import { describe, expect, it } from 'vitest';
import type { LogSummaryBuildContext, SectorLogItem } from '@/features/sector-logs/types';
import { CLASSIC_COMMANDS } from './commands';
import { buildClassicLogSummary } from './log-summary';
import { CLASSIC_TERRAINS } from './terrains';

const DEFAULT_CONTEXT: LogSummaryBuildContext = {
    commandDefinitions: CLASSIC_COMMANDS,
    terrainDefinitions: CLASSIC_TERRAINS,
};

function createLog(overrides: Partial<SectorLogItem> & Pick<SectorLogItem, 'id' | 'seq' | 'type'>): SectorLogItem {
    return {
        sectorId: 1,
        globalTurn: 10,
        actionId: overrides.seq,
        text: '',
        visibility: 'public',
        metadata: {},
        createdAt: '2026-12-20T00:00:00Z',
        ...overrides,
    };
}

describe('buildClassicLogSummary', () => {
    it('空配列を渡すと空配列を返す', () => {
        expect(buildClassicLogSummary([], DEFAULT_CONTEXT)).toEqual([]);
    });

    it('食料・資金の合計を固定順で集計し、コマンド実行コストを差し引く', () => {
        const logs: SectorLogItem[] = [
            createLog({
                id: 1,
                seq: 1,
                type: 'resource_change',
                metadata: { resource_type: 'food', delta: 5800, cause: 'food_production' },
            }),
            createLog({
                id: 2,
                seq: 2,
                type: 'resource_change',
                metadata: { resource_type: 'food', delta: -1400, cause: 'food_consumption' },
            }),
            createLog({
                id: 3,
                seq: 3,
                type: 'resource_change',
                metadata: { resource_type: 'food', delta: -1000, cause: 'export_food' },
            }),
            createLog({
                id: 4,
                seq: 4,
                type: 'resource_change',
                metadata: { resource_type: 'food', delta: -200, cause: 'excess_food_conversion' },
            }),
            createLog({
                id: 5,
                seq: 5,
                type: 'resource_change',
                metadata: { resource_type: 'food', delta: 50, cause: 'custom_food_bonus' },
            }),
            createLog({
                id: 6,
                seq: 6,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: 300, cause: 'funds_income' },
            }),
            createLog({
                id: 7,
                seq: 7,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: 500, cause: 'buried_treasure' },
            }),
            createLog({
                id: 8,
                seq: 8,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: 120, cause: 'oil_field_income' },
            }),
            createLog({
                id: 9,
                seq: 9,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: 80, cause: 'export_food' },
            }),
            createLog({
                id: 10,
                seq: 10,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: 20, cause: 'excess_food_conversion' },
            }),
            createLog({
                id: 11,
                seq: 11,
                type: 'command_execute',
                metadata: { command_code: 'RECLAIM', cost: 150, coord: { x: 2, y: 3 } },
            }),
            createLog({
                id: 12,
                seq: 12,
                type: 'command_execute',
                metadata: { command_code: 'FARM', cost: 20, coord: { x: 4, y: 5 } },
            }),
            createLog({
                id: 13,
                seq: 13,
                type: 'command_execute',
                metadata: { command_code: 'EXPORT_FOOD', cost: 0 },
            }),
            createLog({
                id: 14,
                seq: 14,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: -50, cause: 'funds_cap' },
            }),
            createLog({
                id: 15,
                seq: 15,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: -10, cause: 'unknown_funds_event' },
            }),
        ];

        const sections = buildClassicLogSummary(logs, DEFAULT_CONTEXT);
        const income = sections.find((section) => section.id === 'income');

        expect(income).toBeDefined();
        expect(income?.title).toBe('【収益情報】');

        const food = income?.groups.find((group) => group.id === 'food');
        expect(food?.label).toBe('食料');
        expect(food?.valueText).toBe('+3,250トン');
        expect(food?.tone).toBe('positive');
        expect(food?.detailLines.map((line) => [line.text, line.valueText])).toEqual([
            ['農場', '+5,800トン'],
            ['人口', '-1,400トン'],
            ['食料輸出', '-1,000トン'],
            ['食料超過分', '-200トン'],
            ['その他', '+50トン'],
        ]);

        const funds = income?.groups.find((group) => group.id === 'funds');
        expect(funds?.label).toBe('資金');
        expect(funds?.valueText).toBe('+790億円');
        expect(funds?.tone).toBe('positive');
        expect(funds?.detailLines.map((line) => [line.text, line.valueText])).toEqual([
            ['埋蔵金', '+500億円'],
            ['収入', '+300億円'],
            ['海底油田', '+120億円'],
            ['食料輸出', '+80億円'],
            ['食料超過分', '+20億円'],
            ['コマンド', '-170億円'],
            ['上限切り捨て', '-50億円'],
            ['その他', '-10億円'],
        ]);
    });

    it('コスト 0 のコマンドのみの場合は資金グループを省略し、負数・ゼロのトーンを適切に整形する', () => {
        const logs: SectorLogItem[] = [
            createLog({
                id: 1,
                seq: 1,
                type: 'resource_change',
                metadata: { resource_type: 'food', delta: 0, cause: 'food_production' },
            }),
            createLog({
                id: 2,
                seq: 2,
                type: 'command_execute',
                metadata: { command_code: 'EXPORT_FOOD', cost: 0 },
            }),
        ];

        const sections = buildClassicLogSummary(logs, DEFAULT_CONTEXT);
        const income = sections.find((section) => section.id === 'income');

        expect(income?.groups.map((group) => group.id)).toEqual(['food']);
        expect(income?.groups[0]?.valueText).toBe('0トン');
        expect(income?.groups[0]?.tone).toBe('default');
    });

    it('コマンドを初出順でグループ化して座標を連結し、座標なしコマンドとスキップ理由の文言変換を行う', () => {
        const logs: SectorLogItem[] = [
            createLog({
                id: 1,
                seq: 1,
                type: 'command_execute',
                metadata: { command_code: 'LEVELING', cost: 5, coord: { x: 8, y: 7 } },
            }),
            createLog({
                id: 2,
                seq: 2,
                type: 'command_execute',
                metadata: { command_code: 'EXPORT_FOOD', cost: 0, params: { exportAmount: 10000 } },
            }),
            createLog({
                id: 3,
                seq: 3,
                type: 'command_execute',
                metadata: { command_code: 'LEVELING', cost: 5, coord: { x: 8, y: 6 } },
            }),
            createLog({
                id: 4,
                seq: 4,
                type: 'command_execute',
                metadata: { command_code: 'LEVELING', cost: 5, coord: { x: 10, y: 7 } },
            }),
            createLog({
                id: 5,
                seq: 5,
                type: 'command_execute',
                metadata: { command_code: 'RECRUIT', cost: 1000 },
            }),
            createLog({
                id: 6,
                seq: 6,
                type: 'command_execute',
                metadata: { command_code: 'CUSTOM_CMD', cost: 0, coord: { x: 1, y: 2 } },
            }),
            createLog({
                id: 7,
                seq: 7,
                type: 'command_execute',
                metadata: { command_code: 'CUSTOM_CMD', cost: 0 },
            }),
            createLog({
                id: 8,
                seq: 8,
                type: 'command_skipped',
                metadata: {
                    command_code: 'RECLAIM',
                    reason: 'insufficient_funds',
                    coord: { x: 3, y: 4 },
                },
            }),
            createLog({
                id: 9,
                seq: 9,
                type: 'command_skipped',
                metadata: { command_code: 'EXPORT_FOOD', reason: 'insufficient_food' },
            }),
            createLog({
                id: 10,
                seq: 10,
                type: 'command_skipped',
                metadata: { command_code: 'MINE', reason: 'invalid_terrain', coord: { x: 5, y: 6 } },
            }),
            createLog({
                id: 11,
                seq: 11,
                type: 'command_skipped',
                metadata: { command_code: 'UNKNOWN', reason: 'unsupported_command' },
            }),
            createLog({
                id: 12,
                seq: 12,
                type: 'command_skipped',
                metadata: { command_code: 'FARM', reason: 'invalid_object' },
            }),
            createLog({
                id: 13,
                seq: 13,
                type: 'command_skipped',
                metadata: { command_code: 'FARM', reason: 'max_scale_reached' },
            }),
            createLog({
                id: 14,
                seq: 14,
                type: 'command_skipped',
                metadata: { command_code: 'RECRUIT', reason: 'invalid_params' },
            }),
        ];

        const sections = buildClassicLogSummary(logs, DEFAULT_CONTEXT);
        const commands = sections.find((section) => section.id === 'commands');

        expect(commands?.title).toBe('【コマンド実行内容】');
        expect(commands?.groups.map((group) => [group.id, group.label, group.valueText])).toEqual([
            ['command-LEVELING', '整地', '3件'],
            ['command-EXPORT_FOOD', '食料輸出', '1件'],
            ['command-RECRUIT', '誘致活動', '1件'],
            ['command-CUSTOM_CMD', 'CUSTOM_CMD', '2件'],
            ['command-skipped', 'コマンド未実行', '7件'],
        ]);

        expect(commands?.groups[0]?.detailLines.map((line) => line.text)).toEqual(['(8, 7)(8, 6)(10, 7)']);
        expect(commands?.groups[1]?.detailLines.map((line) => line.text)).toEqual(['輸出量: 10,000']);
        expect(commands?.groups[2]?.detailLines.map((line) => line.text)).toEqual(['1回実行']);
        expect(commands?.groups[3]?.detailLines.map((line) => line.text)).toEqual(['(1, 2)', '1回実行']);

        const skipped = commands?.groups[4];
        expect(skipped?.tone).toBe('muted');
        expect(skipped?.detailLines.map((line) => line.text)).toEqual([
            '埋め立て(3, 4): 資金不足',
            '食料輸出: 食料不足',
            '採掘場整備(5, 6): 対象外の地形',
            'UNKNOWN: 未対応のコマンド',
            '農場整備: 対象外の施設',
            '農場整備: 規模上限到達',
            '誘致活動: 不正なパラメータ',
        ]);
    });

    it('町人口の増減フォールバックと要因ラベルを処理し、森は座標ごとの最新値のみ残して重複排除する', () => {
        const logs: SectorLogItem[] = [
            createLog({
                id: 1,
                seq: 1,
                type: 'object_change',
                metadata: {
                    object_type: 'town',
                    action: 'updated',
                    cause: 'natural_growth',
                    coord: { x: 1, y: 1 },
                    delta: 500,
                },
            }),
            createLog({
                id: 2,
                seq: 2,
                type: 'object_change',
                metadata: {
                    object_type: 'town',
                    action: 'updated',
                    cause: 'attracted_growth',
                    coord: { x: 2, y: 2 },
                    before_scale: 1000,
                    after_scale: 1600,
                },
            }),
            createLog({
                id: 3,
                seq: 3,
                type: 'object_change',
                metadata: {
                    object_type: 'town',
                    action: 'created',
                    cause: 'natural_spawn',
                    coord: { x: 3, y: 3 },
                    after_scale: 100,
                },
            }),
            createLog({
                id: 4,
                seq: 4,
                type: 'object_change',
                metadata: {
                    object_type: 'town',
                    action: 'removed',
                    cause: 'food_shortage',
                    coord: { x: 4, y: 4 },
                    before_scale: 2000,
                },
            }),
            createLog({
                id: 5,
                seq: 5,
                type: 'object_change',
                metadata: {
                    object_type: 'town',
                    action: 'removed',
                    cause: 'command',
                    command_code: 'MISSILE_NORMAL',
                    coord: { x: 5, y: 5 },
                    before_scale: 300,
                },
            }),
            createLog({
                id: 6,
                seq: 6,
                type: 'object_change',
                metadata: {
                    object_type: 'town',
                    action: 'removed',
                    cause: 'shallow_rule',
                    coord: { x: 6, y: 6 },
                    before_scale: 100,
                },
            }),
            createLog({
                id: 7,
                seq: 7,
                type: 'object_change',
                metadata: {
                    object_type: 'town',
                    action: 'removed',
                    cause: 'command',
                },
            }),
            createLog({
                id: 8,
                seq: 8,
                type: 'object_change',
                metadata: {
                    object_type: 'woods',
                    action: 'updated',
                    coord: { x: 11, y: 9 },
                    before_scale: 5000,
                    after_scale: 6000,
                },
            }),
            createLog({
                id: 9,
                seq: 9,
                type: 'object_change',
                metadata: {
                    object_type: 'woods',
                    action: 'updated',
                    coord: { x: 11, y: 9 },
                    before_scale: 6000,
                    after_scale: 10000,
                },
            }),
            createLog({
                id: 10,
                seq: 10,
                type: 'object_change',
                metadata: {
                    object_type: 'woods',
                    action: 'created',
                    coord: { x: 12, y: 4 },
                    after_scale: 5200,
                },
            }),
            createLog({
                id: 11,
                seq: 11,
                type: 'object_change',
                metadata: {
                    object_type: 'woods',
                    action: 'removed',
                    coord: { x: 13, y: 5 },
                    before_scale: 1000,
                },
            }),
        ];

        const sections = buildClassicLogSummary(logs, DEFAULT_CONTEXT);
        const records = sections.find((section) => section.id === 'island-records');

        expect(records?.title).toBe('【島の記録】');

        const population = records?.groups.find((group) => group.id === 'population');
        expect(population?.valueText).toBe('-1,200人');
        expect(population?.tone).toBe('negative');
        expect(population?.detailLines.map((line) => [line.text, line.valueText])).toEqual([
            ['(1, 1) 自然増加', '+500人'],
            ['(2, 2) 誘致増加', '+600人'],
            ['(3, 3) 村開拓', '+100人'],
            ['(4, 4) 食料不足', '-2,000人'],
            ['(5, 5) 通常ミサイル', '-300人'],
            ['(6, 6) 浅瀬の法則', '-100人'],
            ['撤去', '0人'],
        ]);

        const woods = records?.groups.find((group) => group.id === 'woods');
        expect(woods?.valueText).toBe('15,200本');
        expect(woods?.detailLines.map((line) => [line.text, line.valueText])).toEqual([
            ['(11, 9)', '10,000本'],
            ['(12, 4)', '5,200本'],
        ]);
    });

    it('同一座標の連続する地形変化を連結し、海底油田および浅瀬の法則による施設イベントを記録する', () => {
        const logs: SectorLogItem[] = [
            createLog({
                id: 2,
                seq: 2,
                type: 'terrain_change',
                metadata: {
                    coord: { x: 5, y: 5 },
                    before_terrain: 'shallow',
                    after_terrain: 'wasteland',
                    cause: 'shallow_rule',
                },
            }),
            createLog({
                id: 1,
                seq: 1,
                type: 'terrain_change',
                metadata: {
                    coord: { x: 5, y: 5 },
                    before_terrain: 'sea',
                    after_terrain: 'shallow',
                    cause: 'command',
                    command_code: 'RECLAIM',
                },
            }),
            createLog({
                id: 3,
                seq: 3,
                type: 'object_change',
                metadata: {
                    coord: { x: 7, y: 8 },
                    object_type: 'oil_field',
                    action: 'created',
                    cause: 'excavation',
                },
            }),
            createLog({
                id: 4,
                seq: 4,
                type: 'object_change',
                metadata: {
                    coord: { x: 7, y: 8 },
                    object_type: 'oil_field',
                    action: 'removed',
                    cause: 'depletion',
                },
            }),
            createLog({
                id: 5,
                seq: 5,
                type: 'object_change',
                metadata: {
                    coord: { x: 5, y: 6 },
                    object_type: 'factory',
                    action: 'removed',
                    cause: 'shallow_rule',
                },
            }),
            createLog({
                id: 6,
                seq: 6,
                type: 'terrain_change',
                metadata: {
                    coord: { x: 9, y: 1 },
                    before_terrain: 'wasteland',
                    after_terrain: 'plains',
                    cause: 'command',
                },
            }),
        ];

        const sections = buildClassicLogSummary(logs, DEFAULT_CONTEXT);
        const records = sections.find((section) => section.id === 'island-records');
        const facilities = records?.groups.find((group) => group.id === 'terrain-and-facilities');

        expect(facilities?.label).toBe('施設・地形変化');
        expect(facilities?.valueText).toBe('5件');
        expect(facilities?.detailLines.map((line) => line.text)).toEqual([
            '(5, 5) 海 → 浅瀬 → 荒地（浅瀬の法則）',
            '(7, 8) 海底油田発見',
            '(7, 8) 海底油田枯渇',
            '(5, 6) 工場撤去（浅瀬の法則）',
            '(9, 1) 荒地 → 平地',
        ]);
    });

    it('classic の既定値へフォールバックする前にコンテキスト定義を使ってラベルを解決する', () => {
        const logs: SectorLogItem[] = [
            createLog({
                id: 1,
                seq: 1,
                type: 'command_execute',
                metadata: { command_code: 'RECLAIM', cost: 100, coord: { x: 1, y: 2 } },
            }),
            createLog({
                id: 2,
                seq: 2,
                type: 'terrain_change',
                metadata: {
                    coord: { x: 1, y: 2 },
                    before_terrain: 'sea',
                    after_terrain: 'shallow',
                    cause: 'command',
                },
            }),
        ];

        const sections = buildClassicLogSummary(logs, {
            commandDefinitions: [
                {
                    commandCode: 'RECLAIM',
                    name: '干拓',
                    commandType: 'normal',
                    hasCoordinate: true,
                    cost: 100,
                    requiresNoObject: false,
                    parameterSchemas: [],
                    estimatedTurn: 0,
                    estimatedFundsDelta: 0,
                },
            ],
            terrainDefinitions: [
                { type: 'sea', name: '深海' },
                { type: 'shallow', name: '干潟' },
            ],
        });

        expect(sections.find((s) => s.id === 'commands')?.groups[0]?.label).toBe('干拓');
        expect(sections.find((s) => s.id === 'island-records')?.groups[0]?.detailLines[0]?.text).toBe(
            '(1, 2) 深海 → 干潟'
        );
    });

    it('不正または欠落したメタデータを例外を投げずに安全に処理する', () => {
        const logs: SectorLogItem[] = [
            createLog({
                id: 1,
                seq: 1,
                type: 'resource_change',
                metadata: { resource_type: 'food', delta: 'not-a-number' },
            }),
            createLog({
                id: 2,
                seq: 2,
                type: 'resource_change',
                metadata: { resource_type: 'funds', delta: Number.NaN },
            }),
            createLog({
                id: 3,
                seq: 3,
                type: 'command_execute',
                metadata: { command_code: '', cost: -50, coord: { x: 'bad', y: 1 } },
            }),
            createLog({
                id: 4,
                seq: 4,
                type: 'object_change',
                metadata: { object_type: 'woods', action: 'updated', after_scale: 'many' },
            }),
            createLog({
                id: 5,
                seq: 5,
                type: 'terrain_change',
                metadata: { coord: { x: 1, y: 2 }, before_terrain: 123 },
            }),
            createLog({
                id: 6,
                seq: 6,
                type: 'unknown_event_type',
                metadata: {},
            }),
        ];

        expect(() => buildClassicLogSummary(logs, DEFAULT_CONTEXT)).not.toThrow();
        expect(buildClassicLogSummary(logs, DEFAULT_CONTEXT)).toEqual([]);
    });

    it('同一 seq 値を含む降順入力でも昇順入力と同じサマリーを生成する', () => {
        const logsAsc: SectorLogItem[] = [
            createLog({
                id: 1,
                seq: 1,
                type: 'terrain_change',
                metadata: { coord: { x: 2, y: 3 }, before_terrain: 'sea', after_terrain: 'shallow', cause: 'command' },
            }),
            createLog({
                id: 2,
                seq: 1,
                type: 'terrain_change',
                metadata: {
                    coord: { x: 2, y: 3 },
                    before_terrain: 'shallow',
                    after_terrain: 'wasteland',
                    cause: 'command',
                },
            }),
            createLog({
                id: 3,
                seq: 2,
                type: 'object_change',
                metadata: { object_type: 'woods', action: 'updated', coord: { x: 4, y: 5 }, after_scale: 1200 },
            }),
            createLog({
                id: 4,
                seq: 2,
                type: 'object_change',
                metadata: { object_type: 'woods', action: 'updated', coord: { x: 4, y: 5 }, after_scale: 1300 },
            }),
            createLog({
                id: 5,
                seq: 3,
                type: 'command_execute',
                metadata: { command_code: 'RECLAIM', cost: 150, coord: { x: 2, y: 3 } },
            }),
        ];
        const logsDesc = [...logsAsc].reverse();

        expect(buildClassicLogSummary(logsDesc, DEFAULT_CONTEXT)).toEqual(
            buildClassicLogSummary(logsAsc, DEFAULT_CONTEXT)
        );
    });
});
