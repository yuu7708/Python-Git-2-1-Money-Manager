
# 2-1. 나만의 용돈 기입장 프로그램

**Python 기반 콘솔 가계부 프로그램**

수입과 지출 내역을 기록하고 관리하기 위해 제작한 Python 콘솔 가계부 프로그램입니다.

거래 추가, 조회, 검색, 수정, 삭제부터 월별 수입·지출 요약, 예산 관리, 카테고리 관리, CSV 가져오기 및 내보내기 기능을 제공합니다.

## 1. 프로젝트 소개

본 프로젝트는 파일 입출력을 활용하여 데이터를 영구적으로 저장하고 관리하는 가계부 프로그램입니다.

프로그램을 종료한 후 다시 실행해도 기존 거래 내역과 예산 정보가 유지되도록 구현했습니다.

## 2. 주요 기능

- 거래 추가: 수입과 지출 내역 등록
- 거래 목록: 최신순 거래 내역 조회
- 거래 검색: 날짜, 카테고리, 거래 유형, 메모, 태그로 검색
- 거래 수정: 기존 거래 정보 수정
- 거래 삭제: 특정 거래 내역 삭제
- 월별 요약: 총수입, 총지출, 잔액 계산
- 예산 관리: 월별 예산 설정 및 초과 경고
- 카테고리 관리: 카테고리 추가, 조회, 삭제
- CSV 가져오기: 외부 CSV 파일의 거래 내역 등록 및 중복 거래 방지
- CSV 내보내기: 기간별 거래 내역을 CSV 파일로 저장

## 3. 개발 환경

- Python 3.10 이상
- VS Code
- Windows PowerShell
- Python 표준 라이브러리 사용
- 외부 패키지 설치 없이 실행

## 4. 실행 방법

프로젝트 최상위 폴더에서 터미널을 열고 다음 명령어를 실행합니다.

```powershell
py -m budget_app -help
```

사용 가능한 명령어와 도움말을 확인할 수 있습니다.

## 5. 주요 명령어 예시

### 거래 추가

```powershell
py -m budget_app add
```

대화형 입력으로 날짜, 유형, 카테고리, 금액, 메모 및 태그를 입력합니다.

### 거래 목록

```powershell
py -m budget_app list --limit 10
```

최근 거래 내역을 최대 10개까지 조회합니다.

### 거래 검색

```powershell
py -m budget_app search -category food
py -m budget_app search -type expense
py -m budget_app search -from 2026-12-01 -to 2026-12-31
```

### 거래 수정

거래 수정은 옵션 기반으로 실행합니다. `--id`로 수정할 거래를 지정하고, 변경할 항목만 옵션으로 입력합니다.

```powershell
py -m budget_app update --id TX-000001 --amount 2000
```

날짜, 유형, 카테고리, 금액, 메모, 태그를 필요한 항목만 선택하여 수정할 수 있습니다.

### 거래 삭제

```powershell
py -m budget_app delete --id TX-000001
```

### 월별 요약

```powershell
py -m budget_app summary -month 2026-12 -top 3
```

### 예산 설정

```powershell
py -m budget_app budget set -month 2026-12 -amount 500000
```

### 카테고리 관리

```powershell
py -m budget_app category add
py -m budget_app category list
py -m budget_app category remove
```

### CSV 내보내기

```powershell
py -m budget_app export --out december.csv -month 2026-12
```

### CSV 가져오기

```powershell
py -m budget_app import --from sample-import.csv
```

## 6. 데이터 저장 위치 및 형식

프로그램 데이터는 프로젝트 최상위 폴더의 `data` 디렉터리에 저장됩니다.

```text
data/
├── transactions.jsonl
├── categories.jsonl
└── budgets.jsonl
```

- `transactions.jsonl`: 수입 및 지출 거래 데이터
- `categories.jsonl`: 등록된 카테고리 데이터
- `budgets.jsonl`: 월별 예산 데이터

JSONL 형식을 사용하며, 각 데이터는 한 줄씩 저장됩니다.

프로그램 최초 실행 시 데이터 폴더와 저장 파일을 자동으로 준비합니다.

기본 저장 위치는 `data`이며, `-data-dir` 옵션으로 저장 폴더를 변경할 수 있습니다.

예시:

```powershell
py -m budget_app list -data-dir my_data
py -m budget_app add -data-dir my_data
```

지정한 폴더가 없으면 자동으로 생성하며, 거래·카테고리·예산 파일도 해당 폴더에 저장됩니다.


## 7. CSV 파일 형식

CSV 가져오기와 내보내기는 헤더가 포함된 UTF-8 형식을 사용합니다.

| column | required | 설명 |
|---|---|---|
| date | Y | 날짜 (YYYY-MM-DD) |
| type | Y | income 또는 expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 금액 |
| memo | N | 거래 메모 |
| tags | N | 쉼표(,)로 구분한 태그 |

CSV 예시:

```csv
date,type,category,amount,memo,tags
2026-12-19,income,salary,300000,월급,payday
2026-12-20,expense,food,15000,점심 식사,meal
```

## 8. 프로그램 구조

```text
2-1-Money-Manager/
│
├── budget_app/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── models.py
│   ├── storage.py
│   ├── service.py
│   └── decorators.py
│
├── data/
│   ├── transactions.jsonl
│   ├── categories.jsonl
│   └── budgets.jsonl
│
└── README.md
```

### 주요 모듈의 역할

- `__main__.py`: 프로그램 실행 진입점
- `cli.py`: 사용자 명령어 및 입력 처리
- `models.py`: 거래 및 예산 데이터 구조 정의
- `storage.py`: JSONL 파일 저장 및 읽기
- `service.py`: 거래, 검색, 예산 및 카테고리 관리
- `decorators.py`: 공통 기능 및 실행 시간 측정

## 9. 주요 학습 내용

- 클래스와 dataclass를 활용한 데이터 구조화
- 타입 힌트를 통한 함수 입출력 명시
- JSONL 파일을 이용한 데이터 영구 저장
- 제너레이터(yield)를 활용한 데이터 스트리밍
- 데코레이터를 활용한 실행 시간 측정
- CLI 명령어를 이용한 프로그램 실행
- 모듈 분리를 통한 유지보수 가능한 구조 설계
- CSV 파일을 이용한 데이터 가져오기 및 내보내기
- 파일 수정 및 삭제 시 임시 파일과 교체 방식을 활용한 데이터 안전성 고려
- CSV 가져오기 과정에서 기존 거래와 비교하여 중복 데이터 방지
