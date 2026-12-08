import dataclasses
import unittest
from pathlib import Path
from unittest import mock

import algoritmos
import asloterias
import catalogo
import historico
from asloterias import Regras
from tests.base import (
    TesteIsolado,
    pagina_de_bolas,
    pagina_federal,
    planilha,
    sortear_resultados,
)

REGRAS = Regras("teste", "pagina-teste", codigo="xx", total=60, por_jogo=6)
SEM_PLANILHA = Regras("teste", "pagina-teste", total=60, por_jogo=6)
BOLAS = {1: (60, 5, 10, 40, 30, 20), 2: (1, 2, 3, 4, 5, 6)}
NOVO = (7, 8, 9, 10, 11, 12)
RESULTADOS = {1: [(5, 10, 20, 30, 40, 60)], 2: [(1, 2, 3, 4, 5, 6)]}


def sorteios(resultados):
    return {concurso: dados.sorteios for concurso, dados in resultados.items()}


def carregar(regras):
    return sorteios(asloterias.carregar_resultados(regras))


class LerResultados(TesteIsolado):
    def test_planilha_le_e_ordena_os_numeros(self):
        resultados = asloterias.ler_planilha(planilha(BOLAS), REGRAS)
        self.assertEqual(sorteios(resultados), RESULTADOS)

    def test_planilha_le_data_e_extra(self):
        conteudo = planilha(BOLAS, {1: "CUIABA           /MT", 2: "SAMP CORREA/MA."})
        resultados = asloterias.ler_planilha(conteudo, REGRAS)
        self.assertEqual(resultados[1].data, "2026-01-01")
        self.assertEqual((resultados[1].extra, resultados[2].extra), ("CUIABA/MT", "SAMP CORREA/MA"))

    def test_planilha_recusa_conteudo_invalido(self):
        casos = {
            "vazia": b"",
            "html no lugar do xlsx": b"<html>erro</html>",
            "sem resultados": planilha({}),
            "numero acima do limite": planilha({1: (1, 2, 3, 4, 5, 61)}),
            "numero zero": planilha({1: (0, 2, 3, 4, 5, 6)}),
            "numero repetido": planilha({1: (1, 1, 3, 4, 5, 6)}),
            "numero faltando": planilha({1: (1, 2, 3, 4, 5)}),
            "texto no lugar do numero": planilha({1: (1, 2, 3, 4, 5)}, {1: "seis"}),
        }
        for nome, conteudo in casos.items():
            with self.subTest(nome), self.assertRaises(ValueError):
                asloterias.ler_planilha(conteudo, REGRAS)

    def test_ignora_ate_1_por_cento_de_sorteios_invalidos(self):
        # O concurso 2373 da Dupla Sena tem um número repetido no site.
        bolas = dict(enumerate(sortear_resultados(60, 6, 200), 1))
        bolas[200] = bolas[199] = (1, 1, 2, 3, 4, 5)
        resultados = asloterias.ler_planilha(planilha(bolas), REGRAS)
        self.assertEqual((len(resultados), resultados[200].sorteios), (200, [None]))
        bolas[198] = (1, 1, 2, 3, 4, 5)
        with self.assertRaises(ValueError):
            asloterias.ler_planilha(planilha(bolas), REGRAS)

    def test_dupla_sena_tem_dois_sorteios_por_concurso(self):
        conteudo = planilha({1: (6, 5, 4, 3, 2, 1, 50, 9, 8, 7, 6, 5)})
        self.assertEqual(
            sorteios(asloterias.ler_planilha(conteudo, catalogo.LOTERIAS["dupla_sena"])),
            {1: [(1, 2, 3, 4, 5, 6), (5, 6, 7, 8, 9, 50)]},
        )

    def test_lotomania_trata_00_como_100(self):
        conteudo = planilha({1: range(20)})
        self.assertEqual(
            sorteios(asloterias.ler_planilha(conteudo, catalogo.LOTERIAS["lotomania"])),
            {1: [(*range(1, 20), 100)]},
        )

    def test_pagina_com_bolas(self):
        resultados = asloterias.ler_pagina(pagina_de_bolas(BOLAS), SEM_PLANILHA)
        self.assertEqual(sorteios(resultados), RESULTADOS)
        self.assertEqual(resultados[1].data, "2026-12-07")

    def test_pagina_do_super_sete_mantem_ordem_e_repetidos(self):
        html = pagina_de_bolas({9: (6, 1, 9, 7, 8, 8, 0)})
        self.assertEqual(
            sorteios(asloterias.ler_pagina(html, catalogo.LOTERIAS["super_sete"])),
            {9: [(6, 1, 9, 7, 8, 8, 0)]},
        )

    def test_pagina_da_federal(self):
        html = pagina_federal({9: ["42046", "06564", "53708", "18061", "00530"]})
        resultados = asloterias.ler_pagina(html, catalogo.LOTERIAS["loteria_federal"])
        self.assertEqual(len(resultados[9].sorteios), 5)
        self.assertEqual(resultados[9].sorteios[4], (0, 0, 5, 3, 0))

    def test_pagina_recusa_conteudo_invalido(self):
        federal = catalogo.LOTERIAS["loteria_federal"]
        casos = (
            ("página mudou", SEM_PLANILHA),
            (pagina_de_bolas({1: (1, 2, 3)}), SEM_PLANILHA),
            (pagina_federal({1: ["42046"]}), federal),
            (pagina_federal({1: ["420461"] * 5}), federal),
        )
        for html, regras in casos:
            with self.subTest(html[:60]), self.assertRaises(ValueError):
                asloterias.ler_pagina(html, regras)


class CarregarResultados(TesteIsolado):
    def setUp(self):
        super().setUp()
        self.site.resultados = dict(BOLAS)

    def guardados(self):
        return sorteios(historico.ler_resultados("teste"))

    def test_baixa_a_planilha_em_data_e_guarda_no_banco(self):
        self.assertEqual(carregar(REGRAS), RESULTADOS)
        self.assertEqual(self.guardados(), RESULTADOS)
        self.assertEqual(self.site.paginas, ["https://asloterias.com.br/pagina-teste"])
        self.assertEqual(self.site.downloads, ["l=xx&t=t&o=c&f1=&f2="])
        self.assertEqual([a.name for a in (self.pasta / "data").iterdir()], ["teste.xlsx"])

    def test_so_baixa_de_novo_se_houver_concurso_novo(self):
        carregar(REGRAS)
        self.assertEqual(carregar(REGRAS), RESULTADOS)
        self.assertEqual(len(self.site.downloads), 1)
        self.site.resultados[3] = NOVO
        self.assertIn(3, carregar(REGRAS))
        self.assertEqual(len(self.site.downloads), 2)

    def test_usa_o_banco_e_nao_a_planilha(self):
        carregar(REGRAS)
        REGRAS.arquivo.unlink()
        self.assertEqual(carregar(REGRAS), RESULTADOS)
        self.assertEqual(len(self.site.downloads), 1)

    def test_concurso_que_some_do_site_continua_no_banco(self):
        for regras in (REGRAS, SEM_PLANILHA):
            with self.subTest(codigo=regras.codigo):
                historico.ARQUIVO.unlink(missing_ok=True)
                REGRAS.arquivo.unlink(missing_ok=True)
                for bolas in (BOLAS, {3: NOVO}):
                    self.site.resultados = dict(bolas)
                    self.site.html = None if regras.codigo else pagina_de_bolas(bolas)
                    resultados = carregar(regras)
                self.assertEqual(resultados, {**RESULTADOS, 3: [NOVO]})
                self.assertEqual(self.guardados(), resultados)

    def test_sem_planilha_nao_baixa_nenhum_arquivo(self):
        self.site.html = pagina_de_bolas(BOLAS)
        self.assertEqual(carregar(SEM_PLANILHA), RESULTADOS)
        self.assertEqual(self.site.downloads, [])
        self.assertFalse((self.pasta / "data").exists())

    def test_banco_apagado_aproveita_a_planilha_local(self):
        carregar(REGRAS)
        historico.ARQUIVO.unlink()
        self.site.fora_do_ar = True
        self.assertEqual(carregar(REGRAS), RESULTADOS)
        self.assertEqual(self.guardados(), RESULTADOS)

    def test_banco_apagado_e_planilha_corrompida_baixa_de_novo(self):
        (self.pasta / "data").mkdir()
        REGRAS.arquivo.write_bytes(b"corrompido")
        self.assertEqual(carregar(REGRAS), RESULTADOS)

    def test_falhas_usam_o_banco_sem_altera_lo(self):
        carregar(REGRAS)
        planilha_original = REGRAS.arquivo.read_bytes()
        self.site.resultados[3] = NOVO
        for falha in ({"fora_do_ar": True}, {"html": "página mudou"}, {"conteudo": b"erro"}):
            with self.subTest(falha):
                vars(self.site).update({"fora_do_ar": False, "html": None, "conteudo": None})
                vars(self.site).update(falha)
                self.avisos.seek(0)
                self.avisos.truncate()
                self.assertEqual(carregar(REGRAS), RESULTADOS)
                self.assertEqual(self.guardados(), RESULTADOS)
                self.assertEqual(REGRAS.arquivo.read_bytes(), planilha_original)
                self.assertIn("Usando os resultados guardados", self.avisos.getvalue())

    def test_falha_sem_nada_guardado_vira_erro(self):
        self.site.fora_do_ar = True
        with self.assertRaisesRegex(RuntimeError, "não foi possível baixar"):
            carregar(REGRAS)


class Gerar(TesteIsolado):
    def test_nunca_gera_resultado_sorteado_nem_jogo_guardado(self):
        # Só existem 10 jogos de 2 números entre 1 e 5: 2 já saíram e 1 está guardado.
        mini = Regras("mini", "pagina", codigo="xx", total=5, por_jogo=2)
        self.site.resultados = {1: (1, 2), 2: (3, 4)}
        with historico.jogos_do_concurso("mini", 3) as (_, novos):
            novos.append(((1, 5), "primos", ""))

        so_aleatorio = {"mais sorteados": algoritmos.ALGORITMOS["aleatório"]}
        with mock.patch.dict(algoritmos.ALGORITMOS, so_aleatorio):
            jogos = {jogo for jogo, _, _ in asloterias.gerar(mini, 7)}
            self.assertEqual(len(jogos), 7)
            self.assertFalse(jogos & {(1, 2), (3, 4), (1, 5)})
            with self.assertRaisesRegex(RuntimeError, "inéditos"):
                asloterias.gerar(mini, 1)

    def test_passa_resultados_em_ordem_e_volante_aos_algoritmos(self):
        # A planilha vem do concurso mais novo ao mais antigo; "atrasados" e
        # "quentes do momento" precisam do contrário.
        regras = Regras("mini", "pagina", codigo="xx", total=25, por_jogo=2, colunas=5, sorteios=2)
        self.site.resultados = {1: (1, 2, 3, 4), 2: (2, 5, 6, 7)}
        with mock.patch("algoritmos.gerar_jogos", return_value=[]) as gerar_jogos:
            with mock.patch.object(algoritmos, "CONCURSOS_RECENTES", 1):
                asloterias.gerar(regras, 1)
        loteria = gerar_jogos.call_args.args[0]
        self.assertEqual(loteria.resultados, [(1, 2), (3, 4), (2, 5), (6, 7)])
        self.assertEqual(loteria.recentes, [(2, 5), (6, 7)])
        self.assertEqual((loteria.total, loteria.por_jogo, loteria.colunas), (25, 2, 5))

    def test_sorteio_invalido_fica_fora_das_estatisticas(self):
        historico.guardar_resultados(
            "teste", {1: historico.Concurso([NOVO]), 2: historico.Concurso([None])}
        )
        self.site.fora_do_ar = True
        with mock.patch("algoritmos.gerar_jogos", return_value=[]) as gerar_jogos:
            asloterias.gerar(REGRAS, 1)
        self.assertEqual(gerar_jogos.call_args.args[0].resultados, [NOVO])
        self.assertIn("Concurso 3:", self.avisos.getvalue())

    def test_passa_os_extras_do_mais_novo_ao_mais_antigo(self):
        extra = mock.Mock(return_value=["time: X"])
        self.site.conteudo = planilha(BOLAS, {1: "ANTIGO/RJ", 2: "ATUAL/SP"})
        self.site.resultados = dict(BOLAS)
        asloterias.gerar(dataclasses.replace(REGRAS, extra=extra), 1)
        extra.assert_called_once_with(["ATUAL/SP", "ANTIGO/RJ"], 1)

    def test_passa_os_sorteios_por_concurso_a_loteria_de_digitos(self):
        self.site.html = pagina_federal({i: [f"{i}000{p}" for p in range(5)] for i in (1, 2)})
        with mock.patch("algoritmos.gerar_jogos", return_value=[]) as gerar_jogos:
            with mock.patch.object(algoritmos, "CONCURSOS_RECENTES", 1):
                asloterias.gerar(catalogo.LOTERIAS["loteria_federal"], 1)
        self.assertEqual(
            gerar_jogos.call_args.args[0].recentes, [(2, 0, 0, 0, p) for p in range(5)]
        )


class PastaDosDownloads(unittest.TestCase):
    def test_downloads_ficam_em_data(self):
        projeto = Path(asloterias.__file__).resolve().parent
        self.assertEqual(asloterias.PASTA, projeto / "data")
