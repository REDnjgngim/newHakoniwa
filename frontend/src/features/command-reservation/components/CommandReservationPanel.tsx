import { useState, useCallback } from 'react';
import { ApiError } from '@/shared/api-client';
import type { ObjectResolver } from '@/shared/terrain-types';
import type { ReservationCommand, TabType } from '../types';
import {
    useGameSessionCommands,
    useGameSessionDispatch,
    useGameSessionHistoryStatus,
    useGameSessionMasters,
} from '../../game-session';
import { SectorLogPanel, type LogSummaryBuilder } from '../../sector-logs';
import { BottomSheetContainer } from './BottomSheetContainer';
import { PanelTabBar } from './PanelTabBar';
import { CommandList } from './CommandList';
import { PanelFooter } from './PanelFooter';
import { ToastNotification } from './ToastNotification';

export type CommandReservationPanelProps = {
    onSelectCommand?: (command: ReservationCommand | null) => void;
    resolveObject?: ObjectResolver;
    buildLogSummary?: LogSummaryBuilder;
};

export function CommandReservationPanel({
    onSelectCommand,
    resolveObject,
    buildLogSummary,
}: CommandReservationPanelProps) {
    const commands = useGameSessionCommands();
    const { sectorTerrain, sectorOptions, commandDefinitions, terrainDefinitions, sessionRevision, resetRevision } =
        useGameSessionMasters();
    const { canUndo, canRedo } = useGameSessionHistoryStatus();
    const { updateCommand, deleteCommand, reorderCommandsById, undo, redo, saveCommands, loadLogs } =
        useGameSessionDispatch();
    // タブ選択状態（デフォルト「予約」）
    const [activeTab, setActiveTab] = useState<TabType>('reservation');

    // 行選択状態
    const [focusedId, setFocusedId] = useState<string | null>(null);

    // アコーディオン開閉状態（展開中のID一覧）
    const [expandedIds, setExpandedIds] = useState<Set<string>>(() => new Set());

    // トースト通知状態
    const [isToastVisible, setIsToastVisible] = useState<boolean>(false);
    const [toastMessage, setToastMessage] = useState<string>('');

    // 行選択処理
    const handleSelectCommand = useCallback(
        (cmd: ReservationCommand | null) => {
            setFocusedId(cmd ? cmd.id : null);
            onSelectCommand?.(cmd);
        },
        [onSelectCommand]
    );

    // 個別アコーディオン開閉
    const handleToggleExpand = useCallback((id: string) => {
        setExpandedIds((prev) => {
            const next = new Set(prev);
            if (next.has(id)) {
                next.delete(id);
            } else {
                next.add(id);
            }
            return next;
        });
    }, []);

    // 一括開閉 [全開/全閉]
    const handleToggleAll = useCallback(() => {
        setExpandedIds((prev) => {
            if (prev.size === commands.length) {
                // すべて開いていれば全閉
                return new Set();
            }
            // 1つでも閉じていれば全開
            return new Set(commands.map((c: ReservationCommand) => c.id));
        });
    }, [commands]);

    // 予約登録 [予約登録]
    const handleSubmit = useCallback(async () => {
        try {
            await saveCommands();
            setToastMessage('予約を登録しました');
            setIsToastVisible(true);
        } catch (error) {
            if (error instanceof ApiError) {
                console.error('予約コマンドの保存に失敗しました:', {
                    status: error.status,
                    code: error.code,
                    message: error.message,
                    index: error.index,
                    details: error.details,
                });
            } else {
                console.error('予約コマンドの保存中に予期しないエラーが発生しました:', error);
            }
        }
    }, [saveCommands]);

    return (
        <BottomSheetContainer>
            {/* 上部タブバー */}
            <PanelTabBar activeTab={activeTab} onChangeTab={setActiveTab} />

            {/* トースト通知 */}
            <ToastNotification
                message={toastMessage}
                isVisible={isToastVisible}
                onClose={() => setIsToastVisible(false)}
            />

            {/* タブコンテンツ */}
            {activeTab === 'reservation' ? (
                <>
                    <CommandList
                        commands={commands}
                        terrain={sectorTerrain}
                        commandDefinitions={commandDefinitions}
                        terrainDefinitions={terrainDefinitions}
                        resolveObject={resolveObject}
                        expandedIds={expandedIds}
                        focusedId={focusedId}
                        onToggleExpand={handleToggleExpand}
                        onSelectCommand={handleSelectCommand}
                        onUpdateCommand={updateCommand}
                        onDeleteCommand={deleteCommand}
                        sectorOptions={sectorOptions}
                        onReorderCommands={reorderCommandsById}
                    />
                    <PanelFooter
                        canUndo={canUndo}
                        canRedo={canRedo}
                        onUndo={undo}
                        onRedo={redo}
                        onToggleAllAccordion={handleToggleAll}
                        onSubmit={() => {
                            void handleSubmit();
                        }}
                    />
                </>
            ) : activeTab === 'message' ? (
                <div
                    data-testid="tab-content-message"
                    className="flex flex-1 items-center justify-center p-6 text-sm text-slate-400"
                >
                    通信機能は準備中です
                </div>
            ) : null}

            {/* 取得済みログや表示状態をタブ切り替えで失わないよう常駐させ、表示有無のみ切り替える */}
            <SectorLogPanel
                isActive={activeTab === 'log'}
                loadLogs={loadLogs}
                refreshKey={sessionRevision}
                resetKey={`${sectorTerrain.sectorId}:${resetRevision}`}
                buildLogSummary={buildLogSummary}
                commandDefinitions={commandDefinitions}
                terrainDefinitions={terrainDefinitions}
            />
        </BottomSheetContainer>
    );
}
