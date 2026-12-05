import { useEffect, useMemo, useState } from 'react';

type PeriodCountdownBadgeProps = {
    nextTurnAt: string;
};

function formatRemainingFromTargetMs(targetMs: number, nowMs: number): string {
    if (!Number.isFinite(targetMs)) {
        return '0:00:00';
    }
    const totalSeconds = Math.max(0, Math.floor((targetMs - nowMs) / 1000));
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    const mm = String(minutes).padStart(2, '0');
    const ss = String(seconds).padStart(2, '0');
    return `${hours}:${mm}:${ss}`;
}

export function PeriodCountdownBadge({ nextTurnAt }: PeriodCountdownBadgeProps) {
    const targetMs = useMemo(() => Date.parse(nextTurnAt), [nextTurnAt]);
    const [nowMs, setNowMs] = useState(() => Date.now());

    useEffect(() => {
        const timerId = setInterval(() => {
            setNowMs(Date.now());
        }, 1000);
        return () => clearInterval(timerId);
    }, []);

    return <>{formatRemainingFromTargetMs(targetMs, nowMs)}</>;
}
