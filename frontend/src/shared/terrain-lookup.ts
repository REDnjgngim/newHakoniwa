import type {
    Coordinate,
    MapObject,
    ObjectDisplay,
    ObjectResolver,
    SectorData,
    TerrainCell,
    TerrainDisplay,
    TerrainResolver,
    TerrainType,
} from './terrain-types';

/** 座標のセルを取得する（範囲外は undefined） */
export function getTerrainCellAt(sector: SectorData, coordinate?: Coordinate): TerrainCell | undefined {
    if (!coordinate) return undefined;
    if (coordinate.x < 0 || coordinate.y < 0) return undefined;
    if (coordinate.x >= sector.mapWidth || coordinate.y >= sector.mapHeight) return undefined;
    return sector.terrainGrid[coordinate.y]?.[coordinate.x];
}

/** コマンド座標に対応する地形種別を取得する（範囲外は undefined） */
export function getTerrainTypeAt(sector: SectorData, coordinate?: Coordinate): TerrainType | undefined {
    return getTerrainCellAt(sector, coordinate)?.type;
}

/** 地形種別を表示用情報に解決する（リゾルバ未指定・未定義の地形は種別名をそのまま使う） */
export function resolveTerrainDisplay(type: TerrainType, resolver?: TerrainResolver): TerrainDisplay {
    const def = resolver?.(type);
    return { name: def?.name ?? type, image: def?.image };
}

/** 指定座標にあるマップオブジェクトを layerId 昇順（同値は元配列順）で解決する */
export function resolveObjectsAt(
    objects: readonly MapObject[],
    coordinate: Coordinate,
    resolver?: ObjectResolver
): ObjectDisplay[] {
    if (!resolver) return [];

    const matched = objects
        .filter((obj) => obj.coordinate.x === coordinate.x && obj.coordinate.y === coordinate.y)
        .sort((a, b) => a.layerId - b.layerId);

    const displays: ObjectDisplay[] = [];
    for (const obj of matched) {
        const display = resolver(obj);
        if (display) displays.push(display);
    }
    return displays;
}

/** 指定座標の最上位レイヤー（layerId 最大、同値は後順）のオブジェクトを解決する */
export function resolveTopObjectAt(
    objects: readonly MapObject[],
    coordinate: Coordinate,
    resolver?: ObjectResolver
): ObjectDisplay | undefined {
    return resolveObjectsAt(objects, coordinate, resolver).at(-1);
}

/** 座標を一意の文字列キーにする（React key / usePresence の getKey 用） */
export function toCoordKey(coord: Coordinate): string {
    return `${coord.x},${coord.y}`;
}
