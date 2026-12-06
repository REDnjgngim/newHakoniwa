import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchSectorMap } from './sector-map-api';

describe('sector-map-api', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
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

        it('scale と level が null のオブジェクトを欠落させず undefined に正規化する', async () => {
            const payload = {
                sectorId: 3,
                mapWidth: 12,
                mapHeight: 12,
                terrainGrid: [[{ type: 'sea' }]],
                objects: [
                    {
                        id: 'oil-1',
                        coordinate: { x: 0, y: 0 },
                        layerId: 10,
                        objectType: 'oil_field',
                        scale: null,
                        level: null,
                    },
                ],
                units: [],
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await fetchSectorMap(8520, 3);

            expect(result.objects).toEqual([
                {
                    id: 'oil-1',
                    coordinate: { x: 0, y: 0 },
                    layerId: 10,
                    objectType: 'oil_field',
                },
            ]);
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
});
