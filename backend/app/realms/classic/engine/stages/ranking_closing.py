from collections.abc import Sequence

from app.realms.classic.engine.state import ClassicWorldState


def execute_ranking_closing(world: ClassicWorldState, sector_ids: Sequence[int]) -> None:
    """人口降順（同値は更新直前順位・sector_id 昇順）でソートし順位を確定する。"""
    ranked_sectors = sorted(
        (world.sectors[sector_id] for sector_id in sector_ids),
        key=lambda sector: (-sector.population, sector.rank, sector.sector_id),
    )
    for rank, sector in enumerate(ranked_sectors, start=1):
        sector.rank = rank
