import { describe, expect, it } from 'vitest';
import { loadMockSectorLogs } from './mocks/sector-logs';
import { getLatestLogCursor, groupLogsByTurn, mergeLogsById } from './turn-grouping';
import type { SectorLogItem } from './types';

function makeLog(overrides: Partial<SectorLogItem> & { id: number; globalTurn: number; seq: number }): SectorLogItem {
    return {
        sectorId: 1,
        type: 'resource_change',
        actionId: 0,
        text: `ログ ${overrides.id}`,
        visibility: 'public',
        metadata: {},
        createdAt: '2026-12-20T04:00:00Z',
        ...overrides,
    };
}

describe('turn-grouping', () => {
    describe('groupLogsByTurn', () => {
        it('ターン降順・各ターン内は seq 降順（同値は id 降順）でグループ化する', () => {
            const logs = [
                makeLog({ id: 1, globalTurn: 14, seq: 1 }),
                makeLog({ id: 3, globalTurn: 15, seq: 2 }),
                makeLog({ id: 2, globalTurn: 15, seq: 1 }),
                makeLog({ id: 5, globalTurn: 15, seq: 2 }),
                makeLog({ id: 4, globalTurn: 14, seq: 3 }),
            ];

            const grouped = groupLogsByTurn(logs);

            expect(grouped.map((g) => g.globalTurn)).toEqual([15, 14]);
            expect(grouped[0]?.logs.map((l) => [l.seq, l.id])).toEqual([
                [2, 5],
                [2, 3],
                [1, 2],
            ]);
            expect(grouped[1]?.logs.map((l) => [l.seq, l.id])).toEqual([
                [3, 4],
                [1, 1],
            ]);
        });
    });

    describe('getLatestLogCursor', () => {
        it('空配列は null を返す', () => {
            expect(getLatestLogCursor([])).toBeNull();
        });

        it('並び順に関わらず (globalTurn, seq) の最大値を返す', () => {
            const logs = [
                makeLog({ id: 1, globalTurn: 15, seq: 2 }),
                makeLog({ id: 2, globalTurn: 16, seq: 1 }),
                makeLog({ id: 3, globalTurn: 16, seq: 4 }),
                makeLog({ id: 4, globalTurn: 16, seq: 3 }),
            ];

            expect(getLatestLogCursor(logs)).toEqual({ afterTurn: 16, afterSeq: 4 });
        });
    });

    describe('mergeLogsById', () => {
        it('id で重複排除（incoming 優先）し、ターン降順・seq 降順・id 降順で返す', () => {
            const existing = [
                makeLog({ id: 1, globalTurn: 15, seq: 1, text: '旧1' }),
                makeLog({ id: 2, globalTurn: 15, seq: 2, text: '既存2' }),
                makeLog({ id: 3, globalTurn: 14, seq: 5, text: '既存3' }),
            ];
            const incoming = [
                makeLog({ id: 1, globalTurn: 15, seq: 1, text: '新1' }),
                makeLog({ id: 4, globalTurn: 15, seq: 2, text: '新4' }),
                makeLog({ id: 5, globalTurn: 16, seq: 1, text: '新5' }),
            ];

            const merged = mergeLogsById(existing, incoming);

            expect(merged.map((l) => [l.globalTurn, l.seq, l.id, l.text])).toEqual([
                [16, 1, 5, '新5'],
                [15, 2, 4, '新4'],
                [15, 2, 2, '既存2'],
                [15, 1, 1, '新1'],
                [14, 5, 3, '既存3'],
            ]);
        });
    });

    describe('loadMockSectorLogs', () => {
        it('通常取得と globalTurn 指定取得ではターン降順・seq 降順・id 降順で返す', async () => {
            const latestPage = await loadMockSectorLogs({ turnLimit: 2 });
            expect(latestPage.logs.length).toBeGreaterThan(1);
            for (let i = 1; i < latestPage.logs.length; i += 1) {
                const prev = latestPage.logs[i - 1];
                const curr = latestPage.logs[i];
                const isOrdered =
                    prev.globalTurn > curr.globalTurn ||
                    (prev.globalTurn === curr.globalTurn && prev.seq > curr.seq) ||
                    (prev.globalTurn === curr.globalTurn && prev.seq === curr.seq && prev.id >= curr.id);
                expect(isOrdered).toBe(true);
            }

            const turn15Page = await loadMockSectorLogs({ globalTurn: 15 });
            expect(turn15Page.logs.length).toBeGreaterThan(1);
            for (let i = 1; i < turn15Page.logs.length; i += 1) {
                const prev = turn15Page.logs[i - 1];
                const curr = turn15Page.logs[i];
                expect(prev.globalTurn).toBe(15);
                expect(curr.globalTurn).toBe(15);
                const isOrdered = prev.seq > curr.seq || (prev.seq === curr.seq && prev.id >= curr.id);
                expect(isOrdered).toBe(true);
            }
        });

        it('増分取得（afterTurn / afterSeq）ではターン昇順・seq 昇順・id 昇順を維持する', async () => {
            const page = await loadMockSectorLogs({ afterTurn: 14, afterSeq: 2 });
            expect(page.logs.length).toBeGreaterThan(1);
            for (let i = 1; i < page.logs.length; i += 1) {
                const prev = page.logs[i - 1];
                const curr = page.logs[i];
                const isOrdered =
                    prev.globalTurn < curr.globalTurn ||
                    (prev.globalTurn === curr.globalTurn && prev.seq < curr.seq) ||
                    (prev.globalTurn === curr.globalTurn && prev.seq === curr.seq && prev.id <= curr.id);
                expect(isOrdered).toBe(true);
            }
        });
    });
});
