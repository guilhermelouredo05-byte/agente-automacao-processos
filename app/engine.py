"""Motor de triagem: orquestra classificação, extração, validação,
mapeamento de processo, rascunho de resposta e (opcional) LLM."""
from __future__ import annotations

import itertools
from datetime import date, datetime

from .classifier import assess_priority, classify_area, classify_type
from .extractor import extract_all
from .llm import enrich_with_llm, mode_label
from .process_map import map_process
from .responder import draft_reply
from .validator import validate

MAX_INPUT_CHARS = 10_000
_counter = itertools.count(1)


class TriageError(ValueError):
    """Entrada inválida (vazia ou grande demais)."""


def triage(text: str, *, today: date | None = None, use_llm: bool = True) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise TriageError("Informe o texto da solicitação.")
    if len(text) > MAX_INPUT_CHARS:
        raise TriageError(
            f"Texto muito longo (máx. {MAX_INPUT_CHARS} caracteres).")

    extracted = extract_all(text, today=today)
    classification = classify_area(text)
    tipo = classify_type(text)
    vencimento = extracted.get("vencimento_mais_proximo")
    priority = assess_priority(
        text,
        valor=extracted.get("valor_principal_brl"),
        dias_para_vencimento=(
            vencimento["dias_a_partir_de_hoje"] if vencimento else None),
    )
    validation = validate(classification["area"], extracted)
    process = map_process(
        classification["area"],
        validation["informacoes_faltantes"],
        valor=extracted.get("valor_principal_brl"),
    )
    result = {
        "id": next(_counter),
        "criado_em": datetime.now().isoformat(timespec="seconds"),
        "modo": mode_label(),
        "texto_original": text,
        "classificacao": classification,
        "tipo": tipo,
        "prioridade": priority,
        "extraido": extracted,
        "validacao": validation,
        "processo": process,
        "rascunho_resposta": draft_reply(
            classification["area"], tipo["tipo"], extracted,
            validation["informacoes_faltantes"]),
        "llm": None,
    }
    if use_llm:
        result["llm"] = enrich_with_llm(text, result)
    return result
