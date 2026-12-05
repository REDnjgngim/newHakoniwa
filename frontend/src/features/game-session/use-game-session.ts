import { use } from 'react';
import type { Coordinate } from '@/shared/terrain-types';
import type { ReservationCommand } from '../command-reservation/types';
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
    GameSessionStateContextValue,
    GameSessionActionsContextValue,
    GameSessionMasters,
    GameSessionHistoryStatus,
    GameSessionDispatch,
} from './types';

export function useGameSessionState(): GameSessionStateContextValue {
    const context = use(GameSessionStateContext);
    if (!context) {
        throw new Error('useGameSessionState は GameSessionProvider の内側で使用してください');
    }
    return context;
}

export function useGameSessionActions(): GameSessionActionsContextValue {
    const context = use(GameSessionActionsContext);
    if (!context) {
        throw new Error('useGameSessionActions は GameSessionProvider の内側で使用してください');
    }
    return context;
}

export function useGameSessionMasters(): GameSessionMasters {
    const context = use(GameSessionMastersContext);
    if (!context) {
        throw new Error('useGameSessionMasters は GameSessionProvider の内側で使用してください');
    }
    return context;
}

export function useSelectedCoordinate(): Coordinate | null {
    const context = use(GameSessionSelectedCoordinateContext);
    if (context === undefined) {
        throw new Error('useSelectedCoordinate は GameSessionProvider の内側で使用してください');
    }
    return context;
}

export function useGameSessionCommands(): ReservationCommand[] {
    const context = use(GameSessionCommandsContext);
    if (context === undefined) {
        throw new Error('useGameSessionCommands は GameSessionProvider の内側で使用してください');
    }
    return context;
}

export function useGameSessionHistoryStatus(): GameSessionHistoryStatus {
    const context = use(GameSessionHistoryStatusContext);
    if (!context) {
        throw new Error('useGameSessionHistoryStatus は GameSessionProvider の内側で使用してください');
    }
    return context;
}

export function useGameSessionDispatch(): GameSessionDispatch {
    const context = use(GameSessionDispatchContext);
    if (!context) {
        throw new Error('useGameSessionDispatch は GameSessionProvider の内側で使用してください');
    }
    return context;
}
