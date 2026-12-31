"""Classificação por regras transparentes: área, tipo e prioridade.

Cada decisão carrega as evidências (palavras-chave encontradas), para que
qualquer pessoa consiga auditar *por que* a solicitação foi classificada
daquela forma — requisito importante em automação de processos internos.
"""
from __future__ import annotations

from .textutil import contains_any, normalize

AREA_KEYWORDS: dict[str, list[str]] = {
    "Crédito": [
        "crédito", "limite de crédito", "análise de crédito", "aprovação de limite",
        "cedente", "sacado", "duplicata", "recebível", "recebíveis", "fidc",
        "antecipação", "risco de crédito", "score", "garantia", "aumento de limite",
        "liberação de limite", "operação de crédito",
    ],
    "Financeiro": [
        "pagamento", "boleto", "vencimento", "fatura", "cobrança", "transferência",
        "pix", "conciliação", "reembolso", "fluxo de caixa", "liquidação",
        "baixa do título", "título vencido", "inadimplência",
    ],
    "Operações": [
        "cadastro", "formalização", "assinatura do contrato", "onboarding",
        "pendência cadastral", "registro da operação", "averbação", "processo interno",
        "atualização cadastral", "documentação da operação",
    ],
    "Comercial": [
        "proposta comercial", "novo cliente", "reunião", "apresentação",
        "parceria", "prospecção", "condições comerciais", "desconto",
        "quer conhecer", "interesse em contratar", "orçamento",
    ],
    "Suporte": [
        "erro", "sistema fora", "acesso", "senha", "bug", "indisponível",
        "login", "plataforma", "não consigo entrar", "tela de erro", "suporte técnico",
    ],
}

TYPE_KEYWORDS: dict[str, list[str]] = {
    "Solicitação de análise/aprovação": [
        "análise", "aprovar", "aprovação", "liberar", "liberação", "aumento de limite",
    ],
    "Solicitação de pagamento/liquidação": [
        "pagamento", "pagar", "liquidação", "boleto", "pix", "transferência",
    ],
    "Envio/atualização de documentos": [
        "segue em anexo", "anexo", "enviei", "encaminho", "documentos",
        "atualizar cadastro", "atualização cadastral",
    ],
    "Problema/incidente": [
        "erro", "bug", "não funciona", "fora do ar", "indisponível", "travado",
        "reclamação", "insatisfeito",
    ],
    "Pedido de proposta/reunião": [
        "proposta", "reunião", "apresentação", "orçamento", "conhecer a solução",
    ],
    "Dúvida": ["dúvida", "como funciona", "poderia explicar", "não entendi"],
}

URGENCY_KEYWORDS = [
    "urgente", "urgência", "imediato", "imediatamente", "hoje", "agora",
    "travado", "parado", "vencendo", "vence hoje", "prazo final", "crítico",
]

HIGH_VALUE_THRESHOLD = 100_000.0
VERY_HIGH_VALUE_THRESHOLD = 500_000.0


def classify_area(text: str) -> dict:
    normalized = normalize(text)
    scores: dict[str, list[str]] = {}
    for area, keywords in AREA_KEYWORDS.items():
        hits = contains_any(normalized, keywords)
        if hits:
            scores[area] = hits
    if not scores:
        return {
            "area": "Operações",
            "confianca": "baixa",
            "evidencias": [],
            "motivo": "Nenhuma palavra-chave de área encontrada; "
                      "encaminhado para Operações fazer a triagem manual.",
        }
    # Área com mais evidências vence; empate resolvido pela ordem de prioridade.
    priority_order = ["Crédito", "Financeiro", "Suporte", "Comercial", "Operações"]
    best = max(scores, key=lambda a: (len(scores[a]), -priority_order.index(a)))
    total = sum(len(v) for v in scores.values())
    share = len(scores[best]) / total
    confianca = "alta" if share >= 0.6 else ("média" if share >= 0.4 else "baixa")
    return {
        "area": best,
        "confianca": confianca,
        "evidencias": scores[best],
        "motivo": f"Palavras-chave de {best}: {', '.join(scores[best])}.",
        "areas_consideradas": {a: len(h) for a, h in scores.items()},
    }


def classify_type(text: str) -> dict:
    normalized = normalize(text)
    best_type, best_hits = "Solicitação geral", []
    for tipo, keywords in TYPE_KEYWORDS.items():
        hits = contains_any(normalized, keywords)
        if len(hits) > len(best_hits):
            best_type, best_hits = tipo, hits
    return {"tipo": best_type, "evidencias": best_hits}


def assess_priority(
    text: str,
    *,
    valor: float | None = None,
    dias_para_vencimento: int | None = None,
) -> dict:
    """Pontuação transparente de prioridade (0–100) com justificativas."""
    normalized = normalize(text)
    score = 10
    reasons: list[str] = []

    urgency_hits = contains_any(normalized, URGENCY_KEYWORDS)
    if urgency_hits:
        score += 40
        reasons.append(f"Linguagem de urgência detectada: {', '.join(urgency_hits)}.")

    if valor is not None:
        if valor >= VERY_HIGH_VALUE_THRESHOLD:
            score += 35
            reasons.append(f"Valor muito alto envolvido (R$ {valor:,.2f}).".replace(",", "X").replace(".", ",").replace("X", "."))
        elif valor >= HIGH_VALUE_THRESHOLD:
            score += 20
            reasons.append("Valor alto envolvido (acima de R$ 100.000,00).")

    if dias_para_vencimento is not None:
        if dias_para_vencimento < 0:
            score += 35
            reasons.append("Vencimento já passou (título vencido).")
        elif dias_para_vencimento <= 2:
            score += 30
            reasons.append("Vencimento em até 2 dias.")
        elif dias_para_vencimento <= 7:
            score += 15
            reasons.append("Vencimento em até 7 dias.")

    if contains_any(normalized, ["reclamação", "insatisfeito", "cancelar o contrato"]):
        score += 15
        reasons.append("Cliente insatisfeito / risco de cancelamento.")

    score = min(score, 100)
    if score >= 70:
        level = "Crítica"
    elif score >= 50:
        level = "Alta"
    elif score >= 30:
        level = "Média"
    else:
        level = "Baixa"
    if not reasons:
        reasons.append("Sem sinais de urgência, valor alto ou vencimento próximo.")
    return {"prioridade": level, "pontuacao": score, "justificativas": reasons}
