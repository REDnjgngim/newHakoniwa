from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """アプリケーション全体の設定。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite:///./newhakoniwa.db"


@lru_cache
def get_settings() -> Settings:
    """キャッシュ済みの設定インスタンスを返す。"""
    return Settings()
