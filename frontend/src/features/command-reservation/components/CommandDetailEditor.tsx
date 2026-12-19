import type { ObjectResolver, SectorData, TerrainDefinition } from '@/shared/terrain-types';
import type { ReservationCommand } from '../types';
import { SectorSearchSelect } from './SectorSearchSelect';
import type { SectorSearchOption } from './SectorSearchSelect';
import { TerrainIcon } from './TerrainIcon';
import {
    resolveDefinition,
    clampSliderValue,
    buildCoordUpdate,
    buildTargetSectorUpdate,
    getSelectOptions,
    computeSliderUpdate,
    toNumberParam,
} from '../command-detail-logic';
import type {
    CommandDefinition,
    ParameterSchema,
    SliderParamSchema,
    SelectParamSchema,
} from '../command-definition-types';

export type CommandDetailEditorProps = {
    command: ReservationCommand;
    onUpdate: (updatedCommand: ReservationCommand) => void;
    sectorOptions?: SectorSearchOption[];
    commandDefinitions?: readonly CommandDefinition[];
    terrain?: SectorData;
    terrainDefinitions?: readonly TerrainDefinition[];
    resolveObject?: ObjectResolver;
};

export function CommandDetailEditor({
    command,
    onUpdate,
    sectorOptions = [],
    commandDefinitions,
    terrain,
    terrainDefinitions,
    resolveObject,
}: CommandDetailEditorProps) {
    const definition = resolveDefinition(command, commandDefinitions);
    const params = command.params ?? {};
    const targetSectorValue = typeof params.targetSector === 'string' ? params.targetSector : null;

    const handleCoordSelect = (axis: 'x' | 'y', next: number) => {
        onUpdate(buildCoordUpdate(command, axis, next));
    };
    const handleParamTextChange = (key: string, value: string) => {
        onUpdate({ ...command, params: { ...command.params, [key]: value } });
    };
    const handleTargetSectorChange = (sectorName: string) => {
        onUpdate(buildTargetSectorUpdate(command, sectorName));
    };

    const getSelectOptionsLocal = (schema: SelectParamSchema) => getSelectOptions(schema, sectorOptions);

    const handleSliderValueChange = (schema: SliderParamSchema, nextSliderValue: number) => {
        const result = computeSliderUpdate(schema, command, nextSliderValue);
        onUpdate({
            ...command,
            ...(schema.key !== 'stackCount' ? { summaryText: result.summaryText } : {}),
            params: result.updatedParams,
        });
    };

    const schemas: ParameterSchema[] = definition?.parameterSchemas ?? [];

    return (
        <div
            data-testid={`command-detail-${command.id}`}
            className="w-full space-y-2 py-1 text-left text-white"
            onClick={(e) => e.stopPropagation()}
        >
            <HeaderRow
                command={command}
                onSelect={handleCoordSelect}
                terrain={terrain}
                terrainDefinitions={terrainDefinitions}
                resolveObject={resolveObject}
            />
            {schemas.map((schema) => {
                if (schema.kind === 'slider') {
                    const scale = schema.scale ?? 1;
                    const min = schema.min;
                    const max = schema.max;
                    const raw = toNumberParam(params[schema.key], min * scale);
                    const sliderValue = clampSliderValue(Math.round(raw / scale), min, max);
                    return (
                        <div key={schema.key} className="flex items-center justify-start gap-1 text-left text-xs">
                            <span className="shrink-0">数量:</span>
                            <input
                                type="number"
                                min={min}
                                max={max}
                                value={sliderValue}
                                onChange={(e) => handleSliderValueChange(schema, Number(e.target.value))}
                                className="w-8 [appearance:textfield] rounded border border-white/30 bg-black/30 text-center text-white [&::-webkit-inner-spin-button]:appearance-none [&::-webkit-outer-spin-button]:appearance-none"
                            />
                            <button
                                type="button"
                                aria-label="値を減らす"
                                onClick={() => handleSliderValueChange(schema, sliderValue - 1)}
                                className="shrink-0 cursor-pointer rounded-full border border-current/30 px-2 leading-tight"
                            >
                                −
                            </button>
                            <input
                                type="range"
                                min={min}
                                max={max}
                                value={sliderValue}
                                onChange={(e) => handleSliderValueChange(schema, Number(e.target.value))}
                                className="h-1 w-24 cursor-pointer accent-white"
                            />
                            <button
                                type="button"
                                aria-label="値を増やす"
                                onClick={() => handleSliderValueChange(schema, sliderValue + 1)}
                                className="shrink-0 cursor-pointer rounded-full border border-current/30 px-2 leading-tight"
                            >
                                ＋
                            </button>
                        </div>
                    );
                }
                const selectSchema = schema;
                const options = getSelectOptionsLocal(selectSchema);
                const paramValue = params[selectSchema.key];
                const value =
                    selectSchema.key === 'targetSector'
                        ? targetSectorValue
                        : typeof paramValue === 'string'
                          ? paramValue
                          : null;
                const onChange =
                    selectSchema.key === 'targetSector'
                        ? handleTargetSectorChange
                        : (v: string | null) => handleParamTextChange(selectSchema.key, v ?? '');
                return (
                    <SectorSearchSelect
                        key={selectSchema.key}
                        label={selectSchema.label}
                        options={options}
                        value={value}
                        onChange={onChange}
                        commandId={command.id}
                        labelSuffix={selectSchema.labelSuffix}
                    />
                );
            })}
            <div className="mt-2 space-y-0.5 border-t border-white/20 pt-1 text-left text-[10px] leading-tight text-white/90 sm:text-[11px]">
                <div>実行予定ターン: T{command.estimatedTurn}</div>
                <div>
                    [T{command.estimatedTurn}でのここまでの推定資金増減:{' '}
                    <span className="font-bold">
                        {command.estimatedFundsDelta >= 0 ? '+' : ''}
                        {command.estimatedFundsDelta}億円
                    </span>
                    ]
                </div>
            </div>
        </div>
    );
}

function HeaderRow({
    command,
    onSelect,
    terrain,
    terrainDefinitions,
    resolveObject,
}: {
    command: ReservationCommand;
    onSelect: (axis: 'x' | 'y', next: number) => void;
    terrain?: SectorData;
    terrainDefinitions?: readonly TerrainDefinition[];
    resolveObject?: ObjectResolver;
}) {
    if (!command.coordinate) return <div className="text-left text-xs font-medium sm:text-sm">{command.name}</div>;
    return (
        <div className="flex items-center gap-1.5 text-left text-xs font-medium sm:text-sm">
            <span className="inline-flex items-center">
                (<CoordSelect axis="x" value={command.coordinate.x} onSelect={onSelect} />
            </span>
            <span>,</span>
            <span className="inline-flex items-center">
                <CoordSelect axis="y" value={command.coordinate.y} onSelect={onSelect} />)
            </span>
            <TerrainIcon
                coordinate={command.coordinate}
                terrain={terrain}
                terrainDefinitions={terrainDefinitions}
                resolveObject={resolveObject}
                size={20}
            />
            <span>{command.name}</span>
        </div>
    );
}

function CoordSelect({
    axis,
    value,
    onSelect,
}: {
    axis: 'x' | 'y';
    value: number;
    onSelect: (axis: 'x' | 'y', next: number) => void;
}) {
    return (
        <select
            aria-label={axis === 'x' ? 'X座標選択' : 'Y座標選択'}
            value={value}
            onChange={(e) => onSelect(axis, Number(e.target.value))}
            className="cursor-pointer appearance-none rounded bg-black/30 px-0.5 text-center font-bold text-white underline decoration-dotted underline-offset-4"
        >
            {Array.from({ length: 30 }, (_, i) => i).map((v) => (
                <option key={v} value={v} className="bg-slate-900 text-white">
                    {v}
                </option>
            ))}
        </select>
    );
}
