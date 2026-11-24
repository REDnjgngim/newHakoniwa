import { useCallback, useMemo, useState } from 'react';
import type { Coordinate, SectorTerrainData } from '@/shared/terrain-types';
import type { PeriodState } from '@/shared/period-types';
import type { IslandStatus } from '../island-status/types';
import { useReservationHistory } from '../command-reservation/hooks/use-reservation-history';
import { GameSessionContext, GameSessionStateContext, GameSessionActionsContext } from './context';
import type {
    GameSessionContextValue,
    GameSessionProviderProps,
    GameSessionStateContextValue,
    GameSessionActionsContextValue,
} from './types';

const DEFAULT_PERIOD_STATE: PeriodState = {
    realmId: 8520,
    periodNo: 1,
    globalTurn: 0,
    nextTurnAt: '1970-01-01T00:00:00.000Z',
};

export function GameSessionProvider({
    children,
    initialSector,
    initialIslandStatus,
    initialPeriodState = DEFAULT_PERIOD_STATE,
    initialCommands = [],
    onSaveCommands,
}: GameSessionProviderProps) {
    const [selectedCoordinate, setSelectedCoordinate] = useState<Coordinate | null>(null);
    const [sectorTerrain] = useState<SectorTerrainData>(initialSector);
    const [islandStatus] = useState<IslandStatus>(initialIslandStatus);
    const [periodState] = useState<PeriodState>(initialPeriodState);

    const history = useReservationHistory(initialCommands);
    const { commands, markSaved } = history;

    const selectTile = useCallback((coord: Coordinate | null) => {
        setSelectedCoordinate(coord);
    }, []);

    const saveCommands = useCallback(async () => {
        await onSaveCommands?.(commands);
        markSaved();
    }, [onSaveCommands, commands, markSaved]);

    const stateValue: GameSessionStateContextValue = useMemo(
        () => ({
            selectedCoordinate,
            sectorTerrain,
            islandStatus,
            periodState,
            commands: history.commands,
        }),
        [selectedCoordinate, sectorTerrain, islandStatus, periodState, history.commands]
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

    const value: GameSessionContextValue = useMemo(
        () => ({ ...stateValue, ...actionsValue }),
        [stateValue, actionsValue]
    );

    return (
        <GameSessionStateContext value={stateValue}>
            <GameSessionActionsContext value={actionsValue}>
                <GameSessionContext value={value}>{children}</GameSessionContext>
            </GameSessionActionsContext>
        </GameSessionStateContext>
    );
}
