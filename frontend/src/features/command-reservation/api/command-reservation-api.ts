import { requestJson } from '@/shared/api-client';
import type { components } from '@/shared/api/generated/openapi';
import { isCoordinate, isRecord } from '@/shared/api/api-guards';
import type { ReservationCommand } from '../types';

type ReservationCommandApi = components['schemas']['ReservationCommandSchema'];
type ReservationCommandInput = components['schemas']['ReservationCommandInput'];
type SaveCommandsRequest = components['schemas']['SaveCommandsRequest'];
type SaveCommandsResponse = components['schemas']['SaveCommandsResponse'];

function isCommandType(value: unknown): value is 'normal' | 'fast' {
    return value === 'normal' || value === 'fast';
}

function isCommandParams(value: unknown): value is Record<string, string | number | boolean> {
    if (!isRecord(value)) return false;
    return Object.values(value).every(
        (entry) => typeof entry === 'string' || typeof entry === 'number' || typeof entry === 'boolean'
    );
}

export function isReservationCommandApi(value: unknown): value is ReservationCommandApi {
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

function isSaveCommandsResponse(value: unknown): value is SaveCommandsResponse {
    if (!isRecord(value)) return false;
    return Array.isArray(value.commands) && value.commands.every(isReservationCommandApi);
}

export function toDomainReservationCommand(apiCmd: ReservationCommandApi): ReservationCommand {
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
