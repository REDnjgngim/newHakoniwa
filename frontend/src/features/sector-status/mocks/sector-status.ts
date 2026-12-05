import { CLASSIC_DEFAULT_PERIOD_NO, CLASSIC_REALM_ID } from '@/realms/classic';
import type { PeriodState } from '@/shared/period-types';
import type { SectorStatus } from '../types';

// ============================================================================
// ヘッダー情報表示領域の開発・プレビュー用モックデータ。
// issue-004 の仕様書に記載されたサンプル数値を網羅する。
// ============================================================================

export const mockPeriodState: PeriodState = {
    realmId: CLASSIC_REALM_ID,
    periodNo: CLASSIC_DEFAULT_PERIOD_NO,
    globalTurn: 12345,
    nextTurnAt: new Date(Date.now() + 60 * 60 * 1000).toISOString(),
};

export const mockSectorStatus: SectorStatus = {
    name: 'Nepthune島',
    rank: 1,
    population: 90000,
    funds: 9999,
    food: 999900,
    area: 8800,
    farm: 100000,
    factory: 0,
    mine: 2000000,
    unemployed: 0,
};
