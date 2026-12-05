import { applyCanvasRenderOptions, calcTileRenderSize, getClampedDpr, setupCanvasForDpr } from './canvas';
import { MAP_VIEW_SETTINGS } from './settings';

describe('calcTileRenderSize', () => {
    it('タイルサイズに overlapPx を加えた描画サイズを返す（実測値で固定）', () => {
        expect(calcTileRenderSize(32, MAP_VIEW_SETTINGS.renderOptions)).toBe(32);
        expect(calcTileRenderSize(24, { imageSmoothing: false, overlapPx: 0 })).toBe(24);
        expect(calcTileRenderSize(16, { imageSmoothing: true, overlapPx: 0.5 })).toBe(16.5);
    });
});

describe('applyCanvasRenderOptions', () => {
    it('imageSmoothing の設定をコンテキストへ反映する', () => {
        const ctx = document.createElement('canvas').getContext('2d');
        if (!ctx) throw new Error('Canvas 2D コンテキストのスタブが設定されていない');

        applyCanvasRenderOptions(ctx, { imageSmoothing: false, overlapPx: 0 });
        expect(ctx.imageSmoothingEnabled).toBe(false);

        applyCanvasRenderOptions(ctx, { imageSmoothing: true, overlapPx: 0 });
        expect(ctx.imageSmoothingEnabled).toBe(true);
    });
});

describe('getClampedDpr / setupCanvasForDpr', () => {
    const originalDpr = Object.getOwnPropertyDescriptor(window, 'devicePixelRatio');

    afterEach(() => {
        if (originalDpr) {
            Object.defineProperty(window, 'devicePixelRatio', originalDpr);
        } else {
            Object.defineProperty(window, 'devicePixelRatio', { value: 1, configurable: true });
        }
    });

    it('DPR は最大 2 にキャップされ、0 や未定義時は 1 にフォールバックする', () => {
        Object.defineProperty(window, 'devicePixelRatio', { value: 1, configurable: true });
        expect(getClampedDpr()).toBe(1);

        Object.defineProperty(window, 'devicePixelRatio', { value: 2, configurable: true });
        expect(getClampedDpr()).toBe(2);

        Object.defineProperty(window, 'devicePixelRatio', { value: 3, configurable: true });
        expect(getClampedDpr()).toBe(2);

        Object.defineProperty(window, 'devicePixelRatio', { value: 0, configurable: true });
        expect(getClampedDpr()).toBe(1);
    });

    it('setupCanvasForDpr が上限キャップ済み DPR で解像度・CSSサイズ・transform を設定する', () => {
        Object.defineProperty(window, 'devicePixelRatio', { value: 3, configurable: true });

        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        if (!ctx) throw new Error('Canvas 2D コンテキストのスタブが設定されていない');
        const setTransformSpy = vi.spyOn(ctx, 'setTransform');

        setupCanvasForDpr(canvas, 320, 240);

        expect(canvas.width).toBe(640);
        expect(canvas.height).toBe(480);
        expect(canvas.style.width).toBe('320px');
        expect(canvas.style.height).toBe('240px');
        expect(setTransformSpy).toHaveBeenCalledWith(2, 0, 0, 2, 0, 0);
    });
});
