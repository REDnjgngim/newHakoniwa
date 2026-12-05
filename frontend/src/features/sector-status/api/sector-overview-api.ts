import { requestJson } from '@/shared/api-client';
import { isRecord } from '@/shared/api/api-guards';
import type { components } from '@/shared/api/generated/openapi';
import {
    isReservationCommandApi,
    toDomainReservationCommand,
} from '../../command-reservation/api/command-reservation-api';
import type { ReservationCommand } from '../../command-reservation/types';
import type { SectorStatus } from '../types';

type SectorStatusApi = components['schemas']['SectorStatusSchema'];
type SectorOverviewResponse = components['schemas']['SectorOverviewResponse'];

function isSectorStatusApi(value: unknown): value is SectorStatusApi {
    if (!isRecord(value)) return false;
    return (
        (value.name === undefined || value.name === null || typeof value.name === 'string') &&
        typeof value.rank === 'number' &&
        typeof value.population === 'number' &&
        typeof value.funds === 'number' &&
        typeof value.food === 'number' &&
        typeof value.area === 'number' &&
        typeof value.farm === 'number' &&
        typeof value.factory === 'number' &&
        typeof value.mine === 'number' &&
        typeof value.unemployed === 'number'
    );
}

function isSectorOverviewResponse(value: unknown): value is SectorOverviewResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.sectorId === 'number' &&
        isSectorStatusApi(value.status) &&
        Array.isArray(value.commands) &&
        value.commands.every(isReservationCommandApi)
    );
}

function toDomainSectorStatus(apiStatus: SectorStatusApi): SectorStatus {
    const status: SectorStatus = {
        rank: apiStatus.rank,
        population: apiStatus.population,
        funds: apiStatus.funds,
        food: apiStatus.food,
        area: apiStatus.area,
        farm: apiStatus.farm,
        factory: apiStatus.factory,
        mine: apiStatus.mine,
        unemployed: apiStatus.unemployed,
    };
    if (typeof apiStatus.name === 'string') {
        status.name = apiStatus.name;
    }
    return status;
}

/** 指定されたセクターのステータスと予約コマンド一覧を取得する */
export async function fetchSectorOverview(
    realmId: number,
    sectorId: number
): Promise<{ sectorId: number; status: SectorStatus; commands: ReservationCommand[] }> {
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}`);
    if (!isSectorOverviewResponse(data)) {
        throw new Error('セクター概要のレスポンス形式が不正です');
    }
    return {
        sectorId: data.sectorId,
        status: toDomainSectorStatus(data.status),
        commands: data.commands.map(toDomainReservationCommand),
    };
}
