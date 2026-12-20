import { useCallback, useState, type ReactNode } from 'react';
import type { LogSummarySection, LogSummaryTone } from '../types';

export type TurnSummaryEntry = {
    globalTurn: number;
    sections: readonly LogSummarySection[];
};

export type LogSummaryViewProps = {
    turnSummaries: readonly TurnSummaryEntry[];
    scrollContainerRef?: (element: HTMLDivElement | null) => void;
    footer?: ReactNode;
};

const TONE_CLASS_MAP: Record<LogSummaryTone, string> = {
    default: 'text-slate-100',
    positive: 'text-emerald-300',
    negative: 'text-rose-300',
    muted: 'text-slate-400',
};

function getToneClass(tone: LogSummaryTone | undefined): string {
    return TONE_CLASS_MAP[tone ?? 'default'];
}

/**
 * ターン別の分析モード（サマリー）表示。全アコーディオンは初期状態で折りたたまれている。
 */
export function LogSummaryView({ turnSummaries, scrollContainerRef, footer }: LogSummaryViewProps) {
    const [expandedKeys, setExpandedKeys] = useState<Set<string>>(() => new Set());

    const handleToggle = useCallback((key: string) => {
        setExpandedKeys((prev) => {
            const next = new Set(prev);
            if (next.has(key)) {
                next.delete(key);
            } else {
                next.add(key);
            }
            return next;
        });
    }, []);

    return (
        <div
            ref={scrollContainerRef}
            data-testid="log-summary-view"
            className="min-h-0 flex-1 overflow-y-auto px-3 py-2"
        >
            <div className="space-y-4">
                {turnSummaries.map((entry) => (
                    <section
                        key={entry.globalTurn}
                        data-testid={`summary-turn-${entry.globalTurn}`}
                        className="space-y-2"
                    >
                        <h3 className="border-b border-slate-700/70 pb-1 text-xs font-semibold text-sky-300">
                            【ターン{entry.globalTurn}】
                        </h3>

                        {entry.sections.length === 0 ? (
                            <p className="py-1 text-xs text-slate-400">このターンのサマリー項目はありません</p>
                        ) : (
                            entry.sections.map((section) => (
                                <div key={`${entry.globalTurn}:${section.id}`} className="space-y-1">
                                    <h4 className="text-xs font-semibold text-slate-200">{section.title}</h4>
                                    <ul className="space-y-0.5">
                                        {section.groups.map((group) => {
                                            const groupKey = `${entry.globalTurn}:${section.id}:${group.id}`;
                                            const isExpanded = expandedKeys.has(groupKey);
                                            const hasDetails = group.detailLines.length > 0;

                                            return (
                                                <li key={groupKey}>
                                                    <button
                                                        type="button"
                                                        aria-expanded={isExpanded}
                                                        onClick={() => handleToggle(groupKey)}
                                                        className="flex w-full cursor-pointer items-baseline gap-1.5 rounded px-1.5 py-1 text-left text-xs transition-colors hover:bg-slate-800/70 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-sky-400"
                                                    >
                                                        <span
                                                            aria-hidden="true"
                                                            className="w-3 shrink-0 text-slate-400"
                                                        >
                                                            {isExpanded ? '▾' : '▸'}
                                                        </span>
                                                        <span className="font-medium text-slate-100">
                                                            {group.label}
                                                        </span>
                                                        <span className={`tabular-nums ${getToneClass(group.tone)}`}>
                                                            {group.valueText}
                                                        </span>
                                                        {!isExpanded && hasDetails && (
                                                            <span aria-hidden="true" className="text-slate-500">
                                                                ...
                                                            </span>
                                                        )}
                                                    </button>

                                                    {isExpanded && hasDetails && (
                                                        <ul className="mt-0.5 mb-1.5 space-y-0.5 pl-6 text-xs text-slate-300">
                                                            {group.detailLines.map((line) => (
                                                                <li
                                                                    key={line.id}
                                                                    className="flex items-baseline justify-between gap-2 py-0.5"
                                                                >
                                                                    <span className="min-w-0 wrap-break-word">
                                                                        {line.label && (
                                                                            <span className="text-slate-400">
                                                                                {line.label}:{' '}
                                                                            </span>
                                                                        )}
                                                                        <span>{line.text}</span>
                                                                    </span>
                                                                    {line.valueText && (
                                                                        <span
                                                                            className={`shrink-0 tabular-nums ${getToneClass(line.tone)}`}
                                                                        >
                                                                            {line.valueText}
                                                                        </span>
                                                                    )}
                                                                </li>
                                                            ))}
                                                        </ul>
                                                    )}
                                                </li>
                                            );
                                        })}
                                    </ul>
                                </div>
                            ))
                        )}
                    </section>
                ))}
            </div>
            {footer}
        </div>
    );
}
