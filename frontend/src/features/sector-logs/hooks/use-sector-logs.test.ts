import { createElement, StrictMode, type ReactNode } from 'react';
import { act, renderHook, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { SectorLogItem, SectorLogsPage, SectorLogsQuery } from '../types';
import { useSectorLogs } from './use-sector-logs';

function makeLog(overrides: Partial<SectorLogItem> & { id: number; globalTurn: number }): SectorLogItem {
    return {
        sectorId: 1,
        seq: 1,
        type: 'resource_change',
        actionId: 0,
        text: `ログ ${overrides.id}`,
        visibility: 'public',
        metadata: {},
        createdAt: '2026-12-20T04:00:00Z',
        ...overrides,
    };
}

function createDeferred<T>() {
    let resolveFn: (value: T) => void = () => {};
    let rejectFn: (reason?: unknown) => void = () => {};
    const promise = new Promise<T>((resolve, reject) => {
        resolveFn = resolve;
        rejectFn = reject;
    });
    return {
        promise,
        resolve: resolveFn,
        reject: rejectFn,
    };
}

describe('useSectorLogs', () => {
    it('loadLogs が未指定のときはエラーを出さず空状態を維持する', () => {
        const { result } = renderHook(() => useSectorLogs({ enabled: true }));

        expect(result.current.logs).toEqual([]);
        expect(result.current.turnGroups).toEqual([]);
        expect(result.current.hasMore).toBe(false);
        expect(result.current.nextBeforeTurn).toBeNull();
        expect(result.current.isLoading).toBe(false);
        expect(result.current.isLoadingMore).toBe(false);
        expect(result.current.error).toBeNull();
    });

    it('enabled が true になったタイミングで最新1ターンを遅延取得する', async () => {
        const page15: SectorLogsPage = {
            sectorId: 1,
            logs: [makeLog({ id: 2, globalTurn: 15, seq: 2 }), makeLog({ id: 1, globalTurn: 15, seq: 1 })],
            hasMore: true,
            nextBeforeTurn: 15,
        };
        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(async () => page15);

        const { result, rerender } = renderHook(
            ({ enabled }: { enabled: boolean }) => useSectorLogs({ enabled, loadLogs }),
            { initialProps: { enabled: false } }
        );

        expect(loadLogs).not.toHaveBeenCalled();

        rerender({ enabled: true });

        await waitFor(() => {
            expect(result.current.isLoading).toBe(false);
            expect(result.current.logs).toHaveLength(2);
        });

        expect(loadLogs).toHaveBeenCalledTimes(1);
        expect(loadLogs).toHaveBeenCalledWith({ turnLimit: 1 });
        expect(result.current.hasMore).toBe(true);
        expect(result.current.nextBeforeTurn).toBe(15);
        expect(result.current.turnGroups).toEqual([
            {
                globalTurn: 15,
                logs: [makeLog({ id: 1, globalTurn: 15, seq: 1 }), makeLog({ id: 2, globalTurn: 15, seq: 2 })],
            },
        ]);
    });

    it('loadMore は turnLimit: 1 で取得し既存ログと id で重複排除マージする', async () => {
        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(async (query) => {
            if (query?.beforeTurn === undefined) {
                return {
                    sectorId: 1,
                    logs: [makeLog({ id: 1501, globalTurn: 15, seq: 1, text: '旧テキスト' })],
                    hasMore: true,
                    nextBeforeTurn: 15,
                };
            }
            return {
                sectorId: 1,
                logs: [
                    makeLog({ id: 1501, globalTurn: 15, seq: 1, text: '更新テキスト' }),
                    makeLog({ id: 1401, globalTurn: 14, seq: 1 }),
                ],
                hasMore: false,
                nextBeforeTurn: null,
            };
        });

        const { result } = renderHook(() => useSectorLogs({ enabled: true, loadLogs }));

        await waitFor(() => {
            expect(result.current.logs).toHaveLength(1);
        });

        await act(async () => {
            await result.current.loadMore();
        });

        expect(loadLogs).toHaveBeenCalledTimes(2);
        expect(loadLogs).toHaveBeenLastCalledWith({ beforeTurn: 15, turnLimit: 1 });
        expect(result.current.hasMore).toBe(false);
        expect(result.current.nextBeforeTurn).toBeNull();
        expect(result.current.logs.map((item) => [item.id, item.text])).toEqual([
            [1501, '更新テキスト'],
            [1401, 'ログ 1401'],
        ]);

        // hasMore === false になった後の追加呼び出しは無視される
        await act(async () => {
            await result.current.loadMore();
        });
        expect(loadLogs).toHaveBeenCalledTimes(2);
    });

    it('同時実行された loadMore を二重送信しない', async () => {
        const deferredMore = createDeferred<SectorLogsPage>();
        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>((query) => {
            if (query?.beforeTurn === undefined) {
                return Promise.resolve({
                    sectorId: 1,
                    logs: [makeLog({ id: 1501, globalTurn: 15, seq: 1 })],
                    hasMore: true,
                    nextBeforeTurn: 15,
                });
            }
            return deferredMore.promise;
        });

        const { result } = renderHook(() => useSectorLogs({ enabled: true, loadLogs }));

        await waitFor(() => {
            expect(result.current.hasMore).toBe(true);
        });

        let firstPromise: Promise<void> | undefined;
        let secondPromise: Promise<void> | undefined;
        act(() => {
            firstPromise = result.current.loadMore();
            secondPromise = result.current.loadMore();
        });

        expect(loadLogs).toHaveBeenCalledTimes(2);
        expect(result.current.isLoadingMore).toBe(true);

        await act(async () => {
            deferredMore.resolve({
                sectorId: 1,
                logs: [makeLog({ id: 1401, globalTurn: 14, seq: 1 })],
                hasMore: false,
                nextBeforeTurn: null,
            });
            await Promise.all([firstPromise, secondPromise]);
        });

        expect(result.current.isLoadingMore).toBe(false);
        expect(result.current.logs).toHaveLength(2);
    });

    it('loadMore でエラーが発生しても既存ログを保持する', async () => {
        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(async (query) => {
            if (query?.beforeTurn === undefined) {
                return {
                    sectorId: 1,
                    logs: [makeLog({ id: 1501, globalTurn: 15, seq: 1 })],
                    hasMore: true,
                    nextBeforeTurn: 15,
                };
            }
            throw '文字列エラー';
        });

        const { result } = renderHook(() => useSectorLogs({ enabled: true, loadLogs }));

        await waitFor(() => {
            expect(result.current.logs).toHaveLength(1);
        });

        await act(async () => {
            await result.current.loadMore();
        });

        expect(result.current.error).toBe('ログの取得に失敗しました');
        expect(result.current.logs).toHaveLength(1);
        expect(result.current.hasMore).toBe(true);
        expect(result.current.nextBeforeTurn).toBe(15);
        expect(result.current.isLoadingMore).toBe(false);
    });

    it('refreshKey の変化で既存ログがある場合は差分取得し、hasMore と nextBeforeTurn を維持したままマージする', async () => {
        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(async (query) => {
            if (query?.afterTurn !== undefined) {
                if (query.afterTurn === 15) {
                    return {
                        sectorId: 1,
                        logs: [makeLog({ id: 1601, globalTurn: 16, seq: 1 })],
                        hasMore: false,
                        nextBeforeTurn: null,
                    };
                }
                return {
                    sectorId: 1,
                    logs: [makeLog({ id: 1701, globalTurn: 17, seq: 1 })],
                    hasMore: false,
                    nextBeforeTurn: null,
                };
            }
            return {
                sectorId: 1,
                logs: [makeLog({ id: 1502, globalTurn: 15, seq: 2 }), makeLog({ id: 1501, globalTurn: 15, seq: 1 })],
                hasMore: true,
                nextBeforeTurn: 15,
            };
        });

        const { result, rerender } = renderHook(
            ({ enabled, refreshKey }: { enabled: boolean; refreshKey: number }) =>
                useSectorLogs({ enabled, loadLogs, refreshKey }),
            { initialProps: { enabled: true, refreshKey: 1 } }
        );

        await waitFor(() => {
            expect(result.current.logs).toHaveLength(2);
        });
        expect(loadLogs).toHaveBeenCalledTimes(1);
        expect(loadLogs).toHaveBeenNthCalledWith(1, { turnLimit: 1 });

        // 表示中に refreshKey が変化 -> 最新カーソル (15, 2) で差分取得し、既存ログと hasMore を保持
        rerender({ enabled: true, refreshKey: 2 });
        await waitFor(() => {
            expect(result.current.logs[0]?.globalTurn).toBe(16);
        });
        expect(loadLogs).toHaveBeenCalledTimes(2);
        expect(loadLogs).toHaveBeenNthCalledWith(2, { afterTurn: 15, afterSeq: 2 });
        expect(result.current.logs.map((item) => item.id)).toEqual([1601, 1501, 1502]);
        expect(result.current.hasMore).toBe(true);
        expect(result.current.nextBeforeTurn).toBe(15);

        // 非表示中に refreshKey が変化 -> 即取得せず、再有効化時に差分取得
        rerender({ enabled: false, refreshKey: 2 });
        rerender({ enabled: false, refreshKey: 3 });
        expect(loadLogs).toHaveBeenCalledTimes(2);

        rerender({ enabled: true, refreshKey: 3 });
        await waitFor(() => {
            expect(result.current.logs[0]?.globalTurn).toBe(17);
        });
        expect(loadLogs).toHaveBeenCalledTimes(3);
        expect(loadLogs).toHaveBeenNthCalledWith(3, { afterTurn: 16, afterSeq: 1 });
        expect(result.current.logs.map((item) => item.id)).toEqual([1701, 1601, 1501, 1502]);
        expect(result.current.hasMore).toBe(true);
        expect(result.current.nextBeforeTurn).toBe(15);
    });

    it('resetKey が変化したときは既存ログをクリアして turnLimit: 1 で再取得する', async () => {
        const loadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [makeLog({ id: 1501, globalTurn: 15, seq: 1, text: 'リセット前' })],
                hasMore: true,
                nextBeforeTurn: 15,
            })
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [makeLog({ id: 1, globalTurn: 1, seq: 1, text: 'リセット後' })],
                hasMore: false,
                nextBeforeTurn: null,
            });

        const { result, rerender } = renderHook(
            ({ refreshKey, resetKey }: { refreshKey: number; resetKey: string }) =>
                useSectorLogs({ enabled: true, loadLogs, refreshKey, resetKey }),
            { initialProps: { refreshKey: 0, resetKey: '1:0' } }
        );

        await waitFor(() => {
            expect(result.current.logs[0]?.text).toBe('リセット前');
        });

        rerender({ refreshKey: 1, resetKey: '1:1' });

        await waitFor(() => {
            expect(result.current.logs[0]?.text).toBe('リセット後');
        });
        expect(loadLogs).toHaveBeenCalledTimes(2);
        expect(loadLogs).toHaveBeenNthCalledWith(2, { turnLimit: 1 });
        expect(result.current.logs).toHaveLength(1);
        expect(result.current.hasMore).toBe(false);
        expect(result.current.nextBeforeTurn).toBeNull();
    });

    it('保持ログが 0 件の状態で refreshKey が進んだ場合は turnLimit: 1 で取得する', async () => {
        const loadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [],
                hasMore: false,
                nextBeforeTurn: null,
            })
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [makeLog({ id: 101, globalTurn: 1, seq: 1, text: '初回ログ' })],
                hasMore: false,
                nextBeforeTurn: null,
            });

        const { result, rerender } = renderHook(
            ({ refreshKey }: { refreshKey: number }) => useSectorLogs({ enabled: true, loadLogs, refreshKey }),
            { initialProps: { refreshKey: 0 } }
        );

        await waitFor(() => {
            expect(result.current.isLoading).toBe(false);
        });
        expect(result.current.logs).toHaveLength(0);

        rerender({ refreshKey: 1 });

        await waitFor(() => {
            expect(result.current.logs[0]?.text).toBe('初回ログ');
        });
        expect(loadLogs).toHaveBeenCalledTimes(2);
        expect(loadLogs).toHaveBeenNthCalledWith(2, { turnLimit: 1 });
    });

    it('差分取得でエラーが発生しても既存ログを保持し、retry() で差分取得を再試行する', async () => {
        const loadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [makeLog({ id: 1501, globalTurn: 15, seq: 3, text: '既存ログ' })],
                hasMore: true,
                nextBeforeTurn: 15,
            })
            .mockRejectedValueOnce(new Error('差分取得エラー'))
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [makeLog({ id: 1601, globalTurn: 16, seq: 1, text: '差分復帰ログ' })],
                hasMore: false,
                nextBeforeTurn: null,
            });

        const { result, rerender } = renderHook(
            ({ refreshKey }: { refreshKey: number }) => useSectorLogs({ enabled: true, loadLogs, refreshKey }),
            { initialProps: { refreshKey: 0 } }
        );

        await waitFor(() => {
            expect(result.current.logs[0]?.text).toBe('既存ログ');
        });

        rerender({ refreshKey: 1 });

        await waitFor(() => {
            expect(result.current.error).toBe('差分取得エラー');
        });
        expect(result.current.logs[0]?.text).toBe('既存ログ');
        expect(result.current.hasMore).toBe(true);

        await act(async () => {
            await result.current.retry();
        });

        expect(result.current.error).toBeNull();
        expect(result.current.logs.map((item) => item.text)).toEqual(['差分復帰ログ', '既存ログ']);
        expect(loadLogs).toHaveBeenNthCalledWith(2, { afterTurn: 15, afterSeq: 3 });
        expect(loadLogs).toHaveBeenNthCalledWith(3, { afterTurn: 15, afterSeq: 3 });
    });

    it('古いリクエストの遅延応答が新しい状態や loadMore 後の状態を上書きしない', async () => {
        const firstRequest = createDeferred<SectorLogsPage>();
        const secondRequest = createDeferred<SectorLogsPage>();
        let callCount = 0;

        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(() => {
            callCount += 1;
            return callCount === 1 ? firstRequest.promise : secondRequest.promise;
        });

        const { result, rerender } = renderHook(
            ({ resetKey }: { resetKey: string }) => useSectorLogs({ enabled: true, loadLogs, resetKey }),
            { initialProps: { resetKey: '1:0' } }
        );

        rerender({ resetKey: '1:1' });

        await act(async () => {
            secondRequest.resolve({
                sectorId: 1,
                logs: [makeLog({ id: 1601, globalTurn: 16, seq: 1 })],
                hasMore: false,
                nextBeforeTurn: null,
            });
            await secondRequest.promise;
        });

        expect(result.current.logs[0]?.globalTurn).toBe(16);

        await act(async () => {
            firstRequest.resolve({
                sectorId: 1,
                logs: [makeLog({ id: 1501, globalTurn: 15, seq: 1 })],
                hasMore: true,
                nextBeforeTurn: 15,
            });
            await firstRequest.promise;
        });

        expect(result.current.logs[0]?.globalTurn).toBe(16);
        expect(result.current.hasMore).toBe(false);
        expect(result.current.isLoading).toBe(false);
    });

    it('StrictMode の二重マウントでも非同期取得が完了しログが反映される', async () => {
        const deferred = createDeferred<SectorLogsPage>();
        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(() => deferred.promise);
        const wrapper = ({ children }: { children: ReactNode }) => createElement(StrictMode, null, children);

        const { result } = renderHook(() => useSectorLogs({ enabled: true, loadLogs }), { wrapper });

        expect(result.current.isLoading).toBe(true);

        await act(async () => {
            deferred.resolve({
                sectorId: 1,
                logs: [makeLog({ id: 2001, globalTurn: 20, seq: 1, text: 'StrictMode ログ' })],
                hasMore: false,
                nextBeforeTurn: null,
            });
            await deferred.promise;
        });

        await waitFor(() => {
            expect(result.current.isLoading).toBe(false);
            expect(result.current.logs).toHaveLength(1);
        });
        expect(result.current.logs[0]?.text).toBe('StrictMode ログ');
    });
});
