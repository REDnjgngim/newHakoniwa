import { Profiler, StrictMode } from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CLASSIC_COMMANDS, CLASSIC_TERRAINS } from '@/realms/classic';
import { ApiError } from '@/shared/api-client';
import type { SectorData } from '@/shared/terrain-types';
import {
    GameSessionProvider,
    useGameSessionDispatch,
    useSelectedCoordinate,
    type InitialSession,
} from '../../game-session';
import type { LogSummaryBuilder, SectorLogsPage, SectorLogsQuery } from '../../sector-logs';
import type { SectorStatus } from '../../sector-status/types';
import type { ReservationCommand } from '../types';
import { CommandReservationPanel } from './CommandReservationPanel';

function createTestSector(): SectorData {
    return {
        sectorId: 1,
        mapWidth: 1,
        mapHeight: 1,
        terrainGrid: [[{ type: 'sea' }]],
        objects: [],
        units: [],
    };
}

function createTestStatus(): SectorStatus {
    return {
        name: 'テスト島',
        rank: 1,
        population: 100,
        funds: 100,
        food: 100,
        area: 1,
        farm: 0,
        factory: 0,
        mine: 0,
        unemployed: 100,
    };
}

describe('CommandReservationPanel', () => {
    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('ApiError で保存に失敗したときは日本語の console.error を出力し成功トーストを出さない', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
        const apiError = new ApiError(422, 'COORDINATE_REQUIRED', '座標の指定が必要です', { index: 1 });
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() => Promise.reject(apiError));

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onSaveCommands={onSaveCommands}
            >
                <CommandReservationPanel />
            </GameSessionProvider>
        );

        fireEvent.click(screen.getByTestId('submit-reservation-button'));

        await waitFor(() => {
            expect(errorSpy).toHaveBeenCalledWith('予約コマンドの保存に失敗しました:', {
                status: 422,
                code: 'COORDINATE_REQUIRED',
                message: '座標の指定が必要です',
                index: 1,
                details: { index: 1 },
            });
        });
        expect(screen.queryByText('予約を登録しました')).not.toBeInTheDocument();
    });

    it('予期しないエラーで保存に失敗したときも日本語の console.error を出力する', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
        const unexpectedError = new Error('network error');
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() =>
            Promise.reject(unexpectedError)
        );

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onSaveCommands={onSaveCommands}
            >
                <CommandReservationPanel />
            </GameSessionProvider>
        );

        fireEvent.click(screen.getByTestId('submit-reservation-button'));

        await waitFor(() => {
            expect(errorSpy).toHaveBeenCalledWith(
                '予約コマンドの保存中に予期しないエラーが発生しました:',
                unexpectedError
            );
        });
        expect(screen.queryByText('予約を登録しました')).not.toBeInTheDocument();
    });

    it('保存に成功したときは成功トーストを表示し console.error を呼ばない', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() => Promise.resolve());

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onSaveCommands={onSaveCommands}
            >
                <CommandReservationPanel />
            </GameSessionProvider>
        );

        fireEvent.click(screen.getByTestId('submit-reservation-button'));

        expect(await screen.findByText('予約を登録しました')).toBeInTheDocument();
        expect(errorSpy).not.toHaveBeenCalled();
    });

    it('initialSectorOptions で渡した選択肢が CommandList 内の SectorSearchSelect に反映される', () => {
        const missileCommand: ReservationCommand = {
            id: 'cmd-missile',
            commandCode: 'MISSILE_NORMAL',
            commandType: 'normal',
            name: 'ミサイル発射',
            estimatedTurn: 1,
            estimatedFundsDelta: -200,
            params: {
                targetSector: '注入テスト島B',
            },
        };

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                initialCommands={[missileCommand]}
                initialSectorOptions={[
                    { value: '注入テスト島A', label: '注入テスト島A' },
                    { value: '注入テスト島B', label: '注入テスト島B' },
                ]}
            >
                <CommandReservationPanel />
            </GameSessionProvider>
        );

        fireEvent.click(screen.getByTestId('toggle-all-button'));

        expect(screen.getByRole('option', { name: '注入テスト島A' })).toBeInTheDocument();
        expect(screen.getByRole('option', { name: '注入テスト島B' })).toBeInTheDocument();
    });

    it('タイル選択（selectedCoordinate 更新）時に CommandReservationPanel が再レンダリングされない', () => {
        const onRender = vi.fn();

        function TileSelectorStub() {
            const selectedCoordinate = useSelectedCoordinate();
            const { selectTile } = useGameSessionDispatch();
            return (
                <div>
                    <span data-testid="selected-coord">
                        {selectedCoordinate ? `${selectedCoordinate.x},${selectedCoordinate.y}` : 'none'}
                    </span>
                    <button type="button" data-testid="select-tile-btn" onClick={() => selectTile({ x: 0, y: 0 })}>
                        select
                    </button>
                </div>
            );
        }

        render(
            <GameSessionProvider initialSector={createTestSector()} initialSectorStatus={createTestStatus()}>
                <TileSelectorStub />
                <Profiler id="command-reservation-panel" onRender={onRender}>
                    <CommandReservationPanel />
                </Profiler>
            </GameSessionProvider>
        );

        expect(screen.getByTestId('selected-coord')).toHaveTextContent('none');
        expect(onRender).toHaveBeenCalledTimes(1);

        fireEvent.click(screen.getByTestId('select-tile-btn'));

        expect(screen.getByTestId('selected-coord')).toHaveTextContent('0,0');
        expect(onRender).toHaveBeenCalledTimes(1);
    });

    it('ログタブ切り替えで SectorLogPanel を描画し、サマリーと時系列を切り替えられる', async () => {
        const page: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 101,
                    sectorId: 1,
                    globalTurn: 5,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 1,
                    text: 'テスト島(2, 3)で埋め立てを実行しました。',
                    visibility: 'public',
                    metadata: { command_code: 'RECLAIM' },
                    createdAt: '2026-12-20T00:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };
        const onLoadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(() => Promise.resolve(page));
        const buildLogSummary: LogSummaryBuilder = (logs) => [
            {
                id: 'summary-section',
                title: 'テストサマリー',
                groups: [
                    {
                        id: 'summary-group',
                        label: `件数: ${logs.length}`,
                        valueText: '1件',
                        tone: 'default',
                        detailLines: [],
                    },
                ],
            },
        ];

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onLoadLogs={onLoadLogs}
            >
                <CommandReservationPanel buildLogSummary={buildLogSummary} />
            </GameSessionProvider>
        );

        expect(onLoadLogs).not.toHaveBeenCalled();

        fireEvent.click(screen.getByTestId('tab-log'));

        expect(screen.getByTestId('tab-content-log')).toBeInTheDocument();
        await waitFor(() => {
            expect(onLoadLogs).toHaveBeenCalledWith({ turnLimit: 1 });
        });
        expect(await screen.findByText('テストサマリー')).toBeInTheDocument();
        expect(screen.getByText('件数: 1')).toBeInTheDocument();

        fireEvent.click(screen.getByTestId('log-view-mode-toggle'));

        expect(await screen.findByText(/テスト島\(2, 3\)で埋め立てを実行しました。/)).toBeInTheDocument();
    });

    it('ログタブ表示中に debugAdvanceTurn が完了すると差分取得で既存ログを保持しつつ追記する', async () => {
        const firstPage: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 1,
                    sectorId: 1,
                    globalTurn: 1,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 1,
                    text: 'ターン1のログ',
                    visibility: 'public',
                    metadata: {},
                    createdAt: '2026-12-20T00:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };
        const secondPage: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 2,
                    sectorId: 1,
                    globalTurn: 2,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 2,
                    text: 'ターン2のログ',
                    visibility: 'public',
                    metadata: {},
                    createdAt: '2026-12-20T01:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };

        const onLoadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce(firstPage)
            .mockResolvedValueOnce(secondPage);

        const nextSession: InitialSession = {
            sectorTerrain: createTestSector(),
            sectorStatus: createTestStatus(),
            periodState: {
                realmId: 8520,
                periodNo: 1,
                globalTurn: 2,
                nextTurnAt: '2026-12-20T02:00:00.000Z',
            },
            commands: [],
            sectorOptions: [],
            commandDefinitions: CLASSIC_COMMANDS,
            terrainDefinitions: [...CLASSIC_TERRAINS],
        };
        const onDebugAdvanceTurn = vi.fn<() => Promise<InitialSession>>(() => Promise.resolve(nextSession));

        function AdvanceTurnStub() {
            const { debugAdvanceTurn } = useGameSessionDispatch();
            return (
                <button
                    type="button"
                    data-testid="advance-turn-btn"
                    onClick={() => {
                        void debugAdvanceTurn?.();
                    }}
                >
                    advance
                </button>
            );
        }

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onLoadLogs={onLoadLogs}
                onDebugAdvanceTurn={onDebugAdvanceTurn}
            >
                <AdvanceTurnStub />
                <CommandReservationPanel />
            </GameSessionProvider>
        );

        fireEvent.click(screen.getByTestId('tab-log'));
        expect(await screen.findByText(/ターン1のログ/)).toBeInTheDocument();
        expect(onLoadLogs).toHaveBeenNthCalledWith(1, { turnLimit: 1 });

        fireEvent.click(screen.getByTestId('advance-turn-btn'));
        expect(await screen.findByText(/ターン2のログ/)).toBeInTheDocument();
        expect(screen.getByText(/ターン1のログ/)).toBeInTheDocument();
        expect(onLoadLogs).toHaveBeenNthCalledWith(2, { afterTurn: 1, afterSeq: 1 });
        expect(onLoadLogs).toHaveBeenCalledTimes(2);
    });

    it('StrictMode 下でログタブへ切り替えたときもローディング固着せずログ内容を表示する', async () => {
        const page: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 301,
                    sectorId: 1,
                    globalTurn: 3,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 1,
                    text: 'テスト島(1, 2)で整地を実行しました。',
                    visibility: 'public',
                    metadata: { command_code: 'LEVELING_FAST', cost: 10, coord: { x: 1, y: 2 } },
                    createdAt: '2026-12-20T00:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };
        const onLoadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(
            () => new Promise((resolve) => setTimeout(() => resolve(page), 0))
        );

        render(
            <StrictMode>
                <GameSessionProvider
                    initialSector={createTestSector()}
                    initialSectorStatus={createTestStatus()}
                    onLoadLogs={onLoadLogs}
                >
                    <CommandReservationPanel />
                </GameSessionProvider>
            </StrictMode>
        );

        fireEvent.click(screen.getByTestId('tab-log'));

        expect(await screen.findByText(/テスト島\(1, 2\)で整地を実行しました。/)).toBeInTheDocument();
    });

    it('一度ログを取得した後は予約タブへ切り替えて戻っても再取得せず、表示モードを保持する', async () => {
        const page: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 401,
                    sectorId: 1,
                    globalTurn: 7,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 1,
                    text: '保持テスト島(4, 5)で整地を実行しました。',
                    visibility: 'public',
                    metadata: { command_code: 'LEVELING_FAST', cost: 10, coord: { x: 4, y: 5 } },
                    createdAt: '2026-12-20T00:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };
        const onLoadLogs = vi.fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>(() => Promise.resolve(page));
        const buildLogSummary: LogSummaryBuilder = (logs) => [
            {
                id: 'summary-section',
                title: '保持サマリー',
                groups: [
                    {
                        id: 'summary-group',
                        label: `件数: ${logs.length}`,
                        valueText: '1件',
                        tone: 'default',
                        detailLines: [],
                    },
                ],
            },
        ];

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onLoadLogs={onLoadLogs}
            >
                <CommandReservationPanel buildLogSummary={buildLogSummary} />
            </GameSessionProvider>
        );

        expect(onLoadLogs).not.toHaveBeenCalled();

        fireEvent.click(screen.getByTestId('tab-log'));
        expect(await screen.findByText('保持サマリー')).toBeInTheDocument();
        expect(onLoadLogs).toHaveBeenCalledTimes(1);

        // 通常モードへ切り替えておく
        fireEvent.click(screen.getByTestId('log-view-mode-toggle'));
        expect(await screen.findByText(/保持テスト島\(4, 5\)で整地を実行しました。/)).toBeInTheDocument();

        // 予約タブへ移動して再度ログタブへ戻っても再取得せず、通常モードと内容が保持される
        fireEvent.click(screen.getByTestId('tab-reservation'));
        expect(screen.getByTestId('tab-content-log')).toHaveClass('hidden');
        expect(screen.getByTestId('tab-content-log')).toHaveAttribute('aria-hidden', 'true');

        fireEvent.click(screen.getByTestId('tab-log'));
        expect(screen.getByTestId('tab-content-log')).toHaveClass('flex');
        expect(screen.getByTestId('log-timeline-view')).toBeInTheDocument();
        expect(screen.getByText(/保持テスト島\(4, 5\)で整地を実行しました。/)).toBeInTheDocument();
        expect(onLoadLogs).toHaveBeenCalledTimes(1);
    });

    it('予約タブ表示中に debugAdvanceTurn が実行されたら次にログタブを開いたときに最新ログを再取得する', async () => {
        const firstPage: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 501,
                    sectorId: 1,
                    globalTurn: 1,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 1,
                    text: '更新前のターン1ログ',
                    visibility: 'public',
                    metadata: {},
                    createdAt: '2026-12-20T00:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };
        const secondPage: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 502,
                    sectorId: 1,
                    globalTurn: 2,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 2,
                    text: '更新後のターン2ログ',
                    visibility: 'public',
                    metadata: {},
                    createdAt: '2026-12-20T01:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };
        const onLoadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce(firstPage)
            .mockResolvedValueOnce(secondPage);

        const nextSession: InitialSession = {
            sectorTerrain: createTestSector(),
            sectorStatus: createTestStatus(),
            periodState: {
                realmId: 8520,
                periodNo: 1,
                globalTurn: 2,
                nextTurnAt: '2026-12-20T02:00:00.000Z',
            },
            commands: [],
            sectorOptions: [],
            commandDefinitions: CLASSIC_COMMANDS,
            terrainDefinitions: [...CLASSIC_TERRAINS],
        };
        const onDebugAdvanceTurn = vi.fn<() => Promise<InitialSession>>(() => Promise.resolve(nextSession));

        function AdvanceTurnStub() {
            const { debugAdvanceTurn } = useGameSessionDispatch();
            return (
                <button
                    type="button"
                    data-testid="advance-turn-btn"
                    onClick={() => {
                        void debugAdvanceTurn?.();
                    }}
                >
                    advance
                </button>
            );
        }

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onLoadLogs={onLoadLogs}
                onDebugAdvanceTurn={onDebugAdvanceTurn}
            >
                <AdvanceTurnStub />
                <CommandReservationPanel />
            </GameSessionProvider>
        );

        fireEvent.click(screen.getByTestId('tab-log'));
        expect(await screen.findByText(/更新前のターン1ログ/)).toBeInTheDocument();
        expect(onLoadLogs).toHaveBeenCalledTimes(1);

        // 予約タブへ戻った状態でターン進行しても裏で即座には再取得しない
        fireEvent.click(screen.getByTestId('tab-reservation'));
        fireEvent.click(screen.getByTestId('advance-turn-btn'));
        await waitFor(() => {
            expect(onDebugAdvanceTurn).toHaveBeenCalledTimes(1);
        });
        expect(onLoadLogs).toHaveBeenCalledTimes(1);

        // 次にログタブを開いたときに差分取得して既存ログと合わせて表示する
        fireEvent.click(screen.getByTestId('tab-log'));
        expect(await screen.findByText(/更新後のターン2ログ/)).toBeInTheDocument();
        expect(screen.getByText(/更新前のターン1ログ/)).toBeInTheDocument();
        expect(onLoadLogs).toHaveBeenNthCalledWith(2, { afterTurn: 1, afterSeq: 1 });
        expect(onLoadLogs).toHaveBeenCalledTimes(2);
    });

    it('debugReset が実行されたときは既存ログをリセットして turnLimit: 1 で再取得する', async () => {
        const beforeResetPage: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 601,
                    sectorId: 1,
                    globalTurn: 5,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 1,
                    text: 'リセット前のターン5ログ',
                    visibility: 'public',
                    metadata: {},
                    createdAt: '2026-12-20T00:00:00.000Z',
                },
            ],
            hasMore: true,
            nextBeforeTurn: 5,
        };
        const afterResetPage: SectorLogsPage = {
            sectorId: 1,
            logs: [
                {
                    id: 602,
                    sectorId: 1,
                    globalTurn: 1,
                    seq: 1,
                    type: 'command_execute',
                    actionId: 1,
                    text: 'リセット後のターン1ログ',
                    visibility: 'public',
                    metadata: {},
                    createdAt: '2026-12-20T01:00:00.000Z',
                },
            ],
            hasMore: false,
            nextBeforeTurn: null,
        };
        const onLoadLogs = vi
            .fn<(query?: SectorLogsQuery) => Promise<SectorLogsPage>>()
            .mockResolvedValueOnce(beforeResetPage)
            .mockResolvedValueOnce(afterResetPage);

        const resetSnapshot: InitialSession = {
            sectorTerrain: createTestSector(),
            sectorStatus: createTestStatus(),
            periodState: {
                realmId: 8520,
                periodNo: 1,
                globalTurn: 0,
                nextTurnAt: '2026-12-20T02:00:00.000Z',
            },
            commands: [],
            sectorOptions: [],
            commandDefinitions: CLASSIC_COMMANDS,
            terrainDefinitions: [...CLASSIC_TERRAINS],
        };
        const onDebugReset = vi.fn<() => Promise<InitialSession>>(() => Promise.resolve(resetSnapshot));

        function ResetStub() {
            const { debugReset } = useGameSessionDispatch();
            return (
                <button
                    type="button"
                    data-testid="reset-btn"
                    onClick={() => {
                        void debugReset?.();
                    }}
                >
                    reset
                </button>
            );
        }

        render(
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onLoadLogs={onLoadLogs}
                onDebugReset={onDebugReset}
            >
                <ResetStub />
                <CommandReservationPanel />
            </GameSessionProvider>
        );

        fireEvent.click(screen.getByTestId('tab-log'));
        expect(await screen.findByText(/リセット前のターン5ログ/)).toBeInTheDocument();

        fireEvent.click(screen.getByTestId('reset-btn'));
        expect(await screen.findByText(/リセット後のターン1ログ/)).toBeInTheDocument();
        expect(screen.queryByText(/リセット前のターン5ログ/)).not.toBeInTheDocument();
        expect(onLoadLogs).toHaveBeenNthCalledWith(2, { turnLimit: 1 });
    });
});
