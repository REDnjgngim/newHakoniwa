import { createContext } from 'react';
import type { Coordinate } from '@/shared/terrain-types';
import type { ReservationCommand } from '../command-reservation/types';
import type {
    GameSessionStateContextValue,
    GameSessionActionsContextValue,
    GameSessionMasters,
    GameSessionHistoryStatus,
    GameSessionDispatch,
} from './types';

export const GameSessionStateContext = createContext<GameSessionStateContextValue | null>(null);
export const GameSessionActionsContext = createContext<GameSessionActionsContextValue | null>(null);

export const GameSessionMastersContext = createContext<GameSessionMasters | null>(null);
export const GameSessionSelectedCoordinateContext = createContext<Coordinate | null | undefined>(undefined);
export const GameSessionCommandsContext = createContext<ReservationCommand[] | undefined>(undefined);
export const GameSessionHistoryStatusContext = createContext<GameSessionHistoryStatus | null>(null);
export const GameSessionDispatchContext = createContext<GameSessionDispatch | null>(null);
