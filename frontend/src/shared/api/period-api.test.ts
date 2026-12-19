import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { debugAdvancePeriodTurn, debugResetPeriod, fetchPeriodState } from './period-api';

describe('period-api', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    describe('fetchPeriodState', () => {
        it('正しい URL にリクエストして開催状態を返す', async () => {
            const payload = {
                realmId: 8520,
                periodNo: 2,
                globalTurn: 15,
                nextTurnAt: '2026-01-01T00:00:00.000Z',
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await fetchPeriodState(8520, 2);

            expect(result).toEqual(payload);
            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/periods/2');
            expect(init?.method).toBeUndefined();
        });

        it.each([
            ['null', null],
            ['配列', []],
            [
                'realmId が文字列',
                { realmId: '8520', periodNo: 1, globalTurn: 0, nextTurnAt: '2026-01-01T00:00:00.000Z' },
            ],
            ['nextTurnAt 欠落', { realmId: 8520, periodNo: 1, globalTurn: 0 }],
        ])('不正なレスポンス (%s) を弾く', async (_label, invalidBody) => {
            fetchMock.mockResolvedValue(new Response(JSON.stringify(invalidBody), { status: 200 }));

            await expect(fetchPeriodState(8520, 1)).rejects.toThrow('開催状態のレスポンス形式が不正です');
        });
    });

    describe('debugAdvancePeriodTurn', () => {
        it('POST リクエストでターンを進行し更新後の開催状態を返す', async () => {
            const payload = {
                realmId: 8520,
                periodNo: 2,
                globalTurn: 16,
                nextTurnAt: '2026-01-01T01:00:00.000Z',
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await debugAdvancePeriodTurn(8520, 2);

            expect(result).toEqual(payload);
            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/periods/2/debug/advance-turn');
            expect(init?.method).toBe('POST');
        });

        it('不正なレスポンスを弾く', async () => {
            fetchMock.mockResolvedValue(new Response(JSON.stringify({ invalid: true }), { status: 200 }));

            await expect(debugAdvancePeriodTurn(8520, 1)).rejects.toThrow('開催状態のレスポンス形式が不正です');
        });
    });

    describe('debugResetPeriod', () => {
        it('POST リクエストで初期状態へリセットし開催状態を返す', async () => {
            const payload = {
                realmId: 8520,
                periodNo: 2,
                globalTurn: 0,
                nextTurnAt: '2026-01-01T00:00:00.000Z',
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await debugResetPeriod(8520, 2);

            expect(result).toEqual(payload);
            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/periods/2/debug/reset');
            expect(init?.method).toBe('POST');
        });

        it('不正なレスポンスを弾く', async () => {
            fetchMock.mockResolvedValue(new Response(JSON.stringify({ invalid: true }), { status: 200 }));

            await expect(debugResetPeriod(8520, 1)).rejects.toThrow('開催状態のレスポンス形式が不正です');
        });
    });
});
