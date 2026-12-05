import {
    useState,
    useCallback,
    useRef,
    useEffect,
    useMemo,
    type CSSProperties,
    type PointerEvent as ReactPointerEvent,
    type RefObject,
} from 'react';

export type UseBottomSheetReturn = {
    sheetRef: RefObject<HTMLDivElement | null>;
    sheetHeightVh: number;
    isSheetHidden: boolean;
    isDraggingSheet: boolean;
    sheetCssVars: CSSProperties;
    handleDragHandlePointerDown: (event: ReactPointerEvent<HTMLElement>) => void;
};

// 取っ手のみが見える最小高さ (dvh)
const MIN_SHEET_VH = 2.5;
// ドラッグで広げられる最大高さ (dvh)
const MAX_SHEET_VH = 96;
// この値以下になったらコンテンツを非表示にする閾値 (dvh)
const HIDDEN_THRESHOLD_VH = 8;
// 初期表示時の高さ (dvh)
const INITIAL_SHEET_VH = 50;

export function useBottomSheet(): UseBottomSheetReturn {
    const sheetRef = useRef<HTMLDivElement | null>(null);
    const [sheetHeightVh, setSheetHeightVh] = useState(INITIAL_SHEET_VH);
    const sheetHeightVhRef = useRef(sheetHeightVh);
    useEffect(() => {
        sheetHeightVhRef.current = sheetHeightVh;
    }, [sheetHeightVh]);
    const [isDraggingSheet, setIsDraggingSheet] = useState(false);
    const rafIdRef = useRef<number | null>(null);
    const dragStateRef = useRef<{
        pointerId: number;
        startClientY: number;
        startHeightVh: number;
        latestHeightVh: number;
    } | null>(null);

    useEffect(() => {
        return () => {
            if (rafIdRef.current !== null) {
                window.cancelAnimationFrame(rafIdRef.current);
                rafIdRef.current = null;
            }
        };
    }, []);

    const finishSheetDrag = useCallback((cancelled: boolean) => {
        if (rafIdRef.current !== null) {
            window.cancelAnimationFrame(rafIdRef.current);
            rafIdRef.current = null;
        }
        const state = dragStateRef.current;
        dragStateRef.current = null;
        setIsDraggingSheet(false);
        if (!state) return;

        if (cancelled) {
            sheetHeightVhRef.current = state.startHeightVh;
            const el = sheetRef.current;
            if (el) {
                el.style.setProperty('--sheet-height', `${state.startHeightVh}dvh`);
                el.setAttribute('data-sheet-height-vh', String(Math.round(state.startHeightVh)));
            }
            return;
        }

        // 閾値以下まで下げた場合、取っ手のみが残る最小高さへ吸着させる
        const finalVh = state.latestHeightVh <= HIDDEN_THRESHOLD_VH ? MIN_SHEET_VH : state.latestHeightVh;
        sheetHeightVhRef.current = finalVh;
        const el = sheetRef.current;
        if (el) {
            el.style.setProperty('--sheet-height', `${finalVh}dvh`);
            el.setAttribute('data-sheet-height-vh', String(Math.round(finalVh)));
        }
        setSheetHeightVh(finalVh);
    }, []);

    const handleDragHandlePointerDown = useCallback(
        (event: ReactPointerEvent<HTMLElement>) => {
            if (event.pointerType === 'mouse' && event.button !== 0) return;
            const sourceElement = event.currentTarget;
            try {
                sourceElement?.setPointerCapture?.(event.pointerId);
            } catch {
                // capture不可でも継続する
            }
            const startHeightVh = sheetHeightVhRef.current;
            dragStateRef.current = {
                pointerId: event.pointerId,
                startClientY: event.clientY,
                startHeightVh,
                latestHeightVh: startHeightVh,
            };
            sheetRef.current?.style.setProperty('--sheet-transition', 'none');
            setIsDraggingSheet(true);

            const handlePointerMove = (moveEvent: PointerEvent) => {
                const state = dragStateRef.current;
                if (!state || moveEvent.pointerId !== state.pointerId) return;
                const dyPx = moveEvent.clientY - state.startClientY;
                const viewportH = window.innerHeight || 1;
                const nextVh = Math.max(
                    MIN_SHEET_VH,
                    Math.min(MAX_SHEET_VH, state.startHeightVh - (dyPx / viewportH) * 100)
                );
                state.latestHeightVh = nextVh;
                sheetHeightVhRef.current = nextVh;

                if (rafIdRef.current === null) {
                    rafIdRef.current = window.requestAnimationFrame(() => {
                        rafIdRef.current = null;
                        const el = sheetRef.current;
                        if (!el) return;
                        const currentVh = dragStateRef.current?.latestHeightVh ?? sheetHeightVhRef.current;
                        el.style.setProperty('--sheet-height', `${currentVh}dvh`);
                        el.setAttribute('data-sheet-height-vh', String(Math.round(currentVh)));
                    });
                }
            };
            const handlePointerUp = (upEvent: PointerEvent) => {
                if (dragStateRef.current?.pointerId !== upEvent.pointerId) return;
                window.removeEventListener('pointermove', handlePointerMove);
                window.removeEventListener('pointerup', handlePointerUp);
                window.removeEventListener('pointercancel', handlePointerCancel);
                finishSheetDrag(false);
            };
            const handlePointerCancel = (cancelEvent: PointerEvent) => {
                if (dragStateRef.current?.pointerId !== cancelEvent.pointerId) return;
                window.removeEventListener('pointermove', handlePointerMove);
                window.removeEventListener('pointerup', handlePointerUp);
                window.removeEventListener('pointercancel', handlePointerCancel);
                finishSheetDrag(true);
            };
            window.addEventListener('pointermove', handlePointerMove);
            window.addEventListener('pointerup', handlePointerUp);
            window.addEventListener('pointercancel', handlePointerCancel);
        },
        [finishSheetDrag]
    );

    const isSheetHidden = sheetHeightVh <= HIDDEN_THRESHOLD_VH;

    const sheetCssVars = useMemo<
        CSSProperties & {
            '--sheet-height': string;
            '--sheet-transition': string;
        }
    >(
        () => ({
            '--sheet-height': `${sheetHeightVh}dvh`,
            '--sheet-transition': isDraggingSheet ? 'none' : 'height 0.15s ease-out',
        }),
        [sheetHeightVh, isDraggingSheet]
    );

    return {
        sheetRef,
        sheetHeightVh,
        isSheetHidden,
        sheetCssVars,
        handleDragHandlePointerDown,
        isDraggingSheet,
    };
}
