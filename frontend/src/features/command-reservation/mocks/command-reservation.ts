import type { ReservationCommand } from '../types';

export type SectorOption = {
    id: string;
    name: string;
};

export const mockSectors: SectorOption[] = [
    { id: 'sector-1', name: 'Neptune島' },
    { id: 'sector-2', name: '1 2 3 4 5 6 7 8 9 0...島' },
    { id: 'sector-3', name: 'エデン島' },
    { id: 'sector-4', name: 'ポセイドン島' },
    { id: 'sector-5', name: 'アトランティス島' },
];

export const mockReservationCommands: ReservationCommand[] = [
    {
        id: 'cmd-01',
        commandCode: 'RECLAIM',
        commandType: 'normal',
        name: '埋め立て',
        coordinate: { x: 4, y: 4 },
        estimatedTurn: 101,
        estimatedFundsDelta: -20,
    },
    {
        id: 'cmd-02',
        commandCode: 'EXPORT_FOOD',
        commandType: 'fast',
        name: '食料輸出',
        summaryText: '輸出量: 990000トン',
        estimatedTurn: 102,
        estimatedFundsDelta: 430,
        params: {
            exportAmount: 990000,
        },
    },
    {
        id: 'cmd-03',
        commandCode: 'MISSILE_NORMAL',
        commandType: 'normal',
        name: '通常ミサイル',
        coordinate: { x: 5, y: 6 },
        summaryText: '発射数: 28発',
        estimatedTurn: 103,
        estimatedFundsDelta: -30,
        params: {
            missileCount: 28,
            targetSector: 'Neptune島',
        },
    },
    {
        id: 'cmd-05',
        commandCode: 'EXCAVATION',
        commandType: 'normal',
        name: '掘削',
        coordinate: { x: 10, y: 10 },
        summaryText: '規模: 19800億円',
        estimatedTurn: 105,
        estimatedFundsDelta: -198,
        params: {
            scale: 19800,
        },
    },
    {
        id: 'cmd-06',
        commandCode: 'RECRUIT',
        commandType: 'normal',
        name: '誘致活動',
        estimatedTurn: 106,
        estimatedFundsDelta: -50,
        params: {
            stackCount: 99,
        },
    },
    {
        id: 'cmd-02b',
        commandCode: 'EXPORT_FOOD',
        commandType: 'fast',
        name: '食料輸出',
        summaryText: '輸出量: 990000トン',
        estimatedTurn: 102,
        estimatedFundsDelta: 430,
        params: {
            exportAmount: 990000,
        },
    },
    {
        id: 'cmd-02c',
        commandCode: 'EXPORT_FOOD',
        commandType: 'fast',
        name: '食料輸出',
        summaryText: '輸出量: 990000トン',
        estimatedTurn: 102,
        estimatedFundsDelta: 430,
        params: {
            exportAmount: 990000,
        },
    },
    {
        id: 'cmd-02d',
        commandCode: 'EXPORT_FOOD',
        commandType: 'fast',
        name: '食料輸出',
        summaryText: '輸出量: 990000トン',
        estimatedTurn: 102,
        estimatedFundsDelta: 430,
        params: {
            exportAmount: 990000,
        },
    },
];
