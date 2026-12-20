import { describe, expect, it } from 'vitest';
import { canExecuteCommand } from '@/features/command-reservation/command-execution-check';
import type { CommandDefinition } from '@/features/command-reservation/command-definition-types';
import type { Coordinate, MapObject, SectorData, TerrainType } from '@/shared/terrain-types';
import { CLASSIC_COMMANDS } from './commands';
import { CLASSIC_OBJECT_TYPES } from './objects';

const TARGET_COORD: Coordinate = { x: 0, y: 0 };

function createCommandMap(): Map<string, CommandDefinition> {
    return new Map(CLASSIC_COMMANDS.map((cmd) => [cmd.commandCode, cmd]));
}

function getCommand(commandCode: string): CommandDefinition {
    const def = createCommandMap().get(commandCode);
    if (!def) {
        throw new Error(`未定義のコマンドです: ${commandCode}`);
    }
    return def;
}

function createSector(terrainType: TerrainType, object?: Pick<MapObject, 'objectType' | 'scale'>): SectorData {
    return {
        sectorId: 1,
        mapWidth: 1,
        mapHeight: 1,
        terrainGrid: [[{ type: terrainType }]],
        objects: object
            ? [
                  {
                      id: 1,
                      coordinate: TARGET_COORD,
                      layerId: 10,
                      objectType: object.objectType,
                      ...(object.scale !== undefined ? { scale: object.scale } : {}),
                  },
              ]
            : [],
        units: [],
    };
}

type CellCase = {
    label: string;
    terrain: TerrainType;
    object?: Pick<MapObject, 'objectType' | 'scale'>;
};

const ALL_CELL_CASES: readonly CellCase[] = [
    { label: '海', terrain: 'sea' },
    { label: '海底油田(海)', terrain: 'sea', object: { objectType: CLASSIC_OBJECT_TYPES.OIL_FIELD } },
    { label: '浅瀬', terrain: 'shallow' },
    { label: '荒地', terrain: 'wasteland' },
    { label: '平地', terrain: 'plains' },
    { label: '村(平地)', terrain: 'plains', object: { objectType: CLASSIC_OBJECT_TYPES.TOWN, scale: 1500 } },
    { label: '町(平地)', terrain: 'plains', object: { objectType: CLASSIC_OBJECT_TYPES.TOWN, scale: 5000 } },
    { label: '都市(平地)', terrain: 'plains', object: { objectType: CLASSIC_OBJECT_TYPES.TOWN, scale: 12000 } },
    { label: '森(平地)', terrain: 'plains', object: { objectType: CLASSIC_OBJECT_TYPES.WOODS, scale: 100 } },
    { label: '農場(平地)', terrain: 'plains', object: { objectType: CLASSIC_OBJECT_TYPES.FARM, scale: 10000 } },
    { label: '工場(平地)', terrain: 'plains', object: { objectType: CLASSIC_OBJECT_TYPES.FACTORY, scale: 30000 } },
    { label: '山', terrain: 'mountain' },
    { label: '採掘場(山)', terrain: 'mountain', object: { objectType: CLASSIC_OBJECT_TYPES.MINE, scale: 5000 } },
];

const EXPECTED_ALLOWED_LABELS: Readonly<Record<string, readonly string[]>> = {
    LEVELING: ['荒地', '平地', '村(平地)', '町(平地)', '都市(平地)', '森(平地)', '農場(平地)', '工場(平地)'],
    LEVELING_FAST: ['荒地', '平地', '村(平地)', '町(平地)', '都市(平地)', '森(平地)', '農場(平地)', '工場(平地)'],
    RECLAIM: ['海', '海底油田(海)', '浅瀬'],
    EXCAVATION: [
        '海',
        '浅瀬',
        '荒地',
        '平地',
        '村(平地)',
        '町(平地)',
        '都市(平地)',
        '森(平地)',
        '農場(平地)',
        '工場(平地)',
        '山',
        '採掘場(山)',
    ],
    FOREST: ['平地', '村(平地)', '町(平地)', '都市(平地)'],
    FARM: ['平地', '村(平地)', '町(平地)', '都市(平地)', '農場(平地)'],
    FACTORY: ['平地', '村(平地)', '町(平地)', '都市(平地)', '工場(平地)'],
    MINE: ['山', '採掘場(山)'],
    MISSILE_NORMAL: ALL_CELL_CASES.map((c) => c.label),
};

describe('CLASSIC_COMMANDS 実行可能地形・オブジェクト仕様', () => {
    it.each(Object.entries(EXPECTED_ALLOWED_LABELS))(
        '%s は仕様書どおりの地形・オブジェクトでのみ実行可能',
        (commandCode, expectedLabels) => {
            const def = getCommand(commandCode);
            const actualAllowedLabels = ALL_CELL_CASES.filter(
                (cell) => canExecuteCommand(def, createSector(cell.terrain, cell.object), TARGET_COORD).ok
            ).map((cell) => cell.label);

            expect(actualAllowedLabels).toEqual(expectedLabels);
        }
    );

    it('整地・地ならしは平地系・荒地系上でも非対象オブジェクト（採掘場など）では実行不可', () => {
        for (const code of ['LEVELING', 'LEVELING_FAST']) {
            const def = getCommand(code);
            expect(
                canExecuteCommand(def, createSector('plains', { objectType: CLASSIC_OBJECT_TYPES.MINE }), TARGET_COORD)
            ).toEqual({
                ok: false,
                reason: 'このオブジェクトでは実行できません',
            });
        }
    });

    it('埋め立ては海系上でも非対象オブジェクト（町など）では実行不可', () => {
        const def = getCommand('RECLAIM');
        expect(
            canExecuteCommand(def, createSector('sea', { objectType: CLASSIC_OBJECT_TYPES.TOWN }), TARGET_COORD)
        ).toEqual({
            ok: false,
            reason: 'このオブジェクトでは実行できません',
        });
    });

    it('工場建設・農場整備・植林は平地上の町系（村・町・都市）で実行可能', () => {
        const scales = [1500, 5000, 12000];
        for (const code of ['FACTORY', 'FARM', 'FOREST']) {
            const def = getCommand(code);
            for (const scale of scales) {
                expect(
                    canExecuteCommand(
                        def,
                        createSector('plains', { objectType: CLASSIC_OBJECT_TYPES.TOWN, scale }),
                        TARGET_COORD
                    )
                ).toEqual({ ok: true });
            }
        }
    });

    it('座標不要コマンド（誘致活動・食料輸出）は座標なしで実行可能', () => {
        const sector = createSector('plains');
        expect(canExecuteCommand(getCommand('RECRUIT'), sector)).toEqual({ ok: true });
        expect(canExecuteCommand(getCommand('EXPORT_FOOD'), sector)).toEqual({ ok: true });
    });
});
