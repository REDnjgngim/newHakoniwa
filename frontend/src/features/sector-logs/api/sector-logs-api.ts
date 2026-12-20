import { requestJson } from '@/shared/api-client';
import { isRecord } from '@/shared/api/api-guards';
import type { components } from '@/shared/api/generated/openapi';
import type { SectorLogItem, SectorLogVisibility, SectorLogsPage, SectorLogsQuery } from '../types';

type SectorLogsResponse = components['schemas']['SectorLogsResponse'];
type LogItemSchema = components['schemas']['LogItemSchema'];

const INVALID_RESPONSE_MESSAGE = 'セクターログのレスポンス形式が不正です';

function isFiniteNumber(value: unknown): value is number {
    return typeof value === 'number' && Number.isFinite(value);
}

function isSectorLogVisibility(value: unknown): value is SectorLogVisibility {
    return value === 'public' || value === 'secret';
}

function isLogItemSchema(value: unknown): value is LogItemSchema {
    if (!isRecord(value)) {
        return false;
    }
    return (
        isFiniteNumber(value.id) &&
        isFiniteNumber(value.sectorId) &&
        isFiniteNumber(value.globalTurn) &&
        isFiniteNumber(value.seq) &&
        typeof value.type === 'string' &&
        isFiniteNumber(value.actionId) &&
        typeof value.text === 'string' &&
        typeof value.visibility === 'string' &&
        isRecord(value.metadata) &&
        typeof value.createdAt === 'string'
    );
}

function isSectorLogsResponse(value: unknown): value is SectorLogsResponse {
    if (!isRecord(value)) {
        return false;
    }
    const nextBeforeTurn = value.nextBeforeTurn;
    const isValidNextBeforeTurn =
        nextBeforeTurn === undefined || nextBeforeTurn === null || isFiniteNumber(nextBeforeTurn);
    return (
        isFiniteNumber(value.sectorId) &&
        Array.isArray(value.logs) &&
        value.logs.every(isLogItemSchema) &&
        typeof value.hasMore === 'boolean' &&
        isValidNextBeforeTurn
    );
}

function toSectorLogItem(raw: LogItemSchema): SectorLogItem {
    if (!isSectorLogVisibility(raw.visibility)) {
        throw new Error(INVALID_RESPONSE_MESSAGE);
    }
    return {
        id: raw.id,
        sectorId: raw.sectorId,
        globalTurn: raw.globalTurn,
        seq: raw.seq,
        type: raw.type,
        actionId: raw.actionId,
        text: raw.text,
        visibility: raw.visibility,
        metadata: raw.metadata,
        createdAt: raw.createdAt,
    };
}

function buildQueryString(query?: SectorLogsQuery): string {
    if (query === undefined) {
        return '';
    }
    const params = new URLSearchParams();
    if (query.globalTurn !== undefined) {
        params.set('globalTurn', String(query.globalTurn));
    }
    if (query.beforeTurn !== undefined) {
        params.set('beforeTurn', String(query.beforeTurn));
    }
    if (query.turnLimit !== undefined) {
        params.set('turnLimit', String(query.turnLimit));
    }
    if (query.afterTurn !== undefined) {
        params.set('afterTurn', String(query.afterTurn));
    }
    if (query.afterSeq !== undefined) {
        params.set('afterSeq', String(query.afterSeq));
    }
    if (query.eventTypes !== undefined) {
        for (const eventType of query.eventTypes) {
            params.append('eventType', eventType);
        }
    }
    const serialized = params.toString();
    return serialized.length > 0 ? `?${serialized}` : '';
}

/**
 * 指定セクターのログを API から取得し、検証済みのページデータとして返す。
 */
export async function fetchSectorLogs(
    realmId: number,
    sectorId: number,
    query?: SectorLogsQuery
): Promise<SectorLogsPage> {
    const queryString = buildQueryString(query);
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}/logs${queryString}`);
    if (!isSectorLogsResponse(data)) {
        throw new Error(INVALID_RESPONSE_MESSAGE);
    }
    return {
        sectorId: data.sectorId,
        logs: data.logs.map(toSectorLogItem),
        hasMore: data.hasMore,
        nextBeforeTurn: data.nextBeforeTurn ?? null,
    };
}
