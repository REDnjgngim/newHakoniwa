import argparse
import json
import sys
from pathlib import Path

# どのディレクトリから実行されても backend/app を解決できるようにする
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.main import app  # noqa: E402


def export_openapi(output_path: Path) -> None:
    """FastAPI アプリケーションの OpenAPI スキーマを JSON ファイルとして書き出す。"""
    schema = app.openapi()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(schema, indent=2, ensure_ascii=False) + "\n"
    output_path.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export FastAPI OpenAPI schema to JSON.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("../frontend/src/shared/api/generated/openapi.json"),
        help="出力先 JSON ファイルパス",
    )
    args = parser.parse_args()
    export_openapi(args.output)


if __name__ == "__main__":
    main()
