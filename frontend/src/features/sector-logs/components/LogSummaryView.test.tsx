import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { LogSummaryView, type TurnSummaryEntry } from './LogSummaryView';

const sampleTurnSummaries: TurnSummaryEntry[] = [
    {
        globalTurn: 15,
        sections: [
            {
                id: 'income',
                title: '【収益情報】',
                groups: [
                    {
                        id: 'food',
                        label: '食料',
                        valueText: '+5,800トン',
                        tone: 'positive',
                        detailLines: [
                            { id: 'food-prod', label: '農場', text: '生産', valueText: '+7,200トン', tone: 'positive' },
                            { id: 'food-cons', label: '人口', text: '消費', valueText: '-1,400トン', tone: 'negative' },
                        ],
                    },
                    {
                        id: 'funds',
                        label: '資金',
                        valueText: '-120億円',
                        tone: 'negative',
                        detailLines: [
                            {
                                id: 'funds-cmd',
                                label: 'コマンド',
                                text: '埋め立て',
                                valueText: '-300億円',
                                tone: 'negative',
                            },
                        ],
                    },
                ],
            },
            {
                id: 'commands',
                title: '【コマンド実行内容】',
                groups: [
                    {
                        id: 'skipped',
                        label: 'コマンド未実行',
                        valueText: '1件',
                        tone: 'muted',
                        detailLines: [{ id: 'skip-1', text: '採掘場整備(9, 4): 資金不足' }],
                    },
                ],
            },
        ],
    },
    {
        globalTurn: 14,
        sections: [
            {
                id: 'income',
                title: '【収益情報】',
                groups: [
                    {
                        id: 'food',
                        label: '食料',
                        valueText: '0トン',
                        tone: 'default',
                        detailLines: [{ id: 'food-zero', text: '変動なし' }],
                    },
                ],
            },
        ],
    },
];

describe('LogSummaryView', () => {
    it('renders multiple turns with all accordions collapsed by default and shows truncation hint', () => {
        render(<LogSummaryView turnSummaries={sampleTurnSummaries} />);

        expect(screen.getByText('【ターン15】')).toBeInTheDocument();
        expect(screen.getByText('【ターン14】')).toBeInTheDocument();
        expect(screen.getAllByText('【収益情報】')).toHaveLength(2);
        expect(screen.getByText('【コマンド実行内容】')).toBeInTheDocument();

        const buttons = screen.getAllByRole('button');
        expect(buttons).toHaveLength(4);
        for (const button of buttons) {
            expect(button).toHaveAttribute('aria-expanded', 'false');
        }

        // 折りたたみ時は省略ヒント(...)が表示され、詳細行は非表示
        expect(screen.getAllByText('...')).toHaveLength(4);
        expect(screen.queryByText('+7,200トン')).not.toBeInTheDocument();
        expect(screen.queryByText('採掘場整備(9, 4): 資金不足')).not.toBeInTheDocument();
    });

    it('expands and collapses individual accordion groups independently per turn', () => {
        render(<LogSummaryView turnSummaries={sampleTurnSummaries} />);

        const foodButtons = screen.getAllByRole('button', { name: /食料/ });
        expect(foodButtons).toHaveLength(2);

        fireEvent.click(foodButtons[0]);

        expect(foodButtons[0]).toHaveAttribute('aria-expanded', 'true');
        expect(foodButtons[1]).toHaveAttribute('aria-expanded', 'false');
        expect(screen.getByText('+7,200トン')).toBeInTheDocument();
        expect(screen.getByText('-1,400トン')).toBeInTheDocument();
        expect(screen.queryByText('変動なし')).not.toBeInTheDocument();

        fireEvent.click(foodButtons[0]);

        expect(foodButtons[0]).toHaveAttribute('aria-expanded', 'false');
        expect(screen.queryByText('+7,200トン')).not.toBeInTheDocument();
    });

    it('applies tone classes paired with text values', () => {
        render(<LogSummaryView turnSummaries={sampleTurnSummaries} />);

        expect(screen.getByText('+5,800トン')).toHaveClass('text-emerald-300', 'tabular-nums');
        expect(screen.getByText('-120億円')).toHaveClass('text-rose-300', 'tabular-nums');
        expect(screen.getByText('1件')).toHaveClass('text-slate-400', 'tabular-nums');
        expect(screen.getByText('0トン')).toHaveClass('text-slate-100', 'tabular-nums');
    });

    it('shows fallback text when a turn has no sections', () => {
        render(<LogSummaryView turnSummaries={[{ globalTurn: 10, sections: [] }]} />);

        expect(screen.getByText('【ターン10】')).toBeInTheDocument();
        expect(screen.getByText('このターンのサマリー項目はありません')).toBeInTheDocument();
    });
});
