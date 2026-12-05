import type { ReactNode } from 'react';
import { act, render, renderHook } from '@testing-library/react';
import type { SectorData } from '@/shared/terrain-types';
import type { ReservationCommand } from '../command-reservation/types';
import type { SectorStatus } from '../sector-status/types';
import { GameSessionProvider } from './GameSessionProvider';
import {
    useGameSessionActions,
    useGameSessionCommands,
    useGameSessionDispatch,
    useGameSessionHistoryStatus,
    useGameSessionMasters,
    useGameSessionState,
    useSelectedCoordinate,
} from './use-game-session';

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

function createTestCommand(id = 'cmd-1'): ReservationCommand {
    return {
        id,
        commandCode: 'RECLAIM',
        commandType: 'normal',
        name: '埋め立て',
        estimatedTurn: 1,
        estimatedFundsDelta: -100,
    };
}

function createDeferredPromise(): {
    promise: Promise<void>;
    resolve: () => void;
    reject: (reason?: unknown) => void;
} {
    let resolve: () => void = () => {};
    let reject: (reason?: unknown) => void = () => {};
    const promise = new Promise<void>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return { promise, resolve, reject };
}

describe('GameSessionProvider', () => {
    it('provider が children を描画', () => {
        const sector = createTestSector();
        const status = createTestStatus();
        render(
            <GameSessionProvider initialSector={sector} initialSectorStatus={status}>
                <div>child</div>
            </GameSessionProvider>
        );
        expect(true).toBe(true);
    });
});

describe('GameSessionProvider saveCommands', () => {
    function renderSessionHook(onSaveCommands?: (commands: ReservationCommand[]) => Promise<void>) {
        const wrapper = ({ children }: { children: ReactNode }) => (
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onSaveCommands={onSaveCommands}
            >
                {children}
            </GameSessionProvider>
        );

        return renderHook(
            () => ({
                state: useGameSessionState(),
                actions: useGameSessionActions(),
            }),
            { wrapper }
        );
    }

    it('成功時は onSaveCommands が呼ばれてから isDirty が false になる', async () => {
        const deferred = createDeferredPromise();
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() => deferred.promise);
        const { result } = renderSessionHook(onSaveCommands);
        const command = createTestCommand();

        act(() => {
            result.current.actions.addCommand(command);
        });
        expect(result.current.actions.isDirty).toBe(true);

        let savePromise: Promise<void> | undefined;
        act(() => {
            savePromise = result.current.actions.saveCommands();
        });

        expect(onSaveCommands).toHaveBeenCalledTimes(1);
        expect(onSaveCommands).toHaveBeenCalledWith([command]);
        expect(result.current.actions.isDirty).toBe(true);

        await act(async () => {
            deferred.resolve();
            await savePromise;
        });

        expect(result.current.actions.isDirty).toBe(false);
    });

    it('失敗時は例外が伝播し isDirty が true のまま残る', async () => {
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() =>
            Promise.reject(new Error('保存失敗'))
        );
        const { result } = renderSessionHook(onSaveCommands);

        act(() => {
            result.current.actions.addCommand(createTestCommand());
        });
        expect(result.current.actions.isDirty).toBe(true);

        await act(async () => {
            await expect(result.current.actions.saveCommands()).rejects.toThrow('保存失敗');
        });

        expect(onSaveCommands).toHaveBeenCalledTimes(1);
        expect(result.current.actions.isDirty).toBe(true);
    });

    it('onSaveCommands 未指定でも saveCommands 後に isDirty が false になる', async () => {
        const { result } = renderSessionHook();

        act(() => {
            result.current.actions.addCommand(createTestCommand());
        });
        expect(result.current.actions.isDirty).toBe(true);

        await act(async () => {
            await result.current.actions.saveCommands();
        });

        expect(result.current.actions.isDirty).toBe(false);
    });

    it('saveCommands 実行中に編集が入った場合は保存完了後も isDirty が true のまま維持される', async () => {
        const deferred = createDeferredPromise();
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() => deferred.promise);
        const { result } = renderSessionHook(onSaveCommands);
        const cmd1 = createTestCommand('cmd-1');
        const cmd2 = createTestCommand('cmd-2');

        act(() => {
            result.current.actions.addCommand(cmd1);
        });

        let savePromise: Promise<void> | undefined;
        act(() => {
            savePromise = result.current.actions.saveCommands();
        });

        act(() => {
            result.current.actions.addCommand(cmd2);
        });

        await act(async () => {
            deferred.resolve();
            await savePromise;
        });

        expect(result.current.state.commands).toEqual([cmd1, cmd2]);
        expect(result.current.actions.isDirty).toBe(true);
    });

    it('保存中に編集した後に undo で送信時点の状態へ戻してから保存完了した場合は isDirty が false になる', async () => {
        const deferred = createDeferredPromise();
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() => deferred.promise);
        const { result } = renderSessionHook(onSaveCommands);
        const cmd1 = createTestCommand('cmd-1');
        const cmd2 = createTestCommand('cmd-2');

        act(() => {
            result.current.actions.addCommand(cmd1);
        });

        let savePromise: Promise<void> | undefined;
        act(() => {
            savePromise = result.current.actions.saveCommands();
        });

        act(() => {
            result.current.actions.addCommand(cmd2);
        });
        act(() => {
            result.current.actions.undo();
        });

        await act(async () => {
            deferred.resolve();
            await savePromise;
        });

        expect(result.current.state.commands).toEqual([cmd1]);
        expect(result.current.actions.isDirty).toBe(false);
    });

    it('initialSectorOptions が useGameSessionState().sectorOptions から取得できる', () => {
        const wrapper = ({ children }: { children: ReactNode }) => (
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                initialSectorOptions={[
                    { value: '島1', label: '島1' },
                    { value: '島2', label: '島2' },
                ]}
            >
                {children}
            </GameSessionProvider>
        );

        const { result } = renderHook(() => useGameSessionState(), { wrapper });

        expect(result.current.sectorOptions).toEqual([
            { value: '島1', label: '島1' },
            { value: '島2', label: '島2' },
        ]);
    });
});

describe('GameSessionProvider 細粒度 Context 分離', () => {
    it('selectTile やコマンド編集を行っても useGameSessionDispatch と useGameSessionMasters の参照は不変で再レンダリングされない', () => {
        let dispatchRenderCount = 0;
        let mastersRenderCount = 0;
        let selectedRenderCount = 0;
        let commandsRenderCount = 0;
        let historyRenderCount = 0;

        let latestDispatch: ReturnType<typeof useGameSessionDispatch> | undefined;
        let latestMasters: ReturnType<typeof useGameSessionMasters> | undefined;

        function DispatchObserver() {
            dispatchRenderCount += 1;
            latestDispatch = useGameSessionDispatch();
            return null;
        }

        function MastersObserver() {
            mastersRenderCount += 1;
            latestMasters = useGameSessionMasters();
            return null;
        }

        function SelectedObserver() {
            selectedRenderCount += 1;
            useSelectedCoordinate();
            return null;
        }

        function CommandsObserver() {
            commandsRenderCount += 1;
            useGameSessionCommands();
            return null;
        }

        function HistoryObserver() {
            historyRenderCount += 1;
            useGameSessionHistoryStatus();
            return null;
        }

        render(
            <GameSessionProvider initialSector={createTestSector()} initialSectorStatus={createTestStatus()}>
                <DispatchObserver />
                <MastersObserver />
                <SelectedObserver />
                <CommandsObserver />
                <HistoryObserver />
            </GameSessionProvider>
        );

        const initialDispatch = latestDispatch;
        const initialMasters = latestMasters;

        expect(dispatchRenderCount).toBe(1);
        expect(mastersRenderCount).toBe(1);
        expect(selectedRenderCount).toBe(1);
        expect(commandsRenderCount).toBe(1);
        expect(historyRenderCount).toBe(1);

        // タイル選択：SelectedObserver のみ再レンダリングされる
        act(() => {
            latestDispatch?.selectTile({ x: 0, y: 0 });
        });

        expect(dispatchRenderCount).toBe(1);
        expect(mastersRenderCount).toBe(1);
        expect(selectedRenderCount).toBe(2);
        expect(commandsRenderCount).toBe(1);
        expect(historyRenderCount).toBe(1);

        // コマンド追加：CommandsObserver と HistoryObserver のみ再レンダリングされる
        act(() => {
            latestDispatch?.addCommand(createTestCommand('cmd-1'));
        });

        expect(dispatchRenderCount).toBe(1);
        expect(mastersRenderCount).toBe(1);
        expect(selectedRenderCount).toBe(2);
        expect(commandsRenderCount).toBe(2);
        expect(historyRenderCount).toBe(2);
        expect(latestDispatch).toBe(initialDispatch);
        expect(latestMasters).toBe(initialMasters);
    });

    it('useGameSessionDispatch().saveCommands() が最新の commands を送信する', async () => {
        const onSaveCommands = vi.fn<(commands: ReservationCommand[]) => Promise<void>>(() => Promise.resolve());
        const wrapper = ({ children }: { children: ReactNode }) => (
            <GameSessionProvider
                initialSector={createTestSector()}
                initialSectorStatus={createTestStatus()}
                onSaveCommands={onSaveCommands}
            >
                {children}
            </GameSessionProvider>
        );

        const { result } = renderHook(
            () => ({
                dispatch: useGameSessionDispatch(),
                history: useGameSessionHistoryStatus(),
            }),
            { wrapper }
        );

        const cmd = createTestCommand('cmd-ref');
        act(() => {
            result.current.dispatch.addCommand(cmd);
        });
        expect(result.current.history.isDirty).toBe(true);

        await act(async () => {
            await result.current.dispatch.saveCommands();
        });

        expect(onSaveCommands).toHaveBeenCalledWith([cmd]);
        expect(result.current.history.isDirty).toBe(false);
    });
});
