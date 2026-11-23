export type PeriodState = {
    realmId: number;
    periodNo: number;
    globalTurn: number;
    /** 次回ターン更新時刻（ISO 8601 形式） */
    nextTurnAt: string;
};
