export function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function isCoordinate(value: unknown): value is { x: number; y: number } {
    return isRecord(value) && typeof value.x === 'number' && typeof value.y === 'number';
}
