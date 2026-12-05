from app.realms.classic.masters.definitions import CommandType
from app.realms.classic.reservations.schemas import CoordinateSchema, ReservationCommandSchema
from app.realms.classic.reservations.validation import validate_commands

COMMAND_HAS_COORDINATE = {
    "LEVELING": True,
    "RECRUIT": False,
}


def _make_command(
    command_id: str,
    command_code: str = "LEVELING",
    coordinate: tuple[int, int] | None = (0, 0),
) -> ReservationCommandSchema:
    return ReservationCommandSchema(
        id=command_id,
        command_code=command_code,
        command_type=CommandType.NORMAL,
        name="テストコマンド",
        coordinate=(
            CoordinateSchema(x=coordinate[0], y=coordinate[1]) if coordinate is not None else None
        ),
        estimated_turn=1,
        estimated_funds_delta=-100,
    )


def test_validate_commands_accepts_valid_boundaries() -> None:
    """空配列・上限ちょうど・マップ境界座標が検証を通過することを確認する。"""
    assert validate_commands([], COMMAND_HAS_COORDINATE, 12, 12, 30) is None

    commands = [
        _make_command("cmd-0", "LEVELING", (0, 0)),
        _make_command("cmd-1", "LEVELING", (11, 11)),
        *[_make_command(f"cmd-{i}", "RECRUIT", None) for i in range(2, 30)],
    ]
    assert len(commands) == 30
    assert validate_commands(commands, COMMAND_HAS_COORDINATE, 12, 12, 30) is None


def test_validate_commands_allows_coordinate_when_not_required() -> None:
    """座標を持たないコマンドに座標が付いていてもエラーにならないことを確認する。"""
    commands = [_make_command("cmd-0", "RECRUIT", (3, 4))]

    issue = validate_commands(commands, COMMAND_HAS_COORDINATE, 12, 12, 30)

    assert issue is None


def test_validate_commands_rejects_too_many_commands() -> None:
    """予約上限を超えた場合に TOO_MANY_COMMANDS を返すことを確認する。"""
    commands = [_make_command(f"cmd-{i}", "RECRUIT", None) for i in range(31)]

    issue = validate_commands(commands, COMMAND_HAS_COORDINATE, 12, 12, 30)

    assert issue is not None
    assert issue.code == "TOO_MANY_COMMANDS"
    assert issue.index is None


def test_validate_commands_rejects_duplicate_command_id() -> None:
    """予約 ID が重複している場合に DUPLICATE_COMMAND_ID を返すことを確認する。"""
    commands = [
        _make_command("dup-id", "RECRUIT", None),
        _make_command("dup-id", "LEVELING", (1, 1)),
    ]

    issue = validate_commands(commands, COMMAND_HAS_COORDINATE, 12, 12, 30)

    assert issue is not None
    assert issue.code == "DUPLICATE_COMMAND_ID"
    assert issue.index == 1


def test_validate_commands_rejects_unknown_command_code() -> None:
    """未知のコマンドコードの場合に UNKNOWN_COMMAND_CODE を返すことを確認する。"""
    commands = [_make_command("cmd-0", "UNKNOWN_CMD", None)]

    issue = validate_commands(commands, COMMAND_HAS_COORDINATE, 12, 12, 30)

    assert issue is not None
    assert issue.code == "UNKNOWN_COMMAND_CODE"
    assert issue.index == 0


def test_validate_commands_rejects_missing_coordinate() -> None:
    """座標必須コマンドで座標が未指定の場合に COORDINATE_REQUIRED を返すことを確認する。"""
    commands = [_make_command("cmd-0", "LEVELING", None)]

    issue = validate_commands(commands, COMMAND_HAS_COORDINATE, 12, 12, 30)

    assert issue is not None
    assert issue.code == "COORDINATE_REQUIRED"
    assert issue.index == 0


def test_validate_commands_rejects_out_of_range_coordinates() -> None:
    """座標がマップ範囲外の場合に COORDINATE_OUT_OF_RANGE を返すことを確認する。"""
    out_of_range_cases = [
        (12, 0),
        (0, 12),
        (-1, 0),
        (0, -1),
    ]
    for coord in out_of_range_cases:
        commands = [_make_command("cmd-0", "LEVELING", coord)]
        issue = validate_commands(commands, COMMAND_HAS_COORDINATE, 12, 12, 30)
        assert issue is not None
        assert issue.code == "COORDINATE_OUT_OF_RANGE"
        assert issue.index == 0
