import { TERRAIN_IMAGE_MAP } from '@/shared/terrain-images';
import { getTerrainTypeAt, resolveObjectsAt } from '@/shared/terrain-lookup';
import { TileVisual } from '@/shared/TileVisual';
import type { Coordinate, ObjectResolver, SectorData, TerrainDefinition } from '@/shared/terrain-types';

export type TerrainIconProps = {
    coordinate?: Coordinate;
    terrain?: SectorData;
    terrainDefinitions?: readonly TerrainDefinition[];
    resolveObject?: ObjectResolver;
    size?: number;
};

/** コマンド座標の地形とオブジェクトをマップと同じ重ね合わせで表示する */
export function TerrainIcon({ coordinate, terrain, terrainDefinitions, resolveObject, size = 20 }: TerrainIconProps) {
    if (!coordinate || !terrain) return null;
    const terrainType = getTerrainTypeAt(terrain, coordinate);
    if (!terrainType) return null;

    const terrainDef = terrainDefinitions?.find((t) => t.type === terrainType);
    const src = terrainDef?.image ?? TERRAIN_IMAGE_MAP[terrainType];
    const label = terrainDef?.name ?? terrainType;
    const objectDisplays = resolveObjectsAt(terrain.objects, coordinate, resolveObject);
    const sizeClass = size <= 16 ? 'size-4' : 'size-5';

    return (
        <TileVisual
            terrainImage={src}
            terrainName={label}
            objectDisplays={objectDisplays}
            className={`${sizeClass} rounded-[3px] border border-slate-700/70`}
        />
    );
}
