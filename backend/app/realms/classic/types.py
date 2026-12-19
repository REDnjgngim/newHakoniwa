from collections.abc import Mapping
from typing import TypeAlias, TypeGuard

# bool は int のサブクラスのため、先に評価させて型が潰れるのを防ぐ。
# Pydantic v2 / SQLAlchemy Mapped 互換のため PEP 695 の type 文ではなく TypeAlias を使う。
CommandParamValue: TypeAlias = bool | int | float | str  # noqa: UP040
CommandParams: TypeAlias = dict[str, CommandParamValue]  # noqa: UP040
CommandParamsMapping: TypeAlias = Mapping[str, CommandParamValue]  # noqa: UP040


def is_strict_int(value: object) -> TypeGuard[int]:
    """bool を除外して純粋な int 値かどうかを判定する。"""
    return isinstance(value, int) and not isinstance(value, bool)
