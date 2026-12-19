import type { MapObject, ObjectDisplay, ObjectResolver } from '@/shared/terrain-types';

import land3 from '@/shared/assets/land3.gif';
import land4 from '@/shared/assets/land4.gif';
import land5 from '@/shared/assets/land5.gif';
import land6 from '@/shared/assets/land6.gif';
import land7 from '@/shared/assets/land7.gif';
import land8 from '@/shared/assets/land8.gif';
import land15 from '@/shared/assets/land15.gif';
import land16 from '@/shared/assets/land16.gif';

export const CLASSIC_OBJECT_TYPES = {
    FARM: 'farm',
    MINE: 'mine',
    WOODS: 'woods',
    TOWN: 'town',
    FACTORY: 'factory',
    OIL_FIELD: 'oil_field',
} as const;

export type ClassicObjectType = (typeof CLASSIC_OBJECT_TYPES)[keyof typeof CLASSIC_OBJECT_TYPES];

export type TownStage = 'village' | 'town' | 'city';

/** オブジェクト画像キーとアセットの対応表 */
export const CLASSIC_OBJECT_IMAGE_MAP: Record<string, string> = {
    town_village: land3,
    town_town: land4,
    town_city: land5,
    woods: land6,
    farm: land7,
    factory: land8,
    mine: land15,
    oil_field: land16,
};

const TOWN_STAGE_META: Record<TownStage, { imageKey: string; name: string; shortLabel: string }> = {
    village: { imageKey: 'town_village', name: '村', shortLabel: '村' },
    town: { imageKey: 'town_town', name: '町', shortLabel: '町' },
    city: { imageKey: 'town_city', name: '都市', shortLabel: '都' },
};

const SIMPLE_OBJECT_META: Record<string, { name: string; shortLabel: string; unit?: string }> = {
    [CLASSIC_OBJECT_TYPES.WOODS]: { name: '森', shortLabel: '森', unit: '本' },
    [CLASSIC_OBJECT_TYPES.FARM]: { name: '農場', shortLabel: '農', unit: '人' },
    [CLASSIC_OBJECT_TYPES.FACTORY]: { name: '工場', shortLabel: '工', unit: '人' },
    [CLASSIC_OBJECT_TYPES.MINE]: { name: '採掘場', shortLabel: '鉱', unit: '人' },
    [CLASSIC_OBJECT_TYPES.OIL_FIELD]: { name: '海底油田', shortLabel: '油' },
};

/** 都市の人口規模から表示段階（村 / 町 / 都市）を判定する */
export function resolveTownStage(scale?: number): TownStage {
    if (scale === undefined || scale < 3000) {
        return 'village';
    }
    if (scale < 10000) {
        return 'town';
    }
    return 'city';
}

function formatScaleText(scale: number | undefined, unit?: string): string | undefined {
    if (typeof scale !== 'number') {
        return undefined;
    }
    const formatted = scale.toLocaleString();
    return unit ? `${formatted}${unit}` : formatted;
}

/** クラシック箱庭のマップオブジェクトを表示用情報へ解決する */
export const resolveClassicObject: ObjectResolver = (obj: MapObject): ObjectDisplay => {
    if (obj.objectType === CLASSIC_OBJECT_TYPES.TOWN) {
        const stage = resolveTownStage(obj.scale);
        const meta = TOWN_STAGE_META[stage];
        const image = CLASSIC_OBJECT_IMAGE_MAP[meta.imageKey];
        const scaleText = formatScaleText(obj.scale, '人');
        return {
            imageKey: meta.imageKey,
            name: meta.name,
            shortLabel: meta.shortLabel,
            ...(image !== undefined ? { image } : {}),
            ...(scaleText !== undefined ? { scaleText } : {}),
        };
    }

    const simpleMeta = SIMPLE_OBJECT_META[obj.objectType];
    if (simpleMeta) {
        const image = CLASSIC_OBJECT_IMAGE_MAP[obj.objectType];
        const scaleText = simpleMeta.unit ? formatScaleText(obj.scale, simpleMeta.unit) : undefined;
        return {
            imageKey: obj.objectType,
            name: simpleMeta.name,
            shortLabel: simpleMeta.shortLabel,
            ...(image !== undefined ? { image } : {}),
            ...(scaleText !== undefined ? { scaleText } : {}),
        };
    }

    const fallbackImage = CLASSIC_OBJECT_IMAGE_MAP[obj.objectType];
    const fallbackScaleText = formatScaleText(obj.scale);
    return {
        imageKey: obj.objectType,
        name: obj.objectType,
        shortLabel: obj.objectType.slice(0, 1) || '?',
        ...(fallbackImage !== undefined ? { image: fallbackImage } : {}),
        ...(fallbackScaleText !== undefined ? { scaleText: fallbackScaleText } : {}),
    };
};
