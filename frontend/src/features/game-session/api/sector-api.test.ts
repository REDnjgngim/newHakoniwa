import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ReservationCommand } from '../../command-reservation/types';
import { fetchPeriodState, fetchSectorMap, fetchSectorOverview, saveSectorCommands } from './sector-api';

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

describe('sector-api', () => {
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

    describe('fetchSectorMap', () => {
        it('正しい URL にリクエストしてセクターマップを返す', async () => {
            const payload = {
                sectorId: 3,
                mapWidth: 12,
                mapHeight: 12,
                terrainGrid: [[{ type: 'sea' }]],
                objects: [],
                units: [],
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await fetchSectorMap(8520, 3);

            expect(result).toEqual(payload);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/sectors/3/map');
            expect(init?.method).toBeUndefined();
        });

        it.each([
            ['配列', []],
            ['mapWidth 欠落', { sectorId: 3, mapHeight: 12, terrainGrid: [], objects: [], units: [] }],
            [
                'terrainGrid が配列でない',
                { sectorId: 3, mapWidth: 12, mapHeight: 12, terrainGrid: {}, objects: [], units: [] },
            ],
            ['objects 欠落', { sectorId: 3, mapWidth: 12, mapHeight: 12, terrainGrid: [], units: [] }],
            ['units 欠落', { sectorId: 3, mapWidth: 12, mapHeight: 12, terrainGrid: [], objects: [] }],
        ])('不正なレスポンス (%s) を弾く', async (_label, invalidBody) => {
            fetchMock.mockResolvedValue(new Response(JSON.stringify(invalidBody), { status: 200 }));

            await expect(fetchSectorMap(8520, 3)).rejects.toThrow('セクターマップのレスポンス形式が不正です');
        });
    });

    describe('saveSectorCommands', () => {
        it('PUT メソッドと JSON ボディでコマンドを保存しレスポンスを返す', async () => {
            const commands = [makeCommand('cmd-1'), makeCommand('cmd-2')];
            const payload = { commands };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await saveSectorCommands(8520, 3, commands);

            expect(result).toEqual(payload);
            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/sectors/3/commands');
            expect(init?.method).toBe('PUT');
            expect(init?.body).toBe(JSON.stringify({ commands }));
            const headers = new Headers(init?.headers);
            expect(headers.get('Content-Type')).toBe('application/json');
        });

        it.each([
            ['null', null],
            ['配列', []],
            ['commands 欠落', {}],
            ['commands が配列でない', { commands: 'invalid' }],
        ])('不正なレスポンス (%s) を弾く', async (_label, invalidBody) => {
            fetchMock.mockResolvedValue(new Response(JSON.stringify(invalidBody), { status: 200 }));

            await expect(saveSectorCommands(8520, 3, [makeCommand()])).rejects.toThrow(
                'コマンド保存のレスポンス形式が不正です'
            );
        });
    });
});
