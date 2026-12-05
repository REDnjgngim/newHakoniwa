import { createContext } from 'react';
import type { GameSessionStateContextValue, GameSessionActionsContextValue } from './types';

export const GameSessionStateContext = createContext<GameSessionStateContextValue | null>(null);
export const GameSessionActionsContext = createContext<GameSessionActionsContextValue | null>(null);
