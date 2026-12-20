import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import type { SectorLogItem, TurnLogGroup } from '../types';
import { LogTimelineView } from './LogTimelineView';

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

describe('LogTimelineView', () => {
    it('renders turn headings, bullet prefixes, and (秘) prefix only for secret logs', () => {
        const turnGroups: TurnLogGroup[] = [
            {
                globalTurn: 15,
                logs: [
                    createLog(2, 15, 2, 'Nepthune島で7200トンの食料が生産されました。', 'secret'),
                    createLog(1, 15, 1, 'Nepthune島(5, 5)で埋め立てを実行しました。', 'public'),
                ],
            },
            {
                globalTurn: 14,
                logs: [createLog(3, 14, 1, 'Nepthune島で資金収入がありました。', 'public')],
            },
        ];

        render(<LogTimelineView turnGroups={turnGroups} />);

        expect(screen.getByText('【ターン15】')).toBeInTheDocument();
        expect(screen.getByText('【ターン14】')).toBeInTheDocument();
        expect(screen.getByText('- Nepthune島(5, 5)で埋め立てを実行しました。')).toBeInTheDocument();
        expect(screen.getByText('- (秘) Nepthune島で7200トンの食料が生産されました。')).toBeInTheDocument();
        expect(screen.getByText('- Nepthune島で資金収入がありました。')).toBeInTheDocument();

        const turn15Header = screen.getByTestId('timeline-turn-15');
        const log1 = screen.getByTestId('timeline-log-1');
        const log2 = screen.getByTestId('timeline-log-2');
        expect(turn15Header.compareDocumentPosition(log2) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
        expect(log2.compareDocumentPosition(log1) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    it('virtualizes large log lists and renders different rows after scrolling', () => {
        const logs = Array.from({ length: 300 }, (_, i) => createLog(i + 1, 15, i + 1, `ログエントリ ${i + 1}`));
        const turnGroups: TurnLogGroup[] = [{ globalTurn: 15, logs }];

        render(<LogTimelineView turnGroups={turnGroups} />);

        const renderedLogs = screen.getAllByTestId(/^timeline-log-/);
        expect(renderedLogs.length).toBeLessThan(40);
        expect(screen.getByText('- ログエントリ 1')).toBeInTheDocument();
        expect(screen.queryByText('- ログエントリ 250')).not.toBeInTheDocument();

        const scrollContainer = screen.getByTestId('log-timeline-view');
        Object.defineProperty(scrollContainer, 'scrollTop', {
            configurable: true,
            writable: true,
            value: 3000,
        });
        fireEvent.scroll(scrollContainer);

        expect(screen.queryByText('- ログエントリ 1')).not.toBeInTheDocument();
        const afterScrollLogs = screen.getAllByTestId(/^timeline-log-/);
        expect(afterScrollLogs.length).toBeLessThan(40);
    });

    it('renders footer content below the virtualized area', () => {
        const turnGroups: TurnLogGroup[] = [
            {
                globalTurn: 15,
                logs: [createLog(1, 15, 1, 'テストログ')],
            },
        ];

        render(<LogTimelineView turnGroups={turnGroups} footer={<div data-testid="custom-footer">footer</div>} />);

        expect(screen.getByTestId('custom-footer')).toBeInTheDocument();
    });
});
