import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { useState } from 'react';
import { describe, expect, it, vi } from 'vitest';
import type { TerrainDefinition } from '@/shared/terrain-types';
import type { CommandDefinition } from '../../command-reservation/command-definition-types';
import type { LogSummaryBuilder, SectorLogItem, SectorLogsPage, SectorLogsQuery } from '../types';
import { SectorLogPanel } from './SectorLogPanel';

const useSectorLogsCallSpy = vi.hoisted(() => vi.fn());

vi.mock('../hooks/use-sector-logs', async () => {
    const actual = await vi.importActual<typeof import('../hooks/use-sector-logs')>('../hooks/use-sector-logs');
    return {
        ...actual,
        useSectorLogs: (options: Parameters<typeof actual.useSectorLogs>[0]) => {
            useSectorLogsCallSpy();
            return actual.useSectorLogs(options);
        },
    };
});

function createLog(
    id: number,
    globalTurn: number,
    seq: number,
    text: string,
    visibility: 'public' | 'secret' = 'public'
): SectorLogItem {
    return {
        id,
        sectorId: 1,
        globalTurn,
        seq,
        type: 'resource_change',
        actionId: 0,
        text,
        visibility,
        metadata: {},
        createdAt: '2026-12-20T04:00:00Z',
    };
}

const sampleSummaryBuilder: LogSummaryBuilder = (turnLogs) => [
    {
        id: 'income',
        title: '【収益情報】',
        groups: [
            {
                id: 'food',
                label: '食料',
                valueText: `+${turnLogs.length * 100}トン`,
                tone: 'positive',
                detailLines: [{ id: 'd-1', text: 'テスト内訳' }],
            },
        ],
    },
];

describe('SectorLogPanel', () => {
    it('初回ログ読み込み中はスケルトンを表示する', () => {
        const loadLogs = vi.fn(() => new Promise<SectorLogsPage>(() => {}));

        render(
            <SectorLogPanel
                isActive={true}
                loadLogs={loadLogs}
                buildLogSummary={sampleSummaryBuilder}
                commandDefinitions={[]}
                terrainDefinitions={[]}
            />
        );

        const loading = screen.getByRole('status', { name: 'ログを読み込み中' });
        expect(loading).toHaveAttribute('aria-busy', 'true');
        expect(screen.getByTestId('tab-content-log')).toHaveClass('text-left');
    });

    it('buildLogSummary 指定時は初期表示をサマリーモードにし、通常ログモードと切り替えられる', async () => {
        const loadLogs = vi.fn(async (): Promise<SectorLogsPage> => ({
            sectorId: 1,
            logs: [createLog(1, 15, 1, '秘密の食料生産', 'secret')],
            hasMore: false,
            nextBeforeTurn: null,
        }));

        render(
            <SectorLogPanel
                isActive={true}
                loadLogs={loadLogs}
                buildLogSummary={sampleSummaryBuilder}
                commandDefinitions={[]}
                terrainDefinitions={[]}
            />
        );

        expect(await screen.findByTestId('log-summary-view')).toBeInTheDocument();
        expect(screen.getByText('【収益情報】')).toBeInTheDocument();

        const toggleButton = screen.getByRole('button', { name: '通常ログ表示に切り替え' });
        fireEvent.click(toggleButton);

        expect(await screen.findByTestId('log-timeline-view')).toBeInTheDocument();
        expect(screen.getByText('- (秘) 秘密の食料生産')).toBeInTheDocument();

        const backButton = screen.getByRole('button', { name: '分析モード表示に切り替え' });
        fireEvent.click(backButton);
        expect(await screen.findByTestId('log-summary-view')).toBeInTheDocument();
    });

    it('buildLogSummary 未指定時は初期表示を通常ログモードにする', async () => {
        const loadLogs = vi.fn(async (): Promise<SectorLogsPage> => ({
            sectorId: 1,
            logs: [createLog(1, 15, 1, '通常ログ表示')],
            hasMore: false,
            nextBeforeTurn: null,
        }));

        render(<SectorLogPanel isActive={true} loadLogs={loadLogs} commandDefinitions={[]} terrainDefinitions={[]} />);

        expect(await screen.findByTestId('log-timeline-view')).toBeInTheDocument();
        expect(screen.getByText('- 通常ログ表示')).toBeInTheDocument();
    });

    it('ログが 0 件のときは空状態を表示する', async () => {
        const loadLogs = vi.fn(async (): Promise<SectorLogsPage> => ({
            sectorId: 1,
            logs: [],
            hasMore: false,
            nextBeforeTurn: null,
        }));

        render(
            <SectorLogPanel
                isActive={true}
                loadLogs={loadLogs}
                buildLogSummary={sampleSummaryBuilder}
                commandDefinitions={[]}
                terrainDefinitions={[]}
            />
        );

        expect(await screen.findByText('まだログはありません')).toBeInTheDocument();
    });

    it('初回読み込み失敗時は再読み込みボタン付きエラーを表示する', async () => {
        const loadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockRejectedValueOnce(new Error('通信エラー'))
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [createLog(1, 15, 1, '復帰後のログ')],
                hasMore: false,
                nextBeforeTurn: null,
            });

        render(<SectorLogPanel isActive={true} loadLogs={loadLogs} commandDefinitions={[]} terrainDefinitions={[]} />);

        expect(await screen.findByRole('alert')).toHaveTextContent('通信エラー');

        fireEvent.click(screen.getByRole('button', { name: '再読み込み' }));
        expect(await screen.findByText('- 復帰後のログ')).toBeInTheDocument();
        expect(loadLogs).toHaveBeenCalledTimes(2);
    });

    it('手動ボタンで前のターンを読み込み、追加読み込みエラー時は既存ログを保持する', async () => {
        const loadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [createLog(1, 15, 1, 'ターン15ログ')],
                hasMore: true,
                nextBeforeTurn: 15,
            })
            .mockRejectedValueOnce(new Error('追加読み込みエラー'))
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [createLog(2, 14, 1, 'ターン14ログ')],
                hasMore: false,
                nextBeforeTurn: null,
            });

        render(<SectorLogPanel isActive={true} loadLogs={loadLogs} commandDefinitions={[]} terrainDefinitions={[]} />);

        expect(await screen.findByText('- ターン15ログ')).toBeInTheDocument();

        fireEvent.click(screen.getByRole('button', { name: '前のターンを読み込む' }));

        expect(await screen.findByRole('alert')).toHaveTextContent('追加読み込みエラー');
        expect(screen.getByText('- ターン15ログ')).toBeInTheDocument();

        fireEvent.click(screen.getByRole('button', { name: '再試行' }));

        expect(await screen.findByText('- ターン14ログ')).toBeInTheDocument();
        expect(screen.getByText('- ターン15ログ')).toBeInTheDocument();
        expect(loadLogs).toHaveBeenLastCalledWith({ beforeTurn: 15, turnLimit: 1 });
    });

    it('IntersectionObserver が sentinel の交差を検知したら自動で loadMore を呼び出す', async () => {
        let observerCallback: IntersectionObserverCallback | null = null;
        const originalIntersectionObserver = globalThis.IntersectionObserver;

        const stubObserver: IntersectionObserver = {
            root: null,
            rootMargin: '',
            thresholds: [],
            observe: vi.fn(),
            unobserve: vi.fn(),
            disconnect: vi.fn(),
            takeRecords: vi.fn(() => []),
        };

        class MockIntersectionObserver implements IntersectionObserver {
            root: Element | Document | null = null;
            rootMargin = '';
            thresholds: readonly number[] = [];
            constructor(callback: IntersectionObserverCallback) {
                observerCallback = callback;
            }
            observe = stubObserver.observe;
            unobserve = stubObserver.unobserve;
            disconnect = stubObserver.disconnect;
            takeRecords = stubObserver.takeRecords;
        }

        Object.defineProperty(globalThis, 'IntersectionObserver', {
            configurable: true,
            writable: true,
            value: MockIntersectionObserver,
        });

        try {
            const loadLogs = vi
                .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
                .mockResolvedValueOnce({
                    sectorId: 1,
                    logs: [createLog(1, 15, 1, 'ターン15ログ')],
                    hasMore: true,
                    nextBeforeTurn: 15,
                })
                .mockResolvedValueOnce({
                    sectorId: 1,
                    logs: [createLog(2, 14, 1, 'ターン14ログ')],
                    hasMore: false,
                    nextBeforeTurn: null,
                });

            render(
                <SectorLogPanel isActive={true} loadLogs={loadLogs} commandDefinitions={[]} terrainDefinitions={[]} />
            );

            const sentinel = await screen.findByTestId('log-load-more-sentinel');
            const rect = sentinel.getBoundingClientRect();
            const entry: IntersectionObserverEntry = {
                boundingClientRect: rect,
                intersectionRatio: 1,
                intersectionRect: rect,
                isIntersecting: true,
                rootBounds: null,
                target: sentinel,
                time: 0,
            };

            act(() => {
                observerCallback?.([entry], stubObserver);
            });

            await waitFor(() => {
                expect(screen.getByText('- ターン14ログ')).toBeInTheDocument();
            });
            expect(loadLogs).toHaveBeenCalledTimes(2);
            expect(loadLogs).toHaveBeenLastCalledWith({ beforeTurn: 15, turnLimit: 1 });
        } finally {
            Object.defineProperty(globalThis, 'IntersectionObserver', {
                configurable: true,
                writable: true,
                value: originalIntersectionObserver,
            });
        }
    });

    it('非表示時は aria-hidden でルートを隠し、IntersectionObserver を接続しない', async () => {
        const observeMock = vi.fn();
        const disconnectMock = vi.fn();
        const originalIntersectionObserver = globalThis.IntersectionObserver;

        class MockIntersectionObserver implements IntersectionObserver {
            root: Element | Document | null = null;
            rootMargin = '';
            thresholds: readonly number[] = [];
            observe = observeMock;
            unobserve = vi.fn();
            disconnect = disconnectMock;
            takeRecords = vi.fn(() => []);
        }

        Object.defineProperty(globalThis, 'IntersectionObserver', {
            configurable: true,
            writable: true,
            value: MockIntersectionObserver,
        });

        try {
            const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(async () => ({
                sectorId: 1,
                logs: [createLog(1, 15, 1, 'ターン15ログ')],
                hasMore: true,
                nextBeforeTurn: 15,
            }));

            const { rerender } = render(
                <SectorLogPanel isActive={false} loadLogs={loadLogs} commandDefinitions={[]} terrainDefinitions={[]} />
            );

            const inactiveRoot = screen.getByTestId('tab-content-log');
            expect(inactiveRoot).toHaveClass('hidden');
            expect(inactiveRoot).not.toHaveClass('flex');
            expect(inactiveRoot).toHaveAttribute('aria-hidden', 'true');
            expect(loadLogs).not.toHaveBeenCalled();
            expect(observeMock).not.toHaveBeenCalled();

            rerender(
                <SectorLogPanel isActive={true} loadLogs={loadLogs} commandDefinitions={[]} terrainDefinitions={[]} />
            );

            const activeRoot = screen.getByTestId('tab-content-log');
            expect(activeRoot).toHaveClass('flex');
            expect(activeRoot).not.toHaveClass('hidden');
            expect(activeRoot).toHaveAttribute('aria-hidden', 'false');
            await screen.findByTestId('log-load-more-sentinel');
            await waitFor(() => {
                expect(observeMock).toHaveBeenCalledTimes(1);
            });

            rerender(
                <SectorLogPanel isActive={false} loadLogs={loadLogs} commandDefinitions={[]} terrainDefinitions={[]} />
            );

            expect(screen.getByTestId('tab-content-log')).toHaveClass('hidden');
            expect(screen.getByTestId('tab-content-log')).toHaveAttribute('aria-hidden', 'true');
            expect(disconnectMock).toHaveBeenCalled();
        } finally {
            Object.defineProperty(globalThis, 'IntersectionObserver', {
                configurable: true,
                writable: true,
                value: originalIntersectionObserver,
            });
        }
    });

    it('通常ログモード中の loadMore では buildLogSummary をスキップし、サマリーモードへ戻したときに集計する', async () => {
        const loadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [createLog(1, 15, 1, 'ターン15ログ')],
                hasMore: true,
                nextBeforeTurn: 15,
            })
            .mockResolvedValueOnce({
                sectorId: 1,
                logs: [createLog(2, 14, 1, 'ターン14ログ')],
                hasMore: false,
                nextBeforeTurn: null,
            });
        const buildLogSummary = vi.fn(sampleSummaryBuilder);

        render(
            <SectorLogPanel
                isActive={true}
                loadLogs={loadLogs}
                buildLogSummary={buildLogSummary}
                commandDefinitions={[]}
                terrainDefinitions={[]}
            />
        );

        expect(await screen.findByTestId('log-summary-view')).toBeInTheDocument();
        expect(buildLogSummary).toHaveBeenCalledTimes(1);

        fireEvent.click(screen.getByRole('button', { name: '通常ログ表示に切り替え' }));
        expect(await screen.findByTestId('log-timeline-view')).toBeInTheDocument();

        buildLogSummary.mockClear();

        fireEvent.click(screen.getByRole('button', { name: '前のターンを読み込む' }));
        expect(await screen.findByText('- ターン14ログ')).toBeInTheDocument();
        expect(buildLogSummary).not.toHaveBeenCalled();

        fireEvent.click(screen.getByRole('button', { name: '分析モード表示に切り替え' }));
        expect(await screen.findByTestId('log-summary-view')).toBeInTheDocument();
        expect(screen.getByTestId('summary-turn-15')).toBeInTheDocument();
        expect(screen.getByTestId('summary-turn-14')).toBeInTheDocument();
        expect(buildLogSummary).toHaveBeenCalledTimes(2);
        const calledTurns = buildLogSummary.mock.calls.map(([turnLogs]) => turnLogs[0]?.globalTurn);
        expect(calledTurns).toEqual([15, 14]);
    });

    it('同一参照 props で親が再レンダーされても再評価されない', async () => {
        const loadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(async () => ({
            sectorId: 1,
            logs: [createLog(1, 15, 1, 'ターン15ログ')],
            hasMore: false,
            nextBeforeTurn: null,
        }));
        const buildLogSummary = vi.fn(sampleSummaryBuilder);
        const commandDefinitions: readonly CommandDefinition[] = [];
        const terrainDefinitions: readonly TerrainDefinition[] = [];

        function Parent() {
            const [count, setCount] = useState(0);
            return (
                <div>
                    <button type="button" onClick={() => setCount((prev) => prev + 1)}>
                        親更新:{count}
                    </button>
                    <SectorLogPanel
                        isActive={true}
                        loadLogs={loadLogs}
                        buildLogSummary={buildLogSummary}
                        commandDefinitions={commandDefinitions}
                        terrainDefinitions={terrainDefinitions}
                    />
                </div>
            );
        }

        render(<Parent />);

        expect(await screen.findByTestId('log-summary-view')).toBeInTheDocument();

        useSectorLogsCallSpy.mockClear();
        buildLogSummary.mockClear();
        loadLogs.mockClear();

        fireEvent.click(screen.getByRole('button', { name: '親更新:0' }));
        expect(screen.getByRole('button', { name: '親更新:1' })).toBeInTheDocument();
        expect(useSectorLogsCallSpy).not.toHaveBeenCalled();
        expect(buildLogSummary).not.toHaveBeenCalled();
        expect(loadLogs).not.toHaveBeenCalled();
    });
});
