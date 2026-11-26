from io import BytesIO

from starlette.datastructures import Headers, UploadFile

from app.services.uploads import is_safe_upload_src, save_image, sniff_image


PNG_HEADER = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16


def test_sniff_png() -> None:
    assert sniff_image(PNG_HEADER) == ("image/png", ".png")


def test_sniff_rejects_text() -> None:
    assert sniff_image(b"not-an-image") is None


def test_save_image_writes_png(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.services.uploads.settings.UPLOAD_DIR", str(tmp_path))
    upload = UploadFile(
        file=BytesIO(PNG_HEADER),
        filename="chart.png",
        headers=Headers({"content-type": "image/png"}),
    )
    result = save_image(upload)
    assert result["ok"] is True
    filename = result["data"]["url"].rsplit("/", 1)[-1]
    assert result["data"]["url"] == f"/uploads/editor/{filename}"
    saved = tmp_path / "editor" / filename
    assert saved.is_file()
    assert saved.read_bytes().startswith(b"\x89PNG")


def test_save_image_uses_vercel_blob_when_token_set(monkeypatch) -> None:
    import httpx

    calls: dict = {}

    def fake_put(url, params, content, headers, timeout):
        calls.update(url=url, params=params, content=content, headers=headers)
        return httpx.Response(
            200,
            json={"url": f"https://abc123.public.blob.vercel-storage.com/{params['pathname']}"},
        )

    monkeypatch.setattr("app.services.uploads.settings.BLOB_READ_WRITE_TOKEN", "vercel_blob_rw_abc123_secret")
    monkeypatch.setattr("app.services.uploads.httpx.put", fake_put)
    upload = UploadFile(file=BytesIO(PNG_HEADER), filename="c.png", headers=Headers({"content-type": "image/png"}))
    result = save_image(upload)

    assert result["ok"] is True
    url = result["data"]["url"]
    assert url.startswith("https://abc123.public.blob.vercel-storage.com/editor/")
    assert calls["params"]["pathname"].startswith("editor/")
    assert calls["headers"]["x-vercel-blob-store-id"] == "abc123"
    assert calls["headers"]["x-vercel-blob-access"] == "public"
    assert calls["headers"]["x-content-type"] == "image/png"
    assert is_safe_upload_src(url)


def test_save_image_blob_failure_returns_error(monkeypatch) -> None:
    import httpx

    monkeypatch.setattr("app.services.uploads.settings.BLOB_READ_WRITE_TOKEN", "vercel_blob_rw_abc123_secret")
    monkeypatch.setattr(
        "app.services.uploads.httpx.put",
        lambda *a, **k: httpx.Response(403, json={"error": {"code": "forbidden"}}),
    )
    upload = UploadFile(file=BytesIO(PNG_HEADER), filename="c.png", headers=Headers({"content-type": "image/png"}))
    result = save_image(upload)
    assert result["ok"] is False


def test_save_image_on_vercel_without_blob_token_fails_cleanly(monkeypatch) -> None:
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setattr("app.services.uploads.settings.BLOB_READ_WRITE_TOKEN", "")
    upload = UploadFile(file=BytesIO(PNG_HEADER), filename="c.png", headers=Headers({"content-type": "image/png"}))
    result = save_image(upload)
    assert result == {"ok": False, "message": "media.uploadFailed"}


def test_blob_token_accepts_prefixed_env_name(monkeypatch) -> None:
    from app.services.uploads import blob_token

    monkeypatch.setattr("app.services.uploads.settings.BLOB_READ_WRITE_TOKEN", "")
    monkeypatch.setenv("SARAFI_BLOB_READ_WRITE_TOKEN", "vercel_blob_rw_abc123_secret")
    assert blob_token() == "vercel_blob_rw_abc123_secret"
