"""처리 담당: 대여/반납 흐름. 분류별 규칙은 rules(Strategy)에 맡긴다."""
from .repository import StorageError


def check_input(user, day):
    if not isinstance(user, str) or user.strip() == "":
        return "오류: 이름이 비어 있음"
    if not isinstance(day, int) or isinstance(day, bool) or day < 0:
        return "오류: 잘못된 날짜"
    return None


class RentalService:
    def __init__(self, repo, rules):
        self.repo = repo
        self.rules = rules

    def rent(self, user, item, day):
        err = check_input(user, day)
        if err:
            return False, err
        try:
            state = self.repo.load()
        except StorageError as e:
            return False, str(e)
        if item not in state["items"]:
            return False, "오류: 없는 품목"
        if any(l["user"] == user and l["item"] == item for l in state["loans"]):
            return False, "오류: 이미 대여 중"
        if state["items"][item]["stock"] <= 0:
            return False, "오류: 재고 없음"
        rule = self.rules.get(state["items"][item]["category"])
        if rule is None:
            return False, "오류: 알 수 없는 분류"
        due = day + rule.period_days
        state["items"][item]["stock"] -= 1
        state["loans"].append({"user": user, "item": item, "due": due})
        msg = f"대여 완료: {user} - {item} (반납기한 {due}일)"
        state["log"].append(msg)
        self.repo.save(state)
        return True, msg

    def return_item(self, user, item, day):
        err = check_input(user, day)
        if err:
            return False, err
        try:
            state = self.repo.load()
        except StorageError as e:
            return False, str(e)
        loan = next((l for l in state["loans"]
                     if l["user"] == user and l["item"] == item), None)
        if loan is None:
            return False, "오류: 대여 기록 없음"
        rule = self.rules.get(state["items"][item]["category"])
        if rule is None:
            return False, "오류: 알 수 없는 분류"
        late = max(0, day - loan["due"])
        state["loans"].remove(loan)
        state["items"][item]["stock"] += 1
        if late > 0:
            msg = f"반납 완료: {user} - {item} (연체 {late}일, 연체료 {rule.overdue_fee(late)}원)"
        else:
            msg = f"반납 완료: {user} - {item}"
        state["log"].append(msg)
        self.repo.save(state)
        return True, msg
