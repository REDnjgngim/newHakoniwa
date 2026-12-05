import { renderHook } from '@testing-library/react';
import { useMapAnimations } from './use-map-animations';
import type { Coordinate } from '@/shared/terrain-types';
import type { HoverState } from '../engine/types';

describe('useMapAnimations', () => {
    beforeEach(() => {
        vi.useFakeTimers();
    });

    afterEach(() => {
        vi.useRealTimers();
        vi.restoreAllMocks();
    });

    it('cursorLoop はパルス区間外で rAF を停止し、setTimeout で次のパルス時に再開する', () => {
        const selectedTileRef: { current: Coordinate | null } = { current: { x: 1, y: 2 } };
        const cursorAnimStartRef = { current: 1000 };
        const hoverFadeStartRef = { current: 0 };
        const hoverStateRef: { current: HoverState } = { current: { x: null, y: null } };
        const renderOverlay = vi.fn();

        let rafId = 0;
        const rafCallbacks = new Map<number, FrameRequestCallback>();
        const rafSpy = vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => {
            const id = ++rafId;
            rafCallbacks.set(id, cb);
            return id;
        });
        const cancelSpy = vi.spyOn(window, 'cancelAnimationFrame').mockImplementation((id) => {
            rafCallbacks.delete(id);
        });

        const flushNextRaf = (nowMs: number) => {
            const entry = rafCallbacks.entries().next();
            if (entry.done) return false;
            const [id, cb] = entry.value;
            rafCallbacks.delete(id);
            cb(nowMs);
            return true;
        };

        const { result, unmount } = renderHook(() =>
            useMapAnimations({
                selectedTileRef,
                cursorAnimStartRef,
                cursorConfig: { intervalMs: 2000, pulseDurationMs: 200 },
                hoverFadeStartRef,
                hoverStateRef,
                fadeDurationMs: 1000,
                renderOverlay,
            })
        );

        result.current.cursorLoop.start();
        expect(rafCallbacks.size).toBe(1);
        expect(result.current.cursorLoop.isRunning()).toBe(true);

        // パルス区間内 (elapsed = 50ms)
        expect(flushNextRaf(1050)).toBe(true);
        expect(renderOverlay).toHaveBeenCalledTimes(1);
        expect(rafCallbacks.size).toBe(1);

        // パルス区間終了 (elapsed = 210ms) -> 静止状態を1回描画し、rAF停止・1790ms後にタイマー予約
        expect(flushNextRaf(1210)).toBe(true);
        expect(renderOverlay).toHaveBeenCalledTimes(2);
        expect(rafCallbacks.size).toBe(0);
        expect(result.current.cursorLoop.isRunning()).toBe(true);

        // 1789ms 時点ではまだ rAF は再開しない
        vi.advanceTimersByTime(1789);
        expect(rafCallbacks.size).toBe(0);

        // 1790ms 到達で次のパルスの rAF が再開する
        vi.advanceTimersByTime(1);
        expect(rafCallbacks.size).toBe(1);

        // 選択解除時はタイマー・rAF ともに停止する
        selectedTileRef.current = null;
        result.current.cursorLoop.stop();
        expect(rafCallbacks.size).toBe(0);
        expect(result.current.cursorLoop.isRunning()).toBe(false);
        expect(cancelSpy).toHaveBeenCalled();

        // 再開後にアンマウントしてもタイマー・rAF がリークしない
        selectedTileRef.current = { x: 0, y: 0 };
        cursorAnimStartRef.current = 3000;
        result.current.cursorLoop.start();
        expect(flushNextRaf(3210)).toBe(true);
        expect(rafCallbacks.size).toBe(0);

        const rafCountBeforeUnmount = rafSpy.mock.calls.length;
        unmount();
        vi.advanceTimersByTime(5000);
        expect(rafSpy.mock.calls.length).toBe(rafCountBeforeUnmount);
    });
});
