"""Mapeamento do processo: próximas etapas, responsáveis, dependências
e gargalo provável, conforme área/tipo e informações faltantes."""
from __future__ import annotations

PROCESS_STEPS: dict[str, list[dict]] = {
    "Crédito": [
        {"etapa": "Conferir documentos e dados do cedente/sacado",
         "responsavel": "Operações", "depende_de": "Documentos completos", "sla": "4h úteis"},
        {"etapa": "Consulta cadastral e análise de risco/score",
         "responsavel": "Crédito", "depende_de": "CNPJ e documentos", "sla": "1 dia útil"},
        {"etapa": "Parecer e definição de limite/alçada",
         "responsavel": "Crédito (gestor se valor alto)", "depende_de": "Análise de risco", "sla": "1 dia útil"},
        {"etapa": "Comunicar decisão e formalizar operação",
         "responsavel": "Comercial + Operações", "depende_de": "Parecer aprovado", "sla": "4h úteis"},
    ],
    "Financeiro": [
        {"etapa": "Conferir título, valor e vencimento",
         "responsavel": "Financeiro", "depende_de": "Dados do título", "sla": "2h úteis"},
        {"etapa": "Validar dados bancários/beneficiário",
         "responsavel": "Financeiro", "depende_de": "Cadastro atualizado", "sla": "2h úteis"},
        {"etapa": "Agendar/executar pagamento ou liquidação",
         "responsavel": "Financeiro", "depende_de": "Validação anterior", "sla": "Conforme vencimento"},
        {"etapa": "Enviar comprovante e dar baixa",
         "responsavel": "Financeiro", "depende_de": "Pagamento executado", "sla": "2h úteis"},
    ],
    "Operações": [
        {"etapa": "Conferir cadastro e documentos",
         "responsavel": "Operações", "depende_de": "Documentos enviados", "sla": "4h úteis"},
        {"etapa": "Atualizar/formalizar cadastro no sistema",
         "responsavel": "Operações", "depende_de": "Conferência aprovada", "sla": "1 dia útil"},
        {"etapa": "Confirmar conclusão ao solicitante",
         "responsavel": "Operações", "depende_de": "Cadastro atualizado", "sla": "2h úteis"},
    ],
    "Comercial": [
        {"etapa": "Qualificar interesse e perfil da empresa",
         "responsavel": "Comercial", "depende_de": "Contato válido", "sla": "1 dia útil"},
        {"etapa": "Agendar reunião/apresentação",
         "responsavel": "Comercial", "depende_de": "Qualificação", "sla": "2 dias úteis"},
        {"etapa": "Enviar proposta e acompanhar retorno",
         "responsavel": "Comercial", "depende_de": "Reunião realizada", "sla": "2 dias úteis"},
    ],
    "Suporte": [
        {"etapa": "Reproduzir/confirmar o problema",
         "responsavel": "Suporte", "depende_de": "Descrição do erro", "sla": "2h úteis"},
        {"etapa": "Corrigir ou acionar time técnico",
         "responsavel": "Suporte/TI", "depende_de": "Diagnóstico", "sla": "Conforme severidade"},
        {"etapa": "Validar com o usuário e encerrar chamado",
         "responsavel": "Suporte", "depende_de": "Correção aplicada", "sla": "2h úteis"},
    ],
}


def map_process(area: str, missing: list[str], valor: float | None = None) -> dict:
    steps = [dict(step) for step in PROCESS_STEPS.get(area, PROCESS_STEPS["Operações"])]
    if missing:
        bottleneck = (
            "Informações/documentos faltantes (" + "; ".join(missing[:3]) +
            ") — a solicitação tende a voltar ao solicitante antes de avançar."
        )
    elif valor is not None and valor >= 100_000:
        bottleneck = "Alçada de aprovação por valor alto — depende de gestor/comitê."
    else:
        bottleneck = "Sem gargalo evidente; fluxo pode seguir direto."
    return {
        "etapas": steps,
        "gargalo_provavel": bottleneck,
        "primeira_acao": (
            "Solicitar as informações faltantes ao remetente."
            if missing else steps[0]["etapa"] + "."
        ),
    }
