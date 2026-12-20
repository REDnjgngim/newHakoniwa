import type { SectorLogItem, TurnLogGroup } from './types';

function compareSectorLogs(a: SectorLogItem, b: SectorLogItem): number {
    if (a.globalTurn !== b.globalTurn) {
        return b.globalTurn - a.globalTurn;
    }
    if (a.seq !== b.seq) {
        return a.seq - b.seq;
    }
    return a.id - b.id;
}

function compareWithinTurn(a: SectorLogItem, b: SectorLogItem): number {
    if (a.seq !== b.seq) {
        return a.seq - b.seq;
    }
    return a.id - b.id;
}

/**
 * ログ配列をターン降順にグループ化し、各ターン内は seq 昇順（同値は id 昇順）に並べる。
 */
export function groupLogsByTurn(logs: readonly SectorLogItem[]): TurnLogGroup[] {
    const grouped = new Map<number, SectorLogItem[]>();
    for (const item of logs) {
        const list = grouped.get(item.globalTurn);
        if (list !== undefined) {
            list.push(item);
        } else {
            grouped.set(item.globalTurn, [item]);
        }
    }

    return Array.from(grouped.entries())
        .sort(([turnA], [turnB]) => turnB - turnA)
        .map(([globalTurn, turnLogs]) => ({
            globalTurn,
            logs: [...turnLogs].sort(compareWithinTurn),
        }));
}

/**
 * 増分ログ取得（afterTurn / afterSeq）で指定する最新カーソル。
 */
export type SectorLogCursor = {
    afterTurn: number;
    afterSeq: number;
};

/**
 * ログ配列全体から (globalTurn, seq) の辞書順最大値を返す。
 * 配列は globalTurn DESC, seq ASC で並ぶため先頭要素の seq は最小値である点に注意し、全件走査する。
 */
export function getLatestLogCursor(logs: readonly SectorLogItem[]): SectorLogCursor | null {
    if (logs.length === 0) {
        return null;
    }
    let maxTurn = logs[0].globalTurn;
    let maxSeq = logs[0].seq;
    for (let i = 1; i < logs.length; i += 1) {
        const item = logs[i];
        if (item.globalTurn > maxTurn || (item.globalTurn === maxTurn && item.seq > maxSeq)) {
            maxTurn = item.globalTurn;
            maxSeq = item.seq;
        }
    }
    return { afterTurn: maxTurn, afterSeq: maxSeq };
}

/**
 * 既存ログと新規ログを id で重複排除（incoming 優先）し、ターン降順・seq 昇順・id 昇順で返す。
 */
export function mergeLogsById(existing: readonly SectorLogItem[], incoming: readonly SectorLogItem[]): SectorLogItem[] {
    const byId = new Map<number, SectorLogItem>();
    for (const item of existing) {
        byId.set(item.id, item);
    }
    for (const item of incoming) {
        byId.set(item.id, item);
    }
    return Array.from(byId.values()).sort(compareSectorLogs);
}
