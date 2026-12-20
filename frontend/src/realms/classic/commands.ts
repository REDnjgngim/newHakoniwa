import type { CommandDefinition } from '@/features/command-reservation/command-definition-types';
import type { CommandMasterDto } from '@/shared/api/masters-api';
import { CLASSIC_OBJECT_TYPES } from './objects';

export type CommandUiMeta = Pick<
    CommandDefinition,
    | 'cost'
    | 'allowedTerrains'
    | 'allowedObjects'
    | 'requiresNoObject'
    | 'parameterSchemas'
    | 'estimatedTurn'
    | 'estimatedFundsDelta'
>;

const DEFAULT_COMMAND_UI_META: CommandUiMeta = {
    cost: 0,
    requiresNoObject: false,
    parameterSchemas: [],
    estimatedTurn: 0,
    estimatedFundsDelta: 0,
};

// 平地系（村・町・都市）と実装済み施設系（森・農場・工場）
const LEVELING_ALLOWED_OBJECTS: readonly string[] = [
    CLASSIC_OBJECT_TYPES.TOWN,
    CLASSIC_OBJECT_TYPES.WOODS,
    CLASSIC_OBJECT_TYPES.FARM,
    CLASSIC_OBJECT_TYPES.FACTORY,
];

// 仕様書の掘削対象は荒地系・平地系・施設系・山系・海・浅瀬（海底油田は対象外）
const EXCAVATION_ALLOWED_OBJECTS: readonly string[] = [
    CLASSIC_OBJECT_TYPES.TOWN,
    CLASSIC_OBJECT_TYPES.WOODS,
    CLASSIC_OBJECT_TYPES.FARM,
    CLASSIC_OBJECT_TYPES.FACTORY,
    CLASSIC_OBJECT_TYPES.MINE,
];

/** フロント専有のコマンド UI・入力補助メタ情報 */
export const CLASSIC_COMMAND_UI_META: Record<string, CommandUiMeta> = {
    LEVELING: {
        cost: 5,
        allowedTerrains: ['wasteland', 'plains'],
        allowedObjects: [...LEVELING_ALLOWED_OBJECTS],
        requiresNoObject: false,
        parameterSchemas: [],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    LEVELING_FAST: {
        cost: 100,
        allowedTerrains: ['wasteland', 'plains'],
        allowedObjects: [...LEVELING_ALLOWED_OBJECTS],
        requiresNoObject: false,
        parameterSchemas: [],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    RECLAIM: {
        cost: 150,
        allowedTerrains: ['sea', 'shallow'],
        allowedObjects: [CLASSIC_OBJECT_TYPES.OIL_FIELD],
        requiresNoObject: false,
        parameterSchemas: [],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    EXCAVATION: {
        cost: 200,
        allowedTerrains: ['wasteland', 'plains', 'mountain', 'shallow', 'sea'],
        allowedObjects: [...EXCAVATION_ALLOWED_OBJECTS],
        requiresNoObject: false,
        parameterSchemas: [
            {
                kind: 'slider',
                key: 'scale',
                label: '規模',
                min: 1,
                max: 99,
                scale: 200,
                unit: '億円',
            },
        ],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    FOREST: {
        cost: 50,
        allowedTerrains: ['plains'],
        allowedObjects: [CLASSIC_OBJECT_TYPES.TOWN],
        requiresNoObject: false,
        parameterSchemas: [],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    FARM: {
        cost: 20,
        allowedTerrains: ['plains'],
        allowedObjects: [CLASSIC_OBJECT_TYPES.TOWN, CLASSIC_OBJECT_TYPES.FARM],
        requiresNoObject: false,
        parameterSchemas: [],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    FACTORY: {
        cost: 100,
        allowedTerrains: ['plains'],
        allowedObjects: [CLASSIC_OBJECT_TYPES.TOWN, CLASSIC_OBJECT_TYPES.FACTORY],
        requiresNoObject: false,
        parameterSchemas: [],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    MINE: {
        cost: 300,
        allowedTerrains: ['mountain'],
        allowedObjects: [CLASSIC_OBJECT_TYPES.MINE],
        requiresNoObject: false,
        parameterSchemas: [],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    MISSILE_NORMAL: {
        cost: 20,
        requiresNoObject: false,
        parameterSchemas: [
            {
                kind: 'slider',
                key: 'missileCount',
                label: '発射数',
                min: 1,
                max: 99,
                unit: '発',
            },
            {
                kind: 'sector-select',
                key: 'targetSector',
                label: '目標の世界',
                labelSuffix: '目標の世界',
            },
        ],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    RECRUIT: {
        cost: 1000,
        requiresNoObject: false,
        parameterSchemas: [
            {
                kind: 'slider',
                key: 'stackCount',
                label: '回数',
                min: 1,
                max: 99,
            },
        ],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
    EXPORT_FOOD: {
        cost: 0,
        requiresNoObject: false,
        parameterSchemas: [
            {
                kind: 'slider',
                key: 'exportAmount',
                label: '輸出量',
                min: 1,
                max: 99,
                scale: 10000,
                unit: 'トン',
            },
        ],
        estimatedTurn: 0,
        estimatedFundsDelta: 0,
    },
};

const DEFAULT_COMMAND_MASTERS: readonly CommandMasterDto[] = [
    { commandCode: 'LEVELING', name: '整地', commandType: 'normal', hasCoordinate: true, cost: 5 },
    { commandCode: 'LEVELING_FAST', name: '地ならし', commandType: 'fast', hasCoordinate: true, cost: 100 },
    { commandCode: 'RECLAIM', name: '埋め立て', commandType: 'normal', hasCoordinate: true, cost: 150 },
    { commandCode: 'EXCAVATION', name: '掘削', commandType: 'normal', hasCoordinate: true, cost: 200 },
    { commandCode: 'FOREST', name: '植林', commandType: 'normal', hasCoordinate: true, cost: 50 },
    { commandCode: 'FARM', name: '農場整備', commandType: 'normal', hasCoordinate: true, cost: 20 },
    { commandCode: 'FACTORY', name: '工場建設', commandType: 'normal', hasCoordinate: true, cost: 100 },
    { commandCode: 'MINE', name: '採掘場整備', commandType: 'normal', hasCoordinate: true, cost: 300 },
    { commandCode: 'MISSILE_NORMAL', name: '通常ミサイル', commandType: 'normal', hasCoordinate: true, cost: 20 },
    { commandCode: 'RECRUIT', name: '誘致活動', commandType: 'normal', hasCoordinate: false, cost: 1000 },
    { commandCode: 'EXPORT_FOOD', name: '食料輸出', commandType: 'fast', hasCoordinate: false, cost: 0 },
];

/** サーバー配信のコマンドマスタとフロント専有の UI メタ情報を結合する */
export function mergeCommandMasters(masters: readonly CommandMasterDto[]): CommandDefinition[] {
    return masters.map((master) => {
        const uiMeta = CLASSIC_COMMAND_UI_META[master.commandCode] ?? DEFAULT_COMMAND_UI_META;
        return {
            commandCode: master.commandCode,
            name: master.name,
            commandType: master.commandType,
            hasCoordinate: master.hasCoordinate,
            cost: master.cost,
            ...(uiMeta.allowedTerrains !== undefined ? { allowedTerrains: uiMeta.allowedTerrains } : {}),
            ...(uiMeta.allowedObjects !== undefined ? { allowedObjects: uiMeta.allowedObjects } : {}),
            requiresNoObject: uiMeta.requiresNoObject ?? false,
            parameterSchemas: uiMeta.parameterSchemas,
            estimatedTurn: uiMeta.estimatedTurn,
            estimatedFundsDelta: uiMeta.estimatedFundsDelta,
        };
    });
}

/** クラシック箱庭のデフォルトコマンド定義一覧（モック・フォールバック用） */
export const CLASSIC_COMMANDS: CommandDefinition[] = mergeCommandMasters(DEFAULT_COMMAND_MASTERS);
