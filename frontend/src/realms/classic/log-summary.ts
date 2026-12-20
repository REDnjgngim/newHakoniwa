import type {
    LogSummaryBuilder,
    LogSummaryDetailLine,
    LogSummaryGroup,
    LogSummarySection,
    LogSummaryTone,
    SectorLogItem,
} from '@/features/sector-logs/types';
import { isCoordinate, isRecord } from '@/shared/api/api-guards';
import { CLASSIC_COMMANDS } from './commands';
import { CLASSIC_OBJECT_TYPES } from './objects';
import { CLASSIC_TERRAINS } from './terrains';

type Coord = {
    x: number;
    y: number;
};

type CauseBucketSpec = {
    key: string;
    label: string;
};

const FOOD_CAUSE_ORDER: readonly CauseBucketSpec[] = [
    { key: 'food_production', label: '農場' },
    { key: 'food_consumption', label: '人口' },
    { key: 'export_food', label: '食料輸出' },
    { key: 'excess_food_conversion', label: '食料超過分' },
    { key: 'other', label: 'その他' },
];

const FUNDS_CAUSE_ORDER: readonly CauseBucketSpec[] = [
    { key: 'buried_treasure', label: '埋蔵金' },
    { key: 'funds_income', label: '収入' },
    { key: 'oil_field_income', label: '海底油田' },
    { key: 'export_food', label: '食料輸出' },
    { key: 'excess_food_conversion', label: '食料超過分' },
    { key: 'command', label: 'コマンド' },
    { key: 'funds_cap', label: '上限切り捨て' },
    { key: 'other', label: 'その他' },
];

const FOOD_CAUSE_KEYS = new Set(FOOD_CAUSE_ORDER.map((item) => item.key));
const FUNDS_CAUSE_KEYS = new Set(FUNDS_CAUSE_ORDER.filter((item) => item.key !== 'command').map((item) => item.key));

const FALLBACK_COMMAND_LABELS = new Map<string, string>(CLASSIC_COMMANDS.map((cmd) => [cmd.commandCode, cmd.name]));

const FALLBACK_TERRAIN_LABELS = new Map<string, string>(
    CLASSIC_TERRAINS.map((terrain) => [terrain.type, terrain.name])
);

const OBJECT_LABELS: Record<string, string> = {
    [CLASSIC_OBJECT_TYPES.TOWN]: '町',
    [CLASSIC_OBJECT_TYPES.WOODS]: '森',
    [CLASSIC_OBJECT_TYPES.FARM]: '農場',
    [CLASSIC_OBJECT_TYPES.FACTORY]: '工場',
    [CLASSIC_OBJECT_TYPES.MINE]: '採掘場',
    [CLASSIC_OBJECT_TYPES.OIL_FIELD]: '海底油田',
};

const SKIP_REASON_LABELS: Record<string, string> = {
    unsupported_command: '未対応のコマンド',
    insufficient_funds: '資金不足',
    invalid_terrain: '対象外の地形',
    invalid_object: '対象外の施設',
    max_scale_reached: '規模上限到達',
    insufficient_food: '食料不足',
    invalid_params: '不正なパラメータ',
};

const TOWN_CAUSE_LABELS: Record<string, string> = {
    natural_growth: '自然増加',
    attracted_growth: '誘致増加',
    natural_spawn: '村開拓',
    food_shortage: '食料不足',
    shallow_rule: '浅瀬の法則',
};

const COMMAND_PARAM_LABELS: Record<string, string> = {
    scale: '規模',
    missileCount: '発射数',
    missile_count: '発射数',
    stackCount: '回数',
    stack_count: '回数',
    exportAmount: '輸出量',
    export_amount: '輸出量',
    targetSector: '目標',
    target_sector: '目標',
};

function getFiniteNumber(value: unknown): number | undefined {
    return typeof value === 'number' && Number.isFinite(value) ? value : undefined;
}

function getNonEmptyString(value: unknown): string | undefined {
    if (typeof value !== 'string') {
        return undefined;
    }
    const trimmed = value.trim();
    return trimmed.length > 0 ? trimmed : undefined;
}

function getCoord(metadata: Record<string, unknown>): Coord | undefined {
    const raw = metadata.coord;
    if (!isCoordinate(raw)) {
        return undefined;
    }
    if (!Number.isFinite(raw.x) || !Number.isFinite(raw.y)) {
        return undefined;
    }
    return { x: raw.x, y: raw.y };
}

function formatCoord(coord: Coord): string {
    return `(${coord.x}, ${coord.y})`;
}

function toCoordKey(coord: Coord): string {
    return `${coord.x},${coord.y}`;
}

function formatSignedValue(value: number, unit: string): string {
    if (value > 0) {
        return `+${value.toLocaleString()}${unit}`;
    }
    if (value < 0) {
        return `-${Math.abs(value).toLocaleString()}${unit}`;
    }
    return `0${unit}`;
}

function resolveTone(value: number): LogSummaryTone {
    if (value > 0) {
        return 'positive';
    }
    if (value < 0) {
        return 'negative';
    }
    return 'default';
}

function resolveCommandLabel(code: string, commandLabels: ReadonlyMap<string, string>): string {
    return commandLabels.get(code) ?? FALLBACK_COMMAND_LABELS.get(code) ?? code;
}

function resolveTerrainLabel(type: string, terrainLabels: ReadonlyMap<string, string>): string {
    return terrainLabels.get(type) ?? FALLBACK_TERRAIN_LABELS.get(type) ?? type;
}

function resolveObjectLabel(objectType: string): string {
    return OBJECT_LABELS[objectType] ?? objectType;
}

function resolveSkipReasonLabel(reason: string): string {
    return SKIP_REASON_LABELS[reason] ?? reason;
}

function resolveTownCauseLabel(
    cause: string | undefined,
    commandCode: string | undefined,
    commandLabels: ReadonlyMap<string, string>
): string {
    if (cause === 'command') {
        return commandCode !== undefined ? resolveCommandLabel(commandCode, commandLabels) : '撤去';
    }
    if (cause === undefined) {
        return '変動';
    }
    return TOWN_CAUSE_LABELS[cause] ?? cause;
}

function resolveTownDelta(metadata: Record<string, unknown>): number {
    const explicitDelta = getFiniteNumber(metadata.delta);
    if (explicitDelta !== undefined) {
        return explicitDelta;
    }
    const beforeScale = getFiniteNumber(metadata.before_scale);
    const afterScale = getFiniteNumber(metadata.after_scale);
    if (beforeScale !== undefined && afterScale !== undefined) {
        return afterScale - beforeScale;
    }
    const action = getNonEmptyString(metadata.action);
    if (action === 'created' && afterScale !== undefined) {
        return afterScale;
    }
    if (action === 'removed' && beforeScale !== undefined) {
        return -beforeScale;
    }
    return 0;
}

function formatParamValue(value: unknown): string | undefined {
    if (typeof value === 'number' && Number.isFinite(value)) {
        return value.toLocaleString();
    }
    if (typeof value === 'string') {
        const trimmed = value.trim();
        return trimmed.length > 0 ? trimmed : undefined;
    }
    if (typeof value === 'boolean') {
        return value ? 'true' : 'false';
    }
    return undefined;
}

function summarizeParams(params: unknown): string | undefined {
    if (!isRecord(params)) {
        return undefined;
    }
    const parts: string[] = [];
    for (const [key, rawValue] of Object.entries(params)) {
        const formattedValue = formatParamValue(rawValue);
        if (formattedValue === undefined) {
            continue;
        }
        const label = COMMAND_PARAM_LABELS[key] ?? key;
        parts.push(`${label}: ${formattedValue}`);
    }
    return parts.length > 0 ? parts.join(' / ') : undefined;
}

function buildBreakdownDetailLines(
    prefix: string,
    order: readonly CauseBucketSpec[],
    buckets: ReadonlyMap<string, number>,
    unit: string
): LogSummaryDetailLine[] {
    const lines: LogSummaryDetailLine[] = [];
    for (const spec of order) {
        const amount = buckets.get(spec.key);
        if (amount === undefined) {
            continue;
        }
        lines.push({
            id: `${prefix}-${spec.key}`,
            text: spec.label,
            valueText: formatSignedValue(amount, unit),
            tone: resolveTone(amount),
        });
    }
    return lines;
}

function buildIncomeSection(sortedLogs: readonly SectorLogItem[]): LogSummarySection | undefined {
    const foodBuckets = new Map<string, number>();
    const fundsBuckets = new Map<string, number>();
    let foodTotal = 0;
    let fundsTotal = 0;
    let hasFoodEvents = false;
    let hasFundsEvents = false;

    for (const log of sortedLogs) {
        if (!isRecord(log.metadata)) {
            continue;
        }
        if (log.type === 'resource_change') {
            const resourceType = getNonEmptyString(log.metadata.resource_type);
            const delta = getFiniteNumber(log.metadata.delta);
            if (delta === undefined) {
                continue;
            }
            const rawCause = getNonEmptyString(log.metadata.cause);
            if (resourceType === 'food') {
                hasFoodEvents = true;
                foodTotal += delta;
                const key = rawCause !== undefined && FOOD_CAUSE_KEYS.has(rawCause) ? rawCause : 'other';
                foodBuckets.set(key, (foodBuckets.get(key) ?? 0) + delta);
            } else if (resourceType === 'funds') {
                hasFundsEvents = true;
                fundsTotal += delta;
                const key = rawCause !== undefined && FUNDS_CAUSE_KEYS.has(rawCause) ? rawCause : 'other';
                fundsBuckets.set(key, (fundsBuckets.get(key) ?? 0) + delta);
            }
        } else if (log.type === 'command_execute') {
            // コマンド実行費用は resource_change ではなく command_execute.metadata.cost に格納される
            const cost = getFiniteNumber(log.metadata.cost);
            if (cost !== undefined && cost > 0) {
                hasFundsEvents = true;
                const delta = -cost;
                fundsTotal += delta;
                fundsBuckets.set('command', (fundsBuckets.get('command') ?? 0) + delta);
            }
        }
    }

    const groups: LogSummaryGroup[] = [];
    if (hasFoodEvents) {
        groups.push({
            id: 'food',
            label: '食料',
            valueText: formatSignedValue(foodTotal, 'トン'),
            tone: resolveTone(foodTotal),
            detailLines: buildBreakdownDetailLines('food', FOOD_CAUSE_ORDER, foodBuckets, 'トン'),
        });
    }
    if (hasFundsEvents) {
        groups.push({
            id: 'funds',
            label: '資金',
            valueText: formatSignedValue(fundsTotal, '億円'),
            tone: resolveTone(fundsTotal),
            detailLines: buildBreakdownDetailLines('funds', FUNDS_CAUSE_ORDER, fundsBuckets, '億円'),
        });
    }

    if (groups.length === 0) {
        return undefined;
    }
    return {
        id: 'income',
        title: '【収益情報】',
        groups,
    };
}

type CommandExecutionEntry = {
    code: string;
    count: number;
    coords: Coord[];
    noCoordCount: number;
    paramSummaries: string[];
};

function buildCommandDetailLines(entry: CommandExecutionEntry): LogSummaryDetailLine[] {
    const lines: LogSummaryDetailLine[] = [];
    if (entry.coords.length > 0) {
        lines.push({
            id: `command-${entry.code}-coords`,
            text: entry.coords.map(formatCoord).join(''),
        });
    }
    if (entry.noCoordCount > 0) {
        if (entry.paramSummaries.length > 0) {
            lines.push({
                id: `command-${entry.code}-params`,
                text: entry.paramSummaries.join('、'),
            });
        } else {
            lines.push({
                id: `command-${entry.code}-count`,
                text: `${entry.noCoordCount}回実行`,
            });
        }
    }
    return lines;
}

function buildCommandsSection(
    sortedLogs: readonly SectorLogItem[],
    commandLabels: ReadonlyMap<string, string>
): LogSummarySection | undefined {
    const executions = new Map<string, CommandExecutionEntry>();
    const skippedLines: LogSummaryDetailLine[] = [];

    for (const log of sortedLogs) {
        if (!isRecord(log.metadata)) {
            continue;
        }
        if (log.type === 'command_execute') {
            const commandCode = getNonEmptyString(log.metadata.command_code);
            if (commandCode === undefined) {
                continue;
            }
            let entry = executions.get(commandCode);
            if (entry === undefined) {
                entry = {
                    code: commandCode,
                    count: 0,
                    coords: [],
                    noCoordCount: 0,
                    paramSummaries: [],
                };
                executions.set(commandCode, entry);
            }
            entry.count += 1;
            const coord = getCoord(log.metadata);
            if (coord !== undefined) {
                entry.coords.push(coord);
            } else {
                entry.noCoordCount += 1;
                const paramSummary = summarizeParams(log.metadata.params);
                if (paramSummary !== undefined) {
                    entry.paramSummaries.push(paramSummary);
                }
            }
        } else if (log.type === 'command_skipped') {
            const commandCode = getNonEmptyString(log.metadata.command_code);
            const reason = getNonEmptyString(log.metadata.reason);
            const coord = getCoord(log.metadata);
            const commandLabel =
                commandCode !== undefined ? resolveCommandLabel(commandCode, commandLabels) : '不明なコマンド';
            const coordText = coord !== undefined ? formatCoord(coord) : '';
            const reasonLabel = reason !== undefined ? resolveSkipReasonLabel(reason) : '不明な理由';
            skippedLines.push({
                id: `skipped-${log.id}`,
                text: `${commandLabel}${coordText}: ${reasonLabel}`,
                tone: 'muted',
            });
        }
    }

    const groups: LogSummaryGroup[] = [];
    for (const entry of executions.values()) {
        groups.push({
            id: `command-${entry.code}`,
            label: resolveCommandLabel(entry.code, commandLabels),
            valueText: `${entry.count}件`,
            tone: 'default',
            detailLines: buildCommandDetailLines(entry),
        });
    }

    if (skippedLines.length > 0) {
        groups.push({
            id: 'command-skipped',
            label: 'コマンド未実行',
            valueText: `${skippedLines.length}件`,
            tone: 'muted',
            detailLines: skippedLines,
        });
    }

    if (groups.length === 0) {
        return undefined;
    }
    return {
        id: 'commands',
        title: '【コマンド実行内容】',
        groups,
    };
}

type TerrainChainEntry = {
    firstSeq: number;
    firstId: number;
    coord: Coord | undefined;
    steps: string[];
    hasShallowRule: boolean;
};

type IndexedDetailLine = {
    seq: number;
    id: number;
    line: LogSummaryDetailLine;
};

function formatOtherObjectLine(
    log: SectorLogItem,
    metadata: Record<string, unknown>,
    objectType: string,
    commandLabels: ReadonlyMap<string, string>
): string {
    const coord = getCoord(metadata);
    const coordPrefix = coord !== undefined ? `${formatCoord(coord)} ` : '';
    const objectLabel = resolveObjectLabel(objectType);
    const action = getNonEmptyString(metadata.action);
    const cause = getNonEmptyString(metadata.cause);
    const commandCode = getNonEmptyString(metadata.command_code);
    const afterScale = getFiniteNumber(metadata.after_scale);

    if (objectType === CLASSIC_OBJECT_TYPES.OIL_FIELD) {
        if (action === 'created' && cause === 'excavation') {
            return `${coordPrefix}海底油田発見`;
        }
        if (action === 'removed' && cause === 'depletion') {
            return `${coordPrefix}海底油田枯渇`;
        }
    }

    if (action === 'removed' && cause === 'shallow_rule') {
        return `${coordPrefix}${objectLabel}撤去（浅瀬の法則）`;
    }
    if (action === 'removed' && cause === 'command') {
        const commandLabel = commandCode !== undefined ? resolveCommandLabel(commandCode, commandLabels) : undefined;
        return commandLabel !== undefined
            ? `${coordPrefix}${objectLabel}撤去（${commandLabel}）`
            : `${coordPrefix}${objectLabel}撤去`;
    }
    if (action === 'created') {
        if (afterScale !== undefined) {
            return `${coordPrefix}${objectLabel}建設（規模 ${afterScale.toLocaleString()}）`;
        }
        return `${coordPrefix}${objectLabel}出現`;
    }
    if (action === 'removed') {
        return `${coordPrefix}${objectLabel}撤去`;
    }

    const fallbackText = getNonEmptyString(log.text);
    if (fallbackText !== undefined) {
        if (coord !== undefined && fallbackText.includes(formatCoord(coord))) {
            return fallbackText;
        }
        return `${coordPrefix}${fallbackText}`;
    }
    return `${coordPrefix}${objectLabel}変化`;
}

function buildIslandRecordsSection(
    sortedLogs: readonly SectorLogItem[],
    commandLabels: ReadonlyMap<string, string>,
    terrainLabels: ReadonlyMap<string, string>
): LogSummarySection | undefined {
    let populationTotal = 0;
    const populationLines: LogSummaryDetailLine[] = [];

    const woodsLatestByCoord = new Map<string, { coord: Coord | undefined; afterScale: number; logId: number }>();

    const terrainChainsByCoord = new Map<string, TerrainChainEntry>();
    const terrainChainsOrder: TerrainChainEntry[] = [];
    const otherObjectLines: IndexedDetailLine[] = [];

    for (const log of sortedLogs) {
        if (!isRecord(log.metadata)) {
            continue;
        }

        if (log.type === 'object_change') {
            const objectType = getNonEmptyString(log.metadata.object_type);
            if (objectType === undefined) {
                continue;
            }
            const coord = getCoord(log.metadata);

            if (objectType === CLASSIC_OBJECT_TYPES.TOWN) {
                const delta = resolveTownDelta(log.metadata);
                populationTotal += delta;
                const cause = getNonEmptyString(log.metadata.cause);
                const commandCode = getNonEmptyString(log.metadata.command_code);
                const causeLabel = resolveTownCauseLabel(cause, commandCode, commandLabels);
                const text = coord !== undefined ? `${formatCoord(coord)} ${causeLabel}` : causeLabel;
                populationLines.push({
                    id: `population-${log.id}`,
                    text,
                    valueText: formatSignedValue(delta, '人'),
                    tone: resolveTone(delta),
                });
                continue;
            }

            if (objectType === CLASSIC_OBJECT_TYPES.WOODS) {
                const action = getNonEmptyString(log.metadata.action);
                const afterScale = getFiniteNumber(log.metadata.after_scale);
                if (action !== 'removed' && afterScale !== undefined) {
                    const key = coord !== undefined ? toCoordKey(coord) : `no-coord-${log.id}`;
                    woodsLatestByCoord.set(key, { coord, afterScale, logId: log.id });
                }
                continue;
            }

            otherObjectLines.push({
                seq: log.seq,
                id: log.id,
                line: {
                    id: `object-${log.id}`,
                    text: formatOtherObjectLine(log, log.metadata, objectType, commandLabels),
                },
            });
            continue;
        }

        if (log.type === 'terrain_change') {
            const beforeTerrain = getNonEmptyString(log.metadata.before_terrain);
            const afterTerrain = getNonEmptyString(log.metadata.after_terrain);
            if (beforeTerrain === undefined || afterTerrain === undefined) {
                continue;
            }
            const coord = getCoord(log.metadata);
            const isShallowRule = getNonEmptyString(log.metadata.cause) === 'shallow_rule';

            if (coord === undefined) {
                const entry: TerrainChainEntry = {
                    firstSeq: log.seq,
                    firstId: log.id,
                    coord: undefined,
                    steps: [beforeTerrain, afterTerrain],
                    hasShallowRule: isShallowRule,
                };
                terrainChainsOrder.push(entry);
                continue;
            }

            const key = toCoordKey(coord);
            const existing = terrainChainsByCoord.get(key);
            if (existing === undefined) {
                const entry: TerrainChainEntry = {
                    firstSeq: log.seq,
                    firstId: log.id,
                    coord,
                    steps: [beforeTerrain, afterTerrain],
                    hasShallowRule: isShallowRule,
                };
                terrainChainsByCoord.set(key, entry);
                terrainChainsOrder.push(entry);
            } else {
                // 同一座標の連続した地形変化を A → B → C の形式に連結する
                const lastStep = existing.steps[existing.steps.length - 1];
                if (lastStep !== beforeTerrain) {
                    existing.steps.push(beforeTerrain);
                }
                existing.steps.push(afterTerrain);
                if (isShallowRule) {
                    existing.hasShallowRule = true;
                }
            }
        }
    }

    const groups: LogSummaryGroup[] = [];

    if (populationLines.length > 0) {
        groups.push({
            id: 'population',
            label: '人口変動',
            valueText: formatSignedValue(populationTotal, '人'),
            tone: resolveTone(populationTotal),
            detailLines: populationLines,
        });
    }

    if (woodsLatestByCoord.size > 0) {
        let woodsTotal = 0;
        const woodsLines: LogSummaryDetailLine[] = [];
        for (const entry of woodsLatestByCoord.values()) {
            woodsTotal += entry.afterScale;
            woodsLines.push({
                id: `woods-${entry.logId}`,
                text: entry.coord !== undefined ? formatCoord(entry.coord) : '森',
                valueText: `${entry.afterScale.toLocaleString()}本`,
                tone: 'default',
            });
        }
        groups.push({
            id: 'woods',
            label: '森林数',
            valueText: `${woodsTotal.toLocaleString()}本`,
            tone: 'default',
            detailLines: woodsLines,
        });
    }

    const indexedFacilityLines: IndexedDetailLine[] = [...otherObjectLines];
    for (const chain of terrainChainsOrder) {
        const labels = chain.steps.map((terrainType) => resolveTerrainLabel(terrainType, terrainLabels));
        const coordPrefix = chain.coord !== undefined ? `${formatCoord(chain.coord)} ` : '';
        const causeSuffix = chain.hasShallowRule ? '（浅瀬の法則）' : '';
        indexedFacilityLines.push({
            seq: chain.firstSeq,
            id: chain.firstId,
            line: {
                id: `terrain-${chain.firstId}`,
                text: `${coordPrefix}${labels.join(' → ')}${causeSuffix}`,
            },
        });
    }

    if (indexedFacilityLines.length > 0) {
        indexedFacilityLines.sort((a, b) => a.seq - b.seq || a.id - b.id);
        const detailLines = indexedFacilityLines.map((item) => item.line);
        groups.push({
            id: 'terrain-and-facilities',
            label: '施設・地形変化',
            valueText: `${detailLines.length}件`,
            tone: 'default',
            detailLines,
        });
    }

    if (groups.length === 0) {
        return undefined;
    }
    return {
        id: 'island-records',
        title: '【島の記録】',
        groups,
    };
}

/** クラシック箱庭のターン内ログをセクション別の分析サマリーへ集計する */
export const buildClassicLogSummary: LogSummaryBuilder = (turnLogs, context) => {
    if (turnLogs.length === 0) {
        return [];
    }

    // 同一座標の最新状態判定・連続地形変化の連結を安定させるため seq 昇順（同値は id 昇順）で処理する
    const sortedLogs = [...turnLogs].sort((a, b) => a.seq - b.seq || a.id - b.id);
    const commandLabels = new Map<string, string>(
        context.commandDefinitions.map((definition) => [definition.commandCode, definition.name])
    );
    const terrainLabels = new Map<string, string>(
        context.terrainDefinitions.map((definition) => [definition.type, definition.name])
    );

    const sections: LogSummarySection[] = [];
    const incomeSection = buildIncomeSection(sortedLogs);
    if (incomeSection !== undefined) {
        sections.push(incomeSection);
    }
    const commandsSection = buildCommandsSection(sortedLogs, commandLabels);
    if (commandsSection !== undefined) {
        sections.push(commandsSection);
    }
    const islandRecordsSection = buildIslandRecordsSection(sortedLogs, commandLabels, terrainLabels);
    if (islandRecordsSection !== undefined) {
        sections.push(islandRecordsSection);
    }
    return sections;
};
