# 공유 물품 대여 프로그램 (과제2: 디자인 패턴 리팩터링)

## 환경
- Python 3.8 이상 (작성·검사: Python 3.12), 외부 패키지 없음 (requirements.txt 불필요)

## 폴더 구성
| 폴더/파일 | 내용 |
|---|---|
| `before/rental_before.py` | 구조 개선 전 (한 파일, 분류별 if/elif) |
| `refactored/` | 구조 개선 후 (Strategy 패턴 `rules.py`, 저장 `repository.py`, 처리 `service.py`, 입력 `cli.py`) |
| `changed/` | 기능 변경 후 (`rules.py`에 노트북 규칙 추가, 나머지는 refactored와 동일) |
| `sample_data/items.json` | 예시 데이터 (우산, 고장우산(재고 0), 보조배터리) |
| `sample_data/items_v2.json` | 예시 데이터 + 노트북 (기능 변경 검사용) |
| `sample_data/bad_broken.json`, `bad_missing_key.json` | 저장 파일 오류 검사용 (JSON 깨짐, 필수 키 `loans` 누락) |
| `tests/compare.py`, `tests/results.txt` | 검사 코드와 예상·실제 결과 기록 (터미널 프로그램 49개) |
| `webapp/app.py` | **선택 가산점: 웹 화면** (`changed`의 서비스·저장·규칙을 수정 없이 재사용) |
| `tests/web_test.py`, `tests/web_results.txt` | 웹 화면 검사 코드와 결과 기록 (11개) |
| `docs/web_*.png` | 웹 화면 실행 캡처 (동작 근거) |

## 코드 버전 구분 (중요)
| 폴더 | 의미 | 노트북 규칙 |
|---|---|---|
| `before/` | 구조 개선 전 | 없음 |
| `refactored/` | 구조 개선 후 (기능 변경 전 상태) | **없음 (의도된 것)** |
| `changed/` | 기능 변경 후 | 있음 (`rules.py`에서만 8줄 추가, 1줄 수정) |

변경 내용 확인: `diff -u refactored/rules.py changed/rules.py`

## 실행 방법 (프로젝트 폴더에서)
```
cp sample_data/items.json state.json
python -m refactored.cli state.json rent 철수 투명우산 1
python -m refactored.cli state.json return 철수 투명우산 5
```
- 명령: `rent` 또는 `return`, 인자: `<state.json> <명령> <이름> <품목> <날짜(정수)>`
- 개선 전 프로그램: `python -m before.rental_before state.json rent 철수 투명우산 1`
- 기능 변경 후 프로그램(노트북 지원): `cp sample_data/items_v2.json state.json` 후 `python -m changed.cli state.json rent 지수 노트북 1`

## 검사 방법
```
python tests/compare.py
```
개선 전/후/기능 변경 후를 같은 입력으로 실행해 예상 결과와 저장 값을 비교하고 `tests/results.txt`에 기록한다 (1단계 27개 + 2단계 16개 + 3단계 6개 = 49개 항목, 단계별 소계가 results.txt에 기록됨).

## 웹 화면 실행 (선택 가산점)
```
cp sample_data/items_v2.json state.json
python -m webapp.app state.json 8000
```
브라우저에서 `http://127.0.0.1:8000` 을 연다. 외부 패키지 없이 표준 라이브러리(`http.server`)만 쓴다.
- 화면 구성: 재고 현황(품목·분류·재고·대여 기간), 대여 중 목록, 대여/반납 입력 폼, 처리 기록(최근 10건)
- 사용 방법: 이름, 품목(목록에서 선택), 날짜(일, 정수)를 입력하고 `대여하기` 또는 `반납하기`를 누른다. 결과 메시지는 화면 위쪽에 표시된다(성공은 초록, 오류는 빨강).
- 종료: 터미널에서 `Ctrl+C`
- 검사: `python tests/web_test.py` (실제 HTTP 서버를 띄워 요청을 보내고 `tests/web_results.txt`에 기록)

## 저장 파일 오류 처리
저장 파일이 없으면 `오류: 저장 파일 없음`, JSON이 깨졌거나 필수 키(`items`, `loans`, `log`)·형식이 틀리면 `오류: 저장 파일 손상`을 출력하고, 파일은 수정하지 않는다 (검사 T6a~T6c).

## 대여 규칙
| 분류 | 대여 기간 | 연체료 |
|---|---|---|
| 우산 | 3일 | 하루 500원 |
| 배터리 | 2일 | 하루 1000원 |
| 노트북 (기능 변경 후) | 7일 | 하루 2000원 |

반납기한 = 대여일 + 대여 기간, 반납일이 기한을 넘기면 초과 일수만큼 연체료를 계산한다.
