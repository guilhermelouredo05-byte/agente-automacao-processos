"""Rascunho de resposta profissional em pt-BR, pronto para revisar/copiar.

Nunca é enviado automaticamente: um humano revisa antes — automação com
supervisão, como deve ser em processo interno.
"""
from __future__ import annotations


def format_brl(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def draft_reply(area: str, tipo: str, extracted: dict, missing: list[str]) -> str:
    empresa = extracted.get("empresa")
    saudacao = f"Olá, equipe {empresa}, tudo bem?" if empresa else "Olá, tudo bem?"
    lines = [saudacao, ""]
    lines.append(
        f"Recebemos sua solicitação ({tipo.lower()}) e ela já foi encaminhada "
        f"para a área de {area}, que dará sequência ao atendimento."
    )
    valor = extracted.get("valor_principal_brl")
    if valor:
        lines.append(f"Valor identificado na solicitação: {format_brl(valor)}.")
    vencimento = extracted.get("vencimento_mais_proximo")
    if vencimento:
        lines.append(f"Data/vencimento identificado: {vencimento['data_br']}.")
    if missing:
        lines.append("")
        lines.append("Para avançarmos sem retrabalho, poderia nos enviar também:")
        for item in missing:
            lines.append(f"• {item}")
    else:
        lines.append("")
        lines.append("As informações recebidas são suficientes para iniciarmos "
                     "a análise. Avisaremos assim que houver atualização.")
    lines += ["", "Ficamos à disposição.", "Atenciosamente,", "Equipe de Atendimento"]
    return "\n".join(lines)
