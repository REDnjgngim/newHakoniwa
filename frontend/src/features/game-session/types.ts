import type { ReactNode } from 'react';
import type { Coordinate, SectorData, TerrainDefinition } from '@/shared/terrain-types';
import type { PeriodState } from '@/shared/period-types';
import type { SectorStatus } from '../sector-status/types';
import type { CommandDefinition } from '../command-reservation/command-definition-types';
import type { ReservationCommand, SectorSearchOption } from '../command-reservation/types';
import type { SectorLogsPage, SectorLogsQuery } from '../sector-logs/types';

export type InitialSession = {
    sectorTerrain: SectorData;
    sectorStatus: SectorStatus;
    periodState: PeriodState;
    commands: ReservationCommand[];
    sectorOptions: SectorSearchOption[];
    commandDefinitions: CommandDefinition[];
    terrainDefinitions: TerrainDefinition[];
};

export type SessionDataSource = {
    /** セッション開始に必要な初期データを読み込む */
    load: () => Promise<InitialSession>;
    /** 予約コマンド一覧を永続化する */
    saveCommands: (commands: ReservationCommand[]) => Promise<void>;
    /** デバッグ用: ターンを 1 進め、最新のセッション状態を再取得する */
    debugAdvanceTurn?: () => Promise<InitialSession>;
    /** デバッグ用: 島とターンを初期シード状態へリセットし、最新のセッション状態を再取得する */
    debugReset?: () => Promise<InitialSession>;
    /** セクターの実行ログを取得する */
    loadLogs?: (query?: SectorLogsQuery) => Promise<SectorLogsPage>;
};

export type GameSessionState = {
    /** マップ上で現在選択されているHex座標（未選択時は null） */
    selectedCoordinate: Coordinate | null;
    /** 現在のセクター地形データ */
    sectorTerrain: SectorData;
    /** セクターステータス */
    sectorStatus: SectorStatus;
    /** 開催全体の状態 */
    periodState: PeriodState;
    /** 予約コマンドリスト */
    commands: ReservationCommand[];
    /** 目標セクター選択肢 */
    sectorOptions: SectorSearchOption[];
    /** コマンド定義一覧 */
    commandDefinitions: CommandDefinition[];
    /** 地形定義一覧 */
    terrainDefinitions: TerrainDefinition[];
    /** セッションスナップショット更新リビジョン（ターン進行・リセットで増加） */
    sessionRevision: number;
    /** リセットリビジョン（debugReset 成功時のみ増加） */
    resetRevision: number;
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
    /** デバッグ用ターン進行処理中か */
    isDebugAdvancingTurn: boolean;
    /** デバッグ用リセット処理中か */
    isDebugResetting: boolean;
    /** 保存済みマーク */
    markSaved: (snapshot?: ReservationCommand[]) => void;
    /** 予約コマンドを保存する */
    saveCommands: () => Promise<void>;
    /** コマンドリセット */
    resetCommands: (newCommands: ReservationCommand[]) => void;
    /** デバッグ用: ターンを 1 進め、セッション状態を再読込する */
    debugAdvanceTurn?: () => Promise<void>;
    /** デバッグ用: 島とターンを初期シード状態へリセットし、セッション状態を再読込する */
    debugReset?: () => Promise<void>;
    /** セクターの実行ログを取得する */
    loadLogs?: (query?: SectorLogsQuery) => Promise<SectorLogsPage>;
};

export type GameSessionMasters = {
    /** 現在のセクター地形データ */
    sectorTerrain: SectorData;
    /** セクターステータス */
    sectorStatus: SectorStatus;
    /** 開催全体の状態 */
    periodState: PeriodState;
    /** 目標セクター選択肢 */
    sectorOptions: SectorSearchOption[];
    /** コマンド定義一覧 */
    commandDefinitions: CommandDefinition[];
    /** 地形定義一覧 */
    terrainDefinitions: TerrainDefinition[];
    /** セッションスナップショット更新リビジョン（ターン進行・リセットで増加） */
    sessionRevision: number;
    /** リセットリビジョン（debugReset 成功時のみ増加） */
    resetRevision: number;
};

export type GameSessionHistoryStatus = {
    /** Undo可能か */
    canUndo: boolean;
    /** Redo可能か */
    canRedo: boolean;
    /** 変更があるか */
    isDirty: boolean;
    /** デバッグ用ターン進行処理中か */
    isDebugAdvancingTurn: boolean;
    /** デバッグ用リセット処理中か */
    isDebugResetting: boolean;
};

export type GameSessionDispatch = {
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
    /** 保存済みマーク */
    markSaved: (snapshot?: ReservationCommand[]) => void;
    /** 予約コマンドを保存する */
    saveCommands: () => Promise<void>;
    /** コマンドリセット */
    resetCommands: (newCommands: ReservationCommand[]) => void;
    /** デバッグ用: ターンを 1 進め、セッション状態を再読込する */
    debugAdvanceTurn?: () => Promise<void>;
    /** デバッグ用: 島とターンを初期シード状態へリセットし、セッション状態を再読込する */
    debugReset?: () => Promise<void>;
    /** セクターの実行ログを取得する */
    loadLogs?: (query?: SectorLogsQuery) => Promise<SectorLogsPage>;
};

export type GameSessionStateContextValue = GameSessionState;
export type GameSessionActionsContextValue = GameSessionActions;

export type GameSessionProviderProps = {
    children: ReactNode;
    initialSector: SectorData;
    initialSectorStatus: SectorStatus;
    initialPeriodState?: PeriodState;
    initialCommands?: ReservationCommand[];
    initialSectorOptions?: SectorSearchOption[];
    initialCommandDefinitions?: CommandDefinition[];
    initialTerrainDefinitions?: TerrainDefinition[];
    onSaveCommands?: (commands: ReservationCommand[]) => Promise<void>;
    onDebugAdvanceTurn?: () => Promise<InitialSession>;
    onDebugReset?: () => Promise<InitialSession>;
    onLoadLogs?: (query?: SectorLogsQuery) => Promise<SectorLogsPage>;
};
