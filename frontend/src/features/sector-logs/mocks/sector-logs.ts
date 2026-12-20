import type { SectorLogItem, SectorLogsPage, SectorLogsQuery } from '../types';

const MOCK_SECTOR_ID = 1;
const ISLAND_NAME = 'サンプル島';

export const MOCK_SECTOR_LOGS: readonly SectorLogItem[] = [
    // --- ターン 15（最新）---
    {
        id: 1501,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 1,
        type: 'command_execute',
        actionId: 1,
        text: `${ISLAND_NAME}(5, 5)で埋め立てを実行しました。`,
        visibility: 'public',
        metadata: {
            command_code: 'RECLAIM',
            command_type: 'normal',
            cost: 150,
            coord: { x: 5, y: 5 },
        },
        createdAt: '2026-12-20T04:00:01Z',
    },
    {
        id: 1502,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 2,
        type: 'terrain_change',
        actionId: 1,
        text: `${ISLAND_NAME}(5, 5)が浅瀬になりました。`,
        visibility: 'public',
        metadata: {
            coord: { x: 5, y: 5 },
            before_terrain: 'sea',
            after_terrain: 'shallow',
            cause: 'command',
            command_code: 'RECLAIM',
        },
        createdAt: '2026-12-20T04:00:01Z',
    },
    {
        id: 1503,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 3,
        type: 'command_execute',
        actionId: 2,
        text: `${ISLAND_NAME}(5, 5)で埋め立てを実行しました。`,
        visibility: 'public',
        metadata: {
            command_code: 'RECLAIM',
            command_type: 'normal',
            cost: 150,
            coord: { x: 5, y: 5 },
        },
        createdAt: '2026-12-20T04:00:02Z',
    },
    {
        id: 1504,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 4,
        type: 'terrain_change',
        actionId: 2,
        text: `${ISLAND_NAME}(5, 5)が荒地になりました。`,
        visibility: 'public',
        metadata: {
            coord: { x: 5, y: 5 },
            before_terrain: 'shallow',
            after_terrain: 'wasteland',
            cause: 'command',
            command_code: 'RECLAIM',
        },
        createdAt: '2026-12-20T04:00:02Z',
    },
    {
        id: 1505,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 5,
        type: 'command_execute',
        actionId: 3,
        text: `${ISLAND_NAME}(8, 7)で整地を実行しました。`,
        visibility: 'public',
        metadata: {
            command_code: 'LEVELING',
            command_type: 'normal',
            cost: 5,
            coord: { x: 8, y: 7 },
        },
        createdAt: '2026-12-20T04:00:03Z',
    },
    {
        id: 1506,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 6,
        type: 'resource_change',
        actionId: 3,
        text: `${ISLAND_NAME}での整地中に、120億円もの埋蔵金が発見されました。`,
        visibility: 'public',
        metadata: {
            resource_type: 'funds',
            delta: 120,
            after_value: 2120,
            cause: 'buried_treasure',
            coord: { x: 8, y: 7 },
            command_code: 'LEVELING',
        },
        createdAt: '2026-12-20T04:00:03Z',
    },
    {
        id: 1507,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 7,
        type: 'command_execute',
        actionId: 4,
        text: `${ISLAND_NAME}で食料輸出を実行しました。`,
        visibility: 'public',
        metadata: {
            command_code: 'EXPORT_FOOD',
            command_type: 'fast',
            cost: 0,
            params: { amount: 1000 },
        },
        createdAt: '2026-12-20T04:00:04Z',
    },
    {
        id: 1508,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 8,
        type: 'resource_change',
        actionId: 4,
        text: `${ISLAND_NAME}で1,000トンの食料を輸出しました。`,
        visibility: 'public',
        metadata: {
            resource_type: 'food',
            delta: -1000,
            after_value: 4200,
            cause: 'export_food',
        },
        createdAt: '2026-12-20T04:00:04Z',
    },
    {
        id: 1509,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 9,
        type: 'resource_change',
        actionId: 4,
        text: `${ISLAND_NAME}で食料輸出により100億円を得ました。`,
        visibility: 'public',
        metadata: {
            resource_type: 'funds',
            delta: 100,
            after_value: 2220,
            cause: 'export_food',
        },
        createdAt: '2026-12-20T04:00:04Z',
    },
    {
        id: 1510,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 10,
        type: 'command_skipped',
        actionId: 5,
        text: `${ISLAND_NAME}(9, 4)の採掘場整備は資金不足のため実行できませんでした。`,
        visibility: 'public',
        metadata: {
            command_code: 'MINE',
            command_type: 'normal',
            reason: 'insufficient_funds',
            coord: { x: 9, y: 4 },
        },
        createdAt: '2026-12-20T04:00:05Z',
    },
    {
        id: 1511,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 11,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}で7,200トンの食料が生産されました。`,
        visibility: 'secret',
        metadata: {
            resource_type: 'food',
            delta: 7200,
            after_value: 11400,
            cause: 'food_production',
        },
        createdAt: '2026-12-20T04:00:06Z',
    },
    {
        id: 1512,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 12,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}で1,400トンもの食料が消費されました。`,
        visibility: 'secret',
        metadata: {
            resource_type: 'food',
            delta: -1400,
            after_value: 10000,
            cause: 'food_consumption',
        },
        createdAt: '2026-12-20T04:00:06Z',
    },
    {
        id: 1513,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 13,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}で240億円の資金収入がありました。`,
        visibility: 'secret',
        metadata: {
            resource_type: 'funds',
            delta: 240,
            after_value: 2460,
            cause: 'funds_income',
        },
        createdAt: '2026-12-20T04:00:06Z',
    },
    {
        id: 1514,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 14,
        type: 'object_change',
        actionId: 0,
        text: `${ISLAND_NAME}(6, 6)の町で人口が300人増加しました（3,500人）。`,
        visibility: 'public',
        metadata: {
            coord: { x: 6, y: 6 },
            object_id: 101,
            object_type: 'town',
            action: 'updated',
            cause: 'natural_growth',
            before_scale: 3200,
            after_scale: 3500,
            delta: 300,
        },
        createdAt: '2026-12-20T04:00:07Z',
    },
    {
        id: 1515,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 15,
        type: 'object_change',
        actionId: 0,
        text: `${ISLAND_NAME}(11, 9)の森が成長しました（9,800本 → 10,000本）。`,
        visibility: 'public',
        metadata: {
            coord: { x: 11, y: 9 },
            object_id: 201,
            object_type: 'woods',
            action: 'updated',
            cause: 'natural_growth',
            before_scale: 9800,
            after_scale: 10000,
            delta: 200,
        },
        createdAt: '2026-12-20T04:00:07Z',
    },
    {
        id: 1516,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 15,
        seq: 16,
        type: 'object_change',
        actionId: 0,
        text: `${ISLAND_NAME}(11, 9)の森が成長しました（10,000本 → 10,200本）。`,
        visibility: 'public',
        metadata: {
            coord: { x: 11, y: 9 },
            object_id: 201,
            object_type: 'woods',
            action: 'updated',
            cause: 'natural_growth',
            before_scale: 10000,
            after_scale: 10200,
            delta: 200,
        },
        createdAt: '2026-12-20T04:00:08Z',
    },
    // --- ターン 14 ---
    {
        id: 1401,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 14,
        seq: 1,
        type: 'command_execute',
        actionId: 1,
        text: `${ISLAND_NAME}(3, 8)で掘削を実行しました。`,
        visibility: 'public',
        metadata: {
            command_code: 'EXCAVATION',
            command_type: 'normal',
            cost: 200,
            coord: { x: 3, y: 8 },
        },
        createdAt: '2026-12-20T03:00:01Z',
    },
    {
        id: 1402,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 14,
        seq: 2,
        type: 'object_change',
        actionId: 1,
        text: `${ISLAND_NAME}(3, 8)の掘削により海底油田が発見されました。`,
        visibility: 'public',
        metadata: {
            coord: { x: 3, y: 8 },
            object_id: 301,
            object_type: 'oil_field',
            action: 'created',
            cause: 'excavation',
        },
        createdAt: '2026-12-20T03:00:01Z',
    },
    {
        id: 1403,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 14,
        seq: 3,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}(3, 8)の海底油田から180億円の収益がありました。`,
        visibility: 'public',
        metadata: {
            resource_type: 'funds',
            delta: 180,
            after_value: 2150,
            cause: 'oil_field_income',
            coord: { x: 3, y: 8 },
            object_id: 301,
            object_type: 'oil_field',
        },
        createdAt: '2026-12-20T03:00:02Z',
    },
    {
        id: 1404,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 14,
        seq: 4,
        type: 'terrain_change',
        actionId: 0,
        text: `${ISLAND_NAME}(4, 9)の浅瀬は浅瀬の法則により海になりました。`,
        visibility: 'public',
        metadata: {
            coord: { x: 4, y: 9 },
            before_terrain: 'shallow',
            after_terrain: 'sea',
            cause: 'shallow_rule',
        },
        createdAt: '2026-12-20T03:00:03Z',
    },
    {
        id: 1405,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 14,
        seq: 5,
        type: 'object_change',
        actionId: 0,
        text: `${ISLAND_NAME}(7, 6)の平地が住民によって開拓されました。`,
        visibility: 'public',
        metadata: {
            coord: { x: 7, y: 6 },
            object_id: 102,
            object_type: 'town',
            action: 'created',
            cause: 'natural_spawn',
            after_scale: 100,
            delta: 100,
        },
        createdAt: '2026-12-20T03:00:04Z',
    },
    // --- ターン 13 ---
    {
        id: 1301,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 13,
        seq: 1,
        type: 'command_execute',
        actionId: 1,
        text: `${ISLAND_NAME}(10, 7)で植林を実行しました。`,
        visibility: 'public',
        metadata: {
            command_code: 'FOREST',
            command_type: 'normal',
            cost: 50,
            coord: { x: 10, y: 7 },
        },
        createdAt: '2026-12-20T02:00:01Z',
    },
    {
        id: 1302,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 13,
        seq: 2,
        type: 'object_change',
        actionId: 1,
        text: `${ISLAND_NAME}(10, 7)に森が建設されました（規模 5,000）。`,
        visibility: 'public',
        metadata: {
            coord: { x: 10, y: 7 },
            object_id: 202,
            object_type: 'woods',
            action: 'created',
            cause: 'command',
            after_scale: 5000,
            delta: 5000,
            command_code: 'FOREST',
        },
        createdAt: '2026-12-20T02:00:01Z',
    },
    {
        id: 1303,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 13,
        seq: 3,
        type: 'object_change',
        actionId: 0,
        text: `${ISLAND_NAME}(3, 2)の海底油田が枯渇しました。`,
        visibility: 'public',
        metadata: {
            coord: { x: 3, y: 2 },
            object_id: 300,
            object_type: 'oil_field',
            action: 'removed',
            cause: 'depletion',
        },
        createdAt: '2026-12-20T02:00:02Z',
    },
    {
        id: 1304,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 13,
        seq: 4,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}で食料の超過分が換金され、60億円を得ました。`,
        visibility: 'secret',
        metadata: {
            resource_type: 'funds',
            delta: 60,
            after_value: 2020,
            cause: 'excess_food_conversion',
        },
        createdAt: '2026-12-20T02:00:03Z',
    },
    {
        id: 1305,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 13,
        seq: 5,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}で資金が上限を超えたため、20億円が切り捨てられました。`,
        visibility: 'secret',
        metadata: {
            resource_type: 'funds',
            delta: -20,
            after_value: 2000,
            cause: 'funds_cap',
        },
        createdAt: '2026-12-20T02:00:03Z',
    },
    // --- ターン 12 ---
    {
        id: 1201,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 12,
        seq: 1,
        type: 'command_skipped',
        actionId: 1,
        text: `${ISLAND_NAME}(2, 2)の農場整備は対象外の地形のため実行できませんでした。`,
        visibility: 'public',
        metadata: {
            command_code: 'FARM',
            command_type: 'normal',
            reason: 'invalid_terrain',
            coord: { x: 2, y: 2 },
        },
        createdAt: '2026-12-20T01:00:01Z',
    },
    {
        id: 1202,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 12,
        seq: 2,
        type: 'object_change',
        actionId: 0,
        text: `${ISLAND_NAME}(6, 6)の町が誘致により200人増加しました（3,200人）。`,
        visibility: 'public',
        metadata: {
            coord: { x: 6, y: 6 },
            object_id: 101,
            object_type: 'town',
            action: 'updated',
            cause: 'attracted_growth',
            before_scale: 3000,
            after_scale: 3200,
            delta: 200,
        },
        createdAt: '2026-12-20T01:00:02Z',
    },
    {
        id: 1203,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 12,
        seq: 3,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}で6,000トンの食料が生産されました。`,
        visibility: 'secret',
        metadata: {
            resource_type: 'food',
            delta: 6000,
            after_value: 6000,
            cause: 'food_production',
        },
        createdAt: '2026-12-20T01:00:03Z',
    },
    {
        id: 1204,
        sectorId: MOCK_SECTOR_ID,
        globalTurn: 12,
        seq: 4,
        type: 'resource_change',
        actionId: 0,
        text: `${ISLAND_NAME}で200億円の資金収入がありました。`,
        visibility: 'secret',
        metadata: {
            resource_type: 'funds',
            delta: 200,
            after_value: 1960,
            cause: 'funds_income',
        },
        createdAt: '2026-12-20T01:00:03Z',
    },
];

function filterByEventTypes(logs: readonly SectorLogItem[], eventTypes?: readonly string[]): SectorLogItem[] {
    if (eventTypes === undefined || eventTypes.length === 0) {
        return [...logs];
    }
    const allowed = new Set(eventTypes);
    return logs.filter((item) => allowed.has(item.type));
}

function sortAscByTurnAndSeq(logs: readonly SectorLogItem[]): SectorLogItem[] {
    return [...logs].sort((a, b) => {
        if (a.globalTurn !== b.globalTurn) {
            return a.globalTurn - b.globalTurn;
        }
        if (a.seq !== b.seq) {
            return a.seq - b.seq;
        }
        return a.id - b.id;
    });
}

function sortDescByTurnAscBySeq(logs: readonly SectorLogItem[]): SectorLogItem[] {
    return [...logs].sort((a, b) => {
        if (a.globalTurn !== b.globalTurn) {
            return b.globalTurn - a.globalTurn;
        }
        if (a.seq !== b.seq) {
            return a.seq - b.seq;
        }
        return a.id - b.id;
    });
}

/**
 * 開発プレビューおよびテスト用にバックエンド互換のページネーションを行うモックローダー。
 */
export async function loadMockSectorLogs(query?: SectorLogsQuery): Promise<SectorLogsPage> {
    const filtered = filterByEventTypes(MOCK_SECTOR_LOGS, query?.eventTypes);

    if (query?.afterTurn !== undefined) {
        const afterTurn = query.afterTurn;
        const afterSeq = query.afterSeq;
        const incremental = filtered.filter((item) => {
            if (item.globalTurn > afterTurn) {
                return true;
            }
            if (item.globalTurn === afterTurn && afterSeq !== undefined) {
                return item.seq > afterSeq;
            }
            return false;
        });
        return {
            sectorId: MOCK_SECTOR_ID,
            logs: sortAscByTurnAndSeq(incremental),
            hasMore: false,
            nextBeforeTurn: null,
        };
    }

    const distinctTurnsDesc = Array.from(new Set(filtered.map((item) => item.globalTurn))).sort((a, b) => b - a);

    if (query?.globalTurn !== undefined) {
        const targetTurn = query.globalTurn;
        const logs = sortDescByTurnAscBySeq(filtered.filter((item) => item.globalTurn === targetTurn));
        const hasMore = distinctTurnsDesc.some((turn) => turn < targetTurn);
        return {
            sectorId: MOCK_SECTOR_ID,
            logs,
            hasMore,
            nextBeforeTurn: hasMore ? targetTurn : null,
        };
    }

    const turnLimit = query?.turnLimit ?? 1;
    const beforeTurn = query?.beforeTurn;
    const candidateTurns =
        beforeTurn !== undefined ? distinctTurnsDesc.filter((turn) => turn < beforeTurn) : distinctTurnsDesc;

    const selectedTurns = candidateTurns.slice(0, turnLimit);
    const selectedTurnSet = new Set(selectedTurns);
    const hasMore = candidateTurns.length > turnLimit;
    const oldestSelectedTurn = selectedTurns.length > 0 ? selectedTurns[selectedTurns.length - 1] : null;

    return {
        sectorId: MOCK_SECTOR_ID,
        logs: sortDescByTurnAscBySeq(filtered.filter((item) => selectedTurnSet.has(item.globalTurn))),
        hasMore,
        nextBeforeTurn: hasMore ? oldestSelectedTurn : null,
    };
}
