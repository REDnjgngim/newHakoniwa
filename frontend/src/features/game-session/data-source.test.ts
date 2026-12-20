import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
    CLASSIC_COMMANDS,
    CLASSIC_DEFAULT_PERIOD_NO,
    CLASSIC_DEFAULT_SECTOR_ID,
    CLASSIC_REALM_ID,
    CLASSIC_TERRAINS,
} from '@/realms/classic';
import type { ReservationCommand } from '../command-reservation/types';
import { createApiDataSource } from './api-data-source';
import { mockDataSource } from './mock-data-source';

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

describe('SessionDataSource', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    describe('mockDataSource', () => {
        it('load() がモックデータと sectorOptions を返し、saveCommands() が解決する', async () => {
            const session = await mockDataSource.load();

            expect(session.sectorTerrain.sectorId).toBeGreaterThan(0);
            expect(session.periodState.realmId).toBe(CLASSIC_REALM_ID);
            expect(session.periodState.periodNo).toBe(CLASSIC_DEFAULT_PERIOD_NO);
            expect(session.commands.length).toBeGreaterThan(0);
            expect(session.sectorOptions.length).toBeGreaterThan(0);
            expect(session.sectorOptions[0]).toEqual({
                value: session.sectorOptions[0].value,
                label: session.sectorOptions[0].label,
            });
            expect(session.commandDefinitions).toEqual(CLASSIC_COMMANDS);
            expect(session.terrainDefinitions).toEqual(CLASSIC_TERRAINS);
            expect(fetchMock).not.toHaveBeenCalled();

            await expect(mockDataSource.saveCommands([makeCommand()])).resolves.toBeUndefined();
            expect(mockDataSource.debugAdvanceTurn).toBeUndefined();
            expect(mockDataSource.debugReset).toBeUndefined();
        });

        it('loadLogs() が最新ターンのログを返し beforeTurn ページネーションに対応する', async () => {
            const firstPage = await mockDataSource.loadLogs?.({ turnLimit: 1 });

            expect(firstPage).toBeDefined();
            expect(firstPage?.logs.length).toBeGreaterThan(0);
            expect(firstPage?.hasMore).toBe(true);
            expect(firstPage?.nextBeforeTurn).not.toBeNull();
            expect(fetchMock).not.toHaveBeenCalled();

            const firstTurn = firstPage?.logs[0].globalTurn;
            expect(firstPage?.logs.every((item) => item.globalTurn === firstTurn)).toBe(true);

            const secondPage = await mockDataSource.loadLogs?.({
                beforeTurn: firstPage?.nextBeforeTurn ?? undefined,
                turnLimit: 1,
            });
            expect(secondPage?.logs.length).toBeGreaterThan(0);
            expect(secondPage?.logs.every((item) => item.globalTurn < (firstTurn ?? 0))).toBe(true);
        });
    });

    describe('createApiDataSource', () => {
        it('load() が period / overview / map を並列取得して InitialSession を組み立てる', async () => {
            const periodPayload = {
                realmId: CLASSIC_REALM_ID,
                periodNo: CLASSIC_DEFAULT_PERIOD_NO,
                globalTurn: 42,
                nextTurnAt: '2026-01-01T00:00:00.000Z',
            };
            const overviewPayload = {
                sectorId: CLASSIC_DEFAULT_SECTOR_ID,
                status: {
                    name: 'API島',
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
            const mapPayload = {
                sectorId: CLASSIC_DEFAULT_SECTOR_ID,
                mapWidth: 12,
                mapHeight: 12,
                terrainGrid: [[{ type: 'sea' }]],
                objects: [],
                units: [],
            };
            const mastersPayload = {
                terrains: [{ terrainType: 'sea', name: 'サーバー海' }],
                layers: [{ id: 1, name: '地形', order: 0, category: 'terrain' }],
                commands: [
                    {
                        commandCode: 'RECLAIM',
                        name: 'サーバー埋め立て',
                        commandType: 'fast',
                        hasCoordinate: true,
                        cost: 150,
                    },
                ],
            };

            fetchMock.mockImplementation((input) => {
                const url = String(input);
                if (url === `/api/realms/${CLASSIC_REALM_ID}/periods/${CLASSIC_DEFAULT_PERIOD_NO}`) {
                    return Promise.resolve(new Response(JSON.stringify(periodPayload), { status: 200 }));
                }
                if (url === `/api/realms/${CLASSIC_REALM_ID}/sectors/${CLASSIC_DEFAULT_SECTOR_ID}`) {
                    return Promise.resolve(new Response(JSON.stringify(overviewPayload), { status: 200 }));
                }
                if (url === `/api/realms/${CLASSIC_REALM_ID}/sectors/${CLASSIC_DEFAULT_SECTOR_ID}/map`) {
                    return Promise.resolve(new Response(JSON.stringify(mapPayload), { status: 200 }));
                }
                if (url === `/api/realms/${CLASSIC_REALM_ID}/masters`) {
                    return Promise.resolve(new Response(JSON.stringify(mastersPayload), { status: 200 }));
                }
                return Promise.reject(new Error(`Unexpected URL: ${url}`));
            });

            const dataSource = createApiDataSource();
            const session = await dataSource.load();

            expect(fetchMock).toHaveBeenCalledTimes(4);
            expect(session.periodState).toEqual(periodPayload);
            expect(session.sectorStatus).toEqual(overviewPayload.status);
            expect(session.commands).toEqual(overviewPayload.commands);
            expect(session.sectorTerrain).toEqual(mapPayload);
            expect(session.sectorOptions.length).toBeGreaterThan(0);
            expect(session.terrainDefinitions[0]).toMatchObject({ type: 'sea', name: 'サーバー海' });
            expect(session.commandDefinitions[0]).toMatchObject({
                commandCode: 'RECLAIM',
                name: 'サーバー埋め立て',
                commandType: 'fast',
                hasCoordinate: true,
                cost: 150,
            });
        });

        it('saveCommands() が指定 realmId / sectorId で PUT 保存を呼び出す', async () => {
            const commands = [makeCommand('cmd-save-1')];
            fetchMock.mockResolvedValue(new Response(JSON.stringify({ commands }), { status: 200 }));

            const dataSource = createApiDataSource({ realmId: 9001, periodNo: 3, sectorId: 7 });
            await dataSource.saveCommands(commands);

            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/9001/sectors/7/commands');
            expect(init?.method).toBe('PUT');
        });

        it('debugAdvanceTurn() が POST debug/advance-turn 後に load() で最新セッションを再取得する', async () => {
            const callOrder: string[] = [];
            const periodPayload = {
                realmId: 9001,
                periodNo: 3,
                globalTurn: 43,
                nextTurnAt: '2026-01-01T01:00:00.000Z',
            };
            const overviewPayload = {
                sectorId: 7,
                status: {
                    name: '更新後島',
                    rank: 2,
                    population: 1200,
                    funds: 600,
                    food: 400,
                    area: 12,
                    farm: 120,
                    factory: 100,
                    mine: 50,
                    unemployed: 50,
                },
                commands: [],
            };
            const mapPayload = {
                sectorId: 7,
                mapWidth: 12,
                mapHeight: 12,
                terrainGrid: [[{ type: 'plain' }]],
                objects: [],
                units: [],
            };
            const mastersPayload = {
                terrains: [{ terrainType: 'plain', name: '平地' }],
                layers: [{ id: 1, name: '地形', order: 0, category: 'terrain' }],
                commands: [],
            };

            fetchMock.mockImplementation((input, init) => {
                const url = String(input);
                const method = init?.method ?? 'GET';
                callOrder.push(`${method} ${url}`);
                if (method === 'POST' && url === '/api/realms/9001/periods/3/debug/advance-turn') {
                    return Promise.resolve(new Response(JSON.stringify(periodPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/periods/3') {
                    return Promise.resolve(new Response(JSON.stringify(periodPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/sectors/7') {
                    return Promise.resolve(new Response(JSON.stringify(overviewPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/sectors/7/map') {
                    return Promise.resolve(new Response(JSON.stringify(mapPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/masters') {
                    return Promise.resolve(new Response(JSON.stringify(mastersPayload), { status: 200 }));
                }
                return Promise.reject(new Error(`Unexpected request: ${method} ${url}`));
            });

            const dataSource = createApiDataSource({ realmId: 9001, periodNo: 3, sectorId: 7 });
            const session = await dataSource.debugAdvanceTurn?.();

            expect(callOrder[0]).toBe('POST /api/realms/9001/periods/3/debug/advance-turn');
            expect(fetchMock).toHaveBeenCalledTimes(5);
            expect(session?.periodState).toEqual(periodPayload);
            expect(session?.sectorStatus).toEqual(overviewPayload.status);
            expect(session?.sectorTerrain).toEqual(mapPayload);
            expect(session?.commands).toEqual([]);
        });

        it('debugReset() が POST debug/reset 後に load() で初期セッションを再取得する', async () => {
            const callOrder: string[] = [];
            const periodPayload = {
                realmId: 9001,
                periodNo: 3,
                globalTurn: 0,
                nextTurnAt: '2026-01-01T00:00:00.000Z',
            };
            const overviewPayload = {
                sectorId: 7,
                status: {
                    name: '初期島',
                    rank: 1,
                    population: 18500,
                    funds: 5000,
                    food: 50000,
                    area: 24,
                    farm: 10000,
                    factory: 0,
                    mine: 5000,
                    unemployed: 3500,
                },
                commands: [],
            };
            const mapPayload = {
                sectorId: 7,
                mapWidth: 12,
                mapHeight: 12,
                terrainGrid: [[{ type: 'plains' }]],
                objects: [],
                units: [],
            };
            const mastersPayload = {
                terrains: [{ terrainType: 'plains', name: '平地' }],
                layers: [{ id: 10, name: '地表', order: 10, category: 'surface' }],
                commands: [],
            };

            fetchMock.mockImplementation((input, init) => {
                const url = String(input);
                const method = init?.method ?? 'GET';
                callOrder.push(`${method} ${url}`);
                if (method === 'POST' && url === '/api/realms/9001/periods/3/debug/reset') {
                    return Promise.resolve(new Response(JSON.stringify(periodPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/periods/3') {
                    return Promise.resolve(new Response(JSON.stringify(periodPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/sectors/7') {
                    return Promise.resolve(new Response(JSON.stringify(overviewPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/sectors/7/map') {
                    return Promise.resolve(new Response(JSON.stringify(mapPayload), { status: 200 }));
                }
                if (method === 'GET' && url === '/api/realms/9001/masters') {
                    return Promise.resolve(new Response(JSON.stringify(mastersPayload), { status: 200 }));
                }
                return Promise.reject(new Error(`Unexpected request: ${method} ${url}`));
            });

            const dataSource = createApiDataSource({ realmId: 9001, periodNo: 3, sectorId: 7 });
            const session = await dataSource.debugReset?.();

            expect(callOrder[0]).toBe('POST /api/realms/9001/periods/3/debug/reset');
            expect(fetchMock).toHaveBeenCalledTimes(5);
            expect(session?.periodState).toEqual(periodPayload);
            expect(session?.sectorStatus).toEqual(overviewPayload.status);
            expect(session?.sectorTerrain).toEqual(mapPayload);
            expect(session?.commands).toEqual([]);
        });

        it('loadLogs() が指定 realmId / sectorId とクエリで GET logs を呼び出す', async () => {
            const logsPayload = {
                sectorId: 7,
                logs: [
                    {
                        id: 1,
                        sectorId: 7,
                        globalTurn: 10,
                        seq: 1,
                        type: 'command_execute',
                        actionId: 1,
                        text: '埋め立てを実行しました。',
                        visibility: 'public',
                        metadata: { command_code: 'RECLAIM' },
                        createdAt: '2026-12-20T00:00:00.000Z',
                    },
                ],
                hasMore: true,
                nextBeforeTurn: 10,
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(logsPayload), { status: 200 }));

            const dataSource = createApiDataSource({ realmId: 9001, periodNo: 3, sectorId: 7 });
            const page = await dataSource.loadLogs?.({ beforeTurn: 11, turnLimit: 1 });

            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/9001/sectors/7/logs?beforeTurn=11&turnLimit=1');
            expect(page).toEqual(logsPayload);
        });
    });
});
