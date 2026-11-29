import type { ReservationCommand } from './types';
import type { Coordinate } from '@/shared/terrain-types';
import { getCommandDefinition } from './command-registry';
import type {
    CommandDefinition,
    ParameterSchema,
    SliderParamSchema,
    SelectParamSchema,
} from './command-definition-types';
import type { SectorSearchOption } from './components/SectorSearchSelect';

export function resolveDefinition(
    command: ReservationCommand,
    commandDefinitions?: readonly CommandDefinition[]
): CommandDefinition | undefined {
    if (commandDefinitions) {
        return commandDefinitions.find((def) => def.commandCode === command.commandCode);
    }
    return getCommandDefinition(command.commandCode);
}

export function clampSliderValue(value: number, min: number, max: number): number {
    if (Number.isNaN(value)) return min;
    return Math.min(max, Math.max(min, Math.floor(value)));
}

export function toNumberParam(value: string | number | boolean | undefined, fallback: number): number {
    return typeof value === 'number' && Number.isFinite(value) ? value : fallback;
}

export function resolveTargetSectorValue(params: ReservationCommand['params']): string | null {
    if (typeof params?.targetSector === 'string') return params.targetSector;
    return null;
}

export type SliderUpdateResult = {
    updatedParams: NonNullable<ReservationCommand['params']>;
    actualValue: number;
    summaryText: string;
};

export function computeSliderUpdate(
    schema: SliderParamSchema,
    command: ReservationCommand,
    nextSliderValue: number
): SliderUpdateResult {
    const min = schema.min;
    const max = schema.max;
    const scale = schema.scale ?? 1;
    const safeValue = clampSliderValue(nextSliderValue, min, max);
    const updatedParams = { ...(command.params ?? {}) };
    const actualValue = safeValue * scale;
    updatedParams[schema.key] = actualValue;
    const summaryText = schema.unit ? `${schema.label}: ${actualValue}${schema.unit}` : `${schema.label}: ${safeValue}`;
    return { updatedParams, actualValue, summaryText };
}

export function getSelectOptions(
    _schema: SelectParamSchema,
    sectorOptions: SectorSearchOption[]
): SectorSearchOption[] {
    return sectorOptions;
}

export function buildCoordUpdate(command: ReservationCommand, axis: 'x' | 'y', next: number): ReservationCommand {
    return {
        ...command,
        coordinate: {
            x: axis === 'x' ? next : (command.coordinate?.x ?? 0),
            y: axis === 'y' ? next : (command.coordinate?.y ?? 0),
        },
    };
}

export function buildTargetSectorUpdate(command: ReservationCommand, sectorName: string): ReservationCommand {
    return {
        ...command,
        params: { ...command.params, targetSector: sectorName },
    };
}

/** コマンド定義と入力数量から予約コマンドを生成する */
export function buildReservationCommandFromDefinition(
    def: CommandDefinition,
    quantity: number,
    coordinate?: Coordinate
): ReservationCommand {
    const baseCommand: ReservationCommand = {
        id: crypto.randomUUID(),
        commandCode: def.commandCode,
        commandType: def.commandType,
        name: def.name,
        coordinate: def.hasCoordinate ? coordinate : undefined,
        estimatedTurn: def.estimatedTurn,
        estimatedFundsDelta: def.estimatedFundsDelta,
    };

    const sliderSchema = def.parameterSchemas.find(
        (schema): schema is SliderParamSchema => schema.kind === 'slider' && schema.key !== 'stackCount'
    );

    if (sliderSchema) {
        const result = computeSliderUpdate(sliderSchema, baseCommand, quantity);
        return {
            ...baseCommand,
            summaryText: result.summaryText,
            params: result.updatedParams,
        };
    }

    return quantity > 1 ? { ...baseCommand, params: { stackCount: quantity } } : baseCommand;
}

export type { ParameterSchema };
