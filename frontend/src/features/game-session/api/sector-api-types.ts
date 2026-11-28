import type { SectorData } from '@/shared/terrain-types';
import type { IslandStatus } from '../../sector-status/types';
import type { ReservationCommand } from '../../command-reservation/types';

export type PeriodStateResponse = {
    realmId: number;
    periodNo: number;
    globalTurn: number;
    nextTurnAt: string;
};

export type SectorStatusApi = Omit<IslandStatus, 'turn' | 'timeToNextTurn'>;

export type SectorOverviewResponse = {
    sectorId: number;
    status: SectorStatusApi;
    commands: ReservationCommand[];
};

export type SectorMapResponse = SectorData;

export type SaveCommandsResponse = {
    commands: ReservationCommand[];
};
