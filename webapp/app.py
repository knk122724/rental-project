"""입력·출력 담당(웹 화면, 선택 가산점).
터미널 입력(cli.py) 대신 브라우저 화면을 쓰는 모듈이다.
대여·반납 처리, 규칙, 저장은 changed 패키지의 RentalService/JsonRepository/rules를 수정 없이 그대로 재사용한다.
실행: python -m webapp.app <state.json> [포트]   (기본 포트 8000, 브라우저에서 http://127.0.0.1:8000)
"""
import html
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from changed.repository import JsonRepository, StorageError
from changed.rules import default_rules
from changed.service import RentalService

CSS = """
body{font-family:sans-serif;max-width:760px;margin:24px auto;padding:0 12px;color:#222}
h1{font-size:22px} h2{font-size:16px;margin:20px 0 6px;border-bottom:1px solid #999}
table{border-collapse:collapse;width:100%} th,td{border:1px solid #aaa;padding:4px 8px;text-align:left}
th{background:#eef1f5} .msg{padding:8px 10px;margin:10px 0;border-radius:4px}
.ok{background:#e3f6e8;border:1px solid #6bbf84} .err{background:#fdeaea;border:1px solid #d77}
form{margin:6px 0} label{margin-right:8px} input,select,button{padding:3px 6px}
"""


def _esc(x):
    return html.escape(str(x))


def render_page(repo, message=None):
    """현재 저장 값을 읽어 화면(HTML)을 만든다. message=(성공 여부, 문구)"""
    parts = ["<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'>",
             "<title>공유 물품 대여</title><style>", CSS, "</style></head><body>",
             "<h1>공유 물품 대여</h1>"]
    if message:
        ok, text = message
        parts.append(f"<div class='msg {'ok' if ok else 'err'}'>{_esc(text)}</div>")
    try:
        state = repo.load()
    except StorageError as e:
        parts.append(f"<div class='msg err'>{_esc(e)}</div></body></html>")
        return "".join(parts)
    rules = default_rules()
    parts.append("<h2>재고 현황</h2><table><tr><th>품목</th><th>분류</th><th>재고</th><th>대여 기간</th></tr>")
    for name, v in state["items"].items():
        rule = rules.get(v["category"])
        period = f"{rule.period_days}일" if rule else "-"
        parts.append(f"<tr><td>{_esc(name)}</td><td>{_esc(v['category'])}</td>"
                     f"<td>{_esc(v['stock'])}</td><td>{period}</td></tr>")
    parts.append("</table><h2>대여 중</h2>")
    if state["loans"]:
        parts.append("<table><tr><th>이름</th><th>품목</th><th>반납기한</th></tr>")
        for l in state["loans"]:
            parts.append(f"<tr><td>{_esc(l['user'])}</td><td>{_esc(l['item'])}</td><td>{_esc(l['due'])}일</td></tr>")
        parts.append("</table>")
    else:
        parts.append("<p>대여 중인 물품이 없습니다.</p>")
    options = "".join(f"<option>{_esc(n)}</option>" for n in state["items"])
    for action, title, button in (("rent", "대여", "대여하기"), ("return", "반납", "반납하기")):
        parts.append(f"<h2>{title}</h2><form method='post' action='/{action}'>"
                     f"<label>이름 <input name='user'></label>"
                     f"<label>품목 <select name='item'>{options}</select></label>"
                     f"<label>날짜(일) <input name='day' size='5'></label>"
                     f"<button type='submit'>{button}</button></form>")
    parts.append("<h2>처리 기록 (최근 10건)</h2>")
    recent = state["log"][-10:][::-1]
    if recent:
        parts.append("<ul>" + "".join(f"<li>{_esc(m)}</li>" for m in recent) + "</ul>")
    else:
        parts.append("<p>기록이 없습니다.</p>")
    parts.append("</body></html>")
    return "".join(parts)


def handle_request(state_path, method, path, form):
    """(상태 코드, HTML)을 돌려준다. 소켓 없이도 시험할 수 있게 분리했다."""
    repo = JsonRepository(state_path)
    if method == "GET" and path == "/":
        return 200, render_page(repo)
    if method == "POST" and path in ("/rent", "/return"):
        user = form.get("user", [""])[0]
        item = form.get("item", [""])[0]
        try:
            day = int(form.get("day", [""])[0])
        except ValueError:
            day = None
        service = RentalService(repo, default_rules())
        if path == "/rent":
            result = service.rent(user, item, day)
        else:
            result = service.return_item(user, item, day)
        return 200, render_page(repo, result)
    return 404, "<!DOCTYPE html><meta charset='utf-8'><p>찾을 수 없는 주소입니다.</p>"


def make_server(state_path, port=8000):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body):
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._send(*handle_request(state_path, "GET", self.path, {}))

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            form = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
            self._send(*handle_request(state_path, "POST", self.path, form))

        def log_message(self, *args):
            pass

    return HTTPServer(("127.0.0.1", port), Handler)


def main(argv):
    if not argv:
        print("사용법: python -m webapp.app <state.json> [포트]")
        return 1
    port = int(argv[1]) if len(argv) > 1 else 8000
    server = make_server(argv[0], port)
    print(f"http://127.0.0.1:{port} 에서 실행 중 (종료: Ctrl+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
