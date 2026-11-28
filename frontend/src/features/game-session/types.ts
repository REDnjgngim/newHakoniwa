import type { ReactNode } from 'react';
import type { Coordinate, SectorTerrainData } from '@/shared/terrain-types';
import type { PeriodState } from '@/shared/period-types';
import type { IslandStatus } from '../sector-status/types';
import type { ReservationCommand } from '../command-reservation/types';

export type GameSessionState = {
    /** マップ上で現在選択されているHex座標（未選択時は null） */
    selectedCoordinate: Coordinate | null;
    /** 現在のセクター地形データ */
    sectorTerrain: SectorTerrainData;
    /** 島ステータス */
    islandStatus: IslandStatus;
    /** 開催全体の状態 */
    periodState: PeriodState;
    /** 予約コマンドリスト */
    commands: ReservationCommand[];
};

export type GameSessionActions = {
    /** マス座標選択アクション */
    selectTile: (coord: Coordinate | null) => void;
    /** コマンド追加アクション */
    addCommand: (command: ReservationCommand) => void;
    /** コマンド更新アクション */
    updateCommand: (id: string, partial: Partial<ReservationCommand>) => void;
    /** コマンド削除アクション */
    deleteCommand: (id: string) => void;
    /** コマンド並び替えアクション */
    reorderCommands: (fromIndex: number, toIndex: number) => void;
    reorderCommandsById: (fromId: string, toId: string | null) => void;
    /** 履歴Undo */
    undo: () => void;
    /** 履歴Redo */
    redo: () => void;
    /** Undo可能か */
    canUndo: boolean;
    /** Redo可能か */
    canRedo: boolean;
    /** 変更があるか */
    isDirty: boolean;
    /** 保存済みマーク */
    markSaved: () => void;
    /** 予約コマンドを保存する */
    saveCommands: () => Promise<void>;
    /** コマンドリセット */
    resetCommands: (newCommands: ReservationCommand[]) => void;
};

export type GameSessionContextValue = GameSessionState & GameSessionActions;
export type GameSessionStateContextValue = GameSessionState;
export type GameSessionActionsContextValue = GameSessionActions;

export type GameSessionProviderProps = {
    children: ReactNode;
    initialSector: SectorTerrainData;
    initialIslandStatus: IslandStatus;
    initialPeriodState?: PeriodState;
    initialCommands?: ReservationCommand[];
    onSaveCommands?: (commands: ReservationCommand[]) => Promise<void>;
};
