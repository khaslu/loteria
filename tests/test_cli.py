import sys
from unittest import mock

import cli
import historico
from tests.base import TesteIsolado, pagina_de_bolas, sortear_resultados


class LinhaDeComando(TesteIsolado):
    def setUp(self):
        super().setUp()
        self.site.resultados = dict(enumerate(sortear_resultados(60, 6, 50), 1))

    def executar(self, *args):
        """Executa o comando e devolve o que saiu na saída padrão."""
        self.saida.seek(0)
        self.saida.truncate()
        with mock.patch.object(sys, "argv", ["cli.py", *args]):
            cli.main()
        return self.saida.getvalue()

    def test_ajuda(self):
        for args in ([], ["-h"], ["--help"], ["quina", "--help"]):
            with self.subTest(args):
                ajuda = self.executar(*args)
                for nome in cli.LOTERIAS:
                    self.assertIn(nome, ajuda)
                self.assertIn("anti-aniversário", ajuda)
                self.assertIn("espelho", ajuda)

    def test_formato_dos_jogos(self):
        casos = {
            "mega_sena": ((1, 2, 3, 4, 5, 60), "", "01 - 02 - 03 - 04 - 05 - 60  (primos)"),
            "lotomania": ((1, 99, 100), "", "01 - 99 - 00  (primos)"),
            "dia_de_sorte": ((1, 31), "mês: Maio", "01 - 31 + mês: Maio  (primos)"),
            "super_sete": ((6, 0, 9), "", "6 - 0 - 9  (primos)"),
            "loteria_federal": ((0, 6, 5, 6, 4), "", "06564  (primos)"),
        }
        for nome, (jogo, extra, esperado) in casos.items():
            with self.subTest(nome):
                self.saida.seek(0)
                self.saida.truncate()
                cli.mostrar(nome, [(jogo, "primos", extra)] * 10)
                linhas = self.saida.getvalue().splitlines()
                self.assertEqual(linhas[0], f"Jogo  1: {esperado}")
                self.assertEqual(linhas[9], f"Jogo 10: {esperado}")

    def test_gerar_listar_e_limpar(self):
        gerados = self.executar("mega_sena", "12")
        self.assertEqual(len(gerados.splitlines()), 12)
        self.assertEqual(self.executar("mega_sena", "listar"), gerados)
        self.assertEqual(self.executar("mega_sena", "limpar"), "")
        self.assertIn("12 jogo(s) apagado(s)", self.avisos.getvalue())
        self.assertEqual(self.executar("mega_sena", "listar"), "")

    def test_uso_errado_sai_com_codigo_2_e_nao_gera_nada(self):
        casos = (
            ["loteca", "1"], ["atualizar", "1"], ["mega_sena"], ["mega_sena", "1", "2"], ["mega_sena", "0"],
            ["mega_sena", "-1"], ["mega_sena", "10001"], ["mega_sena", "abc"],
        )
        for args in casos:
            with self.subTest(args), self.assertRaises(SystemExit) as erro:
                self.executar(*args)
            self.assertEqual(erro.exception.code, 2)
        self.assertEqual(historico.listar("mega_sena"), (None, []))

    def test_falha_mostra_mensagem_amigavel(self):
        self.site.fora_do_ar = True
        with self.assertRaises(SystemExit) as erro:
            self.executar("mega_sena", "1")
        self.assertIn("Erro: não foi possível baixar", erro.exception.code)


class Atualizar(TesteIsolado):
    def setUp(self):
        super().setUp()
        # Só a Mega-Sena e a Super Sete, para usar os dois tipos de fonte.
        nomes = ("super_sete", "mega_sena")
        duas = {nome: cli.LOTERIAS[nome] for nome in nomes}
        self._trocar(cli, "LOTERIAS", duas)
        self._trocar(sys, "argv", ["cli.py", "atualizar"])
        self.mega = dict(enumerate(sortear_resultados(60, 6, 3), 1))
        self.super_sete = {8: (0, 0, 1, 2, 3, 4, 5), 9: (6, 1, 9, 7, 8, 8, 0)}

    def executar(self):
        self.saida.seek(0)
        self.saida.truncate()
        # As duas páginas em uma só: cada leitura encontra apenas a sua parte.
        self.site.resultados = self.mega
        ultimo = f"até o concurso <strong>{max(self.mega)}</strong>"
        self.site.html = pagina_de_bolas(self.super_sete) + ultimo
        cli.main()
        return self.saida.getvalue().splitlines()

    def test_atualiza_todas_sem_mexer_nos_jogos(self):
        with historico.jogos_do_concurso("mega_sena", 1) as (_, novos):
            novos.append(((1, 2, 3, 4, 5, 6), "primos", ""))
        self.assertEqual(self.executar(), [
            "super_sete: 2 concurso(s) novo(s), 2 no banco, até o 9",
            "mega_sena: 3 concurso(s) novo(s), 3 no banco, até o 3",
        ])
        self.assertEqual(historico.listar("mega_sena")[0], 1)
        self.assertEqual(historico.listar("super_sete"), (None, []))

        self.super_sete = {9: self.super_sete[9], 10: (1, 1, 1, 1, 1, 1, 1)}
        self.assertEqual(self.executar(), [
            "super_sete: 1 concurso(s) novo(s), 3 no banco, até o 10",
            "mega_sena: 0 concurso(s) novo(s), 3 no banco, até o 3",
        ])

    def test_falha_em_uma_nao_impede_as_outras(self):
        self.super_sete = {9: (1, 2, 3)}  # inválido
        with self.assertRaises(SystemExit) as erro:
            self.executar()
        self.assertEqual(erro.exception.code, "Erro: 1 loteria(s) não atualizada(s).")
        self.assertIn("super_sete: falha ao atualizar", self.avisos.getvalue())
        self.assertEqual(len(historico.ler_resultados("mega_sena")), 3)
