import { useCallback, useEffect, useMemo, useRef, type RefObject } from 'react';
import type { AnimationLoopController, CornerCursorConfig, HoverState } from '../engine/types';
import type { Coordinate } from '@/shared/terrain-types';
import { useAnimationLoop } from './use-animation-loop';

// ============================================================================
// 選択演出のパルス（cursorLoop）とホバーのフェード（hoverFadeLoop）の2本の
// rAF ループをまとめて提供するフック。ホバー変化時の切り替え
// （handleHoverChange）も担い、呼び出し側の loop ref + 同期 useEffect を不要にする。
// cursorLoop はパルス区間外（静止中）の rAF を停止し、setTimeout で次のパルスまで待機する。
// ============================================================================

export type MapAnimationsParams = {
    selectedTileRef: RefObject<Coordinate | null>;
    cursorAnimStartRef: RefObject<number>;
    cursorConfig: Pick<CornerCursorConfig, 'intervalMs' | 'pulseDurationMs'>;
    hoverFadeStartRef: RefObject<number>;
    hoverStateRef: RefObject<HoverState>;
    fadeDurationMs: number;
    renderOverlay: () => void;
};

export type MapAnimationsResult = {
    cursorLoop: AnimationLoopController;
    hoverFadeLoop: AnimationLoopController;
    handleHoverChange: () => void;
};

export function useMapAnimations(params: MapAnimationsParams): MapAnimationsResult {
    const {
        selectedTileRef,
        cursorAnimStartRef,
        cursorConfig,
        hoverFadeStartRef,
        hoverStateRef,
        fadeDurationMs,
        renderOverlay,
    } = params;

    const cursorTimerRef = useRef<number | null>(null);
    const cursorActiveRef = useRef(false);
    const cursorFrameLoopRef = useRef<AnimationLoopController | null>(null);

    const clearCursorTimer = useCallback(() => {
        if (cursorTimerRef.current !== null) {
            window.clearTimeout(cursorTimerRef.current);
            cursorTimerRef.current = null;
        }
    }, []);

    // 選択演出のパルス: パルス区間（pulseDurationMs）のみ rAF で描画し、静止区間は setTimeout で待機する
    const cursorFrameLoop = useAnimationLoop(
        useCallback(
            (nowMs: number, self: AnimationLoopController) => {
                if (!selectedTileRef.current || !cursorActiveRef.current) {
                    cursorActiveRef.current = false;
                    clearCursorTimer();
                    self.stop();
                    return;
                }

                const { intervalMs, pulseDurationMs } = cursorConfig;
                if (intervalMs <= pulseDurationMs) {
                    renderOverlay();
                    return;
                }

                const elapsed = Math.max(0, nowMs - cursorAnimStartRef.current);
                const phase = elapsed % intervalMs;

                if (phase < pulseDurationMs) {
                    renderOverlay();
                    return;
                }

                // パルス終了直後に静止状態(baseScale)を1回描画し、次のパルス開始まで rAF を止める
                renderOverlay();
                self.stop();
                clearCursorTimer();

                const delayMs = Math.max(0, intervalMs - phase);
                cursorTimerRef.current = window.setTimeout(() => {
                    cursorTimerRef.current = null;
                    if (!cursorActiveRef.current || !selectedTileRef.current) return;
                    cursorFrameLoopRef.current?.start();
                }, delayMs);
            },
            [selectedTileRef, cursorAnimStartRef, cursorConfig, renderOverlay, clearCursorTimer]
        )
    );

    useEffect(() => {
        cursorFrameLoopRef.current = cursorFrameLoop;
    }, [cursorFrameLoop]);

    const startCursorLoop = useCallback(() => {
        clearCursorTimer();
        cursorActiveRef.current = true;
        cursorFrameLoop.start();
    }, [clearCursorTimer, cursorFrameLoop]);

    const stopCursorLoop = useCallback(() => {
        cursorActiveRef.current = false;
        clearCursorTimer();
        cursorFrameLoop.stop();
    }, [clearCursorTimer, cursorFrameLoop]);

    const isCursorLoopRunning = useCallback(() => cursorActiveRef.current, []);

    const cursorLoop = useMemo<AnimationLoopController>(
        () => ({
            start: startCursorLoop,
            stop: stopCursorLoop,
            isRunning: isCursorLoopRunning,
        }),
        [startCursorLoop, stopCursorLoop, isCursorLoopRunning]
    );

    // アンマウント時に間欠タイマーを確実に破棄する（rAF は useAnimationLoop 側で停止される）
    useEffect(() => {
        return () => {
            cursorActiveRef.current = false;
            clearCursorTimer();
        };
    }, [clearCursorTimer]);

    // ホバーのフェード: フェード完了時に最後の描画をしてからループを止める
    const hoverFadeLoop = useAnimationLoop(
        useCallback(
            (nowMs: number, self: AnimationLoopController) => {
                if (nowMs - hoverFadeStartRef.current >= fadeDurationMs) {
                    self.stop();
                    renderOverlay();
                    return;
                }
                renderOverlay();
            },
            [hoverFadeStartRef, renderOverlay, fadeDurationMs]
        )
    );

    // ホバー位置が変わったとき: ラインを表示してフェードアウトを開始する（解除時は即座に消す）
    const handleHoverChange = useCallback(() => {
        const hover = hoverStateRef.current;
        if (hover.x === null || hover.y === null) {
            hoverFadeLoop.stop();
            renderOverlay();
            return;
        }

        hoverFadeStartRef.current = performance.now();
        hoverFadeLoop.start();
    }, [hoverStateRef, hoverFadeStartRef, renderOverlay, hoverFadeLoop]);

    return { cursorLoop, hoverFadeLoop, handleHoverChange };
}
