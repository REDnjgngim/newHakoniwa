# =============================================================================
# システム・基盤設定
# =============================================================================
CLASSIC_REALM_ID = 8520
SURFACE_LAYER_ID = 10
MAX_COMMAND_RESERVATIONS = 30
# ターン更新間隔（時間）
TURN_INTERVAL_HOURS = 6

# =============================================================================
# 資源の上限・初期値（単位: 資金=億円、食料=トン）
# =============================================================================
MAX_FUNDS = 9999
MAX_FOOD = 999900
# 新規島作成時の初期資金（億円・デバッグ用に上限値）
INITIAL_FUNDS = 9999
# 新規島作成時の初期食料（トン）
INITIAL_FOOD = 10000

# =============================================================================
# 新規島生成（マップ・地形バランス・初期配置）
# マップ中央の「核（初期配置エリア）」から「陸地の拡張枠」の範囲内で島を生成する。
# マップ縦横・核・拡張枠のサイズは、中央揃えのため偶数にする。
# =============================================================================
DEFAULT_MAP_WIDTH = 12
DEFAULT_MAP_HEIGHT = 12
DEFAULT_SECTOR_ID = 1
DEFAULT_ISLAND_NAME = "新しい島"

# 中央の必ず陸地になる正方形エリア（4×4 = 16 マス）。森・町・山はこの中に配置
NEW_ISLAND_CORE_SIZE = 4
# 陸地が広がれる正方形の上限枠（8×8 = 64 マス）。核サイズ以上・マップサイズ以下にする
NEW_ISLAND_GROWTH_AREA_SIZE = 8
# 生成される陸地の総マス数（最小〜最大）。核のマス数〜拡張枠のマス数の範囲内にする
NEW_ISLAND_MIN_AREA = 26
NEW_ISLAND_MAX_AREA = 35

# 周囲の陸地数がこの値以上なら必ず平地、下の値以上なら確率で平地（それ以外は荒地）
NEW_ISLAND_PLAINS_GUARANTEED_NEIGHBORS = 5
NEW_ISLAND_PLAINS_CHANCE_NEIGHBORS = 3
# 平地化確率（千分率: 600 = 60.0%）
NEW_ISLAND_PLAINS_PERMILLE = 600
# 海岸線（陸地に隣接する海）の浅瀬化確率（千分率: 600 = 60.0%）
NEW_ISLAND_SHALLOW_PERMILLE = 600

# 核エリア内に配置する初期オブジェクトの数と規模（合計数は核のマス数以内にする）
NEW_ISLAND_WOODS_COUNT = 4
NEW_ISLAND_WOODS_SCALE = 500
NEW_ISLAND_TOWN_COUNT = 2
NEW_ISLAND_TOWN_SCALE = 500
NEW_ISLAND_MOUNTAIN_COUNT = 1

# =============================================================================
# 施設規模（初期値・増築幅・上限）（単位: 人/規模）
# =============================================================================
WOODS_INITIAL_SCALE = 100
WOODS_GROWTH_STEP = 100
WOODS_MAX_SCALE = 20000

FARM_INITIAL_SCALE = 10000
FARM_UPGRADE_STEP = 2000
FARM_MAX_SCALE = 50000

FACTORY_INITIAL_SCALE = 30000
FACTORY_UPGRADE_STEP = 10000
FACTORY_MAX_SCALE = 100000

MINE_INITIAL_SCALE = 5000
MINE_UPGRADE_STEP = 5000
MINE_MAX_SCALE = 200000

TOWN_INITIAL_SCALE = 100
TOWN_CITY_THRESHOLD = 10000
TOWN_MAX_SCALE = 20000

# =============================================================================
# 確率基準・コマンド固有パラメータ（確率はすべて千分率: 10 = 1.0%）
# =============================================================================
PROBABILITY_DENOMINATOR = 1000

# 埋蔵金発見確率（千分率: 10 = 1.0%）
BURIED_TREASURE_PERMILLE = 10
# 埋蔵金獲得額の下限・上限（億円）
BURIED_TREASURE_MIN_FUNDS = 100
BURIED_TREASURE_MAX_FUNDS = 1000

# 埋め立て時の浅瀬化法則における最大隣接海マス数
SHALLOW_LAW_MAX_SEA_NEIGHBORS = 3

# 掘削の1単位コスト・最小規模（億円）
EXCAVATION_UNIT_COST = 200
EXCAVATION_MIN_SCALE = 200
# 掘削1単位あたりの油田発見確率（千分率: 10 = 1.0%）
EXCAVATION_OIL_PERMILLE_PER_UNIT = 10

# 食料輸出の単位量・下限・上限（トン）と換金額（億円）
EXPORT_FOOD_UNIT_AMOUNT = 10000
EXPORT_FOOD_MIN_AMOUNT = 10000
EXPORT_FOOD_MAX_AMOUNT = 990000
EXPORT_FOOD_FUNDS_PER_UNIT = 10

# =============================================================================
# ターン成長・収支・換金ルール
# =============================================================================
# 村・町・農場に隣接する平地への自然村発生確率（千分率: 200 = 20.0%）
NATURAL_TOWN_SPAWN_PERMILLE = 200
# 油田収益（億円）と枯渇確率（千分率: 40 = 4.0%）
OIL_FIELD_INCOME_FUNDS = 1000
OIL_FIELD_DEPLETION_PERMILLE = 40

# 人口増減の基本単位（人）
TOWN_GROWTH_UNIT = 100
# 食料不足時の人口減少幅（基本単位の倍率: -3000〜-100 人）
TOWN_SHORTAGE_DELTA_MIN_UNITS = -30
TOWN_SHORTAGE_DELTA_MAX_UNITS = -1
# 通常時の村・町の成長幅（基本単位の倍率: +100〜+1000 人）
TOWN_NORMAL_GROWTH_MIN_UNITS = 1
TOWN_NORMAL_GROWTH_MAX_UNITS = 10
# 誘致中の村・町の成長幅（基本単位の倍率: +1000〜+3000 人）
TOWN_ATTRACTED_GROWTH_MIN_UNITS = 10
TOWN_ATTRACTED_GROWTH_MAX_UNITS = 30
# 誘致中の都市（TOWN_CITY_THRESHOLD 以上）の成長幅（基本単位の倍率: +100〜+300 人）
TOWN_ATTRACTED_CITY_GROWTH_MIN_UNITS = 1
TOWN_ATTRACTED_CITY_GROWTH_MAX_UNITS = 3

# 上限超過した食料の換金レート（1000 トン = 1 億円）
EXCESS_FOOD_FUNDS_DIVISOR = 1000
# 食料生産の切り捨て単位（100 人 = 100 トン）
FARM_FOOD_PRODUCTION_UNIT = 100
# 工場・採掘場の資金収入レート（1000 人 = 1 億円）
WORKPLACE_FUNDS_DIVISOR = 1000
# 人口に対する食料消費率（20% = 100 人あたり 20 トン）
FOOD_CONSUMPTION_PERCENT = 20
