/**
 * 次回更新時刻から現在時刻までの残り時間を H:MM:SS 形式で返す。
 * 過去時刻や不正な日時文字列の場合は 0:00:00 を返す。
 */
export function formatRemainingTime(nextTurnAt: string, nowMs: number = Date.now()): string {
    const targetMs = Date.parse(nextTurnAt);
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
