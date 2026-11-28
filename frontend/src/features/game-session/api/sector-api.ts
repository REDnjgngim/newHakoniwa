import { requestJson } from '@/shared/api-client';
import type { PeriodState } from '@/shared/period-types';
import type { LayerDefinition, MapObject, SectorData, TerrainCell, Unit } from '@/shared/terrain-types';
import type { ReservationCommand } from '../../command-reservation/types';
import type { SectorStatus } from '../../sector-status/types';
import type {
    PeriodStateResponse,
    ReservationCommandApi,
    ReservationCommandInput,
    SaveCommandsRequest,
    SaveCommandsResponse,
    SectorMapResponse,
    SectorOverviewResponse,
    SectorStatusApi,
} from './sector-api-types';

function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isCoordinate(value: unknown): value is { x: number; y: number } {
    return isRecord(value) && typeof value.x === 'number' && typeof value.y === 'number';
}

function isCommandType(value: unknown): value is 'normal' | 'fast' {
    return value === 'normal' || value === 'fast';
}

function isCommandParams(value: unknown): value is Record<string, string | number | boolean> {
    if (!isRecord(value)) return false;
    return Object.values(value).every(
        (entry) => typeof entry === 'string' || typeof entry === 'number' || typeof entry === 'boolean'
    );
}

function isSectorStatusApi(value: unknown): value is SectorStatusApi {
    if (!isRecord(value)) return false;
    return (
        (value.name === undefined || value.name === null || typeof value.name === 'string') &&
        typeof value.rank === 'number' &&
        typeof value.population === 'number' &&
        typeof value.funds === 'number' &&
        typeof value.food === 'number' &&
        typeof value.area === 'number' &&
        typeof value.farm === 'number' &&
        typeof value.factory === 'number' &&
        typeof value.mine === 'number' &&
        typeof value.unemployed === 'number'
    );
}

function isReservationCommandApi(value: unknown): value is ReservationCommandApi {
    if (!isRecord(value)) return false;
    return (
        typeof value.id === 'string' &&
        typeof value.commandCode === 'string' &&
        isCommandType(value.commandType) &&
        typeof value.name === 'string' &&
        (value.coordinate === undefined || value.coordinate === null || isCoordinate(value.coordinate)) &&
        (value.summaryText === undefined || value.summaryText === null || typeof value.summaryText === 'string') &&
        typeof value.estimatedTurn === 'number' &&
        typeof value.estimatedFundsDelta === 'number' &&
        (value.params === undefined || value.params === null || isCommandParams(value.params))
    );
}

function isTerrainCellApi(value: unknown): value is { type: string; hasImpactMark?: boolean | null } {
    if (!isRecord(value)) return false;
    return (
        typeof value.type === 'string' &&
        (value.hasImpactMark === undefined || value.hasImpactMark === null || typeof value.hasImpactMark === 'boolean')
    );
}

function isLayerApi(value: unknown): value is { id: number; name: string; order: number; category?: string | null } {
    if (!isRecord(value)) return false;
    return (
        typeof value.id === 'number' &&
        typeof value.name === 'string' &&
        typeof value.order === 'number' &&
        (value.category === undefined || value.category === null || typeof value.category === 'string')
    );
}

function isMapObject(value: unknown): value is MapObject {
    if (!isRecord(value)) return false;
    return (
        typeof value.id === 'string' &&
        isCoordinate(value.coordinate) &&
        typeof value.layerId === 'number' &&
        typeof value.objectType === 'string' &&
        (value.scale === undefined || typeof value.scale === 'number') &&
        (value.level === undefined || typeof value.level === 'number')
    );
}

function isUnit(value: unknown): value is Unit {
    if (!isRecord(value)) return false;
    return (
        typeof value.id === 'string' &&
        isCoordinate(value.coordinate) &&
        typeof value.layerId === 'number' &&
        typeof value.category === 'string' &&
        typeof value.unitTypeId === 'string' &&
        (value.hp === undefined || typeof value.hp === 'number')
    );
}

function isPeriodStateResponse(value: unknown): value is PeriodStateResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.realmId === 'number' &&
        typeof value.periodNo === 'number' &&
        typeof value.globalTurn === 'number' &&
        typeof value.nextTurnAt === 'string'
    );
}

function isSectorOverviewResponse(value: unknown): value is SectorOverviewResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.sectorId === 'number' &&
        isSectorStatusApi(value.status) &&
        Array.isArray(value.commands) &&
        value.commands.every(isReservationCommandApi)
    );
}

function isSectorMapResponse(value: unknown): value is SectorMapResponse {
    if (!isRecord(value)) return false;
    return (
        typeof value.sectorId === 'number' &&
        typeof value.mapWidth === 'number' &&
        typeof value.mapHeight === 'number' &&
        Array.isArray(value.terrainGrid) &&
        value.terrainGrid.every((row) => Array.isArray(row) && row.every(isTerrainCellApi)) &&
        Array.isArray(value.objects) &&
        Array.isArray(value.units) &&
        (value.layers === undefined ||
            value.layers === null ||
            (Array.isArray(value.layers) && value.layers.every(isLayerApi)))
    );
}

function isSaveCommandsResponse(value: unknown): value is SaveCommandsResponse {
    if (!isRecord(value)) return false;
    return Array.isArray(value.commands) && value.commands.every(isReservationCommandApi);
}

function toDomainSectorStatus(apiStatus: SectorStatusApi): SectorStatus {
    const status: SectorStatus = {
        rank: apiStatus.rank,
        population: apiStatus.population,
        funds: apiStatus.funds,
        food: apiStatus.food,
        area: apiStatus.area,
        farm: apiStatus.farm,
        factory: apiStatus.factory,
        mine: apiStatus.mine,
        unemployed: apiStatus.unemployed,
    };
    if (typeof apiStatus.name === 'string') {
        status.name = apiStatus.name;
    }
    return status;
}

function toDomainReservationCommand(apiCmd: ReservationCommandApi): ReservationCommand {
    const command: ReservationCommand = {
        id: apiCmd.id,
        commandCode: apiCmd.commandCode,
        commandType: apiCmd.commandType,
        name: apiCmd.name,
        estimatedTurn: apiCmd.estimatedTurn,
        estimatedFundsDelta: apiCmd.estimatedFundsDelta,
    };
    if (apiCmd.coordinate != null) {
        command.coordinate = { x: apiCmd.coordinate.x, y: apiCmd.coordinate.y };
    }
    if (typeof apiCmd.summaryText === 'string') {
        command.summaryText = apiCmd.summaryText;
    }
    if (apiCmd.params != null) {
        command.params = { ...apiCmd.params };
    }
    return command;
}

function toDomainSectorMap(apiMap: SectorMapResponse): SectorData {
    const terrainGrid: TerrainCell[][] = apiMap.terrainGrid.map((row) =>
        row.map((cell) => {
            const terrainCell: TerrainCell = { type: cell.type };
            if (typeof cell.hasImpactMark === 'boolean') {
                terrainCell.hasImpactMark = cell.hasImpactMark;
            }
            return terrainCell;
        })
    );

    const sectorData: SectorData = {
        sectorId: apiMap.sectorId,
        mapWidth: apiMap.mapWidth,
        mapHeight: apiMap.mapHeight,
        terrainGrid,
        objects: (apiMap.objects ?? []).filter(isMapObject),
        units: (apiMap.units ?? []).filter(isUnit),
    };

    if (apiMap.layers != null) {
        const layers: LayerDefinition[] = apiMap.layers.map((layer) => {
            const item: LayerDefinition = {
                id: layer.id,
                name: layer.name,
                order: layer.order,
            };
            if (typeof layer.category === 'string') {
                item.category = layer.category;
            }
            return item;
        });
        sectorData.layers = layers;
    }

    return sectorData;
}

/** ドメインモデルの予約コマンドを保存 API 用の入力型へ変換する（name / commandType は除外する） */
export function toReservationInput(command: ReservationCommand): ReservationCommandInput {
    const input: ReservationCommandInput = {
        id: command.id,
        commandCode: command.commandCode,
        estimatedTurn: command.estimatedTurn,
        estimatedFundsDelta: command.estimatedFundsDelta,
    };
    if (command.coordinate !== undefined) {
        input.coordinate = command.coordinate;
    }
    if (command.summaryText !== undefined) {
        input.summaryText = command.summaryText;
    }
    if (command.params !== undefined) {
        input.params = command.params;
    }
    return input;
}

/** 指定された開催（period）の状態を取得する */
export async function fetchPeriodState(realmId: number, periodNo: number): Promise<PeriodState> {
    const data = await requestJson(`/api/realms/${realmId}/periods/${periodNo}`);
    if (!isPeriodStateResponse(data)) {
        throw new Error('開催状態のレスポンス形式が不正です');
    }
    return data;
}

/** 指定されたセクターのステータスと予約コマンド一覧を取得する */
export async function fetchSectorOverview(
    realmId: number,
    sectorId: number
): Promise<{ sectorId: number; status: SectorStatus; commands: ReservationCommand[] }> {
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}`);
    if (!isSectorOverviewResponse(data)) {
        throw new Error('セクター概要のレスポンス形式が不正です');
    }
    return {
        sectorId: data.sectorId,
        status: toDomainSectorStatus(data.status),
        commands: data.commands.map(toDomainReservationCommand),
    };
}

/** 指定されたセクターのマップ本体を取得する */
export async function fetchSectorMap(realmId: number, sectorId: number): Promise<SectorData> {
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}/map`);
    if (!isSectorMapResponse(data)) {
        throw new Error('セクターマップのレスポンス形式が不正です');
    }
    return toDomainSectorMap(data);
}

/** 指定されたセクターの予約コマンドを一括保存する */
export async function saveSectorCommands(
    realmId: number,
    sectorId: number,
    commands: ReservationCommand[]
): Promise<{ commands: ReservationCommand[] }> {
    const payload: SaveCommandsRequest = {
        commands: commands.map(toReservationInput),
    };
    const data = await requestJson(`/api/realms/${realmId}/sectors/${sectorId}/commands`, {
        method: 'PUT',
        body: JSON.stringify(payload),
    });
    if (!isSaveCommandsResponse(data)) {
        throw new Error('コマンド保存のレスポンス形式が不正です');
    }
    return {
        commands: data.commands.map(toDomainReservationCommand),
    };
}
