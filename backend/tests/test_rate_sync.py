from datetime import UTC, datetime, timedelta

from app.services.rate_sync import compute_backoff_delay, compute_is_stale


def test_compute_is_stale_when_never_synced() -> None:
    now = datetime.now(UTC)
    assert compute_is_stale(None, now, 90) is True


def test_compute_is_stale_when_recent() -> None:
    now = datetime.now(UTC)
    last = now - timedelta(seconds=30)
    assert compute_is_stale(last, now, 90) is False


def test_compute_is_stale_when_old() -> None:
    now = datetime.now(UTC)
    last = now - timedelta(seconds=120)
    assert compute_is_stale(last, now, 90) is True


def test_compute_backoff_delay_resets_on_success() -> None:
    assert compute_backoff_delay(0, 30, 300) == 30


def test_compute_backoff_delay_exponential() -> None:
    assert compute_backoff_delay(1, 30, 300) == 30
    assert compute_backoff_delay(2, 30, 300) == 60
    assert compute_backoff_delay(3, 30, 300) == 120
    assert compute_backoff_delay(4, 30, 300) == 240
    assert compute_backoff_delay(5, 30, 300) == 300


def test_on_demand_refresh_runs_once_then_skips_until_stale(monkeypatch) -> None:
    import asyncio

    from app.services import rate_sync

    calls: list[str] = []

    async def fake_run(source_key=None):
        calls.append(source_key)
        rate_sync.sync_status_by_source[source_key].last_success_at = datetime.now(UTC)
        return {"ok": True}

    source = next(iter(rate_sync.sync_status_by_source))
    monkeypatch.setattr(rate_sync.settings, "RATE_SYNC_MODE", "on_demand")
    monkeypatch.setattr(rate_sync.settings, "RATE_SYNC_ENABLED", True)
    monkeypatch.setattr(rate_sync, "run_rate_sync", fake_run)
    monkeypatch.setattr(rate_sync.sync_status_by_source[source], "last_success_at", None)

    asyncio.run(rate_sync.refresh_rates_if_stale(source))
    asyncio.run(rate_sync.refresh_rates_if_stale(source))
    assert calls == [source]


def test_on_demand_refresh_noop_in_loop_mode(monkeypatch) -> None:
    import asyncio

    from app.services import rate_sync

    async def boom(source_key=None):
        raise AssertionError("should not run")

    monkeypatch.setattr(rate_sync.settings, "RATE_SYNC_MODE", "loop")
    monkeypatch.setattr(rate_sync, "run_rate_sync", boom)
    asyncio.run(rate_sync.refresh_rates_if_stale(next(iter(rate_sync.sync_status_by_source))))
