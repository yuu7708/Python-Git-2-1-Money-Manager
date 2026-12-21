
import json
import os
import shutil

from contextlib import contextmanager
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

@contextmanager
def transaction_file_lock():
    """프로그램 간 거래 파일 변경 충돌을 방지합니다."""
    lock_file = TRANSACTIONS_FILE.with_name("transactions.lock")
    lock_file.touch(exist_ok=True)

    with lock_file.open("r+b") as file:
        if os.name == "nt":
            import msvcrt

            file.seek(0, os.SEEK_END)

            if file.tell() == 0:
                file.write(b"0")
                file.flush()

            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_LOCK, 1)

            try:
                yield
            finally:
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(file.fileno(), fcntl.LOCK_EX)

            try:
                yield
            finally:
                fcntl.flock(file.fileno(), fcntl.LOCK_UN)


def replace_transaction_file(temp_file: Path) -> None:
    """거래 파일을 백업한 뒤 교체하고 실패 시 복구합니다."""
    original_file = TRANSACTIONS_FILE
    backup_file = original_file.with_name(original_file.name + ".bak")
    backup_temp = backup_file.with_name(backup_file.name + ".tmp")
    recovery_file = original_file.with_name(
        original_file.name + ".recovery.tmp"
    )

    if not temp_file.is_file():
        raise FileNotFoundError("교체할 임시 거래 파일이 없습니다.")

    backup_created = False

    try:
        # 기존 파일이 있으면 백업을 먼저 생성합니다.
        if original_file.exists():
            shutil.copy2(original_file, backup_temp)
            os.replace(backup_temp, backup_file)
            backup_created = True

        # 새 거래 파일로 교체합니다.
        os.replace(temp_file, original_file)

    except OSError:
        # 이번 작업에서 백업이 정상적으로 생성된 경우에만 복구합니다.
        if backup_created:
            try:
                shutil.copy2(backup_file, recovery_file)
                os.replace(recovery_file, original_file)
            except OSError as recovery_error:
                raise OSError(
                    "거래 파일 교체에 실패했고 백업 복구도 실패했습니다. "
                    f"백업 파일을 확인하세요: {backup_file}"
                ) from recovery_error

        raise

    finally:
        # 남아 있는 임시 파일을 정리합니다.
        for path in (backup_temp, recovery_file):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
