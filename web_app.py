"""Локальный веб-сервер мини-баг-трекера."""

from __future__ import annotations

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bug_storage import SEVERITIES, STATUSES, BugStorage

HOST = "127.0.0.1"
PORT = 8766
URL = "http://" + HOST + ":" + str(PORT)
PROJECT_DIR = Path(__file__).parent

storage = BugStorage(str(PROJECT_DIR / "bugs.json"))


class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send_bytes(200, "text/html; charset=utf-8", (PROJECT_DIR / "index.html").read_bytes())
        elif self.path == "/api/bugs":
            self._send_json(
                200,
                {
                    "bugs": storage.get_all(),
                    "stats": storage.count_by_status(),
                    "severities": list(SEVERITIES),
                    "statuses": list(STATUSES),
                },
            )
        else:
            self._send_json(404, {"error": "Страница не найдена"})

    def do_POST(self) -> None:
        if self.path != "/api/bugs":
            self._send_json(404, {"error": "Адрес не найден"})
            return

        try:
            bug = storage.create(self._read_json())
            self._send_json(201, {"bug": bug})
        except ValueError as error:
            self._send_json(400, {"error": str(error)})

    def do_PATCH(self) -> None:
        bug_id = self._bug_id_from_path()
        if bug_id is None:
            self._send_json(404, {"error": "Адрес не найден"})
            return

        try:
            bug = storage.update(bug_id, self._read_json())
            self._send_json(200, {"bug": bug})
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
        except KeyError as error:
            self._send_json(404, {"error": str(error.args[0])})

    def do_DELETE(self) -> None:
        bug_id = self._bug_id_from_path()
        if bug_id is None:
            self._send_json(404, {"error": "Адрес не найден"})
            return

        try:
            storage.delete(bug_id)
            self._send_json(200, {"deleted": bug_id})
        except KeyError as error:
            self._send_json(404, {"error": str(error.args[0])})

    def _bug_id_from_path(self) -> int | None:
        parts = self.path.strip("/").split("/")
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "bugs" and parts[2].isdigit():
            return int(parts[2])
        return None

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        try:
            data = json.loads(self.rfile.read(length))
        except json.JSONDecodeError as error:
            raise ValueError("Некорректные данные запроса") from error
        if not isinstance(data, dict):
            raise ValueError("Ожидался объект с данными бага")
        return data

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", body)

    def _send_bytes(self, status: int, content_type: str, content: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        return


def open_browser() -> None:
    webbrowser.open(URL)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), RequestHandler)
    threading.Timer(0.6, open_browser).start()
    print("Баг-трекер запущен в браузере:")
    print(URL)
    print("Чтобы остановить программу, вернитесь сюда и нажмите Control+C.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nПрограмма остановлена.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
