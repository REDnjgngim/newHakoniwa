import { describe, expect, it } from 'vitest';
import { CLASSIC_COMMANDS, CLASSIC_TERRAINS } from './index';
import { mergeCommandMasters } from './commands';
import { createTerrainResolver, mergeTerrainMasters } from './terrains';

describe('classic masters merge', () => {
    describe('mergeTerrainMasters', () => {
        it('サーバー配信の name を採用し UI メタ情報を補完する', () => {
            const merged = mergeTerrainMasters([{ terrainType: 'sea', name: '大海原' }]);

            expect(merged).toHaveLength(1);
            expect(merged[0]).toMatchObject({
                type: 'sea',
                name: '大海原',
                description: CLASSIC_TERRAINS.find((t) => t.type === 'sea')?.description,
            });
            expect(merged[0].image).toBeTruthy();
        });

        it('未知の terrainType でもクラッシュせず安全に返却する', () => {
            const merged = mergeTerrainMasters([{ terrainType: 'lava', name: '溶岩' }]);

            expect(merged).toEqual([{ type: 'lava', name: '溶岩' }]);
        });
    });

    describe('createTerrainResolver', () => {
        it('渡された地形配列から型で検索できる', () => {
            const merged = mergeTerrainMasters([{ terrainType: 'plains', name: '大草原' }]);
            const resolver = createTerrainResolver(merged);

            expect(resolver('plains')?.name).toBe('大草原');
            expect(resolver('sea')).toBeUndefined();
        });
    });

    describe('mergeCommandMasters', () => {
        it('サーバー配信の name / commandType / hasCoordinate を採用し UI メタ情報を補完する', () => {
            const merged = mergeCommandMasters([
                {
                    commandCode: 'MISSILE_NORMAL',
                    name: '強化ミサイル',
                    commandType: 'fast',
                    hasCoordinate: false,
                },
            ]);

            expect(merged).toHaveLength(1);
            const expectedUi = CLASSIC_COMMANDS.find((c) => c.commandCode === 'MISSILE_NORMAL');
            expect(merged[0]).toMatchObject({
                commandCode: 'MISSILE_NORMAL',
                name: '強化ミサイル',
                commandType: 'fast',
                hasCoordinate: false,
                cost: expectedUi?.cost,
                parameterSchemas: expectedUi?.parameterSchemas,
            });
        });

        it('未知の commandCode でもデフォルト値で安全に返却する', () => {
            const merged = mergeCommandMasters([
                {
                    commandCode: 'CUSTOM_CMD',
                    name: '特別コマンド',
                    commandType: 'normal',
                    hasCoordinate: true,
                },
            ]);

            expect(merged).toEqual([
                {
                    commandCode: 'CUSTOM_CMD',
                    name: '特別コマンド',
                    commandType: 'normal',
                    hasCoordinate: true,
                    cost: 0,
                    requiresNoObject: false,
                    parameterSchemas: [],
                    estimatedTurn: 0,
                    estimatedFundsDelta: 0,
                },
            ]);
        });
    });
});
