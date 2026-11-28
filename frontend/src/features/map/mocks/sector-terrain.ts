import terrainDataJson from './sector_terrain.json';
import type { SectorTerrainData } from '@/shared/terrain-types';
import { CLASSIC_TERRAINS } from '@/realms/classic';

// ============================================================================
// モックJSONを地形ドメインの型として公開するローダ。
// JSONの文字列は string 型に拡張されるため、既知の地形タイプか検査して絞り込む
// ============================================================================

const TERRAIN_TYPES: readonly string[] = CLASSIC_TERRAINS.map((t) => t.type);

function toTerrainType(value: string): string {
    for (const type of TERRAIN_TYPES) {
        if (type === value) return type;
    }
    throw new Error(`未知の地形タイプです: ${value}`);
}

export const sectorTerrain: SectorTerrainData = {
    ...terrainDataJson,
    terrainGrid: terrainDataJson.terrainGrid.map((row) =>
        row.map((cell) => ({ ...cell, type: toTerrainType(cell.type) }))
    ),
    objects: [],
    units: [],
};
