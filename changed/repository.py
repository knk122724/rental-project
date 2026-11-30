"""저장 담당: JSON 파일 읽기/쓰기와 저장 값 형식 검사. 대여 규칙은 모른다."""
import json


class StorageError(Exception):
    """저장 파일이 없거나 손상된 경우"""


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


class JsonRepository:
    def __init__(self, path):
        self.path = path

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                state = json.load(f)
        except FileNotFoundError:
            raise StorageError("오류: 저장 파일 없음")
        except (ValueError, OSError):
            raise StorageError("오류: 저장 파일 손상")
        if not validate_state(state):
            raise StorageError("오류: 저장 파일 손상")
        return state

    def save(self, state):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
