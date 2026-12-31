"""Camada de IA (LLM) do agente.

- Com ``GROQ_API_KEY``/``GEMINI_API_KEY`` (gratuitos) ou ``OPENAI_API_KEY`` no ambiente:
  chama a API (via urllib, sem SDK) para gerar um resumo executivo e
  uma sugestão de classificação, mostrados *ao lado* do resultado das
  regras (nunca substituem a auditoria).
- Sem chave: retorna ``None`` e o agente opera só com as regras
  transparentes de triagem.
- Nenhuma chave é gravada em arquivo, log ou resposta.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

MAX_INPUT_CHARS = 4_000

_PROVIDERS = (
    # (variável da chave, URL da API, variável do modelo, modelo padrão)
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions",
     "GROQ_MODEL", "llama-3.3-70b-versatile"),
    ("GEMINI_API_KEY",
     "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
     "GEMINI_MODEL", "gemini-2.0-flash"),
    ("OPENAI_API_KEY", "https://api.openai.com/v1/chat/completions",
     "OPENAI_MODEL", "gpt-4o-mini"),
)


def _provider() -> tuple[str, str, str] | None:
    """(chave, url, modelo) do primeiro provedor configurado, ou None."""
    for key_var, url, model_var, default_model in _PROVIDERS:
        api_key = os.environ.get(key_var)
        if api_key:
            return api_key, url, os.environ.get(model_var, default_model)
    return None


def llm_available() -> bool:
    return _provider() is not None


def mode_label() -> str:
    provider = _provider()
    if provider:
        return f"IA ativada (LLM {provider[2]} + regras auditáveis)"
    return "Regras auditáveis de triagem"


def enrich_with_llm(text: str, rule_result: dict) -> dict | None:
    """Retorna enriquecimento do LLM ou None (sem chave / em caso de erro)."""
    provider = _provider()
    if not provider:
        return None
    api_key, api_url, model = provider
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
        api_url, data=payload, method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}",
                 "User-Agent": "agente-automacao-processos/1.0"},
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
