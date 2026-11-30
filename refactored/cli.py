"""입력 담당: 터미널 인자를 읽어 서비스에 전달한다."""
import sys
from .repository import JsonRepository
from .rules import default_rules
from .service import RentalService


def main(argv):
    if len(argv) != 5:
        print("사용법: python -m refactored.cli <state.json> rent|return <이름> <품목> <날짜>")
        return 1
    path, cmd, user, item, day = argv
    try:
        day = int(day)
    except ValueError:
        day = None
    service = RentalService(JsonRepository(path), default_rules())
    if cmd == "rent":
        ok, msg = service.rent(user, item, day)
    elif cmd == "return":
        ok, msg = service.return_item(user, item, day)
    else:
        ok, msg = False, "오류: 알 수 없는 명령"
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
