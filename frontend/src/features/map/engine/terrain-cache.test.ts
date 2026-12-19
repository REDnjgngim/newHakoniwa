import type { ObjectResolver, SectorData } from '@/shared/terrain-types';
import { resolveMapSettings } from './settings';
import { buildTerrainCache, getTerrainCacheKey } from './terrain-cache';

function createLoadedImage(src: string): HTMLImageElement {
    const img = new Image();
    img.src = src;
    Object.defineProperty(img, 'complete', { value: true, configurable: true });
    Object.defineProperty(img, 'naturalWidth', { value: 32, configurable: true });
    return img;
}

describe('buildTerrainCache', () => {
    it('オブジェクト画像がロード済みなら地形の上へ layerId 昇順に drawImage で描画する', () => {
        const sector: SectorData = {
            sectorId: 1,
            mapWidth: 2,
            mapHeight: 1,
            terrainGrid: [[{ type: 'plains' }, { type: 'sea' }]],
            objects: [
                { id: 'obj-top', coordinate: { x: 0, y: 0 }, layerId: 2, objectType: 'town', scale: 12000 },
                { id: 'obj-base', coordinate: { x: 0, y: 0 }, layerId: 1, objectType: 'woods', scale: 500 },
            ],
            units: [],
        };

        const settings = resolveMapSettings({
            terrainImages: { plains: '/plains.gif', sea: '/sea.gif' },
            objectImages: { woods: '/woods.gif', town_city: '/city.gif' },
        });

        const images = new Map<string, HTMLImageElement>([
            ['/plains.gif', createLoadedImage('/plains.gif')],
            ['/sea.gif', createLoadedImage('/sea.gif')],
            ['/woods.gif', createLoadedImage('/woods.gif')],
            ['/city.gif', createLoadedImage('/city.gif')],
        ]);

        const resolveObject: ObjectResolver = (obj) =>
            obj.objectType === 'town'
                ? { imageKey: 'town_city', name: '都市', shortLabel: '都', scaleText: '12,000人' }
                : { imageKey: 'woods', name: '森', shortLabel: '森', scaleText: '500本' };

        const drawOrder: string[] = [];
        const originalCreateElement = document.createElement.bind(document);
        const createSpy = vi.spyOn(document, 'createElement').mockImplementation((tagName: string) => {
            const el = originalCreateElement(tagName);
            if (el instanceof HTMLCanvasElement) {
                const origGetContext = el.getContext.bind(el);
                vi.spyOn(el, 'getContext').mockImplementation((contextId: string) => {
                    if (contextId !== '2d') return null;
                    const ctx = origGetContext('2d');
                    if (ctx) {
                        vi.spyOn(ctx, 'drawImage').mockImplementation((img: CanvasImageSource) => {
                            if (img instanceof HTMLImageElement) {
                                drawOrder.push(img.getAttribute('src') ?? img.src);
                            }
                        });
                    }
                    return ctx;
                });
            }
            return el;
        });

        try {
            buildTerrainCache({ sector, settings, images, resolveObject });
            expect(drawOrder).toEqual(['/plains.gif', '/sea.gif', '/woods.gif', '/city.gif']);
        } finally {
            createSpy.mockRestore();
        }
    });

    it('画像未登録・未ロード時でもクラッシュせず、半透明枠と shortLabel を描画する', () => {
        const sector: SectorData = {
            sectorId: 1,
            mapWidth: 1,
            mapHeight: 1,
            terrainGrid: [[{ type: 'sea' }]],
            objects: [{ id: 'obj-1', coordinate: { x: 0, y: 0 }, layerId: 1, objectType: 'oil_field' }],
            units: [],
        };

        const settings = resolveMapSettings({});
        const images = new Map<string, HTMLImageElement>();
        const resolveObject: ObjectResolver = () => ({
            imageKey: 'oil_field',
            name: '海底油田',
            shortLabel: '油',
        });

        const fillTextCalls: string[] = [];
        const originalCreateElement = document.createElement.bind(document);
        const createSpy = vi.spyOn(document, 'createElement').mockImplementation((tagName: string) => {
            const el = originalCreateElement(tagName);
            if (el instanceof HTMLCanvasElement) {
                const origGetContext = el.getContext.bind(el);
                vi.spyOn(el, 'getContext').mockImplementation((contextId: string) => {
                    if (contextId !== '2d') return null;
                    const ctx = origGetContext('2d');
                    if (ctx) {
                        vi.spyOn(ctx, 'fillText').mockImplementation((text: string) => {
                            fillTextCalls.push(text);
                        });
                    }
                    return ctx;
                });
            }
            return el;
        });

        try {
            const cache = buildTerrainCache({ sector, settings, images, resolveObject });
            expect(cache.width).toBeGreaterThan(0);
            expect(fillTextCalls).toContain('油');
        } finally {
            createSpy.mockRestore();
        }
    });
});

describe('getTerrainCacheKey', () => {
    it('sector.objects や terrainGrid の変化に応じてキャッシュキーが変化する', () => {
        const baseSector: SectorData = {
            sectorId: 1,
            mapWidth: 2,
            mapHeight: 1,
            terrainGrid: [[{ type: 'sea' }, { type: 'plains' }]],
            objects: [{ id: 'obj-1', coordinate: { x: 1, y: 0 }, layerId: 1, objectType: 'town', scale: 1000 }],
            units: [],
        };
        const settings = resolveMapSettings({});
        const images = new Map<string, HTMLImageElement>();

        const key1 = getTerrainCacheKey(baseSector, settings, images);

        const updatedScaleSector: SectorData = {
            ...baseSector,
            objects: [{ id: 'obj-1', coordinate: { x: 1, y: 0 }, layerId: 1, objectType: 'town', scale: 12000 }],
        };
        const key2 = getTerrainCacheKey(updatedScaleSector, settings, images);

        const updatedTerrainSector: SectorData = {
            ...baseSector,
            terrainGrid: [[{ type: 'shallow' }, { type: 'plains' }]],
        };
        const key3 = getTerrainCacheKey(updatedTerrainSector, settings, images);

        expect(key1).not.toBe(key2);
        expect(key1).not.toBe(key3);
    });
});
