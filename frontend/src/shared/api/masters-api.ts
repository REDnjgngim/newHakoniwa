import { requestJson } from '@/shared/api-client';
import type { components } from '@/shared/api/generated/openapi';
import { isRecord } from './api-guards';

export type ClassicMastersResponse = components['schemas']['ClassicMastersResponse'];
export type TerrainMasterDto = components['schemas']['TerrainMasterSchema'];
export type LayerMasterDto = components['schemas']['LayerMasterSchema'];
export type CommandMasterDto = components['schemas']['CommandMasterSchema'];

function isTerrainMasterDto(value: unknown): value is TerrainMasterDto {
    return isRecord(value) && typeof value.terrainType === 'string' && typeof value.name === 'string';
}

function isLayerMasterDto(value: unknown): value is LayerMasterDto {
    return (
        isRecord(value) &&
        typeof value.id === 'number' &&
        typeof value.name === 'string' &&
        typeof value.order === 'number' &&
        typeof value.category === 'string'
    );
}

function isCommandMasterDto(value: unknown): value is CommandMasterDto {
    return (
        isRecord(value) &&
        typeof value.commandCode === 'string' &&
        typeof value.name === 'string' &&
        (value.commandType === 'normal' || value.commandType === 'fast') &&
        typeof value.hasCoordinate === 'boolean' &&
        typeof value.cost === 'number'
    );
}

/** マスタ一覧 API レスポンスの型ガード */
export function isClassicMastersResponse(value: unknown): value is ClassicMastersResponse {
    if (!isRecord(value)) return false;
    return (
        Array.isArray(value.terrains) &&
        value.terrains.every(isTerrainMasterDto) &&
        Array.isArray(value.layers) &&
        value.layers.every(isLayerMasterDto) &&
        Array.isArray(value.commands) &&
        value.commands.every(isCommandMasterDto)
    );
}

/** 指定された realm のマスタ定義一覧を取得する */
export async function fetchRealmMasters(realmId: number): Promise<ClassicMastersResponse> {
    const data = await requestJson(`/api/realms/${realmId}/masters`);
    if (!isClassicMastersResponse(data)) {
        throw new Error('マスタ定義のレスポンス形式が不正です');
    }
    return data;
}
