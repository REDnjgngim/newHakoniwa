from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db.session import get_db

DbSession = Annotated[Session, Depends(get_db)]


def get_db_transaction(db: DbSession) -> Generator[Session]:
    """リクエスト単位でトランザクション（commit / rollback）を管理する DB セッションを提供する。"""
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


DbTransactionSession = Annotated[Session, Depends(get_db_transaction)]
