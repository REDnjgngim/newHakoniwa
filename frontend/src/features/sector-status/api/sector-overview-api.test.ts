import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ReservationCommand } from '../../command-reservation/types';
import { fetchSectorOverview } from './sector-overview-api';

function makeCommand(id = 'cmd-1'): ReservationCommand {
    return {
        id,
        commandCode: 'RECLAIM',
        commandType: 'normal',
        name: '埋め立て',
        estimatedTurn: 1,
        estimatedFundsDelta: -100,
    };
}

describe('sector-overview-api', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    describe('fetchSectorOverview', () => {
        it('正しい URL にリクエストしてセクター概要を返す', async () => {
            const payload = {
                sectorId: 3,
                status: {
                    name: 'テスト島',
                    rank: 1,
                    population: 1000,
                    funds: 500,
                    food: 300,
                    area: 10,
                    farm: 100,
                    factory: 100,
                    mine: 50,
                    unemployed: 50,
                },
                commands: [makeCommand()],
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await fetchSectorOverview(8520, 3);

            expect(result).toEqual(payload);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/sectors/3');
            expect(init?.method).toBeUndefined();
        });

        it('API レスポンスの null フィールドをドメイン型の undefined へ正規化する', async () => {
            const payload = {
                sectorId: 3,
                status: {
                    name: null,
                    rank: 1,
                    population: 1000,
                    funds: 500,
                    food: 300,
                    area: 10,
                    farm: 100,
                    factory: 100,
                    mine: 50,
                    unemployed: 50,
                },
                commands: [
                    {
                        ...makeCommand(),
                        coordinate: null,
                        summaryText: null,
                        params: null,
                    },
                ],
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await fetchSectorOverview(8520, 3);

            expect(result.status.name).toBeUndefined();
            expect('name' in result.status).toBe(false);
            expect(result.commands[0].coordinate).toBeUndefined();
            expect(result.commands[0].summaryText).toBeUndefined();
            expect(result.commands[0].params).toBeUndefined();
        });

        it.each([
            ['null', null],
            ['sectorId が文字列', { sectorId: '3', status: {}, commands: [] }],
            ['status が null', { sectorId: 3, status: null, commands: [] }],
            ['status が配列', { sectorId: 3, status: [], commands: [] }],
            ['commands が配列でない', { sectorId: 3, status: {}, commands: {} }],
        ])('不正なレスポンス (%s) を弾く', async (_label, invalidBody) => {
            fetchMock.mockResolvedValue(new Response(JSON.stringify(invalidBody), { status: 200 }));

            await expect(fetchSectorOverview(8520, 3)).rejects.toThrow('セクター概要のレスポンス形式が不正です');
        });
    });
});
