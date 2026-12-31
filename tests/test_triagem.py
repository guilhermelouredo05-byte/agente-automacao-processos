"""Testes automatizados (unittest, somente biblioteca padrão).

Rodar:  python3 -m unittest discover -s tests -v
"""
import json
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.classifier import assess_priority, classify_area, classify_type
from app.engine import TriageError, triage
from app.exporter import to_csv, to_json
from app.extractor import extract_all, parse_brl
from app.llm import enrich_with_llm, llm_available, mode_label
from app.process_map import map_process
from app.responder import draft_reply, format_brl
from app.validator import validate

TODAY = date(2026, 12, 31)


class TestClassificacao(unittest.TestCase):
    def test_area_credito(self):
        r = classify_area("Precisamos de aumento de limite de crédito para duplicatas")
        self.assertEqual(r["area"], "Crédito")
        self.assertTrue(r["evidencias"])

    def test_area_financeiro(self):
        r = classify_area("O boleto da fatura vence e preciso confirmar o pagamento")
        self.assertEqual(r["area"], "Financeiro")

    def test_area_suporte(self):
        r = classify_area("Erro no login, plataforma indisponível, não consigo entrar")
        self.assertEqual(r["area"], "Suporte")

    def test_area_comercial(self):
        r = classify_area("Queremos uma proposta comercial e agendar reunião")
        self.assertEqual(r["area"], "Comercial")

    def test_area_operacoes(self):
        r = classify_area("Atualização cadastral e formalização do cadastro")
        self.assertEqual(r["area"], "Operações")

    def test_area_desconhecida_vai_para_operacoes_com_confianca_baixa(self):
        r = classify_area("Olá, tudo bem com vocês?")
        self.assertEqual(r["area"], "Operações")
        self.assertEqual(r["confianca"], "baixa")

    def test_tipo_problema(self):
        self.assertEqual(classify_type("O sistema está com erro e travado")["tipo"],
                         "Problema/incidente")

    def test_tipo_pagamento(self):
        self.assertEqual(classify_type("Confirmar pagamento do boleto")["tipo"],
                         "Solicitação de pagamento/liquidação")


class TestPrioridade(unittest.TestCase):
    def test_urgencia_eleva_prioridade(self):
        r = assess_priority("É urgente, preciso hoje")
        self.assertIn(r["prioridade"], ("Alta", "Crítica"))
        self.assertTrue(r["justificativas"])

    def test_sem_sinais_prioridade_baixa(self):
        self.assertEqual(assess_priority("Quando puderem, sem pressa")["prioridade"],
                         "Baixa")

    def test_valor_alto_eleva(self):
        r = assess_priority("Solicitação", valor=600_000)
        self.assertGreaterEqual(r["pontuacao"], 40)

    def test_vencido_eleva(self):
        r = assess_priority("Solicitação", dias_para_vencimento=-3)
        self.assertGreaterEqual(r["pontuacao"], 40)
        self.assertTrue(any("passou" in j for j in r["justificativas"]))


class TestExtracao(unittest.TestCase):
    def test_parse_brl_formatos(self):
        self.assertEqual(parse_brl("1.250.000,00"), 1_250_000.0)
        self.assertEqual(parse_brl("250 mil"), 250_000.0)
        self.assertEqual(parse_brl("1,5 milhões"), 1_500_000.0)
        self.assertIsNone(parse_brl("abc"))

    def test_extrai_valor_empresa_contato(self):
        texto = ("Olá, somos da Distribuidora Vale Verde e precisamos de "
                 "R$ 350.000,00. Contato: financeiro@vale-verde.exemplo.com.br")
        r = extract_all(texto, today=TODAY)
        self.assertEqual(r["valor_principal_brl"], 350_000.0)
        self.assertIn("Vale Verde", r["empresa"])
        self.assertEqual(r["contato"]["emails"],
                         ["financeiro@vale-verde.exemplo.com.br"])

    def test_extrai_data_e_amanha(self):
        r = extract_all("Vence em 05/01/2027, mas pagamos amanhã", today=TODAY)
        datas = [d["data"] for d in r["datas"]]
        self.assertIn("2027-01-05", datas)
        self.assertIn("2027-01-01", datas)

    def test_extrai_documentos(self):
        r = extract_all("Segue contrato social, balanço e DRE em anexo", today=TODAY)
        self.assertTrue({"contrato social", "balanço", "dre"}
                        <= set(r["documentos_citados"]))

    def test_sem_dados_retorna_vazio(self):
        r = extract_all("Olá, tudo bem?", today=TODAY)
        self.assertIsNone(r["valor_principal_brl"])
        self.assertIsNone(r["empresa"])


class TestValidacaoEProcesso(unittest.TestCase):
    def test_credito_sem_documentos_gera_faltantes(self):
        extracted = extract_all("Quero crédito de R$ 10.000,00", today=TODAY)
        r = validate("Crédito", extracted)
        self.assertFalse(r["pronta_para_seguir"])
        self.assertTrue(any("contrato social" in m
                            for m in r["informacoes_faltantes"]))

    def test_valor_alto_gera_alerta(self):
        extracted = extract_all("Crédito de R$ 900.000,00 para a empresa Xyz",
                                today=TODAY)
        r = validate("Crédito", extracted)
        self.assertTrue(any(a["nivel"] == "alto" for a in r["alertas"]))

    def test_mapa_processo_gargalo_documentos(self):
        r = map_process("Crédito", ["Documento: balanço"])
        self.assertIn("faltantes", r["gargalo_provavel"])
        self.assertTrue(r["etapas"])

    def test_mapa_processo_sem_faltantes(self):
        r = map_process("Financeiro", [])
        self.assertIn("Sem gargalo", r["gargalo_provavel"])


class TestRespostaEExportacao(unittest.TestCase):
    def test_rascunho_pede_faltantes(self):
        extracted = extract_all("Somos da Empresa Teste, quero crédito", today=TODAY)
        texto = draft_reply("Crédito", "Solicitação geral", extracted,
                            ["Documento: balanço"])
        self.assertIn("balanço", texto)
        self.assertIn("Crédito", texto)

    def test_format_brl(self):
        self.assertEqual(format_brl(1234567.89), "R$ 1.234.567,89")

    def test_exportacao_json_e_csv(self):
        result = triage("Somos da Empresa Teste e queremos proposta comercial "
                        "e reunião. Contato: a@b.exemplo.com", today=TODAY,
                        use_llm=False)
        parsed = json.loads(to_json([result]))
        self.assertEqual(parsed[0]["classificacao"]["area"], "Comercial")
        csv_text = to_csv([result])
        self.assertIn("area", csv_text.splitlines()[0])
        self.assertIn("Comercial", csv_text)


class TestEngineELlm(unittest.TestCase):
    def test_triagem_completa(self):
        r = triage("Olá, somos da Distribuidora Vale Verde e precisamos urgente "
                   "de aumento de limite de crédito de R$ 350.000,00 para "
                   "antecipação de duplicatas. Segue contrato social e "
                   "faturamento. Contato: f@vale.exemplo.com.br",
                   today=TODAY, use_llm=False)
        self.assertEqual(r["classificacao"]["area"], "Crédito")
        self.assertIn(r["prioridade"]["prioridade"], ("Alta", "Crítica"))
        self.assertTrue(r["rascunho_resposta"])
        self.assertTrue(r["processo"]["etapas"])

    def test_entrada_vazia_e_longa(self):
        with self.assertRaises(TriageError):
            triage("   ", use_llm=False)
        with self.assertRaises(TriageError):
            triage("x" * 10_001, use_llm=False)

    def test_sem_chave_llm_desligado_e_rotulo_honesto(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(llm_available())
            self.assertIn("Regras auditáveis", mode_label())
            self.assertIsNone(enrich_with_llm("teste", {
                "classificacao": {"area": "Crédito"},
                "prioridade": {"prioridade": "Alta"}}))

    def test_exemplos_sao_validos(self):
        path = Path(__file__).resolve().parent.parent / "examples" / "exemplos.json"
        exemplos = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(exemplos), 4)
        for exemplo in exemplos:
            resultado = triage(exemplo["texto"], today=TODAY, use_llm=False)
            self.assertIn(resultado["classificacao"]["area"],
                          ("Crédito", "Financeiro", "Operações",
                           "Comercial", "Suporte"))


if __name__ == "__main__":
    unittest.main()
