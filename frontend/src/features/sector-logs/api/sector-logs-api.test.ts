import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchSectorLogs } from './sector-logs-api';

function createValidLogItem(overrides?: Partial<Record<string, unknown>>) {
    return {
        id: 1,
        sectorId: 7,
        globalTurn: 15,
        seq: 1,
        type: 'resource_change',
        actionId: 0,
        text: 'サンプル島で100億円の資金収入がありました。',
        visibility: 'public',
        metadata: { resource_type: 'funds', delta: 100 },
        createdAt: '2026-12-20T04:00:00Z',
        ...overrides,
    };
}

describe('sector-logs-api', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    it('クエリなしで正しい URL にリクエストしてページデータを返す', async () => {
        const payload = {
            sectorId: 7,
            logs: [createValidLogItem()],
            hasMore: true,
            nextBeforeTurn: 15,
        };
        fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

        const result = await fetchSectorLogs(8520, 7);

        expect(result).toEqual(payload);
        expect(fetchMock).toHaveBeenCalledTimes(1);
        const [url, init] = fetchMock.mock.calls[0];
        expect(url).toBe('/api/realms/8520/sectors/7/logs');
        expect(init?.method).toBeUndefined();
    });

    it('全クエリパラメータを組み立て eventType を繰り返し指定する', async () => {
        const payload = {
            sectorId: 7,
            logs: [],
            hasMore: false,
            nextBeforeTurn: null,
        };
        fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

        await fetchSectorLogs(8520, 7, {
            globalTurn: 12,
            beforeTurn: 15,
            turnLimit: 1,
            afterTurn: 10,
            afterSeq: 3,
            eventTypes: ['command_execute', 'resource_change'],
        });

        const [url] = fetchMock.mock.calls[0];
        expect(url).toBe(
            '/api/realms/8520/sectors/7/logs?globalTurn=12&beforeTurn=15&turnLimit=1&afterTurn=10&afterSeq=3&eventType=command_execute&eventType=resource_change'
        );
    });

    it('nextBeforeTurn が未指定の場合は null に正規化する', async () => {
        const payload = {
            sectorId: 7,
            logs: [createValidLogItem({ visibility: 'secret' })],
            hasMore: false,
        };
        fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

        const result = await fetchSectorLogs(8520, 7);

        expect(result.nextBeforeTurn).toBeNull();
        expect(result.logs[0]?.visibility).toBe('secret');
    });

    it.each([
        ['null', null],
        ['配列', []],
        ['sectorId が文字列', { sectorId: '7', logs: [], hasMore: false, nextBeforeTurn: null }],
        ['logs が配列でない', { sectorId: 7, logs: {}, hasMore: false, nextBeforeTurn: null }],
        ['hasMore が文字列', { sectorId: 7, logs: [], hasMore: 'false', nextBeforeTurn: null }],
        ['nextBeforeTurn が文字列', { sectorId: 7, logs: [], hasMore: true, nextBeforeTurn: '14' }],
        [
            'ログ要素の metadata が null',
            {
                sectorId: 7,
                logs: [createValidLogItem({ metadata: null })],
                hasMore: false,
                nextBeforeTurn: null,
            },
        ],
        [
            'ログ要素の visibility が不正',
            {
                sectorId: 7,
                logs: [createValidLogItem({ visibility: 'internal' })],
                hasMore: false,
                nextBeforeTurn: null,
            },
        ],
        [
            'ログ要素の seq が欠落',
            {
                sectorId: 7,
                logs: [createValidLogItem({ seq: undefined })],
                hasMore: false,
                nextBeforeTurn: null,
            },
        ],
    ])('不正なレスポンス (%s) を弾く', async (_label, invalidBody) => {
        fetchMock.mockResolvedValue(new Response(JSON.stringify(invalidBody), { status: 200 }));

        await expect(fetchSectorLogs(8520, 7)).rejects.toThrow('セクターログのレスポンス形式が不正です');
    });
});
