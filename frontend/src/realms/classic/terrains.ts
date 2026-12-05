import type { TerrainMasterDto } from '@/shared/api/masters-api';
import { TERRAIN_IMAGE_MAP } from '@/shared/terrain-images';
import type { TerrainDefinition, TerrainResolver } from '@/shared/terrain-types';

export type TerrainUiMeta = {
    image?: string;
    description?: string;
};

/** フロント専有の地形 UI メタ情報（画像・説明文） */
export const CLASSIC_TERRAIN_UI_META: Record<string, TerrainUiMeta> = {
    sea: {
        image: TERRAIN_IMAGE_MAP.sea,
        description: '広大な海。埋め立てることで浅瀬にできます。',
    },
    shallow: {
        image: TERRAIN_IMAGE_MAP.shallow,
        description: '浅い海。埋め立てることで荒地にできます。',
    },
    wasteland: {
        image: TERRAIN_IMAGE_MAP.wasteland,
        description: '荒れ果てた土地。整地することで平野になります。',
    },
    plains: {
        image: TERRAIN_IMAGE_MAP.plains,
        description: '平坦な土地。農場や建物を建設できます。',
    },
    mountain: {
        image: TERRAIN_IMAGE_MAP.mountain,
        description: '険しい山。採掘場を整備できます。',
    },
};

const DEFAULT_TERRAIN_MASTERS: readonly TerrainMasterDto[] = [
    { terrainType: 'sea', name: '海' },
    { terrainType: 'shallow', name: '浅瀬' },
    { terrainType: 'wasteland', name: '荒地' },
    { terrainType: 'plains', name: '平地' },
    { terrainType: 'mountain', name: '山' },
];

/** サーバー配信の地形マスタとフロント専有の UI メタ情報を結合する */
export function mergeTerrainMasters(masters: readonly TerrainMasterDto[]): TerrainDefinition[] {
    return masters.map((master) => {
        const uiMeta = CLASSIC_TERRAIN_UI_META[master.terrainType];
        const image = uiMeta?.image ?? TERRAIN_IMAGE_MAP[master.terrainType];
        return {
            type: master.terrainType,
            name: master.name,
            ...(image !== undefined ? { image } : {}),
            ...(uiMeta?.description !== undefined ? { description: uiMeta.description } : {}),
        };
    });
}

/** 地形定義配列から TerrainResolver を生成する */
export function createTerrainResolver(terrains: readonly TerrainDefinition[]): TerrainResolver {
    const terrainByType = new Map<string, TerrainDefinition>(terrains.map((t) => [t.type, t]));
    return (type: string) => terrainByType.get(type);
}

/**
 * クラシック箱庭の土台地形定義一覧（モック・フォールバック用）
 */
export const CLASSIC_TERRAINS: readonly TerrainDefinition[] = mergeTerrainMasters(DEFAULT_TERRAIN_MASTERS);

/** 定義一覧から地形タイプIDを抽出した型 */
export type ClassicTerrainType = (typeof CLASSIC_TERRAINS)[number]['type'];

/** IDから地形定義を取得するヘルパー */
export function getClassicTerrain(type: string): TerrainDefinition | undefined {
    return CLASSIC_TERRAINS.find((t) => t.type === type);
}
