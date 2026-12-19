import type { PointerEvent as ReactPointerEvent, RefObject } from 'react';
import type {
    Coordinate,
    ObjectDisplay,
    ObjectResolver,
    SectorData,
    TerrainCell,
    TerrainDisplay,
    TerrainResolver,
    TerrainType,
} from '@/shared/terrain-types';
import type { Presence } from '@/shared/presence-types';

// マップ表示・描画設定の型定義
export type MapRenderOptions = {
    /** 画像のスムージング（falseでドット絵をくっきり表示） */
    imageSmoothing: boolean;
    /** サブピクセル描画によるタイルの隙間を防ぐ微小オーバーラップ（px） */
    overlapPx: number;
};

// マップ領域の配色（背景・枠線・地形画像が未ロードのときの代替配色）
export type MapTheme = {
    background?: string;
    border: string;
    fallbackBg: string;
    fallbackBorder: string;
    /** 12×12 グリッド外周のベタ塗り色 */
    outerSea: string;
};

export type MapConfig = {
    tileSize: number;
    initialScale: number;
    minScale: number;
    maxScale: number;
    wheelZoomFactor: number;
    /** ドラッグとクリックを判定する移動距離の閾値（px） */
    dragThresholdPx: number;
    marginTiles: number;
    maxViewportWidth: number;
    maxViewportHeight: number;
    /** パン範囲の制限方式（'none' で制限なし） */
    panLimitMode: PanLimitMode;
    theme: MapTheme;
    renderOptions: MapRenderOptions;
};

// 座標ラベルの描画設定
export type OverlayLabelConfig = {
    fontFamily: string;
    baseFontSize: number;
    minFontSize: number;
    maxFontSize: number;
    fontScaleExponent: number;
    color: string;
    highlightColor: string;
    haloColor: string;
    haloWidth: number;
    shadowColor: string;
    shadowOffsetRatio: number;
    glyphScaleY: number;
    edgeInsetPx: number;
};

export type TerrainCache = {
    canvas: HTMLCanvasElement;
    width: number;
    height: number;
    tileSize: number;
};

export type BuildTerrainCacheParams = {
    sector: SectorData;
    settings: ResolvedMapSettings;
    images: ReadonlyMap<string, HTMLImageElement>;
    resolveObject?: ObjectResolver;
};

export type HoverGridConfig = {
    lineColor: string;
    baseLineWidth: number;
    minLineWidth: number;
    maxLineWidth: number;
    lineWidthScaleExponent: number;
    fadeDurationMs: number;
};

// 選択中タイルを示す角ブラケットカーソルの描画設定
export type CornerCursorConfig = {
    intervalMs: number;
    pulseDurationMs: number;
    bracketLenRatio: number;
    lineWidth: number;
    outlineWidth: number; // 縁取りを含めた外側の線幅(px)
    color: string;
    outlineColor: string;
    baseScale: number;
    peakScale: number;
};

// パン範囲の制限方式。'clamp' は最外周タイルの中心が canvas 中央を跨いで
// 画面外へ出ないよう offset を制限する
export type PanLimitMode = 'none' | 'clamp';

// 12×12 グリッドの外枠を囲む境界ラインの描画設定
export type BoundaryLineConfig = {
    color: string;
    lineWidth: number;
    glowColor: string;
    glowBlur: number;
};

export type ViewState = {
    offsetX: number;
    offsetY: number;
    scale: number;
};

export type TileRange = {
    colStart: number;
    colEnd: number;
    rowStart: number;
    rowEnd: number;
    tileSize: number;
};

// ラベル描画用の表示範囲（描画用の余剰マスは含めない）
export type LabelRange = {
    colStart: number;
    colEnd: number;
    rowStart: number;
    rowEnd: number;
};

// ============================================================================
// 公開API（呼び出し側が注入するデータ・通知）
// ============================================================================

// 選択確定の通知内容（座標とセル情報の両方を渡す）
export type MapSelection = {
    coord: Coordinate;
    cell: TerrainCell;
};

export type OnSelectTile = (selection: MapSelection | null) => void;

// 地形画像マップ（呼び出し側が注入する。全キー必須ではない）
export type TerrainImageMap = Partial<Record<TerrainType, string>>;

// エントリコンポーネントのprops（外部から差し替え可能な入力）
export type HexMapPreviewProps = {
    sector: SectorData;
    /** 選択中のマス（制御コンポーネント。未選択は null） */
    selectedCoord: Coordinate | null;
    /** 地形の表示名・画像の解決方法（ルールから注入する） */
    resolveTerrain?: TerrainResolver;
    /** オブジェクトの表示名・画像キーの解決方法（ルールから注入する） */
    resolveObject?: ObjectResolver;
    settings?: MapSettingsInput;
    terrainImages?: TerrainImageMap;
    /** オブジェクト画像キーと画像URLの対応表（プリロード対象） */
    objectImages?: Record<string, string>;
    onSelect?: OnSelectTile;
    sectorName?: string;
};

// ============================================================================
// 設定の部分上書きと、既定値で解決した後の設定
// ============================================================================

export type DeepPartial<T> = { [Key in keyof T]?: T[Key] extends object ? DeepPartial<T[Key]> : T[Key] };

export type MapSettingsInput = {
    view?: DeepPartial<MapConfig>;
    label?: Partial<OverlayLabelConfig>;
    hoverGrid?: Partial<HoverGridConfig>;
    cornerCursor?: Partial<CornerCursorConfig>;
    boundaryLine?: Partial<BoundaryLineConfig>;
};

// 既定値と注入値をマージし終えた設定（描画側はこれだけを参照する）
export type ResolvedMapSettings = {
    view: MapConfig;
    label: OverlayLabelConfig;
    hoverGrid: HoverGridConfig;
    cornerCursor: CornerCursorConfig;
    boundaryLine: BoundaryLineConfig;
    images: TerrainImageMap;
};

// ============================================================================
// フックの入出力型
// ============================================================================

// ホバー対象のセル座標（マス座標の別名）
export type HoverCell = Coordinate;

// ホバー/タップ1回で表示される地形情報バブルのProps
export type TerrainBubbleProps = {
    coord: Coordinate;
    terrain: TerrainDisplay;
    objectDisplays?: readonly ObjectDisplay[];
    sectorName?: string;
    /** バブルアンカー位置（マスの中心スクリーン座標）。バブルはここから上方向へオフセットして表示する */
    anchorPosition: PopupPosition;
    visible: boolean;
};

// ホバーバブルの表示対象（マス情報と、マス中心のスクリーン座標）
export type TerrainBubbleTarget = {
    selection: MapSelection;
    objectDisplays: ObjectDisplay[];
    anchor: PopupPosition;
};

// ポップアップ配置用の位置情報
export type PopupPosition = {
    x: number;
    y: number;
};

// ホバー中の状態。未ホバー時は x / y に null が入る
export type HoverState = {
    x: number | null;
    y: number | null;
};

// ポインターイベントの要素内ローカル座標（CSS px）
export type PointerLocalPosition = {
    x: number;
    y: number;
};

export type HoverTrackingResult<E extends HTMLElement> = {
    // ホバー状態を設定する（同一セルなら再描画しない）
    setHover: (next: HoverState) => void;
    // ホバーを解除する
    clearHover: () => void;
    // 指定セルがホバー中かどうか
    isHoveredCell: (cell: HoverCell | null) => boolean;
    // イベント位置をセル座標へ変換する（範囲外は null）
    resolveEventCell: (event: ReactPointerEvent<E>) => HoverCell | null;
    // pointermove 用: ホバー位置をポインターに追従させる（タッチでは何もしない）
    handlePointerMoveForHover: (event: ReactPointerEvent<E>) => void;
    // pointerleave 用: ホバーを解除する（タッチでは解除しない）
    handlePointerLeaveForHover: (event?: ReactPointerEvent<E>) => void;
    // pointerup 用: ホバー中と同一セルなら onConfirm、別セルならホバー移動のみ。onTap はセル判定直後に通知
    handleTapForHover: (
        event: ReactPointerEvent<E>,
        onConfirm: (cell: HoverCell) => void,
        onTap?: (cell: HoverCell | null) => void
    ) => void;
};

export type PointerPanZoomResult<E extends HTMLElement> = {
    handlePointerDown: (event: ReactPointerEvent<E>) => void;
    handlePointerMove: (event: ReactPointerEvent<E>) => void;
    handlePointerUp: (event: ReactPointerEvent<E>) => void;
    isDraggingRef: RefObject<boolean>;
};

// ピンチ開始時の表示状態と2本指の中心（開始時を基準に計算する）
export type PinchState = {
    view: ViewState;
    startDist: number;
    centerX: number;
    centerY: number;
};

export type AnimationLoopController = {
    start: () => void;
    stop: () => void;
    isRunning: () => boolean;
};
export type UseTerrainBubbleParams = {
    terrainGrid: SectorData['terrainGrid'];
    objects?: SectorData['objects'];
    resolveObject?: ObjectResolver;
    viewRef: RefObject<ViewState>;
    baseTileSize: number;
    fadeOutDelayMs?: number;
    viewChangeDebounceMs?: number;
};

export type UseTerrainBubbleResult = {
    bubble: Presence<TerrainBubbleTarget> | null;
    onCellHovered: (cell: HoverCell | null) => void;
    onViewChange: () => void;
};
