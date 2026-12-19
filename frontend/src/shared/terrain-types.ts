export type Coordinate = {
    x: number;
    y: number;
};

export type TerrainType = string;

export type TerrainDefinition = {
    type: TerrainType;
    name: string;
    description?: string;
    image?: string;
};

/** 地形種別から表示用の地形定義を引くリゾルバ（ルールごとに注入する） */
export type TerrainResolver = (type: TerrainType) => TerrainDefinition | undefined;

/** UI 表示用に解決した地形情報（未定義の地形は name に種別名が入る） */
export type TerrainDisplay = {
    name: string;
    image?: string;
};

export type TerrainCell = {
    type: TerrainType;
    hasImpactMark?: boolean;
};

export type LayerDefinition = {
    id: number;
    name: string;
    order: number;
    category?: string;
};

export type MapObject = {
    id: string;
    coordinate: Coordinate;
    layerId: number;
    objectType: string;
    scale?: number;
    level?: number;
};

/** UI 表示用に解決したオブジェクト情報 */
export type ObjectDisplay = {
    imageKey: string;
    name: string;
    image?: string;
    scaleText?: string;
    shortLabel: string;
};

/** マップオブジェクトから表示用のオブジェクト情報を解決するリゾルバ（ルールごとに注入する） */
export type ObjectResolver = (obj: MapObject) => ObjectDisplay | undefined;

export type Unit = {
    id: string;
    coordinate: Coordinate;
    layerId: number;
    category: string;
    unitTypeId: string;
    hp?: number;
};

export type SectorData = {
    sectorId: number;
    mapWidth: number;
    mapHeight: number;
    terrainGrid: TerrainCell[][];
    objects: MapObject[];
    units: Unit[];
    /** このセクター（マップ）で有効なレイヤー一覧 */
    layers?: LayerDefinition[];
};
