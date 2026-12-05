import { formatRemainingTime } from './period-countdown';

describe('formatRemainingTime', () => {
    const baseMs = Date.parse('2026-11-23T12:00:00.000Z');

    it('残り時間を H:MM:SS 形式でフォーマットする', () => {
        const nextTurnAt = '2026-11-23T12:45:12.000Z';
        expect(formatRemainingTime(nextTurnAt, baseMs)).toBe('0:45:12');
    });

    it('10時間以上の場合は2桁以上の時間表示になる', () => {
        const nextTurnAt = '2026-11-24T00:03:05.000Z';
        expect(formatRemainingTime(nextTurnAt, baseMs)).toBe('12:03:05');
    });

    it('ちょうど0秒の場合は 0:00:00 を返す', () => {
        expect(formatRemainingTime('2026-11-23T12:00:00.000Z', baseMs)).toBe('0:00:00');
    });

    it('過去時刻の場合はマイナスにならず 0:00:00 にクランプする', () => {
        expect(formatRemainingTime('2026-11-23T11:59:00.000Z', baseMs)).toBe('0:00:00');
    });

    it('1秒未満の端数は切り捨てる', () => {
        expect(formatRemainingTime('2026-11-23T12:00:05.999Z', baseMs)).toBe('0:00:05');
    });

    it('不正な日時文字列の場合は 0:00:00 を返す', () => {
        expect(formatRemainingTime('invalid-date', baseMs)).toBe('0:00:00');
    });
});
