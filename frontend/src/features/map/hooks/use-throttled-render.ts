import { useCallback, useEffect, useRef } from 'react';

// ============================================================================
// パン・ズームなどの連続イベントによる描画要求を rAF で 1 フレーム最大 1 回に
// スロットリングするフック。ダーティフラグで不要な再描画を抑止し、
// アンマウント時は予約済み rAF を確実にキャンセルする。
// ============================================================================

export type ThrottledRenderResult = {
    scheduleRender: () => void;
    flushRender: () => void;
};

export function useThrottledRender(renderFn: () => void): ThrottledRenderResult {
    const dirtyRef = useRef(false);
    const rafIdRef = useRef<number | null>(null);
    const renderRef = useRef(renderFn);

    useEffect(() => {
        renderRef.current = renderFn;
    });

    const cancelScheduled = useCallback(() => {
        dirtyRef.current = false;
        if (rafIdRef.current !== null) {
            cancelAnimationFrame(rafIdRef.current);
            rafIdRef.current = null;
        }
    }, []);

    const scheduleRender = useCallback(() => {
        dirtyRef.current = true;
        if (rafIdRef.current !== null) return;

        rafIdRef.current = requestAnimationFrame(() => {
            rafIdRef.current = null;
            if (!dirtyRef.current) return;
            dirtyRef.current = false;
            renderRef.current();
        });
    }, []);

    const flushRender = useCallback(() => {
        cancelScheduled();
        renderRef.current();
    }, [cancelScheduled]);

    useEffect(() => cancelScheduled, [cancelScheduled]);

    return { scheduleRender, flushRender };
}
