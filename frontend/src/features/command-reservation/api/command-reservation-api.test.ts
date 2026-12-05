import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ReservationCommand } from '../types';
import { saveSectorCommands, toReservationInput } from './command-reservation-api';

function makeCommand(id = 'cmd-1'): ReservationCommand {
    return {
        id,
        commandCode: 'RECLAIM',
        commandType: 'normal',
        name: '埋め立て',
        estimatedTurn: 1,
        estimatedFundsDelta: -100,
    };
}

describe('command-reservation-api', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    describe('toReservationInput', () => {
        it('name と commandType を除外し、任意フィールドを変換する', () => {
            const fullCommand: ReservationCommand = {
                id: 'cmd-1',
                commandCode: 'FARM',
                commandType: 'normal',
                name: '農場整備',
                coordinate: { x: 2, y: 3 },
                summaryText: '(2,3) 農場整備',
                estimatedTurn: 1,
                estimatedFundsDelta: -50,
                params: { count: 2 },
            };

            const input = toReservationInput(fullCommand);

            expect(input).toEqual({
                id: 'cmd-1',
                commandCode: 'FARM',
                coordinate: { x: 2, y: 3 },
                summaryText: '(2,3) 農場整備',
                estimatedTurn: 1,
                estimatedFundsDelta: -50,
                params: { count: 2 },
            });
            expect('name' in input).toBe(false);
            expect('commandType' in input).toBe(false);
        });

        it('未設定の任意フィールドは含めない', () => {
            const minimal = makeCommand('cmd-2');
            const input = toReservationInput(minimal);

            expect(input).toEqual({
                id: 'cmd-2',
                commandCode: 'RECLAIM',
                estimatedTurn: 1,
                estimatedFundsDelta: -100,
            });
            expect('coordinate' in input).toBe(false);
            expect('summaryText' in input).toBe(false);
            expect('params' in input).toBe(false);
        });
    });

    describe('saveSectorCommands', () => {
        it('PUT メソッドで name / commandType を除いた入力型を送信しレスポンスを返す', async () => {
            const commands = [makeCommand('cmd-1'), makeCommand('cmd-2')];
            const payload = { commands };
            fetchMock.mockResolvedValue(new Response(JSON.stringify(payload), { status: 200 }));

            const result = await saveSectorCommands(8520, 3, commands);

            expect(result).toEqual(payload);
            expect(fetchMock).toHaveBeenCalledTimes(1);
            const [url, init] = fetchMock.mock.calls[0];
            expect(url).toBe('/api/realms/8520/sectors/3/commands');
            expect(init?.method).toBe('PUT');
            expect(init?.body).toBe(JSON.stringify({ commands: commands.map(toReservationInput) }));
            const headers = new Headers(init?.headers);
            expect(headers.get('Content-Type')).toBe('application/json');
        });

        it.each([
            ['null', null],
            ['配列', []],
            ['commands 欠落', {}],
            ['commands が配列でない', { commands: 'invalid' }],
        ])('不正なレスポンス (%s) を弾く', async (_label, invalidBody) => {
            fetchMock.mockResolvedValue(new Response(JSON.stringify(invalidBody), { status: 200 }));

            await expect(saveSectorCommands(8520, 3, [makeCommand()])).rejects.toThrow(
                'コマンド保存のレスポンス形式が不正です'
            );
        });
    });
});
