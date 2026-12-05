import type { Coordinate } from '@/shared/terrain-types';
import type { BoundaryLineConfig, OverlayLabelConfig, ViewState } from '../engine/types';
import { drawBoundaryLine } from './boundary-line';
import { drawCoordLabels } from './coord-labels';

// ============================================================================
// 静的オーバーレイ（境界線＋座標ラベル）のオフスクリーンキャッシュ。
// ビュー・キャンバスサイズ・DPR・マップサイズ・選択座標・設定が変化したときのみ
// 再描画し、カーソル点滅やホバーフェード中は drawImage 1回で転送する。
// ============================================================================

export type StaticOverlayParams = {
    view: ViewState;
    width: number;
    height: number;
    dpr: number;
    mapWidth: number;
    mapHeight: number;
    baseTileSize: number;
    selectedTile: Coordinate | null;
    boundaryLine: BoundaryLineConfig;
    label: OverlayLabelConfig;
};

type StaticOverlaySnapshot = {
    offsetX: number;
    offsetY: number;
    scale: number;
    width: number;
    height: number;
    dpr: number;
    mapWidth: number;
    mapHeight: number;
    baseTileSize: number;
    selectedX: number | null;
    selectedY: number | null;
    boundaryLine: BoundaryLineConfig;
    label: OverlayLabelConfig;
};

export type StaticOverlayCache = {
    canvas: HTMLCanvasElement;
    snapshot: StaticOverlaySnapshot | null;
};

export function createStaticOverlayCache(): StaticOverlayCache {
    return {
        canvas: document.createElement('canvas'),
        snapshot: null,
    };
}

function isSnapshotMatch(snapshot: StaticOverlaySnapshot | null, params: StaticOverlayParams): boolean {
    if (!snapshot) return false;
    const selectedX = params.selectedTile?.x ?? null;
    const selectedY = params.selectedTile?.y ?? null;

    return (
        snapshot.offsetX === params.view.offsetX &&
        snapshot.offsetY === params.view.offsetY &&
        snapshot.scale === params.view.scale &&
        snapshot.width === params.width &&
        snapshot.height === params.height &&
        snapshot.dpr === params.dpr &&
        snapshot.mapWidth === params.mapWidth &&
        snapshot.mapHeight === params.mapHeight &&
        snapshot.baseTileSize === params.baseTileSize &&
        snapshot.selectedX === selectedX &&
        snapshot.selectedY === selectedY &&
        snapshot.boundaryLine === params.boundaryLine &&
        snapshot.label === params.label
    );
}

export function getStaticOverlayCanvas(cache: StaticOverlayCache, params: StaticOverlayParams): HTMLCanvasElement {
    if (isSnapshotMatch(cache.snapshot, params)) {
        return cache.canvas;
    }

    const { view, width, height, dpr, mapWidth, mapHeight, baseTileSize, selectedTile, boundaryLine, label } = params;
    const pixelWidth = width * dpr;
    const pixelHeight = height * dpr;

    if (cache.canvas.width !== pixelWidth) {
        cache.canvas.width = pixelWidth;
    }
    if (cache.canvas.height !== pixelHeight) {
        cache.canvas.height = pixelHeight;
    }

    const ctx = cache.canvas.getContext('2d');
    if (ctx) {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, width, height);
        drawBoundaryLine(ctx, view, mapWidth, mapHeight, baseTileSize, boundaryLine);
        drawCoordLabels(ctx, view, width, height, mapWidth, mapHeight, baseTileSize, selectedTile, label);
    }

    cache.snapshot = {
        offsetX: view.offsetX,
        offsetY: view.offsetY,
        scale: view.scale,
        width,
        height,
        dpr,
        mapWidth,
        mapHeight,
        baseTileSize,
        selectedX: selectedTile?.x ?? null,
        selectedY: selectedTile?.y ?? null,
        boundaryLine,
        label,
    };

    return cache.canvas;
}
