import {
    CLASSIC_DEFAULT_PERIOD_NO,
    CLASSIC_DEFAULT_SECTOR_ID,
    CLASSIC_REALM_ID,
    mergeCommandMasters,
    mergeTerrainMasters,
} from '@/realms/classic';
import { fetchRealmMasters } from '@/shared/api/masters-api';
import { debugAdvancePeriodTurn, debugResetPeriod, fetchPeriodState } from '@/shared/api/period-api';
import { fetchSectorMap } from '../map/api/sector-map-api';
import { fetchSectorOverview } from '../sector-status/api/sector-overview-api';
import { saveSectorCommands } from '../command-reservation/api/command-reservation-api';
import { mockSectors } from '../command-reservation/mocks/command-reservation';
import type { SectorSearchOption } from '../command-reservation/types';
import { fetchSectorLogs } from '../sector-logs';
import type { SessionDataSource } from './types';

export type ApiDataSourceOptions = {
    realmId?: number;
    periodNo?: number;
    sectorId?: number;
};

/**
 * 将来 GET /api/realms/{realmId}/sectors 実装時に差し替えるための隔離ポイント。
 * 現時点では API モードでも目標セクター選択肢が欠落しないよう暫定値を返す。
 */
async function fetchSectorOptionsFallback(): Promise<SectorSearchOption[]> {
    return mockSectors.map((sector) => ({
        value: sector.name,
        label: sector.name,
    }));
}

export function createApiDataSource(options: ApiDataSourceOptions = {}): SessionDataSource {
    const realmId = options.realmId ?? CLASSIC_REALM_ID;
    const periodNo = options.periodNo ?? CLASSIC_DEFAULT_PERIOD_NO;
    const sectorId = options.sectorId ?? CLASSIC_DEFAULT_SECTOR_ID;

    async function load() {
        const [periodState, overview, sectorTerrain, masters, sectorOptions] = await Promise.all([
            fetchPeriodState(realmId, periodNo),
            fetchSectorOverview(realmId, sectorId),
            fetchSectorMap(realmId, sectorId),
            fetchRealmMasters(realmId),
            fetchSectorOptionsFallback(),
        ]);

        return {
            sectorTerrain,
            sectorStatus: overview.status,
            periodState,
            commands: overview.commands,
            sectorOptions,
            commandDefinitions: mergeCommandMasters(masters.commands),
            terrainDefinitions: mergeTerrainMasters(masters.terrains),
        };
    }

    return {
        load,
        async saveCommands(commands) {
            await saveSectorCommands(realmId, sectorId, commands);
        },
        async debugAdvanceTurn() {
            await debugAdvancePeriodTurn(realmId, periodNo);
            return load();
        },
        async debugReset() {
            await debugResetPeriod(realmId, periodNo);
            return load();
        },
        async loadLogs(query) {
            return fetchSectorLogs(realmId, sectorId, query);
        },
    };
}

export const apiDataSource: SessionDataSource = createApiDataSource();
