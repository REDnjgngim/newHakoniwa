import type { Coordinate, ObjectDisplay, TerrainDisplay } from './terrain-types';
import { TileVisual } from './TileVisual';

type TerrainSummarySize = 'sm' | 'md';

type SizeClassSet = {
    row: string;
    iconBox: string;
    iconImg: string;
};

const SIZE_CLASSES: Record<TerrainSummarySize, SizeClassSet> = {
    sm: {
        row: 'gap-2',
        iconBox: 'size-10',
        iconImg: 'size-8',
    },
    md: {
        row: 'gap-1 p-1',
        iconBox: 'size-11',
        iconImg: 'size-9',
    },
};

export type TerrainSummaryProps = {
    coord: Coordinate;
    terrain: TerrainDisplay;
    objectDisplays?: readonly ObjectDisplay[];
    objectDisplay?: ObjectDisplay;
    sectorName?: string;
    /** sm: ホバーバブル用 / md: コマンド入力ポップアップ用 */
    size?: TerrainSummarySize;
};

/** 地形アイコン・セクター名・座標と地形名（オブジェクトがあればオブジェクト名・規模）をまとめた共通サマリー表示 */
export function TerrainSummary({
    coord,
    terrain,
    objectDisplays,
    objectDisplay,
    sectorName,
    size = 'sm',
}: TerrainSummaryProps) {
    const classes = SIZE_CLASSES[size];
    const layers = objectDisplays ?? (objectDisplay ? [objectDisplay] : []);
    const topObject = layers.at(-1);
    const summaryLabel = topObject
        ? `${topObject.name}${topObject.scaleText ? ` (${topObject.scaleText})` : ''}`
        : terrain.name;

    return (
        <div className={`flex items-center justify-start ${classes.row}`}>
            <div
                className={`flex shrink-0 items-center justify-center rounded-xs bg-[rgba(0,0,0,0.3)] ${classes.iconBox}`}
            >
                <TileVisual
                    terrainImage={terrain.image}
                    terrainName={terrain.name}
                    objectDisplays={layers}
                    className={classes.iconImg}
                />
            </div>
            <div className="min-w-0 flex-1 text-left">
                <div className="truncate text-xs font-bold text-cyan-300">{sectorName ?? '所属不明'}</div>
                <div className="truncate font-mono text-xs text-cyan-200/90 tabular-nums">
                    ({coord.x},{coord.y}) {summaryLabel}
                </div>
            </div>
        </div>
    );
}
