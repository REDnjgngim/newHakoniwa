import asyncio
import socket
import sys
import threading
from typing import Any

import anyio
import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.iocp_event_loop import (
    install_iocp_event_loop,
    uninstall_iocp_event_loop,
)


def _forbid_socketpair(*_args: object, **_kwargs: object) -> tuple[socket.socket, socket.socket]:
    raise AssertionError("テスト中のイベントループは socketpair に依存してはいけません")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows IOCP イベントループ専用テスト")
def test_event_loop_wakes_from_worker_thread_without_socketpair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """debug=True かつ socketpair 禁止でも複数回のスレッド間 wakeup をエラーなく完了できる。"""
    monkeypatch.setattr(socket, "socketpair", _forbid_socketpair)
    loop = asyncio.new_event_loop()
    loop.set_debug(True)
    handled_errors: list[dict[str, Any]] = []
    loop.set_exception_handler(lambda _loop, ctx: handled_errors.append(ctx))
    try:

        async def _wait_for_repeated_wakeups() -> list[int]:
            results: list[int] = []
            for index in range(5):
                future: asyncio.Future[int] = loop.create_future()

                def _notify(value: int = index, target: asyncio.Future[int] = future) -> None:
                    loop.call_soon_threadsafe(target.set_result, value)

                thread = threading.Thread(target=_notify)
                thread.start()
                try:
                    results.append(await asyncio.wait_for(future, timeout=2.0))
                finally:
                    thread.join(timeout=2.0)
            return results

        assert loop.run_until_complete(_wait_for_repeated_wakeups()) == [0, 1, 2, 3, 4]
        assert handled_errors == []
    finally:
        loop.close()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows IOCP イベントループ専用テスト")
def test_asyncio_and_anyio_run_work_without_socketpair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """socketpair を禁止した状態で asyncio.run / anyio.run が正常に完了する。"""
    monkeypatch.setattr(socket, "socketpair", _forbid_socketpair)

    async def _asyncio_task(value: int) -> int:
        await asyncio.sleep(0.01)
        return value

    async def _asyncio_main() -> list[int]:
        return list(await asyncio.gather(_asyncio_task(1), _asyncio_task(2)))

    async def _anyio_main() -> str:
        await anyio.sleep(0.01)
        return "anyio-ok"

    assert asyncio.run(_asyncio_main()) == [1, 2]
    assert anyio.run(_anyio_main) == "anyio-ok"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows IOCP イベントループ専用テスト")
def test_fastapi_testclient_lifespan_and_multiple_requests_without_socketpair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """socketpair 禁止でも with TestClient で lifespan と複数リクエストが動作する。"""
    monkeypatch.setattr(socket, "socketpair", _forbid_socketpair)

    with TestClient(app) as client:
        for _ in range(3):
            response = client.get("/api/health")
            assert response.status_code == 200
            assert response.json() == {"status": "ok"}


@pytest.mark.skipif(sys.platform != "win32", reason="Windows IOCP イベントループ専用テスト")
def test_install_and_uninstall_event_loop_restores_original_factory() -> None:
    """install の冪等性と uninstall による元の生成関数への復元を確認する。"""
    installed_factory = asyncio.events.new_event_loop
    try:
        uninstall_iocp_event_loop()
        original_factory = asyncio.events.new_event_loop
        assert original_factory is not installed_factory
        assert asyncio.new_event_loop is original_factory

        install_iocp_event_loop()
        assert asyncio.events.new_event_loop is installed_factory
        assert asyncio.new_event_loop is installed_factory

        # 2 回目の install は既存設定を上書きしない（冪等）
        install_iocp_event_loop()
        assert asyncio.events.new_event_loop is installed_factory

        uninstall_iocp_event_loop()
        assert asyncio.events.new_event_loop is original_factory
        assert asyncio.new_event_loop is original_factory
    finally:
        install_iocp_event_loop()
