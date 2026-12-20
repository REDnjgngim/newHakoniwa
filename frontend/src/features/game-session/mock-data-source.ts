import { CLASSIC_COMMANDS, CLASSIC_TERRAINS } from '@/realms/classic';
import { sectorTerrain } from '../map/mocks/sector-terrain';
import { mockPeriodState, mockSectorStatus } from '../sector-status/mocks/sector-status';
import { mockReservationCommands, mockSectors } from '../command-reservation/mocks/command-reservation';
import { loadMockSectorLogs } from '../sector-logs';
import type { SessionDataSource } from './types';

export const mockDataSource: SessionDataSource = {
    async load() {
        return {
            sectorTerrain,
            sectorStatus: mockSectorStatus,
            periodState: mockPeriodState,
            commands: mockReservationCommands,
            sectorOptions: mockSectors.map((sector) => ({
                value: sector.name,
                label: sector.name,
            })),
            commandDefinitions: CLASSIC_COMMANDS,
            terrainDefinitions: [...CLASSIC_TERRAINS],
        };
    },
    async saveCommands() {
        // モックモードではメモリ上の状態のみ更新し、永続化は行わない
    },
    async loadLogs(query) {
        return loadMockSectorLogs(query);
    },
};
