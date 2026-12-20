import { describe, it, expect } from 'vitest';
import { canExecuteCommand } from './command-execution-check';
import type { CommandDefinition } from './command-definition-types';
import type { SectorData } from '@/shared/terrain-types';

const baseSector: SectorData = {
    sectorId: 1,
    mapWidth: 2,
    mapHeight: 2,
    terrainGrid: [
        [{ type: 'sea' }, { type: 'plains' }],
        [{ type: 'wasteland' }, { type: 'mountain' }],
    ],
    objects: [],
    units: [],
};

const coordDef: CommandDefinition = {
    commandCode: 'LEVELING',
    name: '整地',
    commandType: 'normal',
    hasCoordinate: true,
    cost: 5,
    allowedTerrains: ['wasteland', 'plains'],
    requiresNoObject: false,
    parameterSchemas: [],
    estimatedTurn: 0,
    estimatedFundsDelta: 0,
};

const forestDef: CommandDefinition = {
    commandCode: 'FOREST',
    name: '植林',
    commandType: 'normal',
    hasCoordinate: true,
    cost: 50,
    allowedTerrains: ['plains'],
    requiresNoObject: true,
    parameterSchemas: [],
    estimatedTurn: 0,
    estimatedFundsDelta: 0,
};

const nonCoordDef: CommandDefinition = {
    commandCode: 'EXPORT_FOOD',
    name: '食料輸出',
    commandType: 'fast',
    hasCoordinate: false,
    cost: 0,
    parameterSchemas: [],
    estimatedTurn: 0,
    estimatedFundsDelta: 0,
};

describe('canExecuteCommand', () => {
    it('座標不要コマンドは常に ok', () => {
        expect(canExecuteCommand(nonCoordDef, baseSector)).toEqual({ ok: true });
    });

    it('座標が必要だが未指定の場合はエラー', () => {
        expect(canExecuteCommand(coordDef, baseSector)).toEqual({
            ok: false,
            reason: '座標が必要です',
        });
    });

    it('範囲外座標はエラー', () => {
        expect(canExecuteCommand(coordDef, baseSector, { x: 5, y: 5 })).toEqual({
            ok: false,
            reason: '範囲外の座標です',
        });
    });

    it('不許可地形の場合はエラー', () => {
        // (0,0) は sea なので DEVELOP 不可
        expect(canExecuteCommand(coordDef, baseSector, { x: 0, y: 0 })).toEqual({
            ok: false,
            reason: 'この地形では実行できません',
        });
    });

    it('許可地形の場合は ok', () => {
        // (1,0) は plains なので DEVELOP 可能
        expect(canExecuteCommand(coordDef, baseSector, { x: 1, y: 0 })).toEqual({ ok: true });
    });

    it('requiresNoObject が true でオブジェクトが存在する場合はエラー', () => {
        const sectorWithObj: SectorData = {
            ...baseSector,
            objects: [
                {
                    id: 1,
                    coordinate: { x: 1, y: 0 },
                    layerId: 10,
                    objectType: 'woods',
                },
            ],
        };
        expect(canExecuteCommand(forestDef, sectorWithObj, { x: 1, y: 0 })).toEqual({
            ok: false,
            reason: 'オブジェクトが存在します',
        });
    });

    it('requiresNoObject が true でオブジェクトが存在しない場合は ok', () => {
        expect(canExecuteCommand(forestDef, baseSector, { x: 1, y: 0 })).toEqual({ ok: true });
    });

    it('allowedObjects に含まれるオブジェクトが存在する場合は ok', () => {
        const factoryDef: CommandDefinition = {
            commandCode: 'FACTORY',
            name: '工場建設',
            commandType: 'normal',
            hasCoordinate: true,
            cost: 100,
            allowedTerrains: ['plains'],
            allowedObjects: ['town', 'factory'],
            requiresNoObject: false,
            parameterSchemas: [],
            estimatedTurn: 0,
            estimatedFundsDelta: 0,
        };
        const sectorWithTown: SectorData = {
            ...baseSector,
            objects: [
                {
                    id: 1,
                    coordinate: { x: 1, y: 0 },
                    layerId: 10,
                    objectType: 'town',
                    scale: 5000,
                },
            ],
        };
        expect(canExecuteCommand(factoryDef, sectorWithTown, { x: 1, y: 0 })).toEqual({ ok: true });
    });

    it('allowedObjects に含まれないオブジェクトが存在する場合はエラー', () => {
        const factoryDef: CommandDefinition = {
            commandCode: 'FACTORY',
            name: '工場建設',
            commandType: 'normal',
            hasCoordinate: true,
            cost: 100,
            allowedTerrains: ['plains'],
            allowedObjects: ['town', 'factory'],
            requiresNoObject: false,
            parameterSchemas: [],
            estimatedTurn: 0,
            estimatedFundsDelta: 0,
        };
        const sectorWithFarm: SectorData = {
            ...baseSector,
            objects: [
                {
                    id: 1,
                    coordinate: { x: 1, y: 0 },
                    layerId: 10,
                    objectType: 'farm',
                    scale: 10000,
                },
            ],
        };
        expect(canExecuteCommand(factoryDef, sectorWithFarm, { x: 1, y: 0 })).toEqual({
            ok: false,
            reason: 'このオブジェクトでは実行できません',
        });
    });
});
