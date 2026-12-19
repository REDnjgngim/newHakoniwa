from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class OffsetCoord:
    """odd-r オフセット座標（奇数行が右に半マスずれる）。"""

    x: int
    y: int


@dataclass(frozen=True, slots=True)
class CubeCoord:
    """キューブ座標（q + r + s == 0 を満たす）。"""

    q: int
    r: int
    s: int

    def __post_init__(self) -> None:
        if self.q + self.r + self.s != 0:
            raise ValueError(
                f"CubeCoord の各成分の和は 0 である必要があります: "
                f"q={self.q}, r={self.r}, s={self.s}"
            )


@dataclass(frozen=True, slots=True)
class GridBounds:
    """グリッドの境界条件。"""

    width: int
    height: int
    is_torus: bool = False

    def __post_init__(self) -> None:
        if self.width <= 0:
            raise ValueError(f"width は 1 以上である必要があります: width={self.width}")
        if self.height <= 0:
            raise ValueError(f"height は 1 以上である必要があります: height={self.height}")
        # odd-r では奇数行が半マス右にずれるため、上下端を接続するには height が偶数必須
        if self.is_torus and self.height % 2 != 0:
            raise ValueError(
                f"トーラスマップでは height は偶数である必要があります: height={self.height}"
            )


def offset_to_cube(coord: OffsetCoord) -> CubeCoord:
    """odd-r オフセット座標をキューブ座標へ変換する。"""
    q = coord.x - (coord.y - (coord.y & 1)) // 2
    r = coord.y
    s = -q - r
    return CubeCoord(q=q, r=r, s=s)


def cube_to_offset(cube: CubeCoord) -> OffsetCoord:
    """キューブ座標を odd-r オフセット座標へ変換する。"""
    x = cube.q + (cube.r - (cube.r & 1)) // 2
    y = cube.r
    return OffsetCoord(x=x, y=y)


def normalize_coord(coord: OffsetCoord, bounds: GridBounds) -> OffsetCoord | None:
    """座標をグリッド境界に合わせて正規化する。範囲外（非トーラス時）は None を返す。"""
    if bounds.is_torus:
        return OffsetCoord(x=coord.x % bounds.width, y=coord.y % bounds.height)
    if coord.x < 0 or coord.x >= bounds.width or coord.y < 0 or coord.y >= bounds.height:
        return None
    return coord


def get_hexes_within_range(
    center: OffsetCoord,
    radius: int,
    bounds: GridBounds,
    *,
    include_center: bool = True,
) -> list[OffsetCoord]:
    """基準点から半径 radius 以内の有効なヘックス座標を重複なく列挙する。"""
    if radius < 0:
        return []

    center_cube = offset_to_cube(center)
    result: list[OffsetCoord] = []
    seen: set[OffsetCoord] = set()

    for dq in range(-radius, radius + 1):
        r_min = max(-radius, -dq - radius)
        r_max = min(radius, -dq + radius)
        for dr in range(r_min, r_max + 1):
            if not include_center and dq == 0 and dr == 0:
                continue
            ds = -dq - dr
            cube = CubeCoord(
                q=center_cube.q + dq,
                r=center_cube.r + dr,
                s=center_cube.s + ds,
            )
            normalized = normalize_coord(cube_to_offset(cube), bounds)
            if normalized is not None and normalized not in seen:
                seen.add(normalized)
                result.append(normalized)

    return result


def get_neighbors(center: OffsetCoord, bounds: GridBounds) -> list[OffsetCoord]:
    """基準点に隣接する有効なヘックス座標（最大 6 マス）を返す。"""
    return get_hexes_within_range(center, 1, bounds, include_center=False)
