"""구조 개선 전/후/기능 변경 후 비교 검사. 실행: python tests/compare.py  (결과: tests/results.txt)"""
import json, os, shutil, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from before import rental_before as B
from refactored import service as S1, repository as R1, rules as U1
from changed import service as S2, repository as R2, rules as U2

DATA = os.path.join(ROOT, "sample_data", "items.json")
DATA2 = os.path.join(ROOT, "sample_data", "items_v2.json")
BAD_BROKEN = os.path.join(ROOT, "sample_data", "bad_broken.json")
BAD_KEY = os.path.join(ROOT, "sample_data", "bad_missing_key.json")


def _prepare(data):
    path = os.path.join(tempfile.mkdtemp(), "state.json")
    if data is not None:
        shutil.copy(data, path)
    return path


def _final(path):
    """저장 파일의 최종 내용(없으면 None)"""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


def run_before(data, ops):
    path = _prepare(data)
    out = []
    for cmd, user, item, day in ops:
        state, err = B.load_checked(path)
        if err:
            out.append(err)
            continue
        fn = B.rent_item if cmd == "rent" else B.return_item
        ok, msg = fn(state, user, item, day)
        if ok:
            B.save_state(state, path)
        out.append(msg)
    return out, _final(path)


def run_service(S, R, U, data, ops):
    path = _prepare(data)
    svc = S.RentalService(R.JsonRepository(path), U.default_rules())
    out = []
    for cmd, user, item, day in ops:
        fn = svc.rent if cmd == "rent" else svc.return_item
        out.append(fn(user, item, day)[1])
    return out, _final(path)


# (이름, 분류, 데이터, 작업 목록, 예상 메시지)
BASE = [
    ("T1 정상 대여·기한 내 반납", "정상", DATA,
     [("rent", "철수", "투명우산", 1), ("return", "철수", "투명우산", 3)],
     ["대여 완료: 철수 - 투명우산 (반납기한 4일)", "반납 완료: 철수 - 투명우산"]),
    ("T2 경계: 기한 당일 반납 / 1일 연체", "경계", DATA,
     [("rent", "영희", "보조배터리", 1), ("return", "영희", "보조배터리", 3),
      ("rent", "영희", "보조배터리", 5), ("return", "영희", "보조배터리", 8)],
     ["대여 완료: 영희 - 보조배터리 (반납기한 3일)", "반납 완료: 영희 - 보조배터리",
      "대여 완료: 영희 - 보조배터리 (반납기한 7일)", "반납 완료: 영희 - 보조배터리 (연체 1일, 연체료 1000원)"]),
    ("T3 경계: 재고 0 / 재고 소진", "경계", DATA,
     [("rent", "철수", "고장우산", 1), ("rent", "영희", "보조배터리", 1), ("rent", "민수", "보조배터리", 1)],
     ["오류: 재고 없음", "대여 완료: 영희 - 보조배터리 (반납기한 3일)", "오류: 재고 없음"]),
    ("T4 잘못된 입력 6종", "오류", DATA,
     [("rent", "철수", "투명우산", -1), ("rent", "", "투명우산", 1), ("rent", "철수", "우산천국", 1),
      ("return", "철수", "투명우산", 2), ("rent", "철수", "투명우산", 1), ("rent", "철수", "투명우산", 2)],
     ["오류: 잘못된 날짜", "오류: 이름이 비어 있음", "오류: 없는 품목", "오류: 대여 기록 없음",
      "대여 완료: 철수 - 투명우산 (반납기한 4일)", "오류: 이미 대여 중"]),
    ("T5 우산 3일 연체", "정상", DATA,
     [("rent", "민수", "투명우산", 2), ("return", "민수", "투명우산", 8)],
     ["대여 완료: 민수 - 투명우산 (반납기한 5일)", "반납 완료: 민수 - 투명우산 (연체 3일, 연체료 1500원)"]),
]
ERR = [
    ("T6a 저장 파일 없음", "오류", None,
     [("rent", "철수", "투명우산", 1)],
     ["오류: 저장 파일 없음"]),
    ("T6b 저장 파일 JSON 깨짐", "오류", BAD_BROKEN,
     [("rent", "철수", "투명우산", 1), ("return", "철수", "투명우산", 2)],
     ["오류: 저장 파일 손상", "오류: 저장 파일 손상"]),
    ("T6c 저장 파일 필수 키(loans) 누락", "오류", BAD_KEY,
     [("rent", "철수", "투명우산", 1), ("return", "철수", "투명우산", 2)],
     ["오류: 저장 파일 손상", "오류: 저장 파일 손상"]),
]
NEW = [
    ("N1 노트북 7일 대여·기한 내 반납", "정상", DATA2,
     [("rent", "지수", "노트북", 1), ("return", "지수", "노트북", 8)],
     ["대여 완료: 지수 - 노트북 (반납기한 8일)", "반납 완료: 지수 - 노트북"]),
    ("N2 노트북 2일 연체", "정상", DATA2,
     [("rent", "지수", "노트북", 1), ("return", "지수", "노트북", 10)],
     ["대여 완료: 지수 - 노트북 (반납기한 8일)", "반납 완료: 지수 - 노트북 (연체 2일, 연체료 4000원)"]),
    ("N3 노트북 재고 소진", "경계", DATA2,
     [("rent", "지수", "노트북", 1), ("rent", "민수", "노트북", 1)],
     ["대여 완료: 지수 - 노트북 (반납기한 8일)", "오류: 재고 없음"]),
]

lines = [
    "검사 대상 코드 버전: before/rental_before.py(구조 개선 전), refactored/(구조 개선 후, 노트북 규칙 없음),",
    "changed/(기능 변경 후, refactored에 NotebookRule 추가). 데이터: sample_data/items.json, items_v2.json, bad_broken.json, bad_missing_key.json",
    "",
]
fails = 0


def rec(label, ok, detail=""):
    global fails
    fails += (not ok)
    lines.append(f"[{'통과' if ok else '실패'}] {label} {detail}".rstrip())


stage_marks = []


def stage_total(title):
    """직전 단계 헤더 이후의 통과 개수를 기록한다."""
    start = stage_marks[-1] if stage_marks else 0
    n = sum(l.startswith("[통과]") for l in lines[start:])
    lines.append(f"-- {title} 소계: {n}개 통과")
    stage_marks.append(len(lines))


lines.append("== 1단계: 구조 개선 전(before) vs 구조 개선 후(refactored) ==")
for name, kind, data, ops, exp in BASE:
    b_out, b_st = run_before(data, ops)
    a_out, a_st = run_service(S1, R1, U1, data, ops)
    rec(f"{name} | 개선 전 결과=예상", b_out == exp)
    rec(f"{name} | 개선 후 결과=예상", a_out == exp)
    rec(f"{name} | 개선 전후 저장 값 동일", b_st == a_st)

for name, kind, data, ops, exp in ERR:
    b_out, b_st = run_before(data, ops)
    a_out, a_st = run_service(S1, R1, U1, data, ops)
    orig = None if data is None else open(data, encoding="utf-8").read()
    rec(f"{name} | 개선 전 결과=예상", b_out == exp)
    rec(f"{name} | 개선 후 결과=예상", a_out == exp)
    rec(f"{name} | 개선 전후 저장 값 동일", b_st == a_st)
    rec(f"{name} | 오류 후 저장 파일 내용 변경 없음(개선 후)", a_st == orig)

stage_total("1단계")
lines.append("")
lines.append("== 2단계: 기능 변경 후(changed) - 기존 검사 재수행 ==")
for name, kind, data, ops, exp in BASE:
    c_out, c_st = run_service(S2, R2, U2, data, ops)
    a_out, a_st = run_service(S1, R1, U1, data, ops)
    rec(f"{name} | 변경 후 결과=예상", c_out == exp)
    rec(f"{name} | 변경 후 저장 값 = 개선 후 저장 값", c_st == a_st)

for name, kind, data, ops, exp in ERR:
    c_out, c_st = run_service(S2, R2, U2, data, ops)
    a_out, a_st = run_service(S1, R1, U1, data, ops)
    rec(f"{name} | 변경 후 결과=예상", c_out == exp)
    rec(f"{name} | 변경 후 저장 값 = 개선 후 저장 값", c_st == a_st)

stage_total("2단계")
lines.append("")
lines.append("== 3단계: 기능 변경 후 새 검사(노트북) ==")
for name, kind, data, ops, exp in NEW:
    c_out, c_st = run_service(S2, R2, U2, data, ops)
    rec(f"{name} | 변경 후 결과=예상", c_out == exp)
    a_out, _ = run_service(S1, R1, U1, data, ops)
    rec(f"{name} | (참고) 변경 전 코드는 노트북 미지원",
        a_out[0] == "오류: 알 수 없는 분류", f"-> {a_out[0]}")

stage_total("3단계")
lines.append("")
lines.append(f"합계: {sum(l.startswith('[통과]') for l in lines)}개 통과 (1단계+2단계+3단계), {fails}개 실패")
text = "\n".join(lines)
print(text)
open(os.path.join(ROOT, "tests", "results.txt"), "w", encoding="utf-8").write(text + "\n")
sys.exit(1 if fails else 0)
