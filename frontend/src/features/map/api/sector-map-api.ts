import { requestJson } from '@/shared/api-client';
import type { components } from '@/shared/api/generated/openapi';
import { isCoordinate, isRecord } from '@/shared/api/api-guards';
import type { Coordinate, LayerDefinition, MapObject, SectorData, TerrainCell, Unit } from '@/shared/terrain-types';

type SectorMapResponse = components['schemas']['SectorMapResponse'];

type MapObjectApi = {
    id: string;
    coordinate: Coordinate;
    layerId: number;
    objectType: string;
    scale?: number | null;
    level?: number | null;
};

function isTerrainCellApi(value: unknown): value is { type: string; hasImpactMark?: boolean | null } {
    if (!isRecord(value)) return false;
    return (
        typeof value.type === 'string' &&
        (value.hasImpactMark === undefined || value.hasImpactMark === null || typeof value.hasImpactMark === 'boolean')
    );
}

function isLayerApi(value: unknown): value is { id: number; name: string; order: number; category?: string | null } {
    if (!isRecord(value)) return false;
    return (
        typeof value.id === 'number' &&
        typeof value.name === 'string' &&
        typeof value.order === 'number' &&
        (value.category === undefined || value.category === null || typeof value.category === 'string')
    );
}

function isMapObject(value: unknown): value is MapObjectApi {
    if (!isRecord(value)) return false;
    return (
        typeof value.id === 'string' &&
        isCoordinate(value.coordinate) &&
        typeof value.layerId === 'number' &&
        typeof value.objectType === 'string' &&
        (value.scale === undefined || value.scale === null || typeof value.scale === 'number') &&
        (value.level === undefined || value.level === null || typeof value.level === 'number')
    );
}

function isUnit(value: unknown): value is Unit {
    if (!isRecord(value)) return false;
    return (
        typeof value.id === 'string' &&
        isCoordinate(value.coordinate) &&
        typeof value.layerId === 'number' &&
        typeof value.category === 'string' &&
        typeof value.unitTypeId === 'string' &&
        (value.hp === undefined || typeof value.hp === 'number')
    );
}

function isSectorMapResponse(value: unknown): value is SectorMapResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.sectorId === 'number' &&
        typeof value.mapWidth === 'number' &&
        typeof value.mapHeight === 'number' &&
        Array.isArray(value.terrainGrid) &&
        value.terrainGrid.every((row) => Array.isArray(row) && row.every(isTerrainCellApi)) &&
        Array.isArray(value.objects) &&
        Array.isArray(value.units) &&
        (value.layers === undefined ||
            value.layers === null ||
            (Array.isArray(value.layers) && value.layers.every(isLayerApi)))
    );
}

function toDomainSectorMap(apiMap: SectorMapResponse): SectorData {
    const terrainGrid: TerrainCell[][] = apiMap.terrainGrid.map((row) =>
        row.map((cell) => {
            const terrainCell: TerrainCell = { type: cell.type };
            if (typeof cell.hasImpactMark === 'boolean') {
                terrainCell.hasImpactMark = cell.hasImpactMark;
            }
            return terrainCell;
        })
    );

    const sectorData: SectorData = {
        sectorId: apiMap.sectorId,
        mapWidth: apiMap.mapWidth,
        mapHeight: apiMap.mapHeight,
        terrainGrid,
        objects: (apiMap.objects ?? []).filter(isMapObject).map((obj) => {
            const item: MapObject = {
                id: obj.id,
                coordinate: obj.coordinate,
                layerId: obj.layerId,
                objectType: obj.objectType,
            };
            if (typeof obj.scale === 'number') {
                item.scale = obj.scale;
            }
            if (typeof obj.level === 'number') {
                item.level = obj.level;
            }
            return item;
        }),
        units: (apiMap.units ?? []).filter(isUnit),
    };

    if (apiMap.layers != null) {
        const layers: LayerDefinition[] = apiMap.layers.map((layer) => {
            const item: LayerDefinition = {
                id: layer.id,
                name: layer.name,
                order: layer.order,
            };
            if (typeof layer.category === 'string') {
                item.category = layer.category;
            }
            return item;
        });
        sectorData.layers = layers;
    }

    return sectorData;
}

/** 指定されたセクターのマップ本体を取得する */
export async function fetchSectorMap(realmId: number, sectorId: number): Promise<SectorData> {
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}/map`);
    if (!isSectorMapResponse(data)) {
        throw new Error('セクターマップのレスポンス形式が不正です');
    }
    return toDomainSectorMap(data);
}
