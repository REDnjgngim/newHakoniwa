import type { PeriodState } from '@/shared/period-types';

export type SectorStatus = {
    // セクター名（所属国名）
    name?: string;
    // 常時表示情報
    rank: number;
    population: number; // 人口（人）
    funds: number; // 資金（億円）
    food: number; // 食料（トン）

    // 展開時詳細情報
    area: number; // 面積（Hex）
    farm: number; // 農場規模（人）
    factory: number; // 工場規模（人）
    mine: number; // 採掘場規模（人）
    unemployed: number; // 失業人数（人）
};

export type HeaderStatusBarProps = {
    status: SectorStatus;
    periodState: PeriodState;
    onDebugAdvanceTurn?: () => Promise<void>;
    onDebugReset?: () => Promise<void>;
    isDirty?: boolean;
    isDebugAdvancingTurn?: boolean;
    isDebugResetting?: boolean;
    className?: string;
};
