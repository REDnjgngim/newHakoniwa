import type { MapRenderOptions } from './types';

// Canvas描画オプションの適用処理
export function applyCanvasRenderOptions(ctx: CanvasRenderingContext2D, options: MapRenderOptions) {
    ctx.imageSmoothingEnabled = options.imageSmoothing;
}

// サブピクセルの隙間防止オーバーラップを考慮したタイル描画サイズの算出
export function calcTileRenderSize(tileSize: number, options: MapRenderOptions): number {
    return tileSize + options.overlapPx;
}

// 高DPR端末での過度なピクセル数・描画負荷を抑えるため、DPRに上限を設ける
export const MAX_CANVAS_DPR = 2;

export function getClampedDpr(): number {
    return Math.min(window.devicePixelRatio || 1, MAX_CANVAS_DPR);
}

// Canvasの内部解像度をDPRに合わせ、CSSサイズと描画座標系(CSS px)を設定する
export function setupCanvasForDpr(canvas: HTMLCanvasElement, w: number, h: number): void {
    const dpr = getClampedDpr();
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
    canvas.getContext('2d')?.setTransform(dpr, 0, 0, dpr, 0, 0);
}
