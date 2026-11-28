import type { SectorData } from '@/shared/terrain-types';
import type { SectorStatus } from '../../sector-status/types';
import type { ReservationCommand } from '../../command-reservation/types';

export type PeriodStateResponse = {
    realmId: number;
    periodNo: number;
    globalTurn: number;
    nextTurnAt: string;
};

export type SectorStatusApi = SectorStatus;

export type SectorOverviewResponse = {
    sectorId: number;
    status: SectorStatusApi;
    commands: ReservationCommand[];
};

export type SectorMapResponse = SectorData;

export type SaveCommandsResponse = {
    commands: ReservationCommand[];
};
