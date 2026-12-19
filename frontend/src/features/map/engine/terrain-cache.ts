import type { MapObject, ObjectDisplay, SectorData } from '@/shared/terrain-types';
import { applyCanvasRenderOptions, calcTileRenderSize } from './canvas';
import { tileToPixel } from './geometry';
import type { BuildTerrainCacheParams, ResolvedMapSettings, TerrainCache } from './types';

function drawObjectFallback(
    ctx: CanvasRenderingContext2D,
    drawX: number,
    drawY: number,
    centerX: number,
    centerY: number,
    renderSize: number,
    obj: MapObject,
    display?: ObjectDisplay
) {
    const label = display?.shortLabel ?? (obj.objectType.slice(0, 1) || '?');
    const inset = 2;
    const boxSize = Math.max(4, renderSize - inset * 2);

    ctx.save();
    ctx.fillStyle = 'rgba(15, 23, 42, 0.55)';
    ctx.fillRect(drawX + inset, drawY + inset, boxSize, boxSize);
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.85)';
    ctx.lineWidth = 1;
    ctx.strokeRect(drawX + inset, drawY + inset, boxSize, boxSize);
    ctx.fillStyle = '#e0f2fe';
    ctx.font = `bold ${Math.max(10, Math.floor(renderSize * 0.45))}px sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, centerX, centerY);
    ctx.restore();
}

export function buildTerrainCache(params: BuildTerrainCacheParams): TerrainCache {
    const { sector, settings, images, resolveObject } = params;
    const { mapWidth, mapHeight, terrainGrid, objects } = sector;
    const { theme, renderOptions, tileSize: baseTileSize } = settings.view;

    const width = (mapWidth + 0.5) * baseTileSize;
    const height = mapHeight * baseTileSize;

    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    if (!ctx) {
        return { canvas, width, height, tileSize: baseTileSize };
    }

    applyCanvasRenderOptions(ctx, renderOptions);

    const tileSize = baseTileSize;
    const renderSize = calcTileRenderSize(tileSize, renderOptions);

    for (let y = 0; y < mapHeight; y++) {
        for (let x = 0; x < mapWidth; x++) {
            const terrain = terrainGrid[y]?.[x];
            const imgSrc = terrain ? settings.images[terrain.type] : undefined;
            const img = imgSrc ? images.get(imgSrc) : undefined;

            const { px, py } = tileToPixel(x, y, { offsetX: 0, offsetY: 0, scale: 1 }, baseTileSize);
            const drawX = px - tileSize / 2;
            const drawY = py - tileSize / 2;

            if (img && img.complete && img.naturalWidth > 0) {
                ctx.drawImage(img, drawX, drawY, renderSize, renderSize);
            } else {
                ctx.fillStyle = theme.fallbackBg;
                ctx.fillRect(drawX, drawY, renderSize, renderSize);
                ctx.strokeStyle = theme.fallbackBorder;
                ctx.strokeRect(drawX, drawY, renderSize, renderSize);
            }
        }
    }

    // 地形の上に layerId 昇順でオブジェクトを重ね描きする
    const sortedObjects = [...objects].sort((a, b) => a.layerId - b.layerId);
    for (const obj of sortedObjects) {
        const { x, y } = obj.coordinate;
        if (x < 0 || y < 0 || x >= mapWidth || y >= mapHeight) continue;

        const { px, py } = tileToPixel(x, y, { offsetX: 0, offsetY: 0, scale: 1 }, baseTileSize);
        const drawX = px - tileSize / 2;
        const drawY = py - tileSize / 2;

        const display = resolveObject?.(obj);
        const imgSrc = display ? (settings.images[display.imageKey] ?? display.image) : settings.images[obj.objectType];
        const img = imgSrc ? images.get(imgSrc) : undefined;

        if (img && img.complete && img.naturalWidth > 0) {
            ctx.drawImage(img, drawX, drawY, renderSize, renderSize);
        } else {
            drawObjectFallback(ctx, drawX, drawY, px, py, renderSize, obj, display);
        }
    }

    return { canvas, width, height, tileSize: baseTileSize };
}

export function getTerrainCacheKey(
    sector: SectorData,
    settings: ResolvedMapSettings,
    images: ReadonlyMap<string, HTMLImageElement>
): string {
    const gridKey = sector.terrainGrid
        .map((row) => row.map((cell) => `${cell.type}${cell.hasImpactMark ? '!' : ''}`).join(','))
        .join(';');
    const objectsKey = sector.objects
        .map(
            (obj) =>
                `${obj.id}@${obj.coordinate.x},${obj.coordinate.y}#${obj.layerId}:${obj.objectType}:${obj.scale ?? ''}`
        )
        .join('|');
    return `${sector.mapWidth}x${sector.mapHeight}:${Object.keys(settings.images).join(',')}:${images.size}:${gridKey}:${objectsKey}`;
}
