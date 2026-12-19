import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchRealmMasters, isClassicMastersResponse } from './masters-api';

describe('masters-api', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    describe('fetchRealmMasters', () => {
        it('正しい URL にリクエストしてマスタ一覧を返す', async () => {
            const payload = {
                terrains: [{ terrainType: 'sea', name: '海' }],
                layers: [{ id: 1, name: '地形', order: 0, category: 'terrain' }],
                commands: [
                    { commandCode: 'LEVELING', name: '整地', commandType: 'normal', hasCoordinate: true, cost: 5 },
                ],
            };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await fetchRealmMasters(8520);

            expect(result).toEqual(payload);
            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/masters');
            expect(init?.method).toBeUndefined();
        });

        it.each([
            ['null', null],
            ['配列', []],
            ['terrains 欠落', { layers: [], commands: [] }],
            [
                'commandType が不正',
                {
                    terrains: [],
                    layers: [],
                    commands: [
                        { commandCode: 'LEVELING', name: '整地', commandType: 'invalid', hasCoordinate: true, cost: 5 },
                    ],
                },
            ],
            [
                'command の cost 欠落',
                {
                    terrains: [],
                    layers: [],
                    commands: [{ commandCode: 'LEVELING', name: '整地', commandType: 'normal', hasCoordinate: true }],
                },
            ],
            [
                'terrain の name が数値',
                {
                    terrains: [{ terrainType: 'sea', name: 123 }],
                    layers: [],
                    commands: [],
                },
            ],
        ])('不正なレスポンス (%s) を弾く', async (_label, invalidBody) => {
            expect(isClassicMastersResponse(invalidBody)).toBe(false);
            fetchMock.mockResolvedValue(new Response(JSON.stringify(invalidBody), { status: 200 }));

            await expect(fetchRealmMasters(8520)).rejects.toThrow('マスタ定義のレスポンス形式が不正です');
        });
    });
});
