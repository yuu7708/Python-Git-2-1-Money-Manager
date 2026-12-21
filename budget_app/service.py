
import json
import csv
import os

from pathlib import Path
from dataclasses import asdict, replace
from datetime import datetime
from typing import Iterator

from .decorators import measure_time
from .models import Transaction
from . import storage
from .storage import iter_transactions, save_transaction


def load_categories() -> list[str]:
    """등록된 카테고리를 불러옵니다."""
    categories = []

    with storage.CATEGORIES_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                categories.append(json.loads(line))

    return categories


def create_transaction(
    transaction_type: str,
    transaction_date: str,
    category: str,
    amount: int,
    memo: str = "",
    tags: list[str] | None = None,
) -> Transaction:
    """새로운 거래를 만들고 저장합니다."""

    if transaction_type not in ("income", "expense"):
        raise ValueError("타입은 income 또는 expense여야 합니다.")

    try:
        datetime.strptime(transaction_date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("날짜는 YYYY-MM-DD 형식으로 입력하세요.")

    if amount <= 0:
        raise ValueError("금액은 0보다 커야 합니다.")

    if category not in load_categories():
        raise ValueError("등록되지 않은 카테고리입니다.")

    last_number = 0

    for transaction in iter_transactions():
        try:
            number = int(transaction.id.split("-")[-1])
            last_number = max(last_number, number)
        except ValueError:
            continue

    transaction_id = f"TX-{last_number + 1:06d}"

    transaction = Transaction(
        id=transaction_id,
        type=transaction_type,
        date=transaction_date,
        amount=amount,
        category=category,
        memo=memo,
        tags=tags or [],
    )

    save_transaction(transaction)

    return transaction


def add_category(category: str) -> None:
    """새로운 카테고리를 등록합니다."""
    category = category.strip()

    if not category:
        raise ValueError("카테고리 이름을 입력하세요.")

    categories = load_categories()

    if category in categories:
        raise ValueError("이미 등록된 카테고리입니다.")

    with storage.CATEGORIES_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(category, ensure_ascii=False) + "\n")


def remove_category(category: str) -> None:
    """사용하지 않는 카테고리를 삭제합니다."""
    categories = load_categories()

    if category not in categories:
        raise ValueError("등록되지 않은 카테고리입니다.")

    for transaction in iter_transactions():
        if transaction.category == category:
            raise ValueError(
                "거래 내역에서 사용 중인 카테고리는 삭제할 수 없습니다."
            )

    remaining = [
        item for item in categories if item != category
    ]

    with storage.CATEGORIES_FILE.open("w", encoding="utf-8") as file:
        for item in remaining:
            file.write(json.dumps(item, ensure_ascii=False) + "\n")


def search_transactions(
    from_date: str | None = None,
    to_date: str | None = None,
    category: str | None = None,
    transaction_type: str | None = None,
    query: str | None = None,
    tag: str | None = None,
) -> Iterator[Transaction]:
    """조건에 맞는 거래를 한 건씩 검색합니다."""

    if from_date:
        try:
            datetime.strptime(from_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("시작 날짜는 YYYY-MM-DD 형식으로 입력하세요.")

    if to_date:
        try:
            datetime.strptime(to_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("종료 날짜는 YYYY-MM-DD 형식으로 입력하세요.")

    if from_date and to_date and from_date > to_date:
        raise ValueError("시작 날짜가 종료 날짜보다 늦을 수 없습니다.")

    if transaction_type and transaction_type not in ("income", "expense"):
        raise ValueError("타입은 income 또는 expense여야 합니다.")

    for transaction in iter_transactions():

        if from_date and transaction.date < from_date:
            continue

        if to_date and transaction.date > to_date:
            continue

        if category and transaction.category != category:
            continue

        if transaction_type and transaction.type != transaction_type:
            continue

        if query and query.casefold() not in transaction.memo.casefold():
            continue

        if tag and tag.casefold() not in [
            item.casefold() for item in transaction.tags
        ]:
            continue

        yield transaction


def update_transaction(
    transaction_id: str,
    transaction_date: str | None = None,
    transaction_type: str | None = None,
    category: str | None = None,
    amount: int | None = None,
    memo: str | None = None,
    tags: list[str] | None = None,
) -> bool:
    """기존 거래를 수정하고 안전하게 저장합니다."""

    temp_file = storage.TRANSACTIONS_FILE.with_name("transactions.tmp")
    found = False

    try:
        with temp_file.open("w", encoding="utf-8") as file:
            for current in iter_transactions():
                if current.id == transaction_id:
                    new_date = transaction_date or current.date
                    new_type = transaction_type or current.type
                    new_category = category or current.category
                    new_amount = (
                        amount if amount is not None else current.amount
                    )

                    try:
                        datetime.strptime(new_date, "%Y-%m-%d")
                    except ValueError:
                        raise ValueError(
                            "날짜는 YYYY-MM-DD 형식으로 입력하세요."
                        )

                    if new_type not in ("income", "expense"):
                        raise ValueError(
                            "타입은 income 또는 expense여야 합니다."
                        )

                    if new_amount <= 0:
                        raise ValueError("금액은 0보다 커야 합니다.")

                    if new_category not in load_categories():
                        raise ValueError("등록되지 않은 카테고리입니다.")

                    current = replace(
                        current,
                        date=new_date,
                        type=new_type,
                        category=new_category,
                        amount=new_amount,
                        memo=current.memo if memo is None else memo,
                        tags=current.tags if tags is None else tags,
                    )

                    found = True

                file.write(
                    json.dumps(asdict(current), ensure_ascii=False) + "\n"
                )

        if found:
            os.replace(temp_file, storage.TRANSACTIONS_FILE)
        else:
            temp_file.unlink(missing_ok=True)

        return found

    except Exception:
        temp_file.unlink(missing_ok=True)
        raise


def delete_transaction(transaction_id: str) -> bool:
    """거래를 삭제하고 파일을 안전하게 교체합니다."""

    temp_file = storage.TRANSACTIONS_FILE.with_name("transactions.tmp")
    found = False

    try:
        with temp_file.open("w", encoding="utf-8") as file:
            for transaction in iter_transactions():
                if transaction.id == transaction_id:
                    found = True
                    continue

                file.write(
                    json.dumps(asdict(transaction), ensure_ascii=False) + "\n"
                )

        if found:
            os.replace(temp_file, storage.TRANSACTIONS_FILE)
        else:
            temp_file.unlink(missing_ok=True)

        return found

    except Exception:
        temp_file.unlink(missing_ok=True)
        raise


@measure_time
def get_month_summary(month: str, top: int = 3) -> dict:
    """월별 수입과 지출을 계산합니다."""

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        raise ValueError("월은 YYYY-MM 형식으로 입력하세요.")

    if top <= 0:
        raise ValueError("TOP 개수는 1 이상이어야 합니다.")

    total_income = 0
    total_expense = 0
    category_expenses = {}

    for transaction in iter_transactions():
        if not transaction.date.startswith(month):
            continue

        if transaction.type == "income":
            total_income += transaction.amount

        elif transaction.type == "expense":
            total_expense += transaction.amount

            category = transaction.category
            category_expenses[category] = (
                category_expenses.get(category, 0)
                + transaction.amount
            )

    top_categories = sorted(
        category_expenses.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:top]

    return {
        "month": month,
        "income": total_income,
        "expense": total_expense,
        "balance": total_income - total_expense,
        "top_categories": top_categories,
    }


def set_month_budget(month: str, amount: int) -> None:
    """월별 예산을 저장하거나 수정합니다."""

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        raise ValueError("월은 YYYY-MM 형식으로 입력하세요.")

    if amount <= 0:
        raise ValueError("예산은 0보다 커야 합니다.")

    budgets = []

    if storage.BUDGETS_FILE.exists():
        with storage.BUDGETS_FILE.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    budgets.append(json.loads(line))

    budgets = [
        budget for budget in budgets
        if budget["month"] != month
    ]

    budgets.append({
        "month": month,
        "amount": amount,
    })

    with storage.BUDGETS_FILE.open("w", encoding="utf-8") as file:
        for budget in budgets:
            file.write(
                json.dumps(budget, ensure_ascii=False) + "\n"
            )

    print(f"[저장 완료] {month} 예산 {amount:,}원")


def get_month_budget(month: str) -> int | None:
    """특정 월에 설정된 예산을 불러옵니다."""

    if not storage.BUDGETS_FILE.exists():
        return None

    with storage.BUDGETS_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            budget = json.loads(line)

            if budget["month"] == month:
                return budget["amount"]

    return None



def import_transactions(csv_path: str) -> tuple[int, int]:
    """CSV 파일에서 거래 내역을 가져옵니다. 중복 거래는 건너뜁니다."""

    path = Path(csv_path)

    if not path.is_file():
        raise FileNotFoundError(f"CSV 파일을 찾을 수 없습니다: {csv_path}")

    required_columns = {"date", "type", "category", "amount"}
    imported_rows = []
    categories = load_categories()

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("CSV 파일에 헤더가 없습니다.")

        missing = required_columns - set(reader.fieldnames)

        if missing:
            raise ValueError(
                f"필수 CSV 항목이 없습니다: {', '.join(sorted(missing))}"
            )

        for row_number, row in enumerate(reader, start=2):
            date = (row.get("date") or "").strip()
            transaction_type = (row.get("type") or "").strip()
            category = (row.get("category") or "").strip()
            amount_text = (row.get("amount") or "").strip()
            memo = (row.get("memo") or "").strip()
            tag_text = (row.get("tags") or "").strip()

            try:
                datetime.strptime(date, "%Y-%m-%d")
                amount = int(amount_text)
            except ValueError:
                raise ValueError(
                    f"CSV {row_number}번째 줄의 날짜 또는 금액이 올바르지 않습니다."
                )

            if transaction_type not in ("income", "expense"):
                raise ValueError(
                    f"CSV {row_number}번째 줄의 거래 타입이 올바르지 않습니다."
                )

            if amount <= 0:
                raise ValueError(
                    f"CSV {row_number}번째 줄의 금액은 양수여야 합니다."
                )

            if category not in categories:
                raise ValueError(
                    f"CSV {row_number}번째 줄의 카테고리가 등록되어 있지 않습니다."
                )

            tags = [
                item.strip()
                for item in tag_text.split(",")
                if item.strip()
            ]

            imported_rows.append({
                "date": date,
                "type": transaction_type,
                "category": category,
                "amount": amount,
                "memo": memo,
                "tags": tags,
            })

    def make_key(row):
        return (
            row["date"],
            row["type"],
            row["category"],
            row["amount"],
            row["memo"],
            tuple(sorted(row["tags"])),
        )

    existing_keys = {
        make_key({
            "date": transaction.date,
            "type": transaction.type,
            "category": transaction.category,
            "amount": transaction.amount,
            "memo": transaction.memo,
            "tags": transaction.tags,
        })
        for transaction in iter_transactions()
    }

    imported_count = 0
    skipped_count = 0

    for row in imported_rows:
        key = make_key(row)

        if key in existing_keys:
            skipped_count += 1
            continue

        create_transaction(
            transaction_type=row["type"],
            transaction_date=row["date"],
            category=row["category"],
            amount=row["amount"],
            memo=row["memo"],
            tags=row["tags"],
        )

        existing_keys.add(key)
        imported_count += 1

    return imported_count, skipped_count



def export_transactions(
    csv_path: str,
    month: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
) -> int:
    """조건에 맞는 거래를 CSV 파일로 내보냅니다."""

    if month:
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError:
            raise ValueError("월은 YYYY-MM 형식으로 입력하세요.")

        if from_date or to_date:
            raise ValueError("월 또는 날짜 범위 중 하나만 선택하세요.")

    elif from_date and to_date:
        try:
            datetime.strptime(from_date, "%Y-%m-%d")
            datetime.strptime(to_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("날짜는 YYYY-MM-DD 형식으로 입력하세요.")

        if from_date > to_date:
            raise ValueError("시작 날짜가 종료 날짜보다 늦을 수 없습니다.")

    else:
        raise ValueError("월 또는 시작일과 종료일을 입력해야 합니다.")

    count = 0

    with Path(csv_path).open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        fieldnames = [
            "date", "type", "category", "amount", "memo", "tags"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for transaction in iter_transactions():
            if month and not transaction.date.startswith(month):
                continue

            if from_date and transaction.date < from_date:
                continue

            if to_date and transaction.date > to_date:
                continue

            writer.writerow({
                "date": transaction.date,
                "type": transaction.type,
                "category": transaction.category,
                "amount": transaction.amount,
                "memo": transaction.memo,
                "tags": ",".join(transaction.tags),
            })

            count += 1

    return count
