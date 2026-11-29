import { useCallback, useMemo, useState } from 'react';
import { CLASSIC_COMMANDS, CLASSIC_DEFAULT_PERIOD_NO, CLASSIC_REALM_ID, CLASSIC_TERRAINS } from '@/realms/classic';
import type { Coordinate, SectorData, TerrainDefinition } from '@/shared/terrain-types';
import type { PeriodState } from '@/shared/period-types';
import type { CommandDefinition } from '../command-reservation/command-definition-types';
import type { SectorSearchOption } from '../command-reservation/types';
import type { SectorStatus } from '../sector-status/types';
import { useReservationHistory } from '../command-reservation/hooks/use-reservation-history';
import { GameSessionStateContext, GameSessionActionsContext } from './context';
import type { GameSessionProviderProps, GameSessionStateContextValue, GameSessionActionsContextValue } from './types';

const DEFAULT_PERIOD_STATE: PeriodState = {
    realmId: CLASSIC_REALM_ID,
    periodNo: CLASSIC_DEFAULT_PERIOD_NO,
    globalTurn: 0,
    nextTurnAt: '1970-01-01T00:00:00.000Z',
};

const DEFAULT_TERRAIN_DEFINITIONS: TerrainDefinition[] = [...CLASSIC_TERRAINS];

export function GameSessionProvider({
    children,
    initialSector,
    initialSectorStatus,
    initialPeriodState = DEFAULT_PERIOD_STATE,
    initialCommands = [],
    initialSectorOptions = [],
    initialCommandDefinitions = CLASSIC_COMMANDS,
    initialTerrainDefinitions = DEFAULT_TERRAIN_DEFINITIONS,
    onSaveCommands,
}: GameSessionProviderProps) {
    const [selectedCoordinate, setSelectedCoordinate] = useState<Coordinate | null>(null);
    const [sectorTerrain] = useState<SectorData>(initialSector);
    const [sectorStatus] = useState<SectorStatus>(initialSectorStatus);
    const [periodState] = useState<PeriodState>(initialPeriodState);
    const [sectorOptions] = useState<SectorSearchOption[]>(initialSectorOptions);
    const [commandDefinitions] = useState<CommandDefinition[]>(initialCommandDefinitions);
    const [terrainDefinitions] = useState<TerrainDefinition[]>(initialTerrainDefinitions);

    const history = useReservationHistory(initialCommands);
    const { commands, markSaved } = history;

    const selectTile = useCallback((coord: Coordinate | null) => {
        setSelectedCoordinate(coord);
    }, []);

    const saveCommands = useCallback(async () => {
        const snapshot = commands;
        await onSaveCommands?.(snapshot);
        markSaved(snapshot);
    }, [onSaveCommands, commands, markSaved]);

    const stateValue: GameSessionStateContextValue = useMemo(
        () => ({
            selectedCoordinate,
            sectorTerrain,
            sectorStatus,
            periodState,
            commands: history.commands,
            sectorOptions,
            commandDefinitions,
            terrainDefinitions,
        }),
        [
            selectedCoordinate,
            sectorTerrain,
            sectorStatus,
            periodState,
            history.commands,
            sectorOptions,
            commandDefinitions,
            terrainDefinitions,
        ]
    );

    const actionsValue: GameSessionActionsContextValue = useMemo(
        () => ({
            selectTile,
            addCommand: history.addCommand,
            updateCommand: history.updateCommand,
            deleteCommand: history.deleteCommand,
            reorderCommands: history.reorderCommands,
            reorderCommandsById: history.reorderCommandsById,
            undo: history.undo,
            redo: history.redo,
            canUndo: history.canUndo,
            canRedo: history.canRedo,
            isDirty: history.isDirty,
            markSaved: history.markSaved,
            saveCommands,
            resetCommands: history.resetCommands,
        }),
        [
            selectTile,
            history.addCommand,
            history.updateCommand,
            history.deleteCommand,
            history.reorderCommands,
            history.reorderCommandsById,
            history.undo,
            history.redo,
            history.canUndo,
            history.canRedo,
            history.isDirty,
            history.markSaved,
            saveCommands,
            history.resetCommands,
        ]
    );

    return (
        <GameSessionStateContext value={stateValue}>
            <GameSessionActionsContext value={actionsValue}>{children}</GameSessionActionsContext>
        </GameSessionStateContext>
    );
}
