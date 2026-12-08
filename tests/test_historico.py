import sqlite3
from contextlib import closing

import historico
from historico import Concurso
from tests.base import TesteIsolado

A, B = (1, 2, 3, 4, 5, 60), (7, 8, 9, 10, 11, 12)


def guardar(loteria, concurso, *jogos):
    """Guarda os jogos e devolve os que já existiam."""
    with historico.jogos_do_concurso(loteria, concurso) as (anteriores, novos):
        novos += [(jogo, "primos", "mês: Maio") for jogo in jogos]
    return anteriores


class Historico(TesteIsolado):
    def test_vazio(self):
        self.assertEqual(historico.listar("quina"), (None, []))
        self.assertEqual(historico.limpar("quina"), 0)

    def test_guarda_algoritmo_e_extra_na_ordem_de_geracao(self):
        guardar("mega_sena", 10, B, A)
        self.assertEqual(
            historico.listar("mega_sena"),
            (10, [(B, "primos", "mês: Maio"), (A, "primos", "mês: Maio")]),
        )

    def test_informa_os_jogos_anteriores(self):
        self.assertEqual(guardar("mega_sena", 10, A), set())
        self.assertEqual(guardar("mega_sena", 10, B), {A})

    def test_concurso_novo_apaga_os_antigos_so_da_mesma_loteria(self):
        guardar("mega_sena", 10, A)
        guardar("quina", 5, A)
        self.assertEqual(guardar("mega_sena", 11, B), set())
        self.assertEqual(historico.listar("mega_sena"), (11, [(B, "primos", "mês: Maio")]))
        self.assertEqual(historico.listar("quina"), (5, [(A, "primos", "mês: Maio")]))

    def test_limpar_apaga_so_a_loteria_pedida(self):
        guardar("mega_sena", 10, A, B)
        guardar("quina", 5, A)
        self.assertEqual(historico.limpar("mega_sena"), 2)
        self.assertEqual(historico.listar("mega_sena"), (None, []))
        self.assertEqual(historico.listar("quina"), (5, [(A, "primos", "mês: Maio")]))

    def test_erro_no_meio_nao_muda_nada(self):
        guardar("mega_sena", 10, A)
        with self.assertRaises(ValueError):
            with historico.jogos_do_concurso("mega_sena", 11) as (_, novos):
                novos.append((B, "primos", "mês: Maio"))
                raise ValueError
        self.assertEqual(historico.listar("mega_sena"), (10, [(A, "primos", "mês: Maio")]))

    def test_bancos_antigos_continuam_funcionando(self):
        with closing(sqlite3.connect(historico.ARQUIVO)) as con, con:
            con.execute(
                "CREATE TABLE jogos (loteria TEXT, concurso INTEGER, numeros TEXT,"
                " PRIMARY KEY (loteria, concurso, numeros))"
            )
            con.execute("INSERT INTO jogos VALUES ('mega_sena', 10, '01-02-03-04-05-60')")
        self.assertEqual(guardar("mega_sena", 10, B), {A})
        self.assertEqual(
            historico.listar("mega_sena"),
            (10, [(A, "mais sorteados", ""), (B, "primos", "mês: Maio")]),
        )

    def test_banco_corrompido_vira_erro_amigavel(self):
        historico.ARQUIVO.write_bytes(b"isto nao e um banco de dados" * 100)
        with self.assertRaisesRegex(RuntimeError, "falha no banco de jogos"):
            historico.listar("mega_sena")


class Resultados(TesteIsolado):
    def test_guarda_tudo_em_ordem_de_concurso(self):
        novo = Concurso([A, B], "2026-12-07", "Maio")
        antigo = Concurso([(0, 0, 5, 3, 0)], "2026-12-04")
        historico.guardar_resultados("quina", {2: novo, 1: antigo})
        self.assertEqual(list(historico.ler_resultados("quina").items()), [(1, antigo), (2, novo)])
        self.assertEqual(historico.ler_resultados("mega_sena"), {})

    def test_inclui_e_corrige_sem_apagar(self):
        historico.guardar_resultados("quina", {1: Concurso([A]), 2: Concurso([A])})
        historico.guardar_resultados("quina", {2: Concurso([B]), 3: Concurso([B])})
        self.assertEqual(
            historico.ler_resultados("quina"),
            {1: Concurso([A]), 2: Concurso([B]), 3: Concurso([B])},
        )

    def test_sorteio_invalido_nao_substitui_um_valido(self):
        historico.guardar_resultados("quina", {1: Concurso([None, A])})
        historico.guardar_resultados("quina", {1: Concurso([B, None])})
        self.assertEqual(historico.ler_resultados("quina"), {1: Concurso([B, A])})

    def test_limpar_e_gerar_jogos_nao_apagam_resultados(self):
        historico.guardar_resultados("quina", {1: Concurso([A])})
        guardar("quina", 1, A)
        guardar("quina", 5, B)
        historico.limpar("quina")
        self.assertEqual(historico.ler_resultados("quina"), {1: Concurso([A])})
