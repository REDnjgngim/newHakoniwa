import { useCallback, useRef, type PointerEvent } from 'react';
import {
    resolveTerrainDisplay,
    type Coordinate,
    type ObjectResolver,
    type SectorData,
    type TerrainResolver,
} from '@/shared';
import {
    clampPanOffset,
    pixelToTile,
    setupCanvasForDpr,
    useElementSize,
    useHoverTracking,
    useMapAnimations,
    useMapRenderer,
    usePointerPanZoom,
    useTileSelection,
    useWheelZoom,
} from '..';
import type { HoverState, MapSelection, OnSelectTile, ResolvedMapSettings, ViewState } from '..';
import { TerrainBubble } from './TerrainBubble';
import { useTerrainBubble } from '../hooks/use-terrain-bubble';
import { useThrottledRender } from '../hooks/use-throttled-render';

// ============================================================================
// マップ本体（地形レイヤーとオーバーレイレイヤーの2枚のcanvas）。
// セクター地形データと解決済み設定をpropsで受け取り、モックデータを直接参照しない。
// ============================================================================

export type CanvasMapProps = {
    sector: SectorData;
    selectedCoord: Coordinate | null;
    resolveTerrain?: TerrainResolver;
    resolveObject?: ObjectResolver;
    settings: ResolvedMapSettings;
    onSelect?: OnSelectTile;
    sectorName?: string;
};

export function CanvasMap({
    sector,
    selectedCoord,
    resolveTerrain,
    resolveObject,
    settings,
    onSelect,
    sectorName,
}: CanvasMapProps) {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const overlayCanvasRef = useRef<HTMLCanvasElement>(null);
    const containerRef = useRef<HTMLDivElement>(null);
    const sizeRef = useRef<{ width: number; height: number }>({ width: 0, height: 0 });
    const selectedTileRef = useRef<{ x: number; y: number } | null>(null);
    const hoverStateRef = useRef<HoverState>({ x: null, y: null });
    const hoverFadeStartRef = useRef<number>(0); // ホバー位置が変わった時刻(ms)。ここからフェードアウトを始める
    const cursorAnimStartRef = useRef<number>(0); // カーソルアニメーション開始時刻(ms)。パルスの位相計算に使う

    const { mapWidth, mapHeight, terrainGrid, objects } = sector;
    const { theme, tileSize: baseTileSize, initialScale, panLimitMode } = settings.view;

    const viewRef = useRef<ViewState>({ offsetX: 0, offsetY: 0, scale: initialScale });

    const { bubble, onCellHovered, onViewChange } = useTerrainBubble({
        terrainGrid,
        objects,
        resolveObject,
        viewRef,
        baseTileSize,
    });

    const handleSelectTile = useCallback(
        (selection: MapSelection | null) => {
            // 確定したマスにはコマンド入力が開くので、バブルを重ねて出さない
            if (selection) onCellHovered(null);
            onSelect?.(selection);
        },
        [onCellHovered, onSelect]
    );
    const initView = useCallback(
        (canvasW: number, canvasH: number) => {
            const centerMapX = (mapWidth / 2) * baseTileSize + baseTileSize * 0.5;
            const centerMapY = (mapHeight / 2) * baseTileSize + baseTileSize * 0.5;
            viewRef.current = {
                offsetX: centerMapX * initialScale - canvasW / 2,
                offsetY: centerMapY * initialScale - canvasH / 2,
                scale: initialScale,
            };
        },
        [mapWidth, mapHeight, baseTileSize, initialScale]
    );

    const { renderOverlay, renderAll } = useMapRenderer({
        canvasRef,
        overlayCanvasRef,
        sizeRef,
        viewRef,
        selectedTileRef,
        hoverStateRef,
        hoverFadeStartRef,
        cursorAnimStartRef,
        sector,
        settings,
        resolveObject,
    });

    const { cursorLoop, handleHoverChange } = useMapAnimations({
        selectedTileRef,
        cursorAnimStartRef,
        cursorConfig: settings.cornerCursor,
        hoverFadeStartRef,
        hoverStateRef,
        fadeDurationMs: settings.hoverGrid.fadeDurationMs,
        renderOverlay,
    });

    const { scheduleRender, flushRender } = useThrottledRender(renderAll);

    const { handleTileConfirm, clearSelection } = useTileSelection({
        selectedCoord,
        selectedTileRef,
        cursorAnimStartRef,
        cursorLoop,
        terrainGrid,
        onSelect: handleSelectTile,
        renderOverlay,
    });

    // ポインター位置→マス座標の変換（viewはref経由で常に最新の表示状態を参照する）
    const resolveHoverCell = useCallback(
        (localX: number, localY: number) =>
            pixelToTile(localX, localY, viewRef.current, mapWidth, mapHeight, baseTileSize),
        [mapWidth, mapHeight, baseTileSize]
    );

    // ホバー追跡（ポインター操作の共通基盤）。位置が変わったときだけ通知され、ラインの再表示とフェードを開始する
    const { handlePointerMoveForHover, handlePointerLeaveForHover, handleTapForHover } = useHoverTracking(
        hoverStateRef,
        containerRef,
        resolveHoverCell,
        handleHoverChange,
        onCellHovered
    );

    // Canvasサイズをコンテナに追従させ、初回のみ中央揃えを実行
    const handleResize = useCallback(
        (size: { width: number; height: number; isFirst: boolean }) => {
            sizeRef.current = { width: size.width, height: size.height };

            const canvas = canvasRef.current;
            if (canvas) setupCanvasForDpr(canvas, size.width, size.height);
            if (overlayCanvasRef.current) setupCanvasForDpr(overlayCanvasRef.current, size.width, size.height);

            if (size.isFirst) initView(size.width, size.height);

            // リサイズで可視領域が変わってもパン範囲内に収まるよう offset を制限し直す
            if (panLimitMode !== 'none') {
                viewRef.current = clampPanOffset(
                    viewRef.current,
                    size.width,
                    size.height,
                    mapWidth,
                    mapHeight,
                    baseTileSize
                );
            }

            flushRender();
        },
        [initView, flushRender, panLimitMode, mapWidth, mapHeight, baseTileSize]
    );

    // InspectorFrame が full-screen を担うため、container 側の上限は実質撤廃する
    useElementSize(
        containerRef,
        { maxWidth: Number.MAX_SAFE_INTEGER, maxHeight: Number.MAX_SAFE_INTEGER },
        handleResize
    );

    const handleViewChange = useCallback(() => {
        scheduleRender();
        onViewChange();
    }, [scheduleRender, onViewChange]);

    const { handlePointerDown, handlePointerMove, handlePointerUp, isDraggingRef } = usePointerPanZoom(
        containerRef,
        viewRef,
        handleViewChange,
        {
            dragThresholdPx: settings.view.dragThresholdPx,
            minScale: settings.view.minScale,
            maxScale: settings.view.maxScale,
            mapWidth: mapWidth,
            mapHeight: mapHeight,
            tileSize: baseTileSize,
            panLimitMode,
            canvasSize: sizeRef,
        }
    );

    useWheelZoom(containerRef, viewRef, handleViewChange, {
        wheelZoomFactor: settings.view.wheelZoomFactor,
        minScale: settings.view.minScale,
        maxScale: settings.view.maxScale,
        mapWidth: mapWidth,
        mapHeight: mapHeight,
        tileSize: baseTileSize,
        panLimitMode,
        canvasSize: sizeRef,
    });

    const onContainerPointerUp = (e: PointerEvent<HTMLDivElement>) => {
        const wasDragging = isDraggingRef.current;
        handlePointerUp(e);

        // ドラッグ（パン/ピンチ）をクリックと誤認しない
        if (wasDragging) return;

        // マウス・ペンはホバー中のマスをクリックで即確定、タッチは同一マスへの2回目のタップで確定する
        handleTapForHover(e, handleTileConfirm, (cell) => {
            if (!cell) clearSelection();
        });
    };

    return (
        <div className="relative size-full min-h-0">
            <div
                ref={containerRef}
                onPointerDown={handlePointerDown}
                onPointerMove={(e) => {
                    handlePointerMove(e);
                    handlePointerMoveForHover(e);
                }}
                onPointerUp={onContainerPointerUp}
                onPointerCancel={handlePointerUp}
                onPointerLeave={handlePointerLeaveForHover}
                style={{
                    position: 'relative',
                    width: '100%',
                    height: '100%',
                    touchAction: 'none',
                    overflow: 'hidden',
                    border: `1px solid ${theme.border}`,
                    background: theme.background ?? 'transparent',
                    boxSizing: 'border-box',
                    minHeight: 0,
                }}
            >
                <canvas ref={canvasRef} style={{ position: 'absolute', top: 0, left: 0 }} />
                <canvas
                    ref={overlayCanvasRef}
                    style={{ position: 'absolute', top: 0, left: 0, pointerEvents: 'none' }}
                />
                {bubble !== null && (
                    <TerrainBubble
                        coord={bubble.item.selection.coord}
                        terrain={resolveTerrainDisplay(bubble.item.selection.cell.type, resolveTerrain)}
                        objectDisplays={bubble.item.objectDisplays}
                        sectorName={sectorName}
                        anchorPosition={bubble.item.anchor}
                        visible={bubble.visible}
                    />
                )}
            </div>
        </div>
    );
}
