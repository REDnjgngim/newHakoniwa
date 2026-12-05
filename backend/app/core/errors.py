class NotFoundError(Exception):
    """対象リソースが存在しない場合の例外。"""


class DomainValidationError(Exception):
    """ドメイン検証エラー例外。"""

    def __init__(self, code: str, message: str, index: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.index = index
