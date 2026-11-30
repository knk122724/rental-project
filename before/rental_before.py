"""구조 개선 전: 공유 물품 대여 프로그램 (입력 검사, 규칙, 저장이 한 파일에 섞여 있음).
품목 분류별 대여 규칙을 함수 안의 if/elif로 직접 처리한다.
"""
import json
import sys


def load_state(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_state(state):
    if not isinstance(state, dict):
        return False
    if not isinstance(state.get("items"), dict):
        return False
    if not isinstance(state.get("loans"), list) or not isinstance(state.get("log"), list):
        return False
    for v in state["items"].values():
        if not isinstance(v, dict) or not isinstance(v.get("category"), str) \
                or not isinstance(v.get("stock"), int):
            return False
    for loan in state["loans"]:
        if not isinstance(loan, dict) or not all(k in loan for k in ("user", "item", "due")):
            return False
        if loan["item"] not in state["items"]:
            return False
    return True


def load_checked(path):
    """저장 파일을 읽고 검사한다. (상태, 오류 메시지)를 돌려준다."""
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
    except FileNotFoundError:
        return None, "오류: 저장 파일 없음"
    except (ValueError, OSError):
        return None, "오류: 저장 파일 손상"
    if not validate_state(state):
        return None, "오류: 저장 파일 손상"
    return state, None


def save_state(state, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def check_input(user, day):
    if not isinstance(user, str) or user.strip() == "":
        return "오류: 이름이 비어 있음"
    if not isinstance(day, int) or isinstance(day, bool) or day < 0:
        return "오류: 잘못된 날짜"
    return None


def rent_item(state, user, item, day):
    err = check_input(user, day)
    if err:
        return False, err
    if item not in state["items"]:
        return False, "오류: 없는 품목"
    for loan in state["loans"]:
        if loan["user"] == user and loan["item"] == item:
            return False, "오류: 이미 대여 중"
    if state["items"][item]["stock"] <= 0:
        return False, "오류: 재고 없음"
    cat = state["items"][item]["category"]
    if cat == "우산":          # 규칙 1: 우산은 3일
        period = 3
    elif cat == "배터리":      # 규칙 2: 배터리는 2일
        period = 2
    else:
        return False, "오류: 알 수 없는 분류"
    due = day + period
    state["items"][item]["stock"] -= 1
    state["loans"].append({"user": user, "item": item, "due": due})
    msg = f"대여 완료: {user} - {item} (반납기한 {due}일)"
    state["log"].append(msg)
    return True, msg


def return_item(state, user, item, day):
    err = check_input(user, day)
    if err:
        return False, err
    found = None
    for loan in state["loans"]:
        if loan["user"] == user and loan["item"] == item:
            found = loan
            break
    if found is None:
        return False, "오류: 대여 기록 없음"
    cat = state["items"][item]["category"]
    late = max(0, day - found["due"])
    if cat == "우산":          # 연체료 규칙 1: 하루 500원
        fee = late * 500
    elif cat == "배터리":      # 연체료 규칙 2: 하루 1000원
        fee = late * 1000
    else:
        return False, "오류: 알 수 없는 분류"
    state["loans"].remove(found)
    state["items"][item]["stock"] += 1
    if late > 0:
        msg = f"반납 완료: {user} - {item} (연체 {late}일, 연체료 {fee}원)"
    else:
        msg = f"반납 완료: {user} - {item}"
    state["log"].append(msg)
    return True, msg


def main(argv):
    if len(argv) != 5:
        print("사용법: python -m before.rental_before <state.json> rent|return <이름> <품목> <날짜>")
        return 1
    path, cmd, user, item, day = argv
    try:
        day = int(day)
    except ValueError:
        day = None
    state, load_err = load_checked(path)
    if load_err:
        print(load_err)
        return 1
    if cmd == "rent":
        ok, msg = rent_item(state, user, item, day)
    elif cmd == "return":
        ok, msg = return_item(state, user, item, day)
    else:
        ok, msg = False, "오류: 알 수 없는 명령"
    print(msg)
    if ok:
        save_state(state, path)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
