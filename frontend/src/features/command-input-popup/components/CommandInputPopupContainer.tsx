import { useCallback, useMemo } from 'react';
import { getTerrainCellAt, resolveObjectsAt, resolveTerrainDisplay, usePresence } from '@/shared';
import { useGameSessionDispatch, useGameSessionMasters, useSelectedCoordinate } from '@/features/game-session';
import { buildReservationCommandFromDefinition, type CommandDefinition } from '@/features/command-reservation';
import { COMMAND_POPUP_EXIT_MS } from '../command-input-logic';
import { CommandInputPopup } from './CommandInputPopup';
import type { CommandInputPopupContainerProps, CommandInputTarget } from '../types';

const POPUP_PRESENCE_KEY = 'command-input-popup';

export function CommandInputPopupContainer({ resolveTerrain, resolveObject }: CommandInputPopupContainerProps) {
    const selectedCoordinate = useSelectedCoordinate();
    const { sectorTerrain, sectorStatus } = useGameSessionMasters();
    const { addCommand, selectTile } = useGameSessionDispatch();

    // 選択座標と地形データからコマンド入力の対象を決める（セルがない座標は対象にしない）
    const target = useMemo<CommandInputTarget | null>(() => {
        if (!selectedCoordinate) return null;
        const cell = getTerrainCellAt(sectorTerrain, selectedCoordinate);
        if (!cell) return null;
        const objectDisplays = resolveObjectsAt(sectorTerrain.objects, selectedCoordinate, resolveObject);
        return { coord: selectedCoordinate, cell, objectDisplays };
    }, [selectedCoordinate, sectorTerrain, resolveObject]);

    // 開いている間の別マス選択では外枠をフェードし直さないよう、存在キーを固定にする
    const presence = usePresence(target, {
        getKey: () => POPUP_PRESENCE_KEY,
        exitDurationMs: COMMAND_POPUP_EXIT_MS,
    });

    // 閉じる＝選択解除。選択状態を GameSession だけで持ち、カーソルとポップアップが食い違わないようにする
    const handleClose = useCallback(() => selectTile(null), [selectTile]);

    const handleSelectCommand = useCallback(
        (def: CommandDefinition, quantity: number) => {
            if (!target) return;
            addCommand(buildReservationCommandFromDefinition(def, quantity, target.coord));
        },
        [target, addCommand]
    );

    if (presence === null) return null;

    return (
        <CommandInputPopup
            key={presence.key}
            coord={presence.item.coord}
            terrain={resolveTerrainDisplay(presence.item.cell.type, resolveTerrain)}
            objectDisplays={presence.item.objectDisplays}
            sectorName={sectorStatus.name}
            visible={presence.visible}
            onClose={handleClose}
            onSelectCommand={handleSelectCommand}
        />
    );
}
