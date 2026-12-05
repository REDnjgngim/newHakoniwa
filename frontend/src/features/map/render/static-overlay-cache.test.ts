import * as boundaryModule from './boundary-line';
import * as coordLabelsModule from './coord-labels';
import { BOUNDARY_LINE_SETTINGS, LABEL_SETTINGS } from '../engine/settings';
import { createStaticOverlayCache, getStaticOverlayCanvas, type StaticOverlayParams } from './static-overlay-cache';

function createBaseParams(): StaticOverlayParams {
    return {
        view: { offsetX: 0, offsetY: 0, scale: 1 },
        width: 400,
        height: 300,
        dpr: 1,
        mapWidth: 12,
        mapHeight: 12,
        baseTileSize: 32,
        selectedTile: { x: 2, y: 3 },
        boundaryLine: BOUNDARY_LINE_SETTINGS,
        label: LABEL_SETTINGS,
    };
}

describe('static-overlay-cache', () => {
    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('同一パラメータで連続呼び出ししたときはキャッシュを再利用し再描画しない', () => {
        const boundarySpy = vi.spyOn(boundaryModule, 'drawBoundaryLine').mockImplementation(() => {});
        const labelSpy = vi.spyOn(coordLabelsModule, 'drawCoordLabels').mockImplementation(() => {});

        const cache = createStaticOverlayCache();
        const params = createBaseParams();

        const first = getStaticOverlayCanvas(cache, params);
        const second = getStaticOverlayCanvas(cache, {
            ...params,
            view: { ...params.view },
            selectedTile: { x: 2, y: 3 },
        });

        expect(first).toBe(second);
        expect(boundarySpy).toHaveBeenCalledTimes(1);
        expect(labelSpy).toHaveBeenCalledTimes(1);
    });

    it('view / サイズ / DPR / マップサイズ / 選択座標 / 設定が変わったときだけ再生成する', () => {
        const boundarySpy = vi.spyOn(boundaryModule, 'drawBoundaryLine').mockImplementation(() => {});
        const labelSpy = vi.spyOn(coordLabelsModule, 'drawCoordLabels').mockImplementation(() => {});

        const cache = createStaticOverlayCache();
        const base = createBaseParams();

        getStaticOverlayCanvas(cache, base);
        expect(boundarySpy).toHaveBeenCalledTimes(1);

        // view 変更
        getStaticOverlayCanvas(cache, { ...base, view: { offsetX: 10, offsetY: 0, scale: 1 } });
        expect(boundarySpy).toHaveBeenCalledTimes(2);

        // サイズ変更
        getStaticOverlayCanvas(cache, { ...base, width: 500 });
        expect(boundarySpy).toHaveBeenCalledTimes(3);

        // DPR 変更
        getStaticOverlayCanvas(cache, { ...base, dpr: 2 });
        expect(boundarySpy).toHaveBeenCalledTimes(4);
        expect(cache.canvas.width).toBe(800);
        expect(cache.canvas.height).toBe(600);

        // マップサイズ変更
        getStaticOverlayCanvas(cache, { ...base, mapWidth: 16 });
        expect(boundarySpy).toHaveBeenCalledTimes(5);

        // 選択座標変更（ラベルのハイライト色が変わるため再生成が必要）
        getStaticOverlayCanvas(cache, { ...base, selectedTile: { x: 4, y: 5 } });
        expect(boundarySpy).toHaveBeenCalledTimes(6);
        expect(labelSpy).toHaveBeenCalledTimes(6);

        // 同じ選択座標で再呼び出し -> キャッシュヒット
        getStaticOverlayCanvas(cache, { ...base, selectedTile: { x: 4, y: 5 } });
        expect(boundarySpy).toHaveBeenCalledTimes(6);

        // 設定参照変更
        getStaticOverlayCanvas(cache, {
            ...base,
            selectedTile: { x: 4, y: 5 },
            boundaryLine: { ...BOUNDARY_LINE_SETTINGS },
        });
        expect(boundarySpy).toHaveBeenCalledTimes(7);
    });
});
