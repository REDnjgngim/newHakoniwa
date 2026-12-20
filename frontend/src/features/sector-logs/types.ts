import type { TerrainDefinition } from '@/shared/terrain-types';
import type { CommandDefinition } from '../command-reservation/command-definition-types';

export type SectorLogVisibility = 'public' | 'secret';

export type SectorLogItem = {
    id: number;
    sectorId: number;
    globalTurn: number;
    seq: number;
    type: string;
    actionId: number;
    text: string;
    visibility: SectorLogVisibility;
    metadata: Record<string, unknown>;
    createdAt: string;
};

export type SectorLogsQuery = {
    globalTurn?: number;
    beforeTurn?: number;
    turnLimit?: number;
    afterTurn?: number;
    afterSeq?: number;
    eventTypes?: string[];
};

export type SectorLogsPage = {
    sectorId: number;
    logs: SectorLogItem[];
    hasMore: boolean;
    nextBeforeTurn: number | null;
};

export type LogViewMode = 'summary' | 'timeline';

export type TurnLogGroup = {
    globalTurn: number;
    logs: SectorLogItem[];
};

export type LogSummaryTone = 'default' | 'positive' | 'negative' | 'muted';

export type LogSummaryDetailLine = {
    id: string;
    label?: string;
    text: string;
    valueText?: string;
    tone?: LogSummaryTone;
};

export type LogSummaryGroup = {
    id: string;
    label: string;
    valueText: string;
    tone?: LogSummaryTone;
    detailLines: LogSummaryDetailLine[];
};

export type LogSummarySection = {
    id: string;
    title: string;
    groups: LogSummaryGroup[];
};

export type LogSummaryBuildContext = {
    commandDefinitions: readonly CommandDefinition[];
    terrainDefinitions: readonly TerrainDefinition[];
};

export type LogSummaryBuilder = (
    turnLogs: readonly SectorLogItem[],
    context: LogSummaryBuildContext
) => LogSummarySection[];
