import { render, screen, fireEvent, act } from '@testing-library/react';
import type { PeriodState } from '@/shared/period-types';
import { HeaderStatusBar } from './HeaderStatusBar';
import type { SectorStatus } from '../types';

const status: SectorStatus = {
    rank: 3,
    population: 1000,
    funds: 2000,
    food: 300,
    area: 10,
    farm: 5,
    factory: 6,
    mine: 7,
    unemployed: 2,
};

const periodState: PeriodState = {
    realmId: 8520,
    periodNo: 1,
    globalTurn: 5,
    nextTurnAt: '2026-11-23T12:45:12.000Z',
};

describe('HeaderStatusBar', () => {
    beforeEach(() => {
        sessionStorage.clear();
        vi.useFakeTimers();
        vi.setSystemTime(new Date('2026-11-23T12:00:00.000Z'));
    });

    afterEach(() => {
        vi.useRealTimers();
    });

    it('Turn/残り時間/順位/人口/資金/食料を表示', () => {
        render(<HeaderStatusBar status={status} periodState={periodState} />);
        expect(screen.getByText('Turn 5 (0:45:12)')).toBeInTheDocument();
        expect(screen.getByText(/3位/)).toBeInTheDocument();
    });

    it('1秒ごとに残り時間をリアルタイム更新し、0:00:00 未満にならない', () => {
        const shortPeriod: PeriodState = {
            realmId: 8520,
            periodNo: 1,
            globalTurn: 5,
            nextTurnAt: '2026-11-23T12:00:02.000Z',
        };
        render(<HeaderStatusBar status={status} periodState={shortPeriod} />);
        expect(screen.getByText('Turn 5 (0:00:02)')).toBeInTheDocument();

        act(() => {
            vi.advanceTimersByTime(1000);
        });
        expect(screen.getByText('Turn 5 (0:00:01)')).toBeInTheDocument();

        act(() => {
            vi.advanceTimersByTime(3000);
        });
        expect(screen.getByText('Turn 5 (0:00:00)')).toBeInTheDocument();
    });

    it('クリックで展開/折りたたみ', () => {
        render(<HeaderStatusBar status={status} periodState={periodState} />);
        const box = screen.getByRole('button');
        fireEvent.click(box);
        expect(box.getAttribute('aria-expanded')).toBe('true');
    });

    it('Enter/Space でトグル', () => {
        render(<HeaderStatusBar status={status} periodState={periodState} />);
        const box = screen.getByRole('button');
        fireEvent.keyDown(box, { key: 'Enter' });
        expect(box.getAttribute('aria-expanded')).toBe('true');
        fireEvent.keyDown(box, { key: ' ' });
        expect(box.getAttribute('aria-expanded')).toBe('false');
    });

    it('sessionStorage 復帰', () => {
        sessionStorage.setItem('header-status-bar:expanded', 'true');
        render(<HeaderStatusBar status={status} periodState={periodState} />);
        const box = screen.getByRole('button');
        expect(box.getAttribute('aria-expanded')).toBe('true');
    });

    it('カウントダウン更新時に Date.parse を毎秒再実行しない', () => {
        const parseSpy = vi.spyOn(Date, 'parse');
        render(<HeaderStatusBar status={status} periodState={periodState} />);
        expect(parseSpy).toHaveBeenCalledTimes(1);

        act(() => {
            vi.advanceTimersByTime(3000);
        });
        expect(parseSpy).toHaveBeenCalledTimes(1);
        expect(screen.getByText('Turn 5 (0:45:09)')).toBeInTheDocument();
        parseSpy.mockRestore();
    });

    it('onDebugAdvanceTurn 未指定時は +1 Turn ボタンを表示しない', () => {
        render(<HeaderStatusBar status={status} periodState={periodState} />);
        expect(screen.queryByRole('button', { name: '+1 Turn' })).toBeNull();
    });

    it('onDebugAdvanceTurn 指定時は +1 Turn ボタンを表示し、クリックで折りたたみと干渉せず実行する', () => {
        const onDebugAdvanceTurn = vi.fn<() => Promise<void>>(() => Promise.resolve());
        render(<HeaderStatusBar status={status} periodState={periodState} onDebugAdvanceTurn={onDebugAdvanceTurn} />);

        const debugButton = screen.getByRole('button', { name: '+1 Turn' });
        const statusBox = screen.getByRole('button', { name: '詳細を開く' });
        expect(statusBox.getAttribute('aria-expanded')).toBe('false');

        fireEvent.click(debugButton);

        expect(onDebugAdvanceTurn).toHaveBeenCalledTimes(1);
        expect(statusBox.getAttribute('aria-expanded')).toBe('false');
    });

    it('isDebugAdvancingTurn が true のときは +1 Turn ボタンを無効化する', () => {
        const onDebugAdvanceTurn = vi.fn<() => Promise<void>>(() => Promise.resolve());
        render(
            <HeaderStatusBar
                status={status}
                periodState={periodState}
                onDebugAdvanceTurn={onDebugAdvanceTurn}
                isDebugAdvancingTurn={true}
            />
        );

        const debugButton = screen.getByRole('button', { name: '+1 Turn' });
        expect(debugButton).toBeDisabled();
        fireEvent.click(debugButton);
        expect(onDebugAdvanceTurn).not.toHaveBeenCalled();
    });

    it('isDirty が true のときは確認ダイアログでキャンセルすると実行せず、OK すると実行する', () => {
        const onDebugAdvanceTurn = vi.fn<() => Promise<void>>(() => Promise.resolve());
        const confirmSpy = vi.spyOn(window, 'confirm');

        render(
            <HeaderStatusBar
                status={status}
                periodState={periodState}
                onDebugAdvanceTurn={onDebugAdvanceTurn}
                isDirty={true}
            />
        );

        const debugButton = screen.getByRole('button', { name: '+1 Turn' });

        confirmSpy.mockReturnValueOnce(false);
        fireEvent.click(debugButton);
        expect(confirmSpy).toHaveBeenCalledWith('未保存のコマンド予約があります。破棄してターンを進めますか？');
        expect(onDebugAdvanceTurn).not.toHaveBeenCalled();

        confirmSpy.mockReturnValueOnce(true);
        fireEvent.click(debugButton);
        expect(confirmSpy).toHaveBeenCalledTimes(2);
        expect(onDebugAdvanceTurn).toHaveBeenCalledTimes(1);

        confirmSpy.mockRestore();
    });

    it('onDebugReset 未指定時は Reset ボタンを表示しない', () => {
        render(<HeaderStatusBar status={status} periodState={periodState} />);
        expect(screen.queryByRole('button', { name: 'Reset' })).toBeNull();
    });

    it('onDebugReset 指定時は Reset ボタンを表示し、確認ダイアログ OK で折りたたみと干渉せず実行する', () => {
        const onDebugReset = vi.fn<() => Promise<void>>(() => Promise.resolve());
        const confirmSpy = vi.spyOn(window, 'confirm');

        render(<HeaderStatusBar status={status} periodState={periodState} onDebugReset={onDebugReset} />);

        const resetButton = screen.getByRole('button', { name: 'Reset' });
        const statusBox = screen.getByRole('button', { name: '詳細を開く' });

        confirmSpy.mockReturnValueOnce(false);
        fireEvent.click(resetButton);
        expect(confirmSpy).toHaveBeenCalledWith('島とターンを初期状態へリセットしますか？');
        expect(onDebugReset).not.toHaveBeenCalled();
        expect(statusBox.getAttribute('aria-expanded')).toBe('false');

        confirmSpy.mockReturnValueOnce(true);
        fireEvent.click(resetButton);
        expect(onDebugReset).toHaveBeenCalledTimes(1);
        expect(statusBox.getAttribute('aria-expanded')).toBe('false');

        confirmSpy.mockRestore();
    });

    it('isDebugResetting が true のときは +1 Turn と Reset ボタンの両方を無効化する', () => {
        const onDebugAdvanceTurn = vi.fn<() => Promise<void>>(() => Promise.resolve());
        const onDebugReset = vi.fn<() => Promise<void>>(() => Promise.resolve());

        render(
            <HeaderStatusBar
                status={status}
                periodState={periodState}
                onDebugAdvanceTurn={onDebugAdvanceTurn}
                onDebugReset={onDebugReset}
                isDebugResetting={true}
            />
        );

        const advanceButton = screen.getByRole('button', { name: '+1 Turn' });
        const resetButton = screen.getByRole('button', { name: 'Reset' });
        expect(advanceButton).toBeDisabled();
        expect(resetButton).toBeDisabled();

        fireEvent.click(advanceButton);
        fireEvent.click(resetButton);
        expect(onDebugAdvanceTurn).not.toHaveBeenCalled();
        expect(onDebugReset).not.toHaveBeenCalled();
    });
});
