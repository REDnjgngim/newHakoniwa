import type {
    Coordinate,
    ObjectDisplay,
    ObjectResolver,
    TerrainCell,
    TerrainDisplay,
    TerrainResolver,
} from '@/shared/terrain-types';
import type { CommandDefinition } from '@/features/command-reservation';

export type CommandInputMode = 'classic' | 'manage';

export type CommandInputModeOption = {
    mode: CommandInputMode;
    label: string;
};

/** コマンド入力の対象マス */
export type CommandInputTarget = {
    coord: Coordinate;
    cell: TerrainCell;
    objectDisplays: ObjectDisplay[];
};

export type CommandInputPopupProps = {
    coord: Coordinate;
    terrain: TerrainDisplay;
    objectDisplays?: readonly ObjectDisplay[];
    sectorName?: string;
    visible: boolean;
    onClose: () => void;
    onSelectCommand: (def: CommandDefinition, quantity: number) => void;
};

export type CommandInputPopupContainerProps = {
    resolveTerrain?: TerrainResolver;
    resolveObject?: ObjectResolver;
};

export type UseCommandInputResult = {
    activeMode: CommandInputMode;
    setActiveMode: (mode: CommandInputMode) => void;
    quantity: number;
    setQuantity: (q: number) => void;
    visibleCommands: CommandDefinition[];
};
