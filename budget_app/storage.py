
import json
from dataclasses import asdict
from pathlib import Path
from typing import Iterator

from .models import Transaction


# 데이터를 저장할 기본 폴더
DATA_DIR = Path("data")

# 데이터를 저장할 파일 3개
TRANSACTIONS_FILE = DATA_DIR / "transactions.jsonl"
CATEGORIES_FILE = DATA_DIR / "categories.jsonl"
BUDGETS_FILE = DATA_DIR / "budgets.jsonl"


# 기본 카테고리
DEFAULT_CATEGORIES = [
    "food",
    "transport",
    "rent",
    "salary",
    "etc",
]


def set_data_dir(data_dir: str | Path) -> None:
    """데이터 저장 폴더와 파일 경로를 변경합니다."""
    global DATA_DIR
    global TRANSACTIONS_FILE
    global CATEGORIES_FILE
    global BUDGETS_FILE

    DATA_DIR = Path(data_dir)

    TRANSACTIONS_FILE = DATA_DIR / "transactions.jsonl"
    CATEGORIES_FILE = DATA_DIR / "categories.jsonl"
    BUDGETS_FILE = DATA_DIR / "budgets.jsonl"


def initialize_data_files(data_dir: str | Path | None = None) -> None:
    """데이터 폴더와 파일을 준비합니다."""
    if data_dir is not None:
        set_data_dir(data_dir)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    TRANSACTIONS_FILE.touch(exist_ok=True)
    BUDGETS_FILE.touch(exist_ok=True)

    if not CATEGORIES_FILE.exists() or CATEGORIES_FILE.stat().st_size == 0:
        with CATEGORIES_FILE.open("w", encoding="utf-8") as file:
            for category in DEFAULT_CATEGORIES:
                file.write(
                    json.dumps(category, ensure_ascii=False) + "\n"
                )


def save_transaction(transaction: Transaction) -> None:
    """거래 한 건을 파일에 추가로 저장합니다."""
    with TRANSACTIONS_FILE.open("a", encoding="utf-8") as file:
        data = asdict(transaction)
        file.write(json.dumps(data, ensure_ascii=False) + "\n")


def iter_transactions() -> Iterator[Transaction]:
    """저장된 거래를 한 건씩 읽어 전달합니다."""
    with TRANSACTIONS_FILE.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                data = json.loads(line)

                if not isinstance(data, dict):
                    raise ValueError("거래 데이터 형식이 올바르지 않습니다.")

                yield Transaction(**data)

            except (json.JSONDecodeError, TypeError) as error:
                raise ValueError(
                    f"거래 파일의 {line_number}번째 줄을 읽을 수 없습니다."
                ) from error
