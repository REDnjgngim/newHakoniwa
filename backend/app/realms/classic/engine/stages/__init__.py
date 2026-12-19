from collections.abc import Sequence

from app.core.engine import TurnStage, build_turn_pipeline
from app.realms.classic.engine.stages.command_execution import execute_commands_stage
from app.realms.classic.engine.stages.income_and_consumption import execute_income_and_consumption
from app.realms.classic.engine.stages.ranking_closing import execute_ranking_closing
from app.realms.classic.engine.stages.tile_growth import execute_tile_growth
from app.realms.classic.engine.stages.turn_settlement import execute_turn_settlement
from app.realms.classic.engine.stages.turn_start import execute_turn_start
from app.realms.classic.engine.state import ClassicWorldState


def build_classic_turn_pipeline(
    *,
    post_growth_extension_stages: Sequence[TurnStage[ClassicWorldState]] = (),
    post_closing_extension_stages: Sequence[TurnStage[ClassicWorldState]] = (),
) -> tuple[TurnStage[ClassicWorldState], ...]:
    """クラシック箱庭の標準ターン処理パイプラインを組み立てる。"""
    return build_turn_pipeline(
        turn_start_stages=(TurnStage(name="turn_start", execute=execute_turn_start),),
        action_and_growth_stages=(
            TurnStage(name="command_execution", execute=execute_commands_stage),
            TurnStage(name="tile_growth", execute=execute_tile_growth),
        ),
        post_growth_extension_stages=post_growth_extension_stages,
        settlement_and_closing_stages=(
            TurnStage(name="turn_settlement", execute=execute_turn_settlement),
            TurnStage(name="ranking_closing", execute=execute_ranking_closing),
        ),
        post_closing_extension_stages=post_closing_extension_stages,
        income_and_consumption_stages=(
            TurnStage(name="income_and_consumption", execute=execute_income_and_consumption),
        ),
    )


__all__ = [
    "build_classic_turn_pipeline",
    "execute_commands_stage",
    "execute_income_and_consumption",
    "execute_ranking_closing",
    "execute_tile_growth",
    "execute_turn_settlement",
    "execute_turn_start",
]
