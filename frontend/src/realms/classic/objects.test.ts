import { describe, expect, it } from 'vitest';
import type { MapObject } from '@/shared/terrain-types';
import { CLASSIC_OBJECT_IMAGE_MAP, CLASSIC_OBJECT_TYPES, resolveClassicObject, resolveTownStage } from './objects';

function makeObject(objectType: string, scale?: number): MapObject {
    return {
        id: 'obj-1',
        coordinate: { x: 1, y: 2 },
        layerId: 10,
        objectType,
        ...(scale !== undefined ? { scale } : {}),
    };
}

describe('classic objects', () => {
    describe('resolveTownStage', () => {
        it('人口規模に応じて村・町・都市を判定する', () => {
            expect(resolveTownStage(undefined)).toBe('village');
            expect(resolveTownStage(100)).toBe('village');
            expect(resolveTownStage(2999)).toBe('village');
            expect(resolveTownStage(3000)).toBe('town');
            expect(resolveTownStage(9999)).toBe('town');
            expect(resolveTownStage(10000)).toBe('city');
        });
    });

    describe('resolveClassicObject', () => {
        it('town は規模に応じた画像・名称・人数単位を返す', () => {
            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.TOWN, 1500))).toEqual({
                imageKey: 'town_village',
                name: '村',
                shortLabel: '村',
                image: CLASSIC_OBJECT_IMAGE_MAP.town_village,
                scaleText: '1,500人',
            });

            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.TOWN, 3000))).toEqual({
                imageKey: 'town_town',
                name: '町',
                shortLabel: '町',
                image: CLASSIC_OBJECT_IMAGE_MAP.town_town,
                scaleText: '3,000人',
            });

            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.TOWN, 12500))).toEqual({
                imageKey: 'town_city',
                name: '都市',
                shortLabel: '都',
                image: CLASSIC_OBJECT_IMAGE_MAP.town_city,
                scaleText: '12,500人',
            });
        });

        it('森・農場・工場・採掘場・海底油田をそれぞれ正しく解決する', () => {
            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.WOODS, 1200))).toEqual({
                imageKey: 'woods',
                name: '森',
                shortLabel: '森',
                image: CLASSIC_OBJECT_IMAGE_MAP.woods,
                scaleText: '1,200本',
            });

            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.FARM, 10000))).toEqual({
                imageKey: 'farm',
                name: '農場',
                shortLabel: '農',
                image: CLASSIC_OBJECT_IMAGE_MAP.farm,
                scaleText: '10,000人',
            });

            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.FACTORY, 30000))).toEqual({
                imageKey: 'factory',
                name: '工場',
                shortLabel: '工',
                image: CLASSIC_OBJECT_IMAGE_MAP.factory,
                scaleText: '30,000人',
            });

            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.MINE, 5000))).toEqual({
                imageKey: 'mine',
                name: '採掘場',
                shortLabel: '鉱',
                image: CLASSIC_OBJECT_IMAGE_MAP.mine,
                scaleText: '5,000人',
            });

            expect(resolveClassicObject(makeObject(CLASSIC_OBJECT_TYPES.OIL_FIELD))).toEqual({
                imageKey: 'oil_field',
                name: '海底油田',
                shortLabel: '油',
                image: CLASSIC_OBJECT_IMAGE_MAP.oil_field,
            });
        });

        it('未知のオブジェクト種別や画像未設定でもクラッシュせずフォールバックを返す', () => {
            expect(resolveClassicObject(makeObject('monument', 500))).toEqual({
                imageKey: 'monument',
                name: 'monument',
                shortLabel: 'm',
                scaleText: '500',
            });

            expect(resolveClassicObject(makeObject(''))).toEqual({
                imageKey: '',
                name: '',
                shortLabel: '?',
            });
        });
    });
});
