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
        it('サーバー配信の name / commandType / hasCoordinate / cost を採用し UI メタ情報を補完する', () => {
            const merged = mergeCommandMasters([
                {
                    commandCode: 'MISSILE_NORMAL',
                    name: '強化ミサイル',
                    commandType: 'fast',
                    hasCoordinate: false,
                    cost: 99,
                },
            ]);

            expect(merged).toHaveLength(1);
            const expectedUi = CLASSIC_COMMANDS.find((c) => c.commandCode === 'MISSILE_NORMAL');
            expect(merged[0]).toMatchObject({
                commandCode: 'MISSILE_NORMAL',
                name: '強化ミサイル',
                commandType: 'fast',
                hasCoordinate: false,
                cost: 99,
                parameterSchemas: expectedUi?.parameterSchemas,
            });
        });

        it('FACTORY 定義と RECRUIT の stackCount 回数スキーマが正しく設定されている', () => {
            const factory = CLASSIC_COMMANDS.find((c) => c.commandCode === 'FACTORY');
            expect(factory).toMatchObject({
                commandCode: 'FACTORY',
                name: '工場建設',
                commandType: 'normal',
                hasCoordinate: true,
                cost: 100,
                allowedTerrains: ['plains'],
                allowedObjects: ['town', 'factory'],
                requiresNoObject: false,
            });

            const recruit = CLASSIC_COMMANDS.find((c) => c.commandCode === 'RECRUIT');
            expect(recruit?.parameterSchemas).toEqual([
                {
                    kind: 'slider',
                    key: 'stackCount',
                    label: '回数',
                    min: 1,
                    max: 99,
                },
            ]);
        });

        it('未知の commandCode でもデフォルト値で安全に返却する', () => {
            const merged = mergeCommandMasters([
                {
                    commandCode: 'CUSTOM_CMD',
                    name: '特別コマンド',
                    commandType: 'normal',
                    hasCoordinate: true,
                    cost: 42,
                },
            ]);

            expect(merged).toEqual([
                {
                    commandCode: 'CUSTOM_CMD',
                    name: '特別コマンド',
                    commandType: 'normal',
                    hasCoordinate: true,
                    cost: 42,
                    requiresNoObject: false,
                    parameterSchemas: [],
                    estimatedTurn: 0,
                    estimatedFundsDelta: 0,
                },
            ]);
        });
    });
});
