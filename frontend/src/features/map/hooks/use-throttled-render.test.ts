import { renderHook } from '@testing-library/react';
import { useThrottledRender } from './use-throttled-render';

describe('useThrottledRender', () => {
    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('同一フレーム内の複数回の scheduleRender を 1 回の描画にまとめる', () => {
        const renderFn = vi.fn();
        let rafId = 0;
        const rafCallbacks = new Map<number, FrameRequestCallback>();

        const rafSpy = vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => {
            const id = ++rafId;
            rafCallbacks.set(id, cb);
            return id;
        });

        const { result } = renderHook(() => useThrottledRender(renderFn));

        result.current.scheduleRender();
        result.current.scheduleRender();
        result.current.scheduleRender();

        expect(rafSpy).toHaveBeenCalledTimes(1);
        expect(renderFn).not.toHaveBeenCalled();

        const entry = rafCallbacks.entries().next();
        if (!entry.done) {
            const [id, cb] = entry.value;
            rafCallbacks.delete(id);
            cb(16);
        }

        expect(renderFn).toHaveBeenCalledTimes(1);
    });

    it('flushRender は予約済み rAF をキャンセルして即時描画する', () => {
        const renderFn = vi.fn();
        const rafCallbacks = new Map<number, FrameRequestCallback>();

        vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => {
            rafCallbacks.set(1, cb);
            return 1;
        });
        const cancelSpy = vi.spyOn(window, 'cancelAnimationFrame').mockImplementation((id) => {
            rafCallbacks.delete(id);
        });

        const { result } = renderHook(() => useThrottledRender(renderFn));

        result.current.scheduleRender();
        expect(rafCallbacks.size).toBe(1);

        result.current.flushRender();
        expect(cancelSpy).toHaveBeenCalledWith(1);
        expect(rafCallbacks.size).toBe(0);
        expect(renderFn).toHaveBeenCalledTimes(1);
    });

    it('アンマウント時に未実行の rAF をキャンセルする', () => {
        const renderFn = vi.fn();
        vi.spyOn(window, 'requestAnimationFrame').mockReturnValue(42);
        const cancelSpy = vi.spyOn(window, 'cancelAnimationFrame').mockImplementation(() => {});

        const { result, unmount } = renderHook(() => useThrottledRender(renderFn));
        result.current.scheduleRender();

        unmount();
        expect(cancelSpy).toHaveBeenCalledWith(42);
        expect(renderFn).not.toHaveBeenCalled();
    });
});
