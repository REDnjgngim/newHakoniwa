import type { LogViewMode } from '../types';

export type LogViewModeToggleButtonProps = {
    mode: LogViewMode;
    onToggle: () => void;
};

/**
 * 分析モード（サマリー）と通常ログ（時系列）を切り替えるフローティングボタン。
 */
export function LogViewModeToggleButton({ mode, onToggle }: LogViewModeToggleButtonProps) {
    const label = mode === 'summary' ? '通常ログ表示に切り替え' : '分析モード表示に切り替え';

    return (
        <button
            type="button"
            data-testid="log-view-mode-toggle"
            aria-label={label}
            title={label}
            onClick={onToggle}
            className="absolute right-3 bottom-3 z-10 flex size-11 cursor-pointer items-center justify-center rounded-full bg-white text-slate-900 shadow-lg transition-colors hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
        >
            <svg
                aria-hidden="true"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="size-5"
            >
                <path d="M7 16l-4-4 4-4" />
                <path d="M3 12h14" />
                <path d="M17 8l4 4-4 4" />
                <path d="M21 12H7" />
            </svg>
        </button>
    );
}
