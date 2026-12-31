"""Exportação do resultado/histórico em JSON e CSV (auditoria)."""
from __future__ import annotations

import csv
import io
import json


def to_json(results: list[dict]) -> str:
    return json.dumps(results, ensure_ascii=False, indent=2)


def _row(result: dict) -> dict:
    extracted = result.get("extraido", {})
    return {
        "id": result.get("id", ""),
        "criado_em": result.get("criado_em", ""),
        "area": result.get("classificacao", {}).get("area", ""),
        "tipo": result.get("tipo", {}).get("tipo", ""),
        "prioridade": result.get("prioridade", {}).get("prioridade", ""),
        "pontuacao": result.get("prioridade", {}).get("pontuacao", ""),
        "empresa": extracted.get("empresa") or "",
        "valor_principal_brl": extracted.get("valor_principal_brl") or "",
        "vencimento": (extracted.get("vencimento_mais_proximo") or {}).get("data_br", ""),
        "informacoes_faltantes": "; ".join(
            result.get("validacao", {}).get("informacoes_faltantes", [])),
        "pronta_para_seguir": result.get("validacao", {}).get("pronta_para_seguir", ""),
        "modo": result.get("modo", ""),
    }


def to_csv(results: list[dict]) -> str:
    buffer = io.StringIO()
    rows = [_row(r) for r in results]
    fieldnames = list(rows[0].keys()) if rows else list(_row({}).keys())
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, delimiter=";")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()
