import json
import subprocess
import threading
import time
import webbrowser
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .live_market import LiveMarket
from .local_copilot import answer


def create_server(page, archive, port, consult=answer):
    market = LiveMarket(archive)
    inference = threading.Lock()
    next_request = 0.0

    class Handler(BaseHTTPRequestHandler):
        timeout = 10
        protocol_version = "HTTP/1.1"

        def send_content(self, status, content, mime):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def reply(self, status, **fields):
            self.send_content(status, json.dumps(fields).encode(), "application/json")

        def dashboard(self):
            html = page.read_text(encoding="utf8")
            data, _ = json.JSONDecoder().raw_decode(html.split("const run=", 1)[1])
            return data

        def reports(self):
            try:
                data = self.dashboard()
                catalog = data["reports"]
                route = urlsplit(self.path)
                params = parse_qs(route.query, keep_blank_values=True)
                if set(params) - {"snapshot"}:
                    return self.reply(400, error="Parâmetro desconhecido.")
                if "snapshot" in params and params["snapshot"] != [data["snapshot"]]:
                    return self.reply(409, error="O relatório mudou. Recarregue o painel.")
                if route.path == "/api/v1/runs":
                    runs = [{key: report[key] for key in ("run", "created", "coverage")}
                            for report in catalog.values()]
                    return self.reply(200, snapshot=data["snapshot"], active_run=data["run"], runs=runs)
                parts = route.path.split("/")
                if len(parts) == 7 and parts[5] == "assets":
                    report = catalog.get(parts[4])
                    if report and parts[6] in report["assets"]:
                        return self.reply(200, snapshot=data["snapshot"], run=report["run"],
                                          created=report["created"], coverage=report["coverage"],
                                          asset=parts[6], **report["assets"][parts[6]])
                self.reply(404, error="Execução ou ativo desconhecido.")
            except (OSError, KeyError, ValueError, TypeError, IndexError):
                self.reply(503, error="Catálogo indisponível. Gere o painel novamente.")

        def do_GET(self):
            if self.path == "/":
                self.send_content(200, page.read_bytes(), "text/html; charset=utf-8")
            elif self.path.partition("?")[0] == "/api/v1/runs" or self.path.startswith("/api/v1/runs/"):
                self.reports()
            elif self.path == "/api/petr4":
                self.reply(200, **market.snapshot())
            else:
                self.send_error(404)

        def do_POST(self):
            nonlocal next_request
            if self.path != "/api/copilot":
                return self.reply(404, error="Consulta desconhecida.")
            try:
                size = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                size = 0
            if not 0 < size <= 3000:
                self.close_connection = True
                return self.reply(413, error="Consulta excede o tamanho permitido.")
            raw = self.rfile.read(size)
            host = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != host or self.headers.get("Origin") != "http://" + host:
                return self.reply(403, error="Abra o Copilot no endereço local do painel.")
            if self.headers.get_content_type() != "application/json":
                return self.reply(415, error="A consulta exige JSON.")
            try:
                query = json.loads(raw)
                if not isinstance(query, dict) or set(query) != {"snapshot", "asset", "question"}:
                    raise ValueError
                if not isinstance(query["question"], str) or not 1 <= len(query["question"].strip()) <= 300:
                    raise ValueError
                if query["asset"] not in ("VALE3", "PETR4"):
                    raise ValueError
            except (UnicodeError, ValueError, RecursionError):
                return self.reply(400, error="Informe um ativo e uma pergunta de até 300 caracteres.")
            if not inference.acquire(blocking=False):
                return self.reply(429, error="Aguarde a consulta em andamento.")
            try:
                if time.monotonic() < next_request:
                    return self.reply(429, error="Aguarde dois segundos antes de consultar novamente.")
                # The dashboard is atomically replaced by painel.build, even during a refresh.
                data = self.dashboard()
                if not data.get("snapshot") or data["snapshot"] != query["snapshot"]:
                    return self.reply(409, error="O painel mudou. Atualize a página para usar os dados novos.")
                next_request = time.monotonic() + 2
                result = consult(data, query["question"], query["asset"])
                self.reply(200, **result)
            except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.SubprocessError, RuntimeError):
                self.reply(503, error="Copilot indisponível. Verifique o snapshot e a instalação com python -m src.setup_copilot.")
            finally:
                inference.release()

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(page, archive, port, open_browser):
    with create_server(page, archive, port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
