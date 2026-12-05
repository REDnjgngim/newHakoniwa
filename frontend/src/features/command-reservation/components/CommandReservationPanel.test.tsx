import { Profiler } from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from '@/shared/api-client';
import type { SectorData } from '@/shared/terrain-types';
import { GameSessionProvider, useGameSessionDispatch, useSelectedCoordinate } from '../../game-session';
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
});
