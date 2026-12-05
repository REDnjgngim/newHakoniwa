import { act, renderHook } from '@testing-library/react';
import { useBottomSheet } from './use-bottom-sheet';

describe('useBottomSheet 基本動作', () => {
    const originalInnerHeight = window.innerHeight;

    beforeEach(() => {
        Object.defineProperty(window, 'innerHeight', {
            configurable: true,
            writable: true,
            value: 1000,
        });
    });

    afterEach(() => {
        Object.defineProperty(window, 'innerHeight', {
            configurable: true,
            writable: true,
            value: originalInnerHeight,
        });
    });

    it('初期高さは 50vh', () => {
        const { result } = renderHook(() => useBottomSheet());
        expect(result.current.sheetHeightVh).toBe(50);
        expect(result.current.isSheetHidden).toBe(false);
    });

    it('Pointer down でドラッグ開始', () => {
        const { result } = renderHook(() => useBottomSheet());
        const el = document.createElement('div');
        const event = new PointerEvent('pointerdown', {
            bubbles: true,
            clientY: 100,
            pointerId: 1,
        }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
        Object.defineProperty(event, 'target', { value: el });
        Object.defineProperty(event, 'currentTarget', { value: el });
        act(() => {
            result.current.handleDragHandlePointerDown(event);
        });
        expect(result.current.isDraggingSheet).toBe(true);
    });

    it('Pointer move で高さがクランプされる（MAX）', () => {
        const { result } = renderHook(() => useBottomSheet());
        const sheetEl = document.createElement('div');
        result.current.sheetRef.current = sheetEl;
        const el = document.createElement('div');
        const event = new PointerEvent('pointerdown', {
            bubbles: true,
            clientY: 100,
            pointerId: 1,
        }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
        Object.defineProperty(event, 'target', { value: el });
        Object.defineProperty(event, 'currentTarget', { value: el });
        act(() => result.current.handleDragHandlePointerDown(event));
        // 上方向に大きくドラッグ
        const move = new PointerEvent('pointermove', { bubbles: true, clientY: 0, pointerId: 1 });
        act(() => window.dispatchEvent(move));
        // ドラッグ中は React state が更新されない
        expect(result.current.sheetHeightVh).toBe(50);

        const up = new PointerEvent('pointerup', { bubbles: true, clientY: 0, pointerId: 1 });
        act(() => window.dispatchEvent(up));
        expect(result.current.sheetHeightVh).toBeLessThanOrEqual(96);
        expect(result.current.sheetHeightVh).toBeGreaterThanOrEqual(2.5);
    });

    it('ドラッグ中は React state を更新せず rAF 経由で --sheet-height CSS 変数を更新する', () => {
        const rafCallbacks: FrameRequestCallback[] = [];
        const rafSpy = vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => {
            rafCallbacks.push(cb);
            return rafCallbacks.length;
        });

        try {
            const { result } = renderHook(() => useBottomSheet());
            const sheetEl = document.createElement('div');
            result.current.sheetRef.current = sheetEl;

            const el = document.createElement('div');
            const event = new PointerEvent('pointerdown', {
                bubbles: true,
                clientY: 100,
                pointerId: 1,
            }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
            Object.defineProperty(event, 'target', { value: el });
            Object.defineProperty(event, 'currentTarget', { value: el });

            act(() => result.current.handleDragHandlePointerDown(event));

            // 50vh -> 30vh (clientY: 100 + 200 = 300)
            act(() =>
                window.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientY: 300, pointerId: 1 }))
            );
            // 連続 move でも rAF は 1 回だけ予約される
            act(() =>
                window.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientY: 250, pointerId: 1 }))
            );
            expect(rafSpy).toHaveBeenCalledTimes(1);
            // React state は確定前なので 50 のまま
            expect(result.current.sheetHeightVh).toBe(50);

            // rAF コールバック実行で CSS 変数に最新値 (35dvh) が反映される
            act(() => {
                rafCallbacks[0]?.(16);
            });
            expect(sheetEl.style.getPropertyValue('--sheet-height')).toBe('35dvh');
            expect(result.current.sheetHeightVh).toBe(50);

            // pointerup で React state が確定する
            act(() =>
                window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientY: 250, pointerId: 1 }))
            );
            expect(result.current.sheetHeightVh).toBe(35);
            expect(sheetEl.style.getPropertyValue('--sheet-height')).toBe('35dvh');
        } finally {
            rafSpy.mockRestore();
        }
    });

    it('キャンセルで復帰（pointer cancel）', () => {
        const { result } = renderHook(() => useBottomSheet());
        const el = document.createElement('div');
        const event = new PointerEvent('pointerdown', {
            bubbles: true,
            clientY: 100,
            pointerId: 1,
        }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
        Object.defineProperty(event, 'target', { value: el });
        Object.defineProperty(event, 'currentTarget', { value: el });
        act(() => result.current.handleDragHandlePointerDown(event));
        const cancel = new PointerEvent('pointercancel', { bubbles: true, clientY: 100, pointerId: 1 });
        act(() => window.dispatchEvent(cancel));
        expect(result.current.isDraggingSheet).toBe(false);
    });

    describe('吸着・非表示・アニメーション', () => {
        it('閾値以下（8vh以下）まで下げると最小高さ（2.5vh）に吸着する', () => {
            const { result } = renderHook(() => useBottomSheet());
            const el = document.createElement('div');
            const event = new PointerEvent('pointerdown', {
                bubbles: true,
                clientY: 100,
                pointerId: 1,
            }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
            Object.defineProperty(event, 'target', { value: el });
            Object.defineProperty(event, 'currentTarget', { value: el });

            act(() => result.current.handleDragHandlePointerDown(event));

            // innerHeight=1000px のため 10px = 1vh。
            // 初期高さ 50vh から 6vh（<= 8vh）にするには 44vh (440px) 下げる。clientY: 100 + 440 = 540
            const move = new PointerEvent('pointermove', { bubbles: true, clientY: 540, pointerId: 1 });
            act(() => window.dispatchEvent(move));

            // ドラッグ中は state を再レンダリングしない
            expect(result.current.sheetHeightVh).toBe(50);

            // 指を離して吸着（finishSheetDrag）
            const up = new PointerEvent('pointerup', { bubbles: true, clientY: 540, pointerId: 1 });
            act(() => window.dispatchEvent(up));

            expect(result.current.isDraggingSheet).toBe(false);
            expect(result.current.sheetHeightVh).toBe(2.5);
            expect(result.current.isSheetHidden).toBe(true);
        });

        it('閾値より上で離した場合は吸着せずその時の高さを維持する', () => {
            const { result } = renderHook(() => useBottomSheet());
            const el = document.createElement('div');
            const event = new PointerEvent('pointerdown', {
                bubbles: true,
                clientY: 100,
                pointerId: 1,
            }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
            Object.defineProperty(event, 'target', { value: el });
            Object.defineProperty(event, 'currentTarget', { value: el });

            act(() => result.current.handleDragHandlePointerDown(event));

            // 50vh から 20vh (200px) 下げて 30vh にする。clientY: 100 + 200 = 300
            const move = new PointerEvent('pointermove', { bubbles: true, clientY: 300, pointerId: 1 });
            act(() => window.dispatchEvent(move));

            const up = new PointerEvent('pointerup', { bubbles: true, clientY: 300, pointerId: 1 });
            act(() => window.dispatchEvent(up));

            expect(result.current.isDraggingSheet).toBe(false);
            expect(result.current.sheetHeightVh).toBe(30);
            expect(result.current.isSheetHidden).toBe(false);
        });

        it('非表示判定の境界値（8vh以下でtrue、8vh超でfalse）', () => {
            const { result } = renderHook(() => useBottomSheet());
            const el = document.createElement('div');
            const startEvent = new PointerEvent('pointerdown', {
                bubbles: true,
                clientY: 100,
                pointerId: 1,
            }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
            Object.defineProperty(startEvent, 'target', { value: el });
            Object.defineProperty(startEvent, 'currentTarget', { value: el });

            act(() => result.current.handleDragHandlePointerDown(startEvent));

            // 8vh になるように移動して確定 (50vh - 42vh = 8vh -> clientY: 100 + 420 = 520)
            act(() =>
                window.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientY: 520, pointerId: 1 }))
            );
            act(() =>
                window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientY: 520, pointerId: 1 }))
            );
            expect(result.current.sheetHeightVh).toBe(2.5);
            expect(result.current.isSheetHidden).toBe(true);

            // 再度ドラッグして 8.1vh に移動して確定 (2.5vh + 5.6vh = 8.1vh -> clientY: 100 - 56 = 44)
            const nextEvent = new PointerEvent('pointerdown', {
                bubbles: true,
                clientY: 100,
                pointerId: 2,
            }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
            Object.defineProperty(nextEvent, 'target', { value: el });
            Object.defineProperty(nextEvent, 'currentTarget', { value: el });
            act(() => result.current.handleDragHandlePointerDown(nextEvent));

            act(() =>
                window.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientY: 44, pointerId: 2 }))
            );
            act(() =>
                window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientY: 44, pointerId: 2 }))
            );
            expect(result.current.sheetHeightVh).toBeCloseTo(8.1);
            expect(result.current.isSheetHidden).toBe(false);
        });

        it('ドラッグ中は遷移アニメーションが無効（none）、非ドラッグ時は有効', () => {
            const { result } = renderHook(() => useBottomSheet());
            // CSS カスタムプロパティは CSSProperties の静的型に存在しないため Record 経由で参照
            const cssVars = () => result.current.sheetCssVars as Record<string, string>;
            expect(cssVars()['--sheet-transition']).toBe('height 0.15s ease-out');

            const el = document.createElement('div');
            const event = new PointerEvent('pointerdown', {
                bubbles: true,
                clientY: 100,
                pointerId: 1,
            }) as unknown as Parameters<typeof result.current.handleDragHandlePointerDown>[0];
            Object.defineProperty(event, 'target', { value: el });
            Object.defineProperty(event, 'currentTarget', { value: el });

            act(() => result.current.handleDragHandlePointerDown(event));
            expect(cssVars()['--sheet-transition']).toBe('none');

            const up = new PointerEvent('pointerup', { bubbles: true, clientY: 100, pointerId: 1 });
            act(() => window.dispatchEvent(up));
            expect(cssVars()['--sheet-transition']).toBe('height 0.15s ease-out');
        });
    });
});
