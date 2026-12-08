import random
from unittest import mock

import algoritmos
from algoritmos_digitos import ALGORITMOS, Digitos
from tests.base import TesteIsolado

REPETICOES = 200


def sortear(por_jogo, quantidade):
    return [tuple(random.choices(range(10), k=por_jogo)) for _ in range(quantidade)]


class Estatisticas(TesteIsolado):
    def setUp(self):
        super().setUp()
        self.loteria = Digitos(2, [(1, 7), (1, 8), (2, 8)])

    def test_rankings_por_posicao(self):
        primeira, segunda = self.loteria.rankings
        self.assertEqual(primeira[:3], [(1, 2), (2, 1), (0, 0)])
        self.assertEqual(segunda[:3], [(8, 2), (7, 1), (0, 0)])

    def test_atrasos_por_posicao(self):
        primeira, segunda = self.loteria.atrasos
        self.assertEqual((primeira[0], primeira[-2:]), ((0, 3), [(1, 1), (2, 0)]))
        self.assertEqual(segunda[-2:], [(7, 2), (8, 0)])

    def test_recentes_contam_concursos_e_nao_sorteios(self):
        with mock.patch.object(algoritmos, "CONCURSOS_RECENTES", 1):
            self.assertEqual(Digitos(2, self.loteria.resultados).recentes, [(2, 8)])
            dois = Digitos(2, self.loteria.resultados, sorteios=2)
        self.assertEqual(dois.recentes, [(1, 8), (2, 8)])
        self.assertEqual(dois.rankings_recentes[0][:2], [(1, 1), (2, 1)])


class RegrasDosAlgoritmos(TesteIsolado):
    def setUp(self):
        super().setUp()
        self.loterias = [Digitos(7, sortear(7, 300)), Digitos(5, sortear(5, 300), sorteios=5)]

    def verificar(self, algoritmo, regra):
        for loteria in self.loterias:
            for _ in range(REPETICOES):
                jogo = ALGORITMOS[algoritmo](loteria)
                self.assertTrue(regra(jogo, loteria), f"{algoritmo} gerou {jogo}")

    def test_lista_de_algoritmos(self):
        self.assertEqual(set(ALGORITMOS), {
            "mais sorteados", "menos sorteados", "aleatório", "menos sequenciais",
            "mais sequenciais", "atrasados", "quentes do momento", "equilibrado", "primos",
            "fibonacci", "espelho", "todos diferentes",
        })

    def test_todos_geram_jogos_validos(self):
        for nome in ALGORITMOS:
            self.verificar(
                nome, lambda jogo, x: len(jogo) == x.por_jogo and set(jogo) <= set(range(10))
            )

    def test_estatisticas_usam_cinco_digitos_por_posicao(self):
        grupos = {
            "mais sorteados": lambda x: [pares[:5] for pares in x.rankings],
            "menos sorteados": lambda x: [pares[-5:] for pares in x.rankings],
            "atrasados": lambda x: [pares[:5] for pares in x.atrasos],
            "quentes do momento": lambda x: [pares[:5] for pares in x.rankings_recentes],
        }
        for nome, grupo in grupos.items():
            self.verificar(
                nome, lambda jogo, x: all(d in dict(pares) for d, pares in zip(jogo, grupo(x)))
            )

    def test_menos_sequenciais(self):
        self.verificar(
            "menos sequenciais", lambda jogo, _: all(abs(a - b) >= 3 for a, b in zip(jogo, jogo[1:]))
        )

    def test_mais_sequenciais(self):
        def regra(jogo, loteria):
            tamanho = {7: 4, 5: 3}[loteria.por_jogo]
            return any(
                jogo[i:i + tamanho] == list(range(jogo[i], jogo[i] + tamanho))
                for i in range(len(jogo) - tamanho + 1)
            )

        self.verificar("mais sequenciais", regra)

    def test_equilibrado(self):
        def regra(jogo, loteria):
            metades = {7: {3, 4}, 5: {2, 3}}[loteria.por_jogo]
            return sum(d % 2 for d in jogo) in metades and sum(d < 5 for d in jogo) in metades

        self.verificar("equilibrado", regra)

    def test_primos_fibonacci_espelho_e_diferentes(self):
        self.verificar("primos", lambda jogo, _: set(jogo) <= {2, 3, 5, 7})
        self.verificar("fibonacci", lambda jogo, _: set(jogo) <= {0, 1, 2, 3, 5, 8})
        self.verificar("espelho", lambda jogo, _: jogo == jogo[::-1])
        self.verificar("todos diferentes", lambda jogo, _: len(set(jogo)) == len(jogo))

    def test_gerar_jogos_mantem_a_ordem_e_os_repetidos(self):
        with mock.patch.dict(ALGORITMOS, {"mais sorteados": lambda _: [9, 0, 9, 1, 1]}):
            jogos = algoritmos.gerar_jogos(self.loterias[1], 1, set())
        self.assertEqual(jogos, [((9, 0, 9, 1, 1), "mais sorteados")])

    def test_gerar_jogos_divide_entre_os_algoritmos_de_digitos(self):
        jogos = algoritmos.gerar_jogos(self.loterias[0], 12, set())
        self.assertEqual({algoritmo for _, algoritmo in jogos}, set(ALGORITMOS))
