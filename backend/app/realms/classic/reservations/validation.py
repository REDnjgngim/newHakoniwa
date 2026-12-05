from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.realms.classic.reservations.schemas import ReservationCommandInput


@dataclass(frozen=True, slots=True)
class CommandValidationIssue:
    """予約コマンドのドメイン検証エラー内容。"""

    code: str
    message: str
    index: int | None = None


def validate_commands(
    commands: Sequence[ReservationCommandInput],
    command_has_coordinate: Mapping[str, bool],
    map_width: int,
    map_height: int,
    max_commands: int,
) -> CommandValidationIssue | None:
    """予約コマンド配列を検証し、最初のエラーを返す（問題なければ None）。"""
    if len(commands) > max_commands:
        return CommandValidationIssue(
            code="TOO_MANY_COMMANDS",
            message=f"予約は最大{max_commands}件までです",
            index=None,
        )

    seen_ids: set[str] = set()
    for index, command in enumerate(commands):
        if command.id in seen_ids:
            return CommandValidationIssue(
                code="DUPLICATE_COMMAND_ID",
                message=f"予約IDが重複しています: {command.id}",
                index=index,
            )
        seen_ids.add(command.id)

        if command.command_code not in command_has_coordinate:
            return CommandValidationIssue(
                code="UNKNOWN_COMMAND_CODE",
                message=f"未知のコマンドコードです: {command.command_code}",
                index=index,
            )

        has_coordinate = command_has_coordinate[command.command_code]
        if has_coordinate:
            if command.coordinate is None:
                return CommandValidationIssue(
                    code="COORDINATE_REQUIRED",
                    message="座標の指定が必要なコマンドです",
                    index=index,
                )
            if not (
                0 <= command.coordinate.x < map_width and 0 <= command.coordinate.y < map_height
            ):
                return CommandValidationIssue(
                    code="COORDINATE_OUT_OF_RANGE",
                    message=(
                        f"座標がマップ範囲外です: ({command.coordinate.x}, {command.coordinate.y})"
                    ),
                    index=index,
                )

    return None
