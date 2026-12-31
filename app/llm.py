"""Modo IA opcional (LLM) — honesto por desenho.

- Com ``OPENAI_API_KEY`` no ambiente: chama a API (via urllib, sem SDK)
  para gerar um resumo executivo e uma sugestão de classificação, que são
  mostrados *ao lado* do resultado das regras (nunca substituem a auditoria).
- Sem chave: retorna ``None`` e a interface declara claramente
  "modo demonstração sem LLM (somente regras)".
- Nenhuma chave é gravada em arquivo, log ou resposta.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

API_URL = "https://api.openai.com/v1/chat/completions"
MAX_INPUT_CHARS = 4_000


def llm_available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def mode_label() -> str:
    if llm_available():
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        return f"Modo IA ativado (LLM {model} + regras)"
    return "Modo demonstração sem LLM (somente regras transparentes)"


def enrich_with_llm(text: str, rule_result: dict) -> dict | None:
    """Retorna enriquecimento do LLM ou None (sem chave / em caso de erro)."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    prompt = (
        "Você é um analista de processos. Leia a solicitação abaixo e responda "
        "SOMENTE com JSON válido no formato "
        '{"resumo_executivo": "...", "area_sugerida": "...", '
        '"risco_principal": "..."} em português. '
        f"Solicitação: {text[:MAX_INPUT_CHARS]!r}. "
        f"Classificação por regras: área={rule_result['classificacao']['area']}, "
        f"prioridade={rule_result['prioridade']['prioridade']}."
    )
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }).encode("utf-8")
    request = urllib.request.Request(
        API_URL, data=payload, method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return {
            "modelo": model,
            "resumo_executivo": str(parsed.get("resumo_executivo", ""))[:1_000],
            "area_sugerida": str(parsed.get("area_sugerida", ""))[:60],
            "risco_principal": str(parsed.get("risco_principal", ""))[:500],
        }
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        return {"erro": "LLM indisponível no momento; resultado por regras mantido."}
