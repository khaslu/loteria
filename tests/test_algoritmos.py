from collections import Counter
from unittest import mock

import algoritmos
from algoritmos import ALGORITMOS, Loteria, gerar_jogos
from algoritmos_digitos import Digitos
from tests.base import TesteIsolado, sortear_resultados

REPETICOES = 200
FIBONACCI = {1, 2, 3, 5, 8, 13, 21, 34, 55}
PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79}


def numeros(pares):
    return {n for n, _ in pares}


def maior_sequencia(jogo):
    maior = atual = 1
    for a, b in zip(jogo, jogo[1:]):
        atual = atual + 1 if b == a + 1 else 1
        maior = max(maior, atual)
    return maior


def menor_distancia(jogo):
    return min(b - a for a, b in zip(jogo, jogo[1:]))


class Estatisticas(TesteIsolado):
    def setUp(self):
        super().setUp()
        self.loteria = Loteria(6, 2, [(1, 2), (1, 3), (1, 2), (4, 5)])

    def test_ranking_inclui_numeros_que_nunca_sairam(self):
        self.assertEqual(self.loteria.ranking, [(1, 3), (2, 2), (3, 1), (4, 1), (5, 1), (6, 0)])

    def test_ranking_recente_so_conta_os_ultimos_concursos(self):
        with mock.patch.object(algoritmos, "CONCURSOS_RECENTES", 1):
            um_sorteio = Loteria(6, 2, self.loteria.resultados)
            dois_sorteios = Loteria(6, 2, self.loteria.resultados, sorteios=2)
        self.assertEqual(um_sorteio.recentes, [(4, 5)])
        self.assertEqual(um_sorteio.ranking_recente[:3], [(4, 1), (5, 1), (1, 0)])
        self.assertEqual(dois_sorteios.recentes, [(1, 2), (4, 5)])

    def test_atrasos(self):
        self.assertEqual(self.loteria.atrasos, [(6, 4), (3, 2), (1, 1), (2, 1), (4, 0), (5, 0)])

    def test_companheiros(self):
        self.assertEqual(self.loteria.companheiros(1)[:2], [(2, 2), (3, 1)])
        self.assertNotIn(1, numeros(self.loteria.companheiros(1)))


class RegrasDosAlgoritmos(TesteIsolado):
    def setUp(self):
        super().setUp()
        self.mega = Loteria(60, 6, sortear_resultados(60, 6, 300))
        self.quina = Loteria(80, 5, sortear_resultados(80, 5, 300))

    def verificar(self, algoritmo, regra_mega, regra_quina):
        for nome, loteria, regra in (
            ("mega", self.mega, regra_mega),
            ("quina", self.quina, regra_quina),
        ):
            for _ in range(REPETICOES):
                jogo = sorted(ALGORITMOS[algoritmo](loteria))
                self.assertTrue(regra(jogo), f"{algoritmo} ({nome}) gerou {jogo}")

    def verificar_grupo(self, algoritmo, grupo_mega, grupo_quina):
        self.assertEqual((len(grupo_mega), len(grupo_quina)), (30, 40))
        self.verificar(algoritmo, grupo_mega.issuperset, grupo_quina.issuperset)

    def test_lista_de_algoritmos(self):
        self.assertEqual(set(ALGORITMOS), {
            "mais sorteados", "menos sorteados", "aleatório", "menos sequenciais",
            "mais sequenciais", "atrasados", "quentes do momento", "casais", "equilibrado",
            "primos", "fibonacci", "desenho no volante", "anti-aniversário",
        })

    def test_todos_geram_jogos_validos_ou_none(self):
        # (total, por jogo, colunas do volante): algoritmos que não servem
        formatos = {
            (60, 6, 10): set(),  # Mega-Sena
            (80, 5, 10): set(),  # Quina
            (50, 6, 10): set(),  # Dupla Sena
            (25, 15, 5): {"menos sequenciais", "primos", "anti-aniversário"},  # Lotofácil
            (31, 7, 10): {"anti-aniversário"},  # Dia de Sorte
            (100, 50, 10): {"menos sequenciais", "primos"},  # Lotomania
            (80, 10, 10): set(),  # Timemania
        }
        for (total, por_jogo, colunas), nao_servem in formatos.items():
            loteria = Loteria(total, por_jogo, sortear_resultados(total, por_jogo, 100), colunas)
            for nome, algoritmo in ALGORITMOS.items():
                with self.subTest(algoritmo=nome, total=total):
                    if nome in nao_servem:
                        self.assertIsNone(algoritmo(loteria))
                        continue
                    for _ in range(REPETICOES):
                        jogo = list(algoritmo(loteria))
                        self.assertEqual(len(jogo), por_jogo)
                        self.assertEqual(len(set(jogo)), por_jogo)
                        self.assertTrue(set(jogo) <= set(range(1, total + 1)), jogo)

    def test_mais_sorteados(self):
        grupos = [numeros(x.ranking[:x.faixa]) for x in (self.mega, self.quina)]
        self.verificar_grupo("mais sorteados", *grupos)

    def test_menos_sorteados(self):
        grupos = [numeros(x.ranking[-x.faixa:]) for x in (self.mega, self.quina)]
        self.verificar_grupo("menos sorteados", *grupos)

    def test_atrasados(self):
        grupos = [numeros(x.atrasos[:x.faixa]) for x in (self.mega, self.quina)]
        self.verificar_grupo("atrasados", *grupos)

    def test_quentes_do_momento(self):
        grupos = [numeros(x.ranking_recente[:x.faixa]) for x in (self.mega, self.quina)]
        self.verificar_grupo("quentes do momento", *grupos)

    def test_pesos_favorecem_o_extremo_do_ranking(self):
        # O número n saiu n vezes: 60 é o mais sorteado e 1 é o menos sorteado.
        loteria = Loteria(60, 6, [(n,) for n in range(1, 61) for _ in range(n)])
        for nome, favorito, preterido in (("mais sorteados", 60, 31), ("menos sorteados", 1, 30)):
            vezes = Counter(n for _ in range(3000) for n in ALGORITMOS[nome](loteria))
            self.assertGreater(vezes[favorito], vezes[preterido], nome)

    def test_menos_sequenciais(self):
        self.verificar(
            "menos sequenciais",
            lambda jogo: menor_distancia(jogo) >= 5,
            lambda jogo: menor_distancia(jogo) >= 8,
        )

    def test_mais_sequenciais(self):
        self.verificar(
            "mais sequenciais",
            lambda jogo: maior_sequencia(jogo) >= 4,
            lambda jogo: maior_sequencia(jogo) >= 3,
        )

    def test_casais(self):
        def regra(loteria, grupo):
            def vale(jogo):
                return any(
                    set(jogo) - {n} <= numeros(loteria.companheiros(n)[:grupo]) for n in jogo
                )
            return vale

        self.verificar("casais", regra(self.mega, 12), regra(self.quina, 10))

    def test_equilibrado(self):
        def regra(metade, permitidos):
            return lambda jogo: (
                sum(n % 2 for n in jogo) in permitidos
                and sum(n <= metade for n in jogo) in permitidos
            )

        self.verificar("equilibrado", regra(30, {3}), regra(40, {2, 3}))

    def test_primos(self):
        self.verificar("primos", PRIMOS.issuperset, PRIMOS.issuperset)

    def test_fibonacci(self):
        self.verificar(
            "fibonacci",
            lambda jogo: len(FIBONACCI.intersection(jogo)) >= 4,
            lambda jogo: len(FIBONACCI.intersection(jogo)) >= 3,
        )

    def test_desenho_no_volante(self):
        def tem_desenho(linhas, diagonal):
            formas = [
                [(i, i) for i in range(diagonal)],
                [(i, -i) for i in range(diagonal)],
                [(0, 0), (1, -1), (1, 0), (1, 1), (2, 0)],  # cruz
                [(0, 0), (0, 1), (1, 0), (1, 1)],  # quadrado
            ]

            def vale(jogo):
                marcados = {divmod(n - 1, 10) for n in jogo}
                return any(
                    all((linha + y, coluna + x) in marcados for y, x in forma)
                    for forma in formas
                    for linha in range(linhas)
                    for coluna in range(10)
                )
            return vale

        self.verificar("desenho no volante", tem_desenho(6, 6), tem_desenho(8, 5))

    def test_anti_aniversario(self):
        self.verificar("anti-aniversário", lambda jogo: jogo[0] > 31, lambda jogo: jogo[0] > 31)


class GerarJogos(TesteIsolado):
    def setUp(self):
        super().setUp()
        self.loteria = Loteria(60, 6, sortear_resultados(60, 6, 100))

    def test_quantidade_pequena_usa_so_mais_sorteados(self):
        jogos = gerar_jogos(self.loteria, 9, set())
        self.assertEqual([algoritmo for _, algoritmo in jogos], ["mais sorteados"] * 9)

    def test_quantidade_grande_comeca_em_10(self):
        jogos = gerar_jogos(self.loteria, 10, set())
        self.assertEqual(len({algoritmo for _, algoritmo in jogos}), 10)

    def test_divide_igualmente_entre_todos(self):
        jogos = gerar_jogos(self.loteria, 5 * len(ALGORITMOS), set())
        self.assertEqual(Counter(a for _, a in jogos), dict.fromkeys(ALGORITMOS, 5))

    def test_jogos_em_ordem_e_sem_repetir(self):
        jogos = [jogo for jogo, _ in gerar_jogos(self.loteria, 1000, set())]
        self.assertEqual(len(set(jogos)), 1000)
        self.assertTrue(all(jogo == tuple(sorted(jogo)) for jogo in jogos))

    def test_nao_repete_usados_e_nao_os_altera(self):
        # Só existem 10 jogos de 2 números entre 1 e 5.
        pequena = Loteria(5, 2, [(1, 2)])
        usados = {(1, 2), (1, 3), (1, 4)}
        with mock.patch.dict(ALGORITMOS, {"mais sorteados": ALGORITMOS["aleatório"]}):
            jogos = {jogo for jogo, _ in gerar_jogos(pequena, 7, usados)}
        self.assertEqual(len(jogos), 7)
        self.assertFalse(jogos & usados)
        self.assertEqual(usados, {(1, 2), (1, 3), (1, 4)})

    def test_algoritmo_esgotado_ou_que_nao_serve_sai_do_revezamento(self):
        trocas = {"primos": lambda _: [1, 2, 3, 4, 5, 6], "casais": lambda _: None}
        with mock.patch.dict(ALGORITMOS, trocas):
            jogos = gerar_jogos(self.loteria, 50, set())
        vezes = Counter(algoritmo for _, algoritmo in jogos)
        self.assertEqual((len(jogos), vezes["primos"], vezes["casais"]), (50, 1, 0))

    def test_algoritmos_escolhidos_valem_para_qualquer_quantidade(self):
        for quantidade in (2, 30):
            jogos = gerar_jogos(self.loteria, quantidade, set(), ["primos", "casais"])
            vezes = Counter(algoritmo for _, algoritmo in jogos)
            self.assertEqual(vezes, dict.fromkeys(("primos", "casais"), quantidade // 2))

    def test_ordem_dos_escolhidos_e_sorteada(self):
        primeiros = {
            gerar_jogos(self.loteria, 1, set(), ["primos", "casais"])[0][1] for _ in range(30)
        }
        self.assertEqual(primeiros, {"primos", "casais"})

    def test_algoritmo_escolhido_sem_jogos_suficientes(self):
        # Só existem 330 jogos de 7 primos no Dia de Sorte.
        with self.assertRaisesRegex(RuntimeError, "dos 331 jogos inéditos"):
            gerar_jogos(Loteria(31, 7, []), 331, set(), ["primos"])

    def test_erro_quando_acabam_os_jogos(self):
        with mock.patch.dict(ALGORITMOS, {"mais sorteados": lambda _: [1, 2, 3, 4, 5, 6]}):
            with self.assertRaisesRegex(RuntimeError, "inéditos"):
                gerar_jogos(self.loteria, 2, set())


class Explicacoes(TesteIsolado):
    def test_todo_algoritmo_tem_explicacao(self):
        for loteria in (Loteria(60, 6, []), Digitos(7, []), Digitos(5, [])):
            self.assertEqual(list(loteria.descricoes()), list(loteria.algoritmos))
            self.assertTrue(all(loteria.descricoes().values()))

    def test_so_inclui_os_que_servem(self):
        faltam = set(ALGORITMOS) - set(algoritmos.explicacoes(Loteria(25, 15, [], 5)))
        self.assertEqual(faltam, {"menos sequenciais", "primos", "anti-aniversário"})
        self.assertEqual(set(algoritmos.explicacoes(Loteria(60, 6, []))), set(ALGORITMOS))

    def test_usa_os_numeros_da_loteria(self):
        mega = Loteria(60, 6, []).descricoes()
        quina = Loteria(80, 5, []).descricoes()
        self.assertIn("entre os 30 números", mega["mais sorteados"])
        self.assertIn("entre os 40 números", quina["mais sorteados"])
        self.assertIn("pelo menos 5.", mega["menos sequenciais"])
        self.assertIn("pelo menos 8.", quina["menos sequenciais"])
        self.assertIn("alguns dos 12 que", mega["casais"])
        self.assertIn("2 ou 3 pares", quina["equilibrado"])
        self.assertIn("(1, 2, 3, 5, 8, 13, 21, 34, 55)", mega["fibonacci"])
