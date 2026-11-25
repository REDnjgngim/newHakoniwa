import { requestJson } from '@/shared/api-client';
import type { ReservationCommand } from '../../command-reservation/types';
import type {
    PeriodStateResponse,
    SaveCommandsResponse,
    SectorMapResponse,
    SectorOverviewResponse,
} from './sector-api-types';

function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isPeriodStateResponse(value: unknown): value is PeriodStateResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.realmId === 'number' &&
        typeof value.periodNo === 'number' &&
        typeof value.globalTurn === 'number' &&
        typeof value.nextTurnAt === 'string'
    );
}

function isSectorOverviewResponse(value: unknown): value is SectorOverviewResponse {
    if (!isRecord(value)) return false;
    return typeof value.sectorId === 'number' && isRecord(value.status) && Array.isArray(value.commands);
}

function isSectorMapResponse(value: unknown): value is SectorMapResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.sectorId === 'number' &&
        typeof value.mapWidth === 'number' &&
        typeof value.mapHeight === 'number' &&
        Array.isArray(value.terrainGrid) &&
        Array.isArray(value.objects) &&
        Array.isArray(value.units)
    );
}

function isSaveCommandsResponse(value: unknown): value is SaveCommandsResponse {
    if (!isRecord(value)) return false;
    return Array.isArray(value.commands);
}

/** 指定された開催（period）の状態を取得する */
export async function fetchPeriodState(realmId: number, periodNo: number): Promise<PeriodStateResponse> {
    const data = await requestJson(`/api/realms/${realmId}/periods/${periodNo}`);
    if (!isPeriodStateResponse(data)) {
        throw new Error('開催状態のレスポンス形式が不正です');
    }
    return data;
}

/** 指定されたセクターのステータスと予約コマンド一覧を取得する */
export async function fetchSectorOverview(realmId: number, sectorId: number): Promise<SectorOverviewResponse> {
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}`);
    if (!isSectorOverviewResponse(data)) {
        throw new Error('セクター概要のレスポンス形式が不正です');
    }
    return data;
}

/** 指定されたセクターのマップ本体を取得する */
export async function fetchSectorMap(realmId: number, sectorId: number): Promise<SectorMapResponse> {
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}/map`);
    if (!isSectorMapResponse(data)) {
        throw new Error('セクターマップのレスポンス形式が不正です');
    }
    return data;
}

/** 指定されたセクターの予約コマンドを一括保存する */
export async function saveSectorCommands(
    realmId: number,
    sectorId: number,
    commands: ReservationCommand[]
): Promise<SaveCommandsResponse> {
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}/commands`, {
        method: 'PUT',
        body: JSON.stringify({ commands }),
    });
    if (!isSaveCommandsResponse(data)) {
        throw new Error('コマンド保存のレスポンス形式が不正です');
    }
    return data;
}
