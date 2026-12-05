from collections.abc import Callable
from dataclasses import dataclass

from fastapi import APIRouter


@dataclass(frozen=True, slots=True)
class RealmDefinition:
    """登録済み realm の定義情報。"""

    realm_id: int
    slug: str
    router: APIRouter
    register_models: Callable[[], None]
