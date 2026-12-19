import asyncio
import contextlib
import sys
from collections.abc import Callable
from typing import Any

# IocpProactor._poll() は address=0 を NULL 扱いしてタイムアウトするため非ゼロ値を渡す
_WAKEUP_SENTINEL = 1
_UNEXPECTED_EVENT_MESSAGE = "GetQueuedCompletionStatus() returned an unexpected event"
_WAKEUP_STATUS_MARKER = f"address={_WAKEUP_SENTINEL:#x}"

_original_new_event_loop: Callable[[], asyncio.AbstractEventLoop] | None = None


def _is_wakeup_sentinel_context(context: dict[str, Any]) -> bool:
    """debug=True 時の wakeup センチネル由来の想定済み通知かどうかを判定する。"""
    return context.get("message") == _UNEXPECTED_EVENT_MESSAGE and _WAKEUP_STATUS_MARKER in str(
        context.get("status", "")
    )


class _NullWakeupSocket:
    """BaseProactorEventLoop の signal.set_wakeup_fd() 呼び出しを安全に no-op 化するダミー。"""

    def fileno(self) -> int:
        return -1


if sys.platform == "win32":
    import _overlapped  # type: ignore[import-not-found]

    class IocpWakeupEventLoop(asyncio.ProactorEventLoop):
        """TCP socketpair を使わず IOCP でスレッド間 wakeup を行う Windows 用イベントループ。"""

        _proactor: Any

        def _make_self_pipe(self) -> None:
            self._ssock = None
            self._csock = _NullWakeupSocket()  # type: ignore[assignment]

        def _close_self_pipe(self) -> None:
            self._ssock = None
            self._csock = None

        def _loop_self_reading(self, f: object = None) -> None:
            pass

        def _write_to_self(self) -> None:
            proactor = self._proactor
            if proactor is None or proactor._iocp is None:
                return
            with contextlib.suppress(OSError):
                _overlapped.PostQueuedCompletionStatus(proactor._iocp, 0, 0, _WAKEUP_SENTINEL)

        def call_exception_handler(self, context: dict[str, Any]) -> None:
            if _is_wakeup_sentinel_context(context):
                return
            super().call_exception_handler(context)

    def _create_iocp_event_loop() -> asyncio.AbstractEventLoop:
        return IocpWakeupEventLoop()


def install_iocp_event_loop() -> None:
    """Windows 環境でソケット不要の IOCP イベントループ生成関数を冪等に設定する。"""
    global _original_new_event_loop
    if sys.platform != "win32":
        return
    if asyncio.events.new_event_loop is _create_iocp_event_loop:
        return
    _original_new_event_loop = asyncio.events.new_event_loop
    asyncio.events.new_event_loop = _create_iocp_event_loop
    asyncio.new_event_loop = _create_iocp_event_loop


def uninstall_iocp_event_loop() -> None:
    """本モジュールが設定した生成関数が有効な場合に限り、元の生成関数へ復元する。"""
    global _original_new_event_loop
    if sys.platform != "win32" or _original_new_event_loop is None:
        return
    if asyncio.events.new_event_loop is not _create_iocp_event_loop:
        return
    asyncio.events.new_event_loop = _original_new_event_loop
    asyncio.new_event_loop = _original_new_event_loop
    _original_new_event_loop = None
