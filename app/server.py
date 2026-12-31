"""Servidor web somente com biblioteca padrão (http.server).

Rotas:
  GET  /                interface (página única)
  GET  /api/health      saúde + modo (com/sem LLM)
  GET  /api/examples    exemplos fictícios clicáveis
  POST /api/triage      {"texto": "..."} -> resultado completo da triagem
  GET  /api/history     histórico da sessão (auditoria em memória)
  POST /api/export      {"formato": "json"|"csv"} -> arquivo do histórico

Segurança: limite de corpo, validação de entrada, cabeçalhos de segurança,
nenhum dado persistido em disco, nenhum segredo exposto.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import TriageError, triage
from .exporter import to_csv, to_json
from .llm import mode_label

BASE_DIR = Path(__file__).resolve().parent.parent
INDEX_HTML = BASE_DIR / "app" / "static" / "index.html"
EXAMPLES_JSON = BASE_DIR / "examples" / "exemplos.json"
MAX_BODY_BYTES = 64 * 1024

_history: list[dict] = []


class Handler(BaseHTTPRequestHandler):
    server_version = "AgenteAutomacao/1.0"

    # -- utilidades -----------------------------------------------------
    def _send(self, status: int, body: bytes, content_type: str,
              extra_headers: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict | list) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _read_json(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(413, {"erro": "Corpo da requisição inválido ou grande demais."})
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send_json(400, {"erro": "JSON inválido."})
            return None

    def log_message(self, format: str, *args) -> None:  # noqa: A002 - assinatura da stdlib
        pass  # sem logs de conteúdo do usuário

    # -- rotas ----------------------------------------------------------
    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send(200, INDEX_HTML.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/health":
            self._send_json(200, {"status": "ok", "modo": mode_label(),
                                  "triagens_na_sessao": len(_history)})
        elif self.path == "/api/examples":
            self._send(200, EXAMPLES_JSON.read_bytes(),
                       "application/json; charset=utf-8")
        elif self.path == "/api/history":
            self._send_json(200, _history)
        else:
            self._send_json(404, {"erro": "Rota não encontrada."})

    def do_POST(self) -> None:
        if self.path == "/api/triage":
            payload = self._read_json()
            if payload is None:
                return
            try:
                result = triage(str(payload.get("texto", "")))
            except TriageError as exc:
                self._send_json(400, {"erro": str(exc)})
                return
            _history.append(result)
            self._send_json(200, result)
        elif self.path == "/api/export":
            payload = self._read_json()
            if payload is None:
                return
            formato = str(payload.get("formato", "json")).lower()
            if formato == "csv":
                body = to_csv(_history).encode("utf-8-sig")
                self._send(200, body, "text/csv; charset=utf-8",
                           {"Content-Disposition": 'attachment; filename="triagens.csv"'})
            elif formato == "json":
                body = to_json(_history).encode("utf-8")
                self._send(200, body, "application/json; charset=utf-8",
                           {"Content-Disposition": 'attachment; filename="triagens.json"'})
            else:
                self._send_json(400, {"erro": "Formato deve ser 'json' ou 'csv'."})
        else:
            self._send_json(404, {"erro": "Rota não encontrada."})


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Agente de Automação de Processos em http://{host}:{port}")
    print(mode_label())
    print("Ctrl+C para parar.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")
