import { describe, it, expect } from 'vitest';
import type { ReservationCommand } from './types';
import {
    resolveDefinition,
    clampSliderValue,
    computeSliderUpdate,
    buildCoordUpdate,
    buildTargetSectorUpdate,
    getSelectOptions,
    resolveTargetSectorValue,
} from './command-detail-logic';

const cmd: ReservationCommand = {
    id: '1',
    name: '通常ミサイル',
    commandType: 'normal',
    commandCode: 'MISSILE_NORMAL',
    estimatedTurn: 0,
    estimatedFundsDelta: 0,
};

describe('command-detail-logic', () => {
    it('resolveDefinition: code 優先', () => {
        expect(resolveDefinition(cmd)?.commandCode).toBe('MISSILE_NORMAL');
    });
    it('resolveDefinition: commandDefinitions 指定時は渡された配列から解決する', () => {
        const customDefinitions = [
            {
                commandCode: 'MISSILE_NORMAL',
                name: 'カスタムミサイル',
                commandType: 'fast' as const,
                hasCoordinate: true,
                cost: 50,
                parameterSchemas: [],
                estimatedTurn: 0,
                estimatedFundsDelta: 0,
            },
        ];
        expect(resolveDefinition(cmd, customDefinitions)?.name).toBe('カスタムミサイル');
        expect(resolveDefinition({ ...cmd, commandCode: 'RECLAIM' }, customDefinitions)).toBeUndefined();
    });
    it('clampSliderValue: NaN→min', () => {
        expect(clampSliderValue(NaN, 1, 5)).toBe(1);
    });
    it('clampSliderValue: 切り捨てと範囲クランプを行う', () => {
        expect(clampSliderValue(2.7, 1, 5)).toBe(2);
        expect(clampSliderValue(10, 1, 5)).toBe(5);
    });
    it('computeSliderUpdate: scale と summary', () => {
        const schema = {
            kind: 'slider' as const,
            key: 'missileCount',
            label: '発射数',
            min: 1,
            max: 99,
            scale: 1,
            unit: '発',
        };
        const r = computeSliderUpdate(schema, cmd, 3);
        expect(r.actualValue).toBe(3);
        expect(r.summaryText).toBe('発射数: 3発');
    });
    it('computeSliderUpdate: params 更新', () => {
        const c = { ...cmd, commandCode: 'RECRUIT', name: '誘致活動' };
        const schema = { kind: 'slider' as const, key: 'stackCount', label: '回数', min: 1, max: 99 };
        const r = computeSliderUpdate(schema, c, 5);
        expect(r.updatedParams.stackCount).toBe(5);
    });
    it('buildCoordUpdate: x/y マージ', () => {
        const c = { ...cmd, coordinate: { x: 1, y: 2 } };
        expect(buildCoordUpdate(c, 'x', 9).coordinate).toEqual({ x: 9, y: 2 });
        expect(buildCoordUpdate(c, 'y', 9).coordinate).toEqual({ x: 1, y: 9 });
    });
    it('buildTargetSectorUpdate: params 更新', () => {
        const r = buildTargetSectorUpdate(cmd, '島A');
        expect(r.params?.targetSector).toBe('島A');
    });
    it('getSelectOptions: sector-select', () => {
        const sector = [{ value: 'i', label: '島' }];
        expect(getSelectOptions({ kind: 'sector-select', key: 'k', label: 'l', labelSuffix: 's' }, sector)).toBe(
            sector
        );
    });
    it('resolveTargetSectorValue: params 取得', () => {
        const c = { ...cmd, params: { targetSector: '島A' } };
        expect(resolveTargetSectorValue(c.params)).toBe('島A');
    });
});
