import { memo, useCallback, useMemo, type ReactNode } from 'react';
import { useVirtualList } from '../hooks/use-virtual-list';
import type { SectorLogItem, TurnLogGroup } from '../types';

export type LogTimelineViewProps = {
    turnGroups: readonly TurnLogGroup[];
    scrollContainerRef?: (element: HTMLDivElement | null) => void;
    footer?: ReactNode;
};

type TimelineRow =
    | {
          kind: 'turn-header';
          key: string;
          globalTurn: number;
      }
    | {
          kind: 'log';
          key: string;
          item: SectorLogItem;
      };

const TURN_HEADER_ESTIMATED_HEIGHT = 32;
const LOG_LINE_HEIGHT = 20;
const LOG_CHARS_PER_LINE = 26;
const LOG_VERTICAL_PADDING = 4;

type TimelineVirtualRowProps = {
    row: TimelineRow;
    offsetTop: number;
    measureItem: (key: string | number, element: HTMLElement | null) => void;
};

const TimelineVirtualRow = memo(function TimelineVirtualRow({ row, offsetTop, measureItem }: TimelineVirtualRowProps) {
    const handleRef = useCallback(
        (element: HTMLDivElement | null) => {
            measureItem(row.key, element);
        },
        [measureItem, row.key]
    );

    return (
        <div
            ref={handleRef}
            data-testid={row.kind === 'turn-header' ? `timeline-turn-${row.globalTurn}` : `timeline-log-${row.item.id}`}
            className="absolute inset-x-0 top-0"
            style={{ transform: `translateY(${offsetTop}px)` }}
        >
            {row.kind === 'turn-header' ? (
                <h3 className="pt-2 pb-1 text-xs font-semibold text-sky-300">【ターン{row.globalTurn}】</h3>
            ) : (
                <p className="py-0.5 text-xs/5 wrap-break-word text-slate-200">
                    - {row.item.visibility === 'secret' ? '(秘) ' : ''}
                    {row.item.text}
                </p>
            )}
        </div>
    );
});

/**
 * 1行1ログのフラットな通常ログ表示。仮想スクロールで大量ログに対応する。
 */
export function LogTimelineView({ turnGroups, scrollContainerRef, footer }: LogTimelineViewProps) {
    const rows = useMemo<TimelineRow[]>(() => {
        const result: TimelineRow[] = [];
        for (const group of turnGroups) {
            result.push({
                kind: 'turn-header',
                key: `turn-${group.globalTurn}`,
                globalTurn: group.globalTurn,
            });
            for (const item of group.logs) {
                result.push({
                    kind: 'log',
                    key: `log-${item.id}`,
                    item,
                });
            }
        }
        return result;
    }, [turnGroups]);

    const getItemKey = useCallback((index: number) => rows[index]?.key ?? index, [rows]);

    const estimateItemHeight = useCallback(
        (index: number) => {
            const row = rows[index];
            if (!row) {
                return LOG_LINE_HEIGHT;
            }
            if (row.kind === 'turn-header') {
                return TURN_HEADER_ESTIMATED_HEIGHT;
            }
            const prefixLength = row.item.visibility === 'secret' ? 6 : 2;
            const totalChars = row.item.text.length + prefixLength;
            const estimatedLines = Math.max(1, Math.ceil(totalChars / LOG_CHARS_PER_LINE));
            return estimatedLines * LOG_LINE_HEIGHT + LOG_VERTICAL_PADDING;
        },
        [rows]
    );

    const { scrollRef, totalHeight, virtualItems, measureItem, handleScroll } = useVirtualList({
        itemCount: rows.length,
        getItemKey,
        estimateItemHeight,
    });

    const mergedScrollRef = useCallback(
        (element: HTMLDivElement | null) => {
            scrollRef(element);
            scrollContainerRef?.(element);
        },
        [scrollContainerRef, scrollRef]
    );

    return (
        <div
            ref={mergedScrollRef}
            data-testid="log-timeline-view"
            onScroll={handleScroll}
            className="min-h-0 flex-1 overflow-y-auto px-3 py-2"
        >
            <div data-testid="log-timeline-inner" className="relative w-full" style={{ height: totalHeight }}>
                {virtualItems.map((vItem) => {
                    const row = rows[vItem.index];
                    if (!row) {
                        return null;
                    }
                    return (
                        <TimelineVirtualRow
                            key={vItem.key}
                            row={row}
                            offsetTop={vItem.offsetTop}
                            measureItem={measureItem}
                        />
                    );
                })}
            </div>
            {footer}
        </div>
    );
}
