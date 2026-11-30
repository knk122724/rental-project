"""웹 화면 동작 검사. 실제 HTTP 서버를 띄워 요청을 보낸다. 실행: python tests/web_test.py (결과: tests/web_results.txt)"""
import json, os, shutil, sys, tempfile, threading, urllib.parse, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from webapp.app import make_server

path = os.path.join(tempfile.mkdtemp(), "state.json")
shutil.copy(os.path.join(ROOT, "sample_data", "items_v2.json"), path)
server = make_server(path, 0)
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{port}"


def get(p):
    try:
        with urllib.request.urlopen(BASE + p) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def post(p, **form):
    data = urllib.parse.urlencode(form).encode("utf-8")
    with urllib.request.urlopen(urllib.request.Request(BASE + p, data=data)) as r:
        return r.status, r.read().decode("utf-8")


def stock(item):
    return json.load(open(path, encoding="utf-8"))["items"][item]["stock"]


lines, fails = [], 0


def rec(label, ok):
    global fails
    fails += (not ok)
    lines.append(f"[{'통과' if ok else '실패'}] {label}")


s, b = get("/")
rec("W1 첫 화면(GET /): 200, 재고 현황과 노트북 표시", s == 200 and "재고 현황" in b and "노트북" in b)
s, b = post("/rent", user="지수", item="노트북", day="1")
rec("W2 대여(POST /rent): 반납기한 8일 메시지", "대여 완료: 지수 - 노트북 (반납기한 8일)" in b)
rec("W3 대여 후 저장 파일 재고 0", stock("노트북") == 0)
s, b = post("/rent", user="민수", item="노트북", day="1")
rec("W4 재고 0 대여 시 '오류: 재고 없음'", "오류: 재고 없음" in b)
s, b = post("/return", user="지수", item="노트북", day="10")
rec("W5 연체 반납(POST /return): 연체 2일, 4000원", "연체 2일, 연체료 4000원" in b)
rec("W6 반납 후 저장 파일 재고 1", stock("노트북") == 1)
s, b = post("/rent", user="철수", item="투명우산", day="abc")
rec("W7 잘못된 날짜 입력 시 '오류: 잘못된 날짜'", "오류: 잘못된 날짜" in b)
s, b = post("/rent", user="", item="투명우산", day="1")
rec("W8 빈 이름 입력 시 '오류: 이름이 비어 있음'", "오류: 이름이 비어 있음" in b)
s, b = post("/rent", user="<b>x</b>", item="투명우산", day="1")
rec("W9 입력값은 HTML로 해석되지 않고 이스케이프됨", "&lt;b&gt;x&lt;/b&gt;" in b and "<b>x</b>" not in b)
s, b = get("/nothing")
rec("W10 없는 주소는 404", s == 404)
os.remove(path)
s, b = get("/")
rec("W11 저장 파일이 없으면 화면에 '오류: 저장 파일 없음' 표시", "오류: 저장 파일 없음" in b)
server.shutdown()

lines.append("")
lines.append(f"합계: {sum(l.startswith('[통과]') for l in lines)}개 통과, {fails}개 실패")
text = "\n".join(lines)
print(text)
open(os.path.join(ROOT, "tests", "web_results.txt"), "w", encoding="utf-8").write(text + "\n")
sys.exit(1 if fails else 0)
