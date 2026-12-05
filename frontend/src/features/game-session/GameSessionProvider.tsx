import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { CLASSIC_COMMANDS, CLASSIC_DEFAULT_PERIOD_NO, CLASSIC_REALM_ID, CLASSIC_TERRAINS } from '@/realms/classic';
import type { Coordinate, SectorData, TerrainDefinition } from '@/shared/terrain-types';
import type { PeriodState } from '@/shared/period-types';
import type { CommandDefinition } from '../command-reservation/command-definition-types';
import type { SectorSearchOption } from '../command-reservation/types';
import type { SectorStatus } from '../sector-status/types';
import { useReservationHistory } from '../command-reservation/hooks/use-reservation-history';
import {
    GameSessionStateContext,
    GameSessionActionsContext,
    GameSessionMastersContext,
    GameSessionSelectedCoordinateContext,
    GameSessionCommandsContext,
    GameSessionHistoryStatusContext,
    GameSessionDispatchContext,
} from './context';
import type {
    GameSessionProviderProps,
    GameSessionStateContextValue,
    GameSessionActionsContextValue,
    GameSessionMasters,
    GameSessionHistoryStatus,
    GameSessionDispatch,
} from './types';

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

    const commandsRef = useRef(commands);
    const onSaveCommandsRef = useRef(onSaveCommands);

    useEffect(() => {
        commandsRef.current = commands;
    }, [commands]);

    useEffect(() => {
        onSaveCommandsRef.current = onSaveCommands;
    }, [onSaveCommands]);

    const selectTile = useCallback((coord: Coordinate | null) => {
        setSelectedCoordinate(coord);
    }, []);

    const saveCommands = useCallback(async () => {
        const snapshot = commandsRef.current;
        await onSaveCommandsRef.current?.(snapshot);
        markSaved(snapshot);
    }, [markSaved]);

    const mastersValue: GameSessionMasters = useMemo(
        () => ({
            sectorTerrain,
            sectorStatus,
            periodState,
            sectorOptions,
            commandDefinitions,
            terrainDefinitions,
        }),
        [sectorTerrain, sectorStatus, periodState, sectorOptions, commandDefinitions, terrainDefinitions]
    );

    const historyStatusValue: GameSessionHistoryStatus = useMemo(
        () => ({
            canUndo: history.canUndo,
            canRedo: history.canRedo,
            isDirty: history.isDirty,
        }),
        [history.canUndo, history.canRedo, history.isDirty]
    );

    const dispatchValue: GameSessionDispatch = useMemo(
        () => ({
            selectTile,
            addCommand: history.addCommand,
            updateCommand: history.updateCommand,
            deleteCommand: history.deleteCommand,
            reorderCommands: history.reorderCommands,
            reorderCommandsById: history.reorderCommandsById,
            undo: history.undo,
            redo: history.redo,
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
            history.markSaved,
            saveCommands,
            history.resetCommands,
        ]
    );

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
            ...dispatchValue,
            ...historyStatusValue,
        }),
        [dispatchValue, historyStatusValue]
    );

    return (
        <GameSessionMastersContext value={mastersValue}>
            <GameSessionDispatchContext value={dispatchValue}>
                <GameSessionSelectedCoordinateContext value={selectedCoordinate}>
                    <GameSessionCommandsContext value={history.commands}>
                        <GameSessionHistoryStatusContext value={historyStatusValue}>
                            <GameSessionStateContext value={stateValue}>
                                <GameSessionActionsContext value={actionsValue}>{children}</GameSessionActionsContext>
                            </GameSessionStateContext>
                        </GameSessionHistoryStatusContext>
                    </GameSessionCommandsContext>
                </GameSessionSelectedCoordinateContext>
            </GameSessionDispatchContext>
        </GameSessionMastersContext>
    );
}
