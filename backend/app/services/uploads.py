import logging
import os
import re
import secrets
import time
import uuid
from pathlib import Path

import httpx
from fastapi import UploadFile

from app.core.config import settings
from app.schemas.common import fail_result, ok_result

MAX_IMAGE_BYTES = 5 * 1024 * 1024
EDITOR_SUBDIR = "editor"
UPLOAD_URL_PREFIX = f"/uploads/{EDITOR_SUBDIR}/"
SAFE_FILENAME = re.compile(r"^[a-f0-9-]{36}\.(jpg|jpeg|png|webp|gif)$")
BLOB_SRC = re.compile(
    r"^https://[a-z0-9]+\.public\.blob\.vercel-storage\.com/"
    + EDITOR_SUBDIR
    + r"/[a-f0-9-]{36}\.(jpg|jpeg|png|webp|gif)$"
)
BLOB_API_URL = "https://vercel.com/api/blob"
BLOB_API_VERSION = "13"

logger = logging.getLogger(__name__)

_MAGIC_TYPES: list[tuple[bytes, str, str]] = [
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
    (b"GIF87a", "image/gif", ".gif"),
    (b"GIF89a", "image/gif", ".gif"),
]


def blob_token() -> str:
    """BLOB_READ_WRITE_TOKEN, or a prefixed variant (e.g. MYSTORE_BLOB_READ_WRITE_TOKEN)
    that Vercel creates when a Blob store is connected with a custom env prefix."""
    token = settings.BLOB_READ_WRITE_TOKEN.strip()
    if token:
        return token
    for name, value in sorted(os.environ.items()):
        if name.endswith("_BLOB_READ_WRITE_TOKEN") and value.strip().startswith("vercel_blob_rw_"):
            return value.strip()
    return ""


def use_blob_storage() -> bool:
    return bool(blob_token())


def upload_dir() -> Path:
    path = Path(settings.UPLOAD_DIR)
    if not path.is_absolute():
        path = Path.cwd() / path
    path.mkdir(parents=True, exist_ok=True)
    (path / EDITOR_SUBDIR).mkdir(parents=True, exist_ok=True)
    return path


def sniff_image(data: bytes) -> tuple[str, str] | None:
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", ".webp"
    for magic, mime, ext in _MAGIC_TYPES:
        if data.startswith(magic):
            return mime, ext
    return None


def is_safe_upload_src(value: str) -> bool:
    src = value.strip()
    if BLOB_SRC.fullmatch(src):
        return True
    if src.startswith(UPLOAD_URL_PREFIX):
        return bool(SAFE_FILENAME.fullmatch(src.removeprefix(UPLOAD_URL_PREFIX)))
    if src.startswith("/api/v1/uploads/"):
        name = src.removeprefix("/api/v1/uploads/")
        return bool(re.fullmatch(r"^[a-f0-9-]{36}(?:\.(?:jpg|jpeg|png|webp|gif))?$", name))
    return False


def save_image(file: UploadFile) -> dict:
    data = file.file.read(MAX_IMAGE_BYTES + 1)
    if not data:
        return fail_result("media.emptyImage")
    if len(data) > MAX_IMAGE_BYTES:
        return fail_result("media.maxSize")

    sniffed = sniff_image(data)
    if sniffed is None:
        return fail_result("media.invalidType")

    mime, ext = sniffed
    filename = f"{uuid.uuid4()}{ext}"
    if use_blob_storage():
        try:
            url = _put_blob(f"{EDITOR_SUBDIR}/{filename}", data, mime)
        except Exception as exc:  # noqa: BLE001 - surface as a normal API failure
            logger.warning("Blob upload failed: %s", exc)
            return fail_result("media.uploadFailed")
        return ok_result({"url": url})

    if settings.is_serverless:
        # Serverless filesystems are read-only; images must go to Vercel Blob.
        logger.error("Image upload needs BLOB_READ_WRITE_TOKEN on Vercel (connect a Blob store)")
        return fail_result("media.uploadFailed")

    try:
        dest = upload_dir() / EDITOR_SUBDIR / filename
        dest.write_bytes(data)
    except OSError as exc:
        logger.error("Could not write upload to %s: %s", settings.UPLOAD_DIR, exc)
        return fail_result("media.uploadFailed")
    return ok_result({"url": f"{UPLOAD_URL_PREFIX}{filename}"})


def _put_blob(pathname: str, data: bytes, content_type: str) -> str:
    """Upload a public file to Vercel Blob (same wire format as the @vercel/blob SDK)."""
    token = blob_token()
    parts = token.split("_")
    store_id = parts[3] if len(parts) > 4 else ""
    headers = {
        "authorization": f"Bearer {token}",
        "x-api-version": BLOB_API_VERSION,
        "x-api-blob-request-id": f"{store_id}:{int(time.time() * 1000)}:{secrets.token_hex(8)}",
        "x-api-blob-request-attempt": "0",
        "x-vercel-blob-access": "public",
        "x-content-type": content_type,
        "x-add-random-suffix": "0",
        "x-allow-overwrite": "0",
    }
    if store_id:
        headers["x-vercel-blob-store-id"] = store_id
    response = httpx.put(
        BLOB_API_URL,
        params={"pathname": pathname},
        content=data,
        headers=headers,
        timeout=30.0,
    )
    if response.status_code != 200:
        raise RuntimeError(f"Vercel Blob responded {response.status_code}: {response.text[:300]}")
    url = response.json().get("url")
    if not isinstance(url, str) or not url.startswith("https://"):
        raise RuntimeError("Vercel Blob response missing url")
    return url
