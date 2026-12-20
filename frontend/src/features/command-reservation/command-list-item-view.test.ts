import { describe, it, expect } from 'vitest';
import type { ReservationCommand } from './types';
import {
    isFastCommand,
    resolveDetailLine,
    resolveTargetSectorLine,
    resolveStackCount,
    isThreeLines,
    formatOrder,
} from './command-list-item-view';

const cmd: ReservationCommand = {
    id: '1',
    commandCode: 'MISSILE_NORMAL',
    name: 'X',
    commandType: 'fast',
    summaryText: '  hello  ',
    params: {
        targetSector: '島A',
        stackCount: 3,
    },
    estimatedTurn: 0,
    estimatedFundsDelta: 0,
};

describe('command-list-item-view', () => {
    it('fast コマンドを判定する', () => expect(isFastCommand(cmd)).toBe(true));
    it('詳細行をそのまま返す', () => expect(resolveDetailLine(cmd)).toBe('  hello  '));
    it('詳細行が空白のみの場合は null を返す', () =>
        expect(resolveDetailLine({ ...cmd, summaryText: '  ' })).toBeNull());
    it('詳細行が undefined の場合は null を返す', () =>
        expect(resolveDetailLine({ ...cmd, summaryText: undefined })).toBeNull());
    it('対象の世界名を返す', () => expect(resolveTargetSectorLine(cmd)).toBe('島A'));
    it('対象の世界名が空白のみの場合は null を返す', () =>
        expect(resolveTargetSectorLine({ ...cmd, params: { targetSector: ' ' } })).toBeNull());
    it('スタック回数を返す', () => expect(resolveStackCount(cmd)).toBe(3));
    it('3行表示かどうかを判定する', () => expect(isThreeLines(cmd)).toBe(true));
    it('実行順を2桁ゼロ埋め文字列に整形する', () => expect(formatOrder(5)).toBe('05'));
});
