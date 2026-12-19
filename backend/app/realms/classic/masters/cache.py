from collections.abc import Mapping
from dataclasses import dataclass
from threading import RLock
from types import MappingProxyType

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.realms.classic.masters.definitions import CommandType
from app.realms.classic.masters.models import (
    ClassicCommandMaster,
    ClassicLayerMaster,
    ClassicTerrainMaster,
)


@dataclass(frozen=True, slots=True)
class CachedTerrainMaster:
    """キャッシュ済みの地形マスタ。"""

    terrain_type: str
    name: str


@dataclass(frozen=True, slots=True)
class CachedLayerMaster:
    """キャッシュ済みのレイヤーマスタ。"""

    layer_id: int
    name: str
    category: str
    display_order: int


@dataclass(frozen=True, slots=True)
class CachedCommandMaster:
    """キャッシュ済みのコマンドマスタ。"""

    command_code: str
    name: str
    command_type: CommandType
    has_coordinate: bool
    cost: int


@dataclass(frozen=True, slots=True)
class ClassicMastersSnapshot:
    """3 マスタの一貫したスナップショット。"""

    terrains: tuple[CachedTerrainMaster, ...]
    layers: tuple[CachedLayerMaster, ...]
    commands: tuple[CachedCommandMaster, ...]
    commands_by_code: Mapping[str, CachedCommandMaster]
    command_has_coordinate: Mapping[str, bool]


class ClassicMastersCache:
    """DB のマスタテーブルを正とし、更新フラグで再読込を制御するキャッシュ。"""

    def __init__(self) -> None:
        self._lock = RLock()
        self._snapshot: ClassicMastersSnapshot | None = None
        self._needs_refresh: bool = True

    def get_snapshot(self, db: Session) -> ClassicMastersSnapshot:
        """キャッシュ済みスナップショットを返す。未読込または要更新時は DB から再読込する。"""
        with self._lock:
            if self._snapshot is None or self._needs_refresh:
                self._snapshot = self._load_from_db(db)
                self._needs_refresh = False
            return self._snapshot

    def invalidate(self) -> None:
        """次回アクセス時に DB から再読込するよう更新フラグを立てる。"""
        with self._lock:
            self._needs_refresh = True

    def reset(self) -> None:
        """キャッシュを完全に破棄し、初期状態に戻す（テスト用）。"""
        with self._lock:
            self._snapshot = None
            self._needs_refresh = True

    def _load_from_db(self, db: Session) -> ClassicMastersSnapshot:
        terrain_rows = db.scalars(
            select(ClassicTerrainMaster).order_by(ClassicTerrainMaster.terrain_type.asc())
        ).all()
        layer_rows = db.scalars(
            select(ClassicLayerMaster).order_by(ClassicLayerMaster.display_order.asc())
        ).all()
        command_rows = db.scalars(
            select(ClassicCommandMaster).order_by(ClassicCommandMaster.command_code.asc())
        ).all()

        terrains = tuple(
            CachedTerrainMaster(
                terrain_type=row.terrain_type,
                name=row.name,
            )
            for row in terrain_rows
        )
        layers = tuple(
            CachedLayerMaster(
                layer_id=row.layer_id,
                name=row.name,
                category=row.category,
                display_order=row.display_order,
            )
            for row in layer_rows
        )
        commands = tuple(
            CachedCommandMaster(
                command_code=row.command_code,
                name=row.name,
                command_type=row.command_type,
                has_coordinate=row.has_coordinate,
                cost=row.cost,
            )
            for row in command_rows
        )
        commands_by_code = MappingProxyType({cmd.command_code: cmd for cmd in commands})
        command_has_coordinate = MappingProxyType(
            {cmd.command_code: cmd.has_coordinate for cmd in commands}
        )
        return ClassicMastersSnapshot(
            terrains=terrains,
            layers=layers,
            commands=commands,
            commands_by_code=commands_by_code,
            command_has_coordinate=command_has_coordinate,
        )


_masters_cache = ClassicMastersCache()


def get_masters_snapshot(db: Session) -> ClassicMastersSnapshot:
    """クラシック箱庭のマスタスナップショットを取得する。"""
    return _masters_cache.get_snapshot(db)


def invalidate_masters_cache() -> None:
    """クラシック箱庭のマスタキャッシュへ更新フラグを立てる。"""
    _masters_cache.invalidate()


def reset_masters_cache() -> None:
    """クラシック箱庭のマスタキャッシュを初期化する（テスト用）。"""
    _masters_cache.reset()
