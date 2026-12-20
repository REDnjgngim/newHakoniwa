import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { CLASSIC_COMMANDS, CLASSIC_DEFAULT_PERIOD_NO, CLASSIC_REALM_ID, CLASSIC_TERRAINS } from '@/realms/classic';
import type { Coordinate, SectorData, TerrainDefinition } from '@/shared/terrain-types';
import type { PeriodState } from '@/shared/period-types';
import type { CommandDefinition } from '../command-reservation/command-definition-types';
import type { SectorSearchOption } from '../command-reservation/types';
import type { SectorStatus } from '../sector-status/types';
import type { SectorLogsPage, SectorLogsQuery } from '../sector-logs/types';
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
    InitialSession,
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
    onDebugAdvanceTurn,
    onDebugReset,
    onLoadLogs,
}: GameSessionProviderProps) {
    const [selectedCoordinate, setSelectedCoordinate] = useState<Coordinate | null>(null);
    const [sectorTerrain, setSectorTerrain] = useState<SectorData>(initialSector);
    const [sectorStatus, setSectorStatus] = useState<SectorStatus>(initialSectorStatus);
    const [periodState, setPeriodState] = useState<PeriodState>(initialPeriodState);
    const [sectorOptions, setSectorOptions] = useState<SectorSearchOption[]>(initialSectorOptions);
    const [commandDefinitions, setCommandDefinitions] = useState<CommandDefinition[]>(initialCommandDefinitions);
    const [terrainDefinitions, setTerrainDefinitions] = useState<TerrainDefinition[]>(initialTerrainDefinitions);
    const [isDebugAdvancingTurn, setIsDebugAdvancingTurn] = useState(false);
    const [isDebugResetting, setIsDebugResetting] = useState(false);
    const [sessionRevision, setSessionRevision] = useState(0);
    const [resetRevision, setResetRevision] = useState(0);

    const history = useReservationHistory(initialCommands);
    const { commands, markSaved, resetCommands } = history;

    const commandsRef = useRef(commands);
    const onSaveCommandsRef = useRef(onSaveCommands);
    const onDebugAdvanceTurnRef = useRef(onDebugAdvanceTurn);
    const onDebugResetRef = useRef(onDebugReset);
    const onLoadLogsRef = useRef(onLoadLogs);
    const sectorIdRef = useRef(sectorTerrain.sectorId);
    const isDebugAdvancingTurnRef = useRef(false);
    const isDebugResettingRef = useRef(false);

    useEffect(() => {
        commandsRef.current = commands;
    }, [commands]);

    useEffect(() => {
        onSaveCommandsRef.current = onSaveCommands;
    }, [onSaveCommands]);

    useEffect(() => {
        onDebugAdvanceTurnRef.current = onDebugAdvanceTurn;
    }, [onDebugAdvanceTurn]);

    useEffect(() => {
        onDebugResetRef.current = onDebugReset;
    }, [onDebugReset]);

    useEffect(() => {
        onLoadLogsRef.current = onLoadLogs;
    }, [onLoadLogs]);

    useEffect(() => {
        sectorIdRef.current = sectorTerrain.sectorId;
    }, [sectorTerrain.sectorId]);

    const selectTile = useCallback((coord: Coordinate | null) => {
        setSelectedCoordinate(coord);
    }, []);

    const saveCommands = useCallback(async () => {
        const snapshot = commandsRef.current;
        await onSaveCommandsRef.current?.(snapshot);
        markSaved(snapshot);
    }, [markSaved]);

    const applySessionSnapshot = useCallback(
        (snapshot: InitialSession) => {
            setSectorTerrain(snapshot.sectorTerrain);
            setSectorStatus(snapshot.sectorStatus);
            setPeriodState(snapshot.periodState);
            setSectorOptions(snapshot.sectorOptions);
            setCommandDefinitions(snapshot.commandDefinitions);
            setTerrainDefinitions(snapshot.terrainDefinitions);
            resetCommands(snapshot.commands);
            setSessionRevision((prev) => prev + 1);
        },
        [resetCommands]
    );

    const executeDebugAdvanceTurn = useCallback(async () => {
        const handler = onDebugAdvanceTurnRef.current;
        if (!handler || isDebugAdvancingTurnRef.current || isDebugResettingRef.current) {
            return;
        }
        isDebugAdvancingTurnRef.current = true;
        setIsDebugAdvancingTurn(true);
        try {
            const snapshot = await handler();
            applySessionSnapshot(snapshot);
        } catch (error) {
            console.error('デバッグ用ターン進行に失敗しました:', error);
        } finally {
            isDebugAdvancingTurnRef.current = false;
            setIsDebugAdvancingTurn(false);
        }
    }, [applySessionSnapshot]);

    const executeDebugReset = useCallback(async () => {
        const handler = onDebugResetRef.current;
        if (!handler || isDebugAdvancingTurnRef.current || isDebugResettingRef.current) {
            return;
        }
        isDebugResettingRef.current = true;
        setIsDebugResetting(true);
        try {
            const snapshot = await handler();
            applySessionSnapshot(snapshot);
            setSelectedCoordinate(null);
            setResetRevision((prev) => prev + 1);
        } catch (error) {
            console.error('デバッグ用リセットに失敗しました:', error);
        } finally {
            isDebugResettingRef.current = false;
            setIsDebugResetting(false);
        }
    }, [applySessionSnapshot]);

    const executeLoadLogs = useCallback(async (query?: SectorLogsQuery): Promise<SectorLogsPage> => {
        const handler = onLoadLogsRef.current;
        if (!handler) {
            return {
                sectorId: sectorIdRef.current,
                logs: [],
                hasMore: false,
                nextBeforeTurn: null,
            };
        }
        return handler(query);
    }, []);

    const hasDebugAdvanceTurn = onDebugAdvanceTurn !== undefined;
    const hasDebugReset = onDebugReset !== undefined;
    const hasLoadLogs = onLoadLogs !== undefined;

    const mastersValue: GameSessionMasters = useMemo(
        () => ({
            sectorTerrain,
            sectorStatus,
            periodState,
            sectorOptions,
            commandDefinitions,
            terrainDefinitions,
            sessionRevision,
            resetRevision,
        }),
        [
            sectorTerrain,
            sectorStatus,
            periodState,
            sectorOptions,
            commandDefinitions,
            terrainDefinitions,
            sessionRevision,
            resetRevision,
        ]
    );

    const historyStatusValue: GameSessionHistoryStatus = useMemo(
        () => ({
            canUndo: history.canUndo,
            canRedo: history.canRedo,
            isDirty: history.isDirty,
            isDebugAdvancingTurn,
            isDebugResetting,
        }),
        [history.canUndo, history.canRedo, history.isDirty, isDebugAdvancingTurn, isDebugResetting]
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
            debugAdvanceTurn: hasDebugAdvanceTurn ? executeDebugAdvanceTurn : undefined,
            debugReset: hasDebugReset ? executeDebugReset : undefined,
            loadLogs: hasLoadLogs ? executeLoadLogs : undefined,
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
            hasDebugAdvanceTurn,
            executeDebugAdvanceTurn,
            hasDebugReset,
            executeDebugReset,
            hasLoadLogs,
            executeLoadLogs,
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
            sessionRevision,
            resetRevision,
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
            sessionRevision,
            resetRevision,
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
