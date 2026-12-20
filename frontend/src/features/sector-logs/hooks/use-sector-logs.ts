import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { getLatestLogCursor, groupLogsByTurn, mergeLogsById } from '../turn-grouping';
import type { SectorLogItem, SectorLogsPage, SectorLogsQuery, TurnLogGroup } from '../types';

export type UseSectorLogsOptions = {
    enabled: boolean;
    loadLogs?: (query?: SectorLogsQuery) => Promise<SectorLogsPage>;
    refreshKey?: number;
    resetKey?: string | number;
};

export type UseSectorLogsResult = {
    logs: SectorLogItem[];
    turnGroups: TurnLogGroup[];
    hasMore: boolean;
    nextBeforeTurn: number | null;
    isLoading: boolean;
    isLoadingMore: boolean;
    error: string | null;
    reload: () => Promise<void>;
    loadMore: () => Promise<void>;
    retry: () => Promise<void>;
};

type PendingSync = 'none' | 'delta' | 'reload' | 'reset';
type FailedAction = 'reload' | 'delta' | 'loadMore' | null;

const FALLBACK_ERROR_MESSAGE = 'ログの取得に失敗しました';
const DEFAULT_TURN_LIMIT = 1;
const EMPTY_LOGS: SectorLogItem[] = [];
const EMPTY_TURN_GROUPS: TurnLogGroup[] = [];

const PENDING_SYNC_PRIORITY: Record<PendingSync, number> = {
    none: 0,
    delta: 1,
    reload: 2,
    reset: 3,
};

function toErrorMessage(error: unknown): string {
    return error instanceof Error ? error.message : FALLBACK_ERROR_MESSAGE;
}

function escalatePendingSync(current: PendingSync, next: PendingSync): PendingSync {
    return PENDING_SYNC_PRIORITY[next] > PENDING_SYNC_PRIORITY[current] ? next : current;
}

/**
 * セクターログをタブ表示に合わせて遅延取得・ターン更新時の差分取り込み・1ターンずつ追加読み込みするフック。
 */
export function useSectorLogs({ enabled, loadLogs, refreshKey, resetKey }: UseSectorLogsOptions): UseSectorLogsResult {
    const [logs, setLogs] = useState<SectorLogItem[]>([]);
    const [hasMore, setHasMore] = useState(false);
    const [nextBeforeTurn, setNextBeforeTurn] = useState<number | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [isLoadingMore, setIsLoadingMore] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const epochRef = useRef(0);
    const isMountedRef = useRef(true);
    const logsRef = useRef<SectorLogItem[]>(logs);
    const pendingSyncRef = useRef<PendingSync>('reload');
    const isLoadingRef = useRef(false);
    const isLoadingMoreRef = useRef(false);
    const isFetchingDeltaRef = useRef(false);
    const needsAnotherDeltaRef = useRef(false);
    const hasMoreRef = useRef(false);
    const nextBeforeTurnRef = useRef<number | null>(null);
    const loadLogsRef = useRef(loadLogs);
    const prevRefreshKeyRef = useRef(refreshKey);
    const prevResetKeyRef = useRef(resetKey);
    const prevHasLoadLogsRef = useRef(loadLogs !== undefined);
    const lastFailedActionRef = useRef<FailedAction>(null);

    const hasLoadLogs = loadLogs !== undefined;

    useEffect(() => {
        loadLogsRef.current = loadLogs;
    }, [loadLogs]);

    const applyLogsState = useCallback((nextLogs: SectorLogItem[]) => {
        logsRef.current = nextLogs;
        setLogs(nextLogs);
    }, []);

    const executeReload = useCallback(
        async (clearExisting: boolean): Promise<void> => {
            const loader = loadLogsRef.current;
            if (loader === undefined) {
                epochRef.current += 1;
                isLoadingRef.current = false;
                isLoadingMoreRef.current = false;
                isFetchingDeltaRef.current = false;
                needsAnotherDeltaRef.current = false;
                hasMoreRef.current = false;
                nextBeforeTurnRef.current = null;
                pendingSyncRef.current = 'reload';
                return;
            }

            const epoch = ++epochRef.current;
            pendingSyncRef.current = 'none';
            isLoadingRef.current = true;
            isLoadingMoreRef.current = false;
            isFetchingDeltaRef.current = false;
            needsAnotherDeltaRef.current = false;
            lastFailedActionRef.current = null;

            if (clearExisting) {
                hasMoreRef.current = false;
                nextBeforeTurnRef.current = null;
                applyLogsState([]);
                setHasMore(false);
                setNextBeforeTurn(null);
            }
            setIsLoading(true);
            setIsLoadingMore(false);
            setError(null);

            try {
                const page = await loader({ turnLimit: DEFAULT_TURN_LIMIT });
                if (!isMountedRef.current || epoch !== epochRef.current) {
                    return;
                }
                const sortedLogs = mergeLogsById([], page.logs);
                hasMoreRef.current = page.hasMore;
                nextBeforeTurnRef.current = page.nextBeforeTurn;
                isLoadingRef.current = false;
                applyLogsState(sortedLogs);
                setHasMore(page.hasMore);
                setNextBeforeTurn(page.nextBeforeTurn);
                setIsLoading(false);
            } catch (err) {
                if (!isMountedRef.current || epoch !== epochRef.current) {
                    return;
                }
                isLoadingRef.current = false;
                lastFailedActionRef.current = 'reload';
                setError(toErrorMessage(err));
                setIsLoading(false);
            }
        },
        [applyLogsState]
    );

    const executeFetchDelta = useCallback(async (): Promise<void> => {
        const loader = loadLogsRef.current;
        if (loader === undefined) {
            return;
        }
        if (isLoadingRef.current) {
            return;
        }
        if (isFetchingDeltaRef.current) {
            needsAnotherDeltaRef.current = true;
            return;
        }

        const cursor = getLatestLogCursor(logsRef.current);
        if (cursor === null) {
            await executeReload(false);
            return;
        }

        const epoch = epochRef.current;
        pendingSyncRef.current = 'none';
        isFetchingDeltaRef.current = true;
        needsAnotherDeltaRef.current = false;
        lastFailedActionRef.current = null;
        setError(null);

        let shouldChainDelta = false;
        try {
            const page = await loader({
                afterTurn: cursor.afterTurn,
                afterSeq: cursor.afterSeq,
            });
            if (!isMountedRef.current || epoch !== epochRef.current) {
                return;
            }
            // 増分レスポンスは常に hasMore: false / nextBeforeTurn: null のため既存ページング状態は上書きしない
            if (page.logs.length > 0) {
                const merged = mergeLogsById(logsRef.current, page.logs);
                applyLogsState(merged);
            }
            shouldChainDelta = needsAnotherDeltaRef.current;
        } catch (err) {
            if (!isMountedRef.current || epoch !== epochRef.current) {
                return;
            }
            lastFailedActionRef.current = 'delta';
            setError(toErrorMessage(err));
        } finally {
            if (epoch === epochRef.current) {
                isFetchingDeltaRef.current = false;
                needsAnotherDeltaRef.current = false;
            }
        }

        if (shouldChainDelta && isMountedRef.current && epoch === epochRef.current) {
            await executeFetchDelta();
        }
    }, [applyLogsState, executeReload]);

    const reload = useCallback(async (): Promise<void> => {
        await executeReload(false);
    }, [executeReload]);

    const loadMore = useCallback(async (): Promise<void> => {
        const loader = loadLogsRef.current;
        const beforeTurn = nextBeforeTurnRef.current;
        if (
            loader === undefined ||
            !hasMoreRef.current ||
            beforeTurn === null ||
            isLoadingRef.current ||
            isLoadingMoreRef.current
        ) {
            return;
        }

        const epoch = epochRef.current;
        isLoadingMoreRef.current = true;
        lastFailedActionRef.current = null;
        setIsLoadingMore(true);
        setError(null);

        try {
            const page = await loader({ beforeTurn, turnLimit: DEFAULT_TURN_LIMIT });
            if (!isMountedRef.current || epoch !== epochRef.current) {
                return;
            }
            hasMoreRef.current = page.hasMore;
            nextBeforeTurnRef.current = page.nextBeforeTurn;
            isLoadingMoreRef.current = false;
            const merged = mergeLogsById(logsRef.current, page.logs);
            applyLogsState(merged);
            setHasMore(page.hasMore);
            setNextBeforeTurn(page.nextBeforeTurn);
            setIsLoadingMore(false);
        } catch (err) {
            if (!isMountedRef.current || epoch !== epochRef.current) {
                return;
            }
            isLoadingMoreRef.current = false;
            lastFailedActionRef.current = 'loadMore';
            setError(toErrorMessage(err));
            setIsLoadingMore(false);
        }
    }, [applyLogsState]);

    const retry = useCallback(async (): Promise<void> => {
        const failedAction = lastFailedActionRef.current;
        if (failedAction === 'delta') {
            await executeFetchDelta();
            return;
        }
        if (failedAction === 'loadMore') {
            await loadMore();
            return;
        }
        await executeReload(false);
    }, [executeFetchDelta, executeReload, loadMore]);

    useEffect(() => {
        // StrictMode の再マウント時に進行中だった取得が破棄されても再同期できるよう pendingSync を復元する
        isMountedRef.current = true;
        return () => {
            isMountedRef.current = false;
            epochRef.current += 1;
            if (isLoadingRef.current) {
                pendingSyncRef.current = escalatePendingSync(pendingSyncRef.current, 'reload');
            } else if (isFetchingDeltaRef.current) {
                pendingSyncRef.current = escalatePendingSync(pendingSyncRef.current, 'delta');
            }
            isLoadingRef.current = false;
            isFetchingDeltaRef.current = false;
            needsAnotherDeltaRef.current = false;
            isLoadingMoreRef.current = false;
        };
    }, []);

    useEffect(() => {
        const hadLoadLogs = prevHasLoadLogsRef.current;
        prevHasLoadLogsRef.current = hasLoadLogs;

        const resetKeyChanged = resetKey !== prevResetKeyRef.current;
        prevResetKeyRef.current = resetKey;

        const refreshKeyChanged = refreshKey !== prevRefreshKeyRef.current;
        prevRefreshKeyRef.current = refreshKey;

        if (!hasLoadLogs) {
            if (hadLoadLogs) {
                epochRef.current += 1;
                isLoadingRef.current = false;
                isFetchingDeltaRef.current = false;
                needsAnotherDeltaRef.current = false;
                isLoadingMoreRef.current = false;
                hasMoreRef.current = false;
                nextBeforeTurnRef.current = null;
                logsRef.current = [];
                pendingSyncRef.current = 'reset';
            }
            return;
        }

        const becameAvailable = !hadLoadLogs;
        if (becameAvailable) {
            pendingSyncRef.current = escalatePendingSync(pendingSyncRef.current, 'reset');
        }
        if (resetKeyChanged) {
            pendingSyncRef.current = 'reset';
        } else if (refreshKeyChanged) {
            const desired: PendingSync = getLatestLogCursor(logsRef.current) !== null ? 'delta' : 'reload';
            pendingSyncRef.current = escalatePendingSync(pendingSyncRef.current, desired);
        }

        if (!enabled) {
            return;
        }

        const pending = pendingSyncRef.current;
        if (pending === 'reset') {
            void executeReload(true);
        } else if (pending === 'reload') {
            void executeReload(false);
        } else if (pending === 'delta') {
            void executeFetchDelta();
        }
    }, [enabled, executeFetchDelta, executeReload, hasLoadLogs, refreshKey, resetKey]);

    const turnGroups = useMemo(() => groupLogsByTurn(logs), [logs]);

    if (!hasLoadLogs) {
        return {
            logs: EMPTY_LOGS,
            turnGroups: EMPTY_TURN_GROUPS,
            hasMore: false,
            nextBeforeTurn: null,
            isLoading: false,
            isLoadingMore: false,
            error: null,
            reload,
            loadMore,
            retry,
        };
    }

    return {
        logs,
        turnGroups,
        hasMore,
        nextBeforeTurn,
        isLoading,
        isLoadingMore,
        error,
        reload,
        loadMore,
        retry,
    };
}
