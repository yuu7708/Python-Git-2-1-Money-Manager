
import argparse
from heapq import nlargest
from datetime import datetime

from .service import (
    create_transaction,
    load_categories,
    add_category,
    remove_category,
    search_transactions,
    update_transaction,
    delete_transaction,
    get_month_summary,
    set_month_budget,
    get_month_budget,
    import_transactions,
    export_transactions,
)
from .storage import initialize_data_files, iter_transactions


def add_data_dir_option(parser: argparse.ArgumentParser) -> None:
    """데이터 저장 폴더 옵션을 추가합니다."""
    parser.add_argument(
        "-data-dir",
        default=argparse.SUPPRESS,
        help="데이터 파일을 저장할 폴더 (기본값: data)",
    )



def add_transaction() -> None:
    """사용자에게 입력받아 검증한 뒤 거래를 추가합니다."""
    print("\n========== 거래 추가 ==========")

    # 날짜 입력 및 검증
    while True:
        transaction_date = input("날짜(YYYY-MM-DD): ").strip()

        try:
            parsed_date = datetime.strptime(
                transaction_date, "%Y-%m-%d"
            )
            if parsed_date.strftime("%Y-%m-%d") != transaction_date:
                raise ValueError

            break
        except ValueError:
            print("[입력 오류] 날짜는 YYYY-MM-DD 형식으로 입력하세요.")

    # 거래 타입 입력 및 검증
    while True:
        transaction_type = input("타입(income/expense): ").strip()

        if transaction_type in ("income", "expense"):
            break

        print("[입력 오류] income 또는 expense를 입력하세요.")

    # 카테고리 입력 및 검증
    categories = load_categories()
    print("등록된 카테고리:", ", ".join(categories))

    while True:
        category = input("카테고리: ").strip()

        if category in categories:
            break

        print("[입력 오류] 등록된 카테고리 중에서 선택하세요.")

    # 금액 입력 및 검증
    while True:
        amount_text = input("금액(양수): ").strip()

        try:
            amount = int(amount_text)

            if amount <= 0:
                print("[입력 오류] 금액은 0보다 큰 숫자여야 합니다.")
                continue

            break
        except ValueError:
            print("[입력 오류] 금액은 숫자로 입력하세요.")

    memo = input("메모(선택): ").strip()

    tag_text = input("태그(쉼표로 구분, 없으면 엔터): ")
    tags = [tag.strip() for tag in tag_text.split(",") if tag.strip()]

    transaction = create_transaction(
        transaction_type=transaction_type,
        transaction_date=transaction_date,
        category=category,
        amount=amount,
        memo=memo,
        tags=tags,
    )

    print(f"\n[저장 완료] id={transaction.id}")


def list_transactions(limit: int) -> None:
    """최근 거래 내역을 조회합니다."""
    if limit <= 0:
        raise ValueError("limit는 1 이상의 숫자여야 합니다.")

    recent = nlargest(
        limit,
        iter_transactions(),
        key=lambda item: (item.date, item.id),
    )

    if not recent:
        print("등록된 거래가 없습니다.")
        return

    print("\n========== 거래 목록 ==========")

    for item in recent:
        print(
            f"{item.id} | {item.date} | {item.type} | "
            f"{item.category} | {item.amount:,}원 | {item.memo}"
        )

    print("===============================")


def show_categories() -> None:
    """등록된 카테고리를 보여줍니다."""
    print("\n========== 카테고리 목록 ==========")

    for category in load_categories():
        print(f"- {category}")

    print("==================================")


def category_menu(action: str) -> None:
    """카테고리를 추가하거나 삭제합니다."""
    if action == "list":
        show_categories()

    elif action == "add":
        category = input("추가할 카테고리 이름: ")
        add_category(category)
        print(f"[저장 완료] category={category.strip()}")

    elif action == "remove":
        category = input("삭제할 카테고리 이름: ")
        remove_category(category)
        print(f"[삭제 완료] category={category.strip()}")


def search_transactions_cli(args: argparse.Namespace) -> None:
    """조건에 맞는 거래를 검색합니다."""
    if args.limit <= 0:
        raise ValueError("limit는 1 이상의 숫자여야 합니다.")

    results = nlargest(
        args.limit,
        search_transactions(
            from_date=args.from_date,
            to_date=args.to_date,
            category=args.category,
            transaction_type=args.transaction_type,
            query=args.query,
            tag=args.tag,
        ),
        key=lambda item: (item.date, item.id),
    )

    if not results:
        print("\n검색 결과가 없습니다.")
        return

    print("\n========== 검색 결과 ==========")

    for item in results:
        print(
            f"{item.id} | {item.date} | {item.type} | "
            f"{item.category} | {item.amount:,}원 | {item.memo}"
        )

    print("===============================")


def update_transaction_cli(args: argparse.Namespace) -> None:
    """거래 내역을 수정합니다."""
    if all(
        value is None
        for value in (
            args.date,
            args.transaction_type,
            args.category,
            args.amount,
            args.memo,
            args.tags,
        )
    ):
        raise ValueError("수정할 항목을 하나 이상 입력하세요.")

    tags = None
    if args.tags is not None:
        tags = [tag.strip() for tag in args.tags.split(",") if tag.strip()]

    found = update_transaction(
        transaction_id=args.id,
        transaction_date=args.date,
        transaction_type=args.transaction_type,
        category=args.category,
        amount=args.amount,
        memo=args.memo,
        tags=tags,
    )

    if found:
        print(f"[수정 완료] id={args.id}")
    else:
        print(f"[수정 실패] 해당 거래가 없습니다. id={args.id}")


def delete_transaction_cli(args: argparse.Namespace) -> None:
    """거래 내역을 삭제합니다."""
    found = delete_transaction(args.id)

    if found:
        print(f"[삭제 완료] id={args.id}")
    else:
        print(f"[삭제 실패] 해당 거래가 없습니다. id={args.id}")


def show_month_summary(month: str, top: int) -> None:
    """월별 수입, 지출, 예산을 보여줍니다."""
    if top <= 0:
        raise ValueError("top은 1 이상의 숫자여야 합니다.")

    result = get_month_summary(month, top)

    print(f"\n========== {month} 월별 요약 ==========")

    if result["income"] == 0 and result["expense"] == 0:
        print("거래 데이터 없음")

    print(f"총 수입: {result['income']:,}원")
    print(f"총 지출: {result['expense']:,}원")
    print(f"잔액: {result['balance']:,}원")

    print(f"\n지출 TOP {top}")

    if result["top_categories"]:
        for index, (category, amount) in enumerate(
            result["top_categories"],
            start=1,
        ):
            print(f"{index}. {category}: {amount:,}원")
    else:
        print("지출 내역 없음")

    budget = get_month_budget(month)

    if budget is not None:
        if budget <= 0:
            raise ValueError("저장된 예산 금액이 올바르지 않습니다.")

        usage_rate = result["expense"] / budget * 100

        print(f"\n월 예산: {budget:,}원")
        print(f"예산 사용률: {usage_rate:.1f}%")

        if result["expense"] > budget:
            print("[경고] 월 예산을 초과했습니다!")
        else:
            print("[정상] 예산 범위 안에서 사용 중입니다.")
    else:
        print("\n설정된 예산이 없습니다.")

    print("===================================")


def import_csv_cli(csv_path: str) -> None:
    imported, duplicates, errors = import_transactions(csv_path)

    print(
        f"[완료] imported={imported}, "
        f"duplicates={duplicates}, failed={len(errors)}"
    )

    for error in errors:
        print(f"[가져오기 실패] {error}")


def export_csv_cli(args: argparse.Namespace) -> None:
    """거래 내역을 CSV 파일로 내보냅니다."""
    count = export_transactions(
        csv_path=args.out,
        month=args.month,
        from_date=args.from_date,
        to_date=args.to_date,
    )
    print(f"[완료] {args.out} ({count} records)")


def main() -> int:
    """프로그램의 명령어를 실행합니다."""
    parser = argparse.ArgumentParser(
        prog="budget_app",
        add_help=False,
    )
    parser.add_argument("-help", action="help", help="사용 방법 보기")
    add_data_dir_option(parser)

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    # 거래 추가
    add_parser = commands.add_parser("add", add_help=False)
    add_parser.add_argument("-help", action="help")
    add_data_dir_option(add_parser)

    # 거래 목록
    list_parser = commands.add_parser("list", add_help=False)
    list_parser.add_argument("-help", action="help")
    list_parser.add_argument("-limit", "--limit", type=int, default=10)
    add_data_dir_option(list_parser)

    # 거래 검색
    search_parser = commands.add_parser("search", add_help=False)
    search_parser.add_argument("-help", action="help")
    search_parser.add_argument("-from", dest="from_date")
    search_parser.add_argument("-to", dest="to_date")
    search_parser.add_argument("-category")
    search_parser.add_argument("-type", dest="transaction_type")
    search_parser.add_argument("-q", dest="query")
    search_parser.add_argument("-tag")
    search_parser.add_argument("-limit", "--limit", type=int, default=10)
    add_data_dir_option(search_parser)

    # 카테고리 관리
    category_parser = commands.add_parser("category", add_help=False)
    category_parser.add_argument("-help", action="help")
    add_data_dir_option(category_parser)

    category_commands = category_parser.add_subparsers(
        dest="category_action",
        required=True,
    )

    for action in ["add", "list", "remove"]:
        sub_parser = category_commands.add_parser(action, add_help=False)
        sub_parser.add_argument("-help", action="help")
        add_data_dir_option(sub_parser)

    # 거래 수정
    update_parser = commands.add_parser("update", add_help=False)
    update_parser.add_argument("-help", action="help")
    update_parser.add_argument("--id", required=True)
    update_parser.add_argument("--date")
    update_parser.add_argument("--type", dest="transaction_type")
    update_parser.add_argument("--category")
    update_parser.add_argument("--amount", type=int)
    update_parser.add_argument("--memo")
    update_parser.add_argument("--tags")
    add_data_dir_option(update_parser)

    # 거래 삭제
    delete_parser = commands.add_parser("delete", add_help=False)
    delete_parser.add_argument("-help", action="help")
    delete_parser.add_argument("--id", required=True)
    add_data_dir_option(delete_parser)

    # 월별 요약
    summary_parser = commands.add_parser("summary", add_help=False)
    summary_parser.add_argument("-help", action="help")
    summary_parser.add_argument("-month", required=True)
    summary_parser.add_argument("-top", type=int, default=3)
    add_data_dir_option(summary_parser)

    # 예산 관리
    budget_parser = commands.add_parser("budget", add_help=False)
    budget_parser.add_argument("-help", action="help")
    add_data_dir_option(budget_parser)

    budget_commands = budget_parser.add_subparsers(
        dest="budget_action",
        required=True,
    )

    budget_set_parser = budget_commands.add_parser(
        "set",
        add_help=False,
    )
    budget_set_parser.add_argument("-help", action="help")
    budget_set_parser.add_argument("-month", "--month", required=True)
    budget_set_parser.add_argument("-amount", "--amount", type=int, required=True)
    add_data_dir_option(budget_set_parser)

    # CSV 가져오기
    import_parser = commands.add_parser("import", add_help=False)
    import_parser.add_argument("-help", action="help")
    import_parser.add_argument("--from", dest="csv_path", required=True)
    add_data_dir_option(import_parser)

    # CSV 내보내기
    export_parser = commands.add_parser("export", add_help=False)
    export_parser.add_argument("-help", action="help")
    export_parser.add_argument("--out", required=True)
    export_parser.add_argument("-month")
    export_parser.add_argument("-from", dest="from_date")
    export_parser.add_argument("-to", dest="to_date")
    add_data_dir_option(export_parser)

    args = parser.parse_args()

    # 기본 저장 폴더를 지정하고 필요한 데이터 파일을 초기화합니다.
    data_dir = getattr(args, "data_dir", "data")

    try:
        initialize_data_files(data_dir)

        if args.command == "add":
            add_transaction()

        elif args.command == "list":
            list_transactions(args.limit)

        elif args.command == "search":
            search_transactions_cli(args)

        elif args.command == "category":
            category_menu(args.category_action)

        elif args.command == "update":
            update_transaction_cli(args)

        elif args.command == "delete":
            delete_transaction_cli(args)

        elif args.command == "summary":
            show_month_summary(args.month, args.top)

        elif args.command == "budget":
            set_month_budget(args.month, args.amount)

        elif args.command == "import":
            import_csv_cli(args.csv_path)

        elif args.command == "export":
            export_csv_cli(args)

        return 0

    except ValueError as error:
        print(f"\n[입력 또는 데이터 오류] {error}")
        print("[힌트] 입력값과 데이터 내용을 확인하세요.")
        return 1

    except OSError as error:
        print(f"\n[파일 입출력 오류] {error}")
        print("[힌트] 저장 폴더와 파일의 접근 권한을 확인하세요.")
        return 3

    except Exception as error:
        print(f"\n[예상하지 못한 오류] {error}")
        print("[힌트] 오류 내용을 확인하고 다시 실행하세요.")
        return 4

if __name__ == "__main__":
    raise SystemExit(main())
