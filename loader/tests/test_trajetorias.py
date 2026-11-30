"""Testes das regras de harmonização das trajetórias (loader/trajetorias_regras.py)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import trajetorias_regras as R  # noqa: E402


class TestNormalizar(unittest.TestCase):
    def test_hifen_e_acento(self):
        self.assertEqual(R.chave_curso("Língua de Sinais Brasileira -Português"), "LINGUA DE SINAIS BRASILEIRA - PORTUGUES")
        self.assertEqual(R.normalizar("  Engenharia   de Software "), "ENGENHARIA DE SOFTWARE")


class TestCampus(unittest.TestCase):
    def test_campi_fora_do_plano(self):
        self.assertEqual(R.campus("FACULDADE DO GAMA"), "Gama")
        self.assertEqual(R.campus("UnB - Faculdade da Ceilândia"), "Ceilândia")
        self.assertEqual(R.campus("FACULDADE DE PLANALTINA"), "Planaltina")

    def test_demais_unidades_ficam_no_darcy(self):
        self.assertEqual(R.campus("INSTITUTO DE LETRAS"), "Darcy Ribeiro")
        self.assertEqual(R.campus(""), "Darcy Ribeiro")


class TestCota(unittest.TestCase):
    def test_rotulos_curtos_do_sigra(self):
        self.assertEqual(R.cota("Universal"), R.AMPLA)
        self.assertEqual(R.cota("Negro"), R.RACIAL_UNB)
        self.assertEqual(R.cota("Escola Pública Baixa Renda-PPI"), R.EP_RENDA_PPI)
        self.assertEqual(R.cota("Escola Púb Baixa Renda-Não PPI"), R.EP_RENDA)
        self.assertEqual(R.cota("Escola Pública Alta Renda-PPI"), R.EP_PPI)
        self.assertEqual(R.cota("Escola Púb. Alta Renda-Não PPI"), R.EP)
        self.assertEqual(R.cota("Escola Púb Baixa Renda-PPI-PCD"), R.PCD)
        self.assertEqual(R.cota("Indígena"), R.INDIGENA)

    def test_texto_da_lei_no_sigaa(self):
        self.assertEqual(R.cota("Egresso de escola pública, renda familiar bruta per capita igual ou inferior a "
                                "1,5 salários mínimo, auto-declarado preto, pardo ou indígena."), R.EP_RENDA_PPI)
        self.assertEqual(R.cota("Egresso de escola pública, renda familiar bruta per capita igual ou inferior a "
                                "1,5 salários mínimo."), R.EP_RENDA)
        self.assertEqual(R.cota("Egresso de escola pública"), R.EP)
        self.assertEqual(R.cota("Candidato Negro"), R.RACIAL_UNB)
        self.assertEqual(R.cota("Candidato Indígena"), R.INDIGENA)
        self.assertEqual(R.cota("Candidato PSDA - pessoa surda com deficiência auditiva."), R.PCD)

    def test_vazio(self):
        self.assertEqual(R.cota(None), R.NAO_INFORMADO)
        self.assertEqual(R.cota("[NULL]"), R.NAO_INFORMADO)

    def test_todo_detalhe_tem_grupo(self):
        for detalhe in (R.AMPLA, R.RACIAL_UNB, R.EP_RENDA_PPI, R.EP_RENDA, R.EP_PPI, R.EP, R.INDIGENA, R.PCD,
                        R.NAO_INFORMADO):
            self.assertIn(detalhe, R.GRUPO_COTA)


class TestIngressoRacaIdade(unittest.TestCase):
    def test_forma_ingresso(self):
        self.assertEqual(R.forma_ingresso("Programa de Avaliação Seriada"), "PAS")
        self.assertEqual(R.forma_ingresso("ENEM - UnB"), "Enem/Sisu")
        self.assertEqual(R.forma_ingresso("Sisu-Sistema de Seleção Unificada"), "Enem/Sisu")
        self.assertEqual(R.forma_ingresso("VESTIBULAR UAB"), "Vestibular")
        self.assertEqual(R.forma_ingresso("Transferência Obrigatória"), "Transferência")
        self.assertEqual(R.forma_ingresso("Portador Diplom Curso Superior"), "Portador de diploma")
        self.assertEqual(R.forma_ingresso("Convênio Funai"), "Convênios e outros")

    def test_raca_cor(self):
        self.assertEqual(R.raca_cor("Negro"), "Preta")
        self.assertEqual(R.raca_cor("Branco"), "Branca")
        self.assertEqual(R.raca_cor("Indígeno"), "Indígena")
        self.assertEqual(R.raca_cor("Amarelo (de origem oriental)"), "Amarela")
        self.assertEqual(R.raca_cor("Não dispõe da informação"), "Não informado")
        self.assertEqual(R.raca_cor("Remanescente de quilombo"), "Não informado")

    def test_faixa_etaria_nao_devolve_data(self):
        self.assertEqual(R.faixa_etaria("21/12/1999", 2017), "Até 18 anos")
        self.assertEqual(R.faixa_etaria("01/01/1990", 2015), "25 a 29 anos")
        self.assertEqual(R.faixa_etaria("", 2015), "Não informado")
        self.assertEqual(R.faixa_etaria("01/01/1800", 2015), "Não informado")


class TestDesfecho(unittest.TestCase):
    def test_sigra(self):
        self.assertEqual(R.desfecho_sigra("Formatura"), R.FORMADO)
        self.assertEqual(R.desfecho_sigra("Desligamento - Abandono"), R.EVASAO)
        self.assertEqual(R.desfecho_sigra("Repr 3 vezes na mesma disc obr"), R.EVASAO)
        self.assertEqual(R.desfecho_sigra("Transferência"), R.EVASAO)
        self.assertEqual(R.desfecho_sigra("Novo Vestibular"), R.TROCA)
        self.assertEqual(R.desfecho_sigra("Mudança de Curso"), R.TROCA)
        self.assertEqual(R.desfecho_sigra("Falecimento"), R.OUTRO)
        self.assertEqual(R.desfecho_sigra("Desligamento por Força de Intercãmbio"), R.OUTRO)
        self.assertEqual(R.desfecho_sigra("Desligamento-Força de Convênio"), R.OUTRO)
        self.assertEqual(R.desfecho_sigra(""), R.OUTRO)

    def test_sigaa(self):
        self.assertEqual(R.desfecho_sigaa("CONCLUÍDO"), R.FORMADO)
        self.assertEqual(R.desfecho_sigaa("CANCELADO"), R.EVASAO)
        self.assertEqual(R.desfecho_sigaa("ATIVO - FORMANDO"), R.ATIVO)
        self.assertEqual(R.desfecho_sigaa("TRANCADO"), R.TRANCADO)
        self.assertIsNone(R.desfecho_sigaa("NÃO CADASTRADO"))
        self.assertIsNone(R.desfecho_sigaa("PRÉ-CADASTRADO"))

    def test_prioridade_cobre_todos(self):
        self.assertEqual(set(R.PRIORIDADE_STATUS), set(R.DESFECHOS))


class TestTempo(unittest.TestCase):
    def test_semestres(self):
        self.assertEqual(R.semestre_de_codigo("20182"), (2018, 2))
        self.assertIsNone(R.semestre_de_codigo("2018"))
        self.assertEqual(R.semestre_de_data("08/02/2023"), (2023, 1))
        self.assertEqual(R.semestre_de_data("28/09/2022"), (2022, 2))
        self.assertEqual(R.semestres_cursados(2014, (2018, 2)), 10)
        self.assertIsNone(R.semestres_cursados(2014, None))
        self.assertIsNone(R.semestres_cursados(2014, (2013, 1)))


if __name__ == "__main__":
    unittest.main()
