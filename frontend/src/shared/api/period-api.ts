import { requestJson } from '@/shared/api-client';
import type { components } from '@/shared/api/generated/openapi';
import type { PeriodState } from '@/shared/period-types';
import { isRecord } from './api-guards';

type PeriodStateResponse = components['schemas']['PeriodStateResponse'];

function isPeriodStateResponse(value: unknown): value is PeriodStateResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.realmId === 'number' &&
        typeof value.periodNo === 'number' &&
        typeof value.globalTurn === 'number' &&
        typeof value.nextTurnAt === 'string'
    );
}

/** 指定された開催（period）の状態を取得する */
export async function fetchPeriodState(realmId: number, periodNo: number): Promise<PeriodState> {
    const data = await requestJson(`/api/realms/${realmId}/periods/${periodNo}`);
    if (!isPeriodStateResponse(data)) {
        throw new Error('開催状態のレスポンス形式が不正です');
    }
    return data;
}

async function postPeriodDebugAction(path: string): Promise<PeriodState> {
    const data = await requestJson(path, {
        method: 'POST',
    });
    if (!isPeriodStateResponse(data)) {
        throw new Error('開催状態のレスポンス形式が不正です');
    }
    return data;
}

/** デバッグ用: 指定された開催（period）のターンを 1 ターン進める */
export async function debugAdvancePeriodTurn(realmId: number, periodNo: number): Promise<PeriodState> {
    return postPeriodDebugAction(`/api/realms/${realmId}/periods/${periodNo}/debug/advance-turn`);
}

/** デバッグ用: 指定された開催のセクター・オブジェクト・予約を初期シード状態へリセットする */
export async function debugResetPeriod(realmId: number, periodNo: number): Promise<PeriodState> {
    return postPeriodDebugAction(`/api/realms/${realmId}/periods/${periodNo}/debug/reset`);
}
