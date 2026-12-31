"""Validação, checklist de informações faltantes e alertas de risco.

Regras de negócio explícitas por área — o tipo de validação que evita
retrabalho (solicitação que volta porque faltou documento, valor ou prazo).
"""
from __future__ import annotations

# Documentos normalmente exigidos por área (regra de negócio demonstrativa).
REQUIRED_DOCUMENTS: dict[str, list[str]] = {
    "Crédito": ["contrato social", "balanço", "dre", "faturamento"],
    "Financeiro": ["comprovante de pagamento"],
    "Operações": ["contrato social", "comprovante de endereço"],
    "Comercial": [],
    "Suporte": [],
}

HIGH_VALUE_ALERT = 100_000.0


def validate(area: str, extracted: dict) -> dict:
    missing: list[str] = []
    alerts: list[dict] = []
    checklist: list[dict] = []

    def check(item: str, ok: bool, detail: str = "") -> None:
        checklist.append({"item": item, "status": "ok" if ok else "faltando",
                          "detalhe": detail})
        if not ok:
            missing.append(item)

    check("Empresa identificada", bool(extracted.get("empresa")),
          extracted.get("empresa") or "Nome da empresa não encontrado no texto.")
    has_contact = bool(extracted["contato"]["emails"] or extracted["contato"]["telefones"])
    check("Contato para retorno (e-mail/telefone)", has_contact)

    if area in ("Crédito", "Financeiro"):
        valor = extracted.get("valor_principal_brl")
        check("Valor envolvido informado", valor is not None,
              f"R$ {valor:,.2f}" if valor else "Nenhum valor em R$ encontrado.")
        if valor is not None and valor >= HIGH_VALUE_ALERT:
            alerts.append({
                "nivel": "alto",
                "mensagem": "Valor alto: exige alçada de aprovação superior "
                            "e dupla conferência antes de seguir.",
            })
    if area == "Financeiro":
        check("Data de vencimento informada",
              extracted.get("vencimento_mais_proximo") is not None)

    vencimento = extracted.get("vencimento_mais_proximo")
    if vencimento:
        dias = vencimento["dias_a_partir_de_hoje"]
        if dias < 0:
            alerts.append({"nivel": "alto",
                           "mensagem": f"Vencimento em {vencimento['data_br']} já passou."})
        elif dias <= 2:
            alerts.append({"nivel": "alto",
                           "mensagem": f"Vencimento próximo: {vencimento['data_br']}."})

    cited = set(extracted.get("documentos_citados", []))
    for doc in REQUIRED_DOCUMENTS.get(area, []):
        check(f"Documento: {doc}", doc in cited,
              "Citado na solicitação." if doc in cited else "Não citado — solicitar.")

    if not extracted["contato"]["cnpjs_citados"] and area in ("Crédito", "Operações"):
        alerts.append({
            "nivel": "médio",
            "mensagem": "CNPJ não informado: necessário para consulta e cadastro.",
        })

    return {
        "checklist": checklist,
        "informacoes_faltantes": missing,
        "alertas": alerts,
        "pronta_para_seguir": not missing,
    }
