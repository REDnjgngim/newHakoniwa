import { use, useCallback, useMemo, useState } from 'react';
import { COMMAND_REGISTRY } from '@/features/command-reservation';
import { GameSessionMastersContext } from '@/features/game-session';
import { clampQuantity, filterCommandsByMode, QUANTITY_MIN } from '../command-input-logic';
import type { CommandInputMode, UseCommandInputResult } from '../types';

export function useCommandInput(): UseCommandInputResult {
    const masters = use(GameSessionMastersContext);
    const commandDefinitions = masters?.commandDefinitions ?? COMMAND_REGISTRY;
    const [activeMode, setActiveMode] = useState<CommandInputMode>('classic');
    const [quantity, setQuantity] = useState<number>(QUANTITY_MIN);

    const setQuantityClamped = useCallback((q: number) => {
        setQuantity(clampQuantity(q));
    }, []);

    const visibleCommands = useMemo(
        () => filterCommandsByMode(commandDefinitions, activeMode),
        [commandDefinitions, activeMode]
    );

    return {
        activeMode,
        setActiveMode,
        quantity,
        setQuantity: setQuantityClamped,
        visibleCommands,
    };
}
