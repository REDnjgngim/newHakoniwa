import math
from dataclasses import FrozenInstanceError

import pytest

from app.core.hex import (
    CubeCoord,
    GridBounds,
    OffsetCoord,
    cube_to_offset,
    get_hexes_within_range,
    get_neighbors,
    normalize_coord,
    offset_to_cube,
)


def _tile_center_px(coord: OffsetCoord, tile_size: float = 1.0) -> tuple[float, float]:
    """frontend/src/features/map/engine/geometry.ts の tileToPixel と同等の中心座標を返す。"""
    row_offset = tile_size / 2 if coord.y % 2 == 1 else 0.0
    px = coord.x * tile_size + row_offset + tile_size * 0.5
    py = coord.y * tile_size + tile_size * 0.5
    return px, py


def test_offset_and_cube_coords_are_immutable() -> None:
    """OffsetCoord / CubeCoord / GridBounds が不変 dataclass であることを確認する。"""
    offset = OffsetCoord(1, 2)
    cube = CubeCoord(0, 2, -2)
    bounds = GridBounds(12, 12)

    with pytest.raises(FrozenInstanceError):
        offset.x = 3  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        cube.q = 1  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        bounds.width = 10  # type: ignore[misc]


def test_cube_coord_validates_zero_sum() -> None:
    """CubeCoord が q + r + s == 0 を満たさない場合に ValueError を送出することを確認する。"""
    with pytest.raises(ValueError, match="和は 0"):
        CubeCoord(1, 1, 1)


@pytest.mark.parametrize(
    ("width", "height", "is_torus", "expected_match"),
    [
        (0, 12, False, "width"),
        (-1, 12, False, "width"),
        (12, 0, False, "height"),
        (12, -2, False, "height"),
        (12, 11, True, "偶数"),
        (11, 12, True, None),  # width が奇数でも height が偶数なら許可される
    ],
)
def test_grid_bounds_validation(
    width: int,
    height: int,
    is_torus: bool,
    expected_match: str | None,
) -> None:
    """GridBounds のサイズ制約およびトーラス時の偶数 height 制約を確認する。"""
    if expected_match is not None:
        with pytest.raises(ValueError, match=expected_match):
            GridBounds(width=width, height=height, is_torus=is_torus)
    else:
        bounds = GridBounds(width=width, height=height, is_torus=is_torus)
        assert bounds.width == width
        assert bounds.height == height
        assert bounds.is_torus is is_torus


def test_offset_cube_roundtrip() -> None:
    """負座標を含む広い範囲で offset_to_cube ⇔ cube_to_offset が完全往復することを確認する。"""
    for y in range(-5, 15):
        for x in range(-5, 15):
            original = OffsetCoord(x=x, y=y)
            cube = offset_to_cube(original)
            assert cube.q + cube.r + cube.s == 0
            assert cube_to_offset(cube) == original


def test_normalize_coord_non_torus_and_torus() -> None:
    """normalize_coord が非トーラスとトーラスで期待通り動作することを確認する。"""
    flat_bounds = GridBounds(width=12, height=12, is_torus=False)
    assert normalize_coord(OffsetCoord(0, 0), flat_bounds) == OffsetCoord(0, 0)
    assert normalize_coord(OffsetCoord(11, 11), flat_bounds) == OffsetCoord(11, 11)
    assert normalize_coord(OffsetCoord(-1, 0), flat_bounds) is None
    assert normalize_coord(OffsetCoord(0, -1), flat_bounds) is None
    assert normalize_coord(OffsetCoord(12, 5), flat_bounds) is None
    assert normalize_coord(OffsetCoord(5, 12), flat_bounds) is None

    torus_bounds = GridBounds(width=12, height=12, is_torus=True)
    assert normalize_coord(OffsetCoord(-1, -1), torus_bounds) == OffsetCoord(11, 11)
    assert normalize_coord(OffsetCoord(12, 13), torus_bounds) == OffsetCoord(0, 1)


@pytest.mark.parametrize(
    ("center", "expected_neighbors"),
    [
        # 偶数行 (y=2)
        (
            OffsetCoord(2, 2),
            {
                OffsetCoord(3, 2),
                OffsetCoord(2, 1),
                OffsetCoord(1, 1),
                OffsetCoord(1, 2),
                OffsetCoord(1, 3),
                OffsetCoord(2, 3),
            },
        ),
        # 奇数行 (y=1)
        (
            OffsetCoord(2, 1),
            {
                OffsetCoord(3, 1),
                OffsetCoord(3, 0),
                OffsetCoord(2, 0),
                OffsetCoord(1, 1),
                OffsetCoord(2, 2),
                OffsetCoord(3, 2),
            },
        ),
    ],
)
def test_get_neighbors_matches_odd_r_geometry(
    center: OffsetCoord,
    expected_neighbors: set[OffsetCoord],
) -> None:
    """偶数行・奇数行それぞれの 6 近傍が geometry.ts の odd-r 配置と一致することを確認する。"""
    bounds = GridBounds(width=12, height=12, is_torus=False)
    neighbors = get_neighbors(center, bounds)
    assert len(neighbors) == 6
    assert set(neighbors) == expected_neighbors

    # geometry.ts のタイル中心座標で、6 近傍がすべて隣接距離内に収まることも検証
    cx, cy = _tile_center_px(center)
    distances = [
        math.hypot(_tile_center_px(n)[0] - cx, _tile_center_px(n)[1] - cy) for n in neighbors
    ]
    assert all(d <= math.hypot(0.5, 1.0) + 1e-9 for d in distances)


def test_get_neighbors_at_corners_and_edges_non_torus() -> None:
    """非トーラスマップの隅・辺で範囲外が除外されることを確認する。"""
    bounds = GridBounds(width=12, height=12, is_torus=False)

    # 左上隅 (0, 0) - 偶数行なので右(1,0), 下左(無), 下右(0,1) -> 2マス
    assert set(get_neighbors(OffsetCoord(0, 0), bounds)) == {
        OffsetCoord(1, 0),
        OffsetCoord(0, 1),
    }
    # 右上隅 (11, 0) - 偶数行なので左(10,0), 下左(10,1), 下右(11,1) -> 3マス
    assert set(get_neighbors(OffsetCoord(11, 0), bounds)) == {
        OffsetCoord(10, 0),
        OffsetCoord(10, 1),
        OffsetCoord(11, 1),
    }
    # 左端奇数行 (0, 1) - 上(0,0),(1,0), 右(1,1), 下(0,2),(1,2) -> 5マス
    assert set(get_neighbors(OffsetCoord(0, 1), bounds)) == {
        OffsetCoord(0, 0),
        OffsetCoord(1, 0),
        OffsetCoord(1, 1),
        OffsetCoord(0, 2),
        OffsetCoord(1, 2),
    }
    # 右下隅 (11, 11) - 奇数行なので上(11,10), 左(10,11) -> 2マス
    assert set(get_neighbors(OffsetCoord(11, 11), bounds)) == {
        OffsetCoord(11, 10),
        OffsetCoord(10, 11),
    }


def test_get_neighbors_torus_wrap() -> None:
    """トーラスマップの端で反対側へ正しくラップすることを確認する。"""
    bounds = GridBounds(width=12, height=12, is_torus=True)

    # 左上隅 (0, 0) 偶数行の 6 近傍
    assert set(get_neighbors(OffsetCoord(0, 0), bounds)) == {
        OffsetCoord(1, 0),
        OffsetCoord(0, 11),
        OffsetCoord(11, 11),
        OffsetCoord(11, 0),
        OffsetCoord(11, 1),
        OffsetCoord(0, 1),
    }
    # 右下隅 (11, 11) 奇数行の 6 近傍
    assert set(get_neighbors(OffsetCoord(11, 11), bounds)) == {
        OffsetCoord(0, 11),
        OffsetCoord(0, 10),
        OffsetCoord(11, 10),
        OffsetCoord(10, 11),
        OffsetCoord(11, 0),
        OffsetCoord(0, 0),
    }


def test_get_hexes_within_range_counts_and_options() -> None:
    """radius=0/1/2/負数 および include_center=False の挙動を確認する。"""
    bounds = GridBounds(width=12, height=12, is_torus=False)
    center = OffsetCoord(5, 5)

    assert get_hexes_within_range(center, -1, bounds) == []
    assert get_hexes_within_range(center, 0, bounds) == [center]
    assert get_hexes_within_range(center, 0, bounds, include_center=False) == []

    # 中心から距離 1 以内: 1 + 6 = 7 マス
    r1 = get_hexes_within_range(center, 1, bounds)
    assert len(r1) == 7
    assert center in r1

    r1_no_center = get_hexes_within_range(center, 1, bounds, include_center=False)
    assert len(r1_no_center) == 6
    assert center not in r1_no_center

    # 中心から距離 2 以内: 1 + 6 + 12 = 19 マス
    r2 = get_hexes_within_range(center, 2, bounds)
    assert len(r2) == 19
    assert len(set(r2)) == 19

    # 範囲外中心でも radius=0 で空リストになる
    assert get_hexes_within_range(OffsetCoord(-1, 0), 0, bounds) == []


def test_get_hexes_within_range_torus_deduplicates() -> None:
    """小さいトーラスマップで半径が大きい場合でも重複なく全マスを返すことを確認する。"""
    bounds = GridBounds(width=4, height=4, is_torus=True)
    result = get_hexes_within_range(OffsetCoord(1, 1), 3, bounds)
    assert len(result) == 16
    assert len(set(result)) == 16
