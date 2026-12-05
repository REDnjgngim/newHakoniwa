// ============================================================================
// マップエンジンの公開API（barrel）。
// 内部モジュールを `export *` で横断公開せず、名前を明示して境界を明確にする。
// ============================================================================

// 型
export type {
    AnimationLoopController,
    BoundaryLineConfig,
    CornerCursorConfig,
    DeepPartial,
    HexMapPreviewProps,
    HoverCell,
    HoverGridConfig,
    HoverState,
    HoverTrackingResult,
    LabelRange,
    MapConfig,
    MapRenderOptions,
    MapSelection,
    MapSettingsInput,
    MapTheme,
    OnSelectTile,
    OverlayLabelConfig,
    PanLimitMode,
    PinchState,
    PointerLocalPosition,
    PointerPanZoomResult,
    PopupPosition,
    ResolvedMapSettings,
    TerrainBubbleTarget,
    TerrainImageMap,
    TileRange,
    UseTerrainBubbleParams,
    UseTerrainBubbleResult,
    ViewState,
} from './engine/types';
// shared 由来の地形・座標型（中継削除後の直接公開）
export type { Coordinate, SectorData, TerrainCell, TerrainType } from '@/shared/terrain-types';

// 設定
export {
    BOUNDARY_LINE_SETTINGS,
    CORNER_CURSOR_SETTINGS,
    HOVER_GRID_SETTINGS,
    LABEL_SETTINGS,
    MAP_VIEW_SETTINGS,
    resolveMapSettings,
} from './engine/settings';

// 幾何・Canvas
export {
    clamp,
    clampPanOffset,
    distance,
    getVisibleLabelRange,
    getVisibleRange,
    pixelToTile,
    tileToPixel,
    zoomAroundPoint,
} from './engine/geometry';
export {
    applyCanvasRenderOptions,
    calcTileRenderSize,
    getClampedDpr,
    MAX_CANVAS_DPR,
    setupCanvasForDpr,
} from './engine/canvas';

// 描画
export { drawBoundaryLine } from './render/boundary-line';
export { drawCoordLabels, drawLabelText } from './render/coord-labels';
export {
    calcHoverFadeAlpha,
    calcHoverLineWidth,
    drawHoverGuideLines,
    drawHoverHorizontalLines,
    drawHoverVerticalLines,
} from './render/hover-grid';
export { drawCornerCursor, getPulseScale } from './render/corner-cursor';

export { CanvasMap } from './components/CanvasMap';
export type { CanvasMapProps } from './components/CanvasMap';
export { HexMapPreview } from './components/HexMapPreview';
export { TerrainBubble } from './components/TerrainBubble';
export type { TerrainBubbleProps } from './engine/types';

export { getPointerLocalPosition, useHoverTracking } from './hooks/use-hover-tracking';
export { usePointerPanZoom } from './hooks/use-pointer-pan-zoom';
export { useWheelZoom } from './hooks/use-wheel-zoom';
export { useAnimationLoop } from './hooks/use-animation-loop';
export { useElementSize } from './hooks/use-element-size';
export { useTerrainImages } from './hooks/use-terrain-images';
export { useMapRenderer } from './hooks/use-map-renderer';
export { useMapAnimations } from './hooks/use-map-animations';
export { useTileSelection } from './hooks/use-tile-selection';
export { useTerrainBubble } from './hooks/use-terrain-bubble';
export { useThrottledRender } from './hooks/use-throttled-render';
export type { PointerPanZoomSettings } from './hooks/use-pointer-pan-zoom';
export type { WheelZoomSettings } from './hooks/use-wheel-zoom';
export type { ElementSize, ElementSizeLimits } from './hooks/use-element-size';
