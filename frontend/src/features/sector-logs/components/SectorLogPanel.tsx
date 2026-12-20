import { memo, useCallback, useEffect, useMemo, useState } from 'react';
import type { TerrainDefinition } from '@/shared/terrain-types';
import type { CommandDefinition } from '../../command-reservation/command-definition-types';
import { useSectorLogs } from '../hooks/use-sector-logs';
import type { LogSummaryBuilder, LogViewMode, SectorLogsPage, SectorLogsQuery } from '../types';
import { LogSummaryView, type TurnSummaryEntry } from './LogSummaryView';
import { LogTimelineView } from './LogTimelineView';
import { LogViewModeToggleButton } from './LogViewModeToggleButton';

export type SectorLogPanelProps = {
    isActive: boolean;
    loadLogs?: (query?: SectorLogsQuery) => Promise<SectorLogsPage>;
    refreshKey?: number;
    resetKey?: string | number;
    buildLogSummary?: LogSummaryBuilder;
    commandDefinitions: readonly CommandDefinition[];
    terrainDefinitions: readonly TerrainDefinition[];
};

const SKELETON_ROW_KEYS = ['skeleton-1', 'skeleton-2', 'skeleton-3', 'skeleton-4', 'skeleton-5', 'skeleton-6'];

/**
 * セクターの実行ログを表示するパネルコンテナ。
 * 分析モード（サマリー）と通常ログ（時系列）を切り替え、下端到達で1ターンずつ追加読み込みする。
 */
export const SectorLogPanel = memo(function SectorLogPanel({
    isActive,
    loadLogs,
    refreshKey,
    resetKey,
    buildLogSummary,
    commandDefinitions,
    terrainDefinitions,
}: SectorLogPanelProps) {
    const [viewMode, setViewMode] = useState<LogViewMode>(() => (buildLogSummary ? 'summary' : 'timeline'));
    const [scrollElement, setScrollElement] = useState<HTMLDivElement | null>(null);
    const [sentinelElement, setSentinelElement] = useState<HTMLDivElement | null>(null);

    const { logs, turnGroups, hasMore, isLoading, isLoadingMore, error, reload, loadMore, retry } = useSectorLogs({
        enabled: isActive,
        loadLogs,
        refreshKey,
        resetKey,
    });

    const summaryContext = useMemo(
        () => ({
            commandDefinitions,
            terrainDefinitions,
        }),
        [commandDefinitions, terrainDefinitions]
    );

    const turnSummaries = useMemo<TurnSummaryEntry[]>(() => {
        // 通常ログ表示中の追加読み込みや差分更新で全ターン再集計が走るのを防ぐ
        if (viewMode !== 'summary') {
            return [];
        }
        if (!buildLogSummary) {
            return turnGroups.map((group) => ({
                globalTurn: group.globalTurn,
                sections: [],
            }));
        }
        return turnGroups.map((group) => ({
            globalTurn: group.globalTurn,
            sections: buildLogSummary(group.logs, summaryContext),
        }));
    }, [buildLogSummary, summaryContext, turnGroups, viewMode]);

    const handleToggleMode = useCallback(() => {
        setViewMode((prev) => (prev === 'summary' ? 'timeline' : 'summary'));
    }, []);

    useEffect(() => {
        if (
            !isActive ||
            !sentinelElement ||
            !hasMore ||
            isLoadingMore ||
            isLoading ||
            error !== null ||
            typeof IntersectionObserver === 'undefined'
        ) {
            return;
        }

        const observer = new IntersectionObserver(
            (entries) => {
                if (entries.some((entry) => entry.isIntersecting)) {
                    void loadMore();
                }
            },
            {
                root: scrollElement,
                rootMargin: '0px 0px 120px 0px',
                threshold: 0,
            }
        );
        observer.observe(sentinelElement);

        return () => {
            observer.disconnect();
        };
    }, [error, hasMore, isActive, isLoading, isLoadingMore, loadMore, scrollElement, sentinelElement]);

    const footerContent = (
        <div className="pt-3 pb-16">
            {error !== null && logs.length > 0 && (
                <div
                    role="alert"
                    className="mb-2 flex items-center justify-between gap-2 rounded border border-rose-500/40 bg-rose-950/50 px-3 py-2 text-xs text-rose-200"
                >
                    <span>{error}</span>
                    <button
                        type="button"
                        onClick={() => {
                            void retry();
                        }}
                        className="shrink-0 cursor-pointer rounded border border-rose-400/50 px-2 py-1 text-xs font-medium text-rose-100 transition-colors hover:bg-rose-900/60"
                    >
                        再試行
                    </button>
                </div>
            )}

            {hasMore && (
                <>
                    <div
                        ref={setSentinelElement}
                        data-testid="log-load-more-sentinel"
                        aria-hidden="true"
                        className="h-1"
                    />
                    <button
                        type="button"
                        disabled={isLoadingMore}
                        onClick={() => {
                            void loadMore();
                        }}
                        className="w-full cursor-pointer rounded border border-slate-700/80 bg-slate-800/70 px-3 py-2 text-xs font-medium text-sky-300 transition-colors hover:bg-slate-700/80 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                        {isLoadingMore ? '読み込み中...' : '前のターンを読み込む'}
                    </button>
                </>
            )}
        </div>
    );

    return (
        <div
            data-testid="tab-content-log"
            aria-hidden={!isActive}
            className={`relative min-h-0 flex-1 flex-col overflow-hidden text-left ${isActive ? 'flex' : 'hidden'}`}
        >
            {isLoading && logs.length === 0 ? (
                <div
                    role="status"
                    aria-busy="true"
                    aria-label="ログを読み込み中"
                    className="flex flex-1 flex-col gap-2.5 overflow-y-auto p-3 pb-16"
                >
                    {SKELETON_ROW_KEYS.map((key) => (
                        <div key={key} className="space-y-1.5">
                            <div className="h-3 w-24 animate-pulse rounded bg-slate-700/60" />
                            <div className="h-3 w-full animate-pulse rounded bg-slate-800/80" />
                        </div>
                    ))}
                </div>
            ) : error !== null && logs.length === 0 ? (
                <div className="flex flex-1 flex-col items-center justify-center gap-3 p-6 pb-16">
                    <p role="alert" className="text-center text-xs text-rose-300">
                        {error}
                    </p>
                    <button
                        type="button"
                        onClick={() => {
                            void reload();
                        }}
                        className="cursor-pointer rounded border border-sky-400/50 bg-slate-800/80 px-3 py-1.5 text-xs font-medium text-sky-300 transition-colors hover:bg-slate-700"
                    >
                        再読み込み
                    </button>
                </div>
            ) : logs.length === 0 ? (
                <div role="status" className="flex flex-1 items-center justify-center p-6 pb-16 text-xs text-slate-400">
                    まだログはありません
                </div>
            ) : viewMode === 'summary' ? (
                <LogSummaryView
                    turnSummaries={turnSummaries}
                    scrollContainerRef={setScrollElement}
                    footer={footerContent}
                />
            ) : (
                <LogTimelineView turnGroups={turnGroups} scrollContainerRef={setScrollElement} footer={footerContent} />
            )}

            <LogViewModeToggleButton mode={viewMode} onToggle={handleToggleMode} />
        </div>
    );
});
