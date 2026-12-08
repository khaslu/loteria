import asloterias
import historico
from catalogo import LOTERIAS
from tests.base import (
    TesteIsolado,
    pagina_de_bolas,
    pagina_federal,
    planilha,
    sortear_resultados,
)

# Regras oficiais. nome: (código, página, menor número, maior, marcados, sorteados por concurso)
BAIXAR = "download-todos-resultados-"
PLANILHAS = {
    "mega_sena": ("ms", BAIXAR + "mega-sena", 1, 60, 6, 6),
    "quina": ("qi", BAIXAR + "quina", 1, 80, 5, 5),
    "lotofacil": ("lf", BAIXAR + "lotofacil", 1, 25, 15, 15),
    "dia_de_sorte": ("dd", BAIXAR + "dia-de-sorte", 1, 31, 7, 7),
    "lotomania": ("lm", BAIXAR + "lotomania", 1, 100, 50, 20),
    "dupla_sena": ("ds", BAIXAR + "dupla-sena", 1, 50, 6, 12),
    "timemania": ("tm", BAIXAR + "timemania", 1, 80, 10, 7),
}
PAGINAS = {
    "loteria_federal": (None, "todos-resultados-loteria-federal", 0, 9, 5, None),
    "super_sete": (None, "todos-resultados-super-sete", 0, 9, 7, None),
    "mais_milionaria": (None, "todos-resultados-mais-milionaria", 1, 50, 6, None),
}
EXTRAS = {
    "dia_de_sorte": r"^mês: (Janeiro|Fevereiro|Março|Abril|Maio|Junho|Julho|Agosto|Setembro"
                    r"|Outubro|Novembro|Dezembro)$",
    "timemania": r"^time: (CUIABA/MT|SAMP CORREA/MA)$",
    "mais_milionaria": r"^trevos: (1 e [2-6]|2 e [3-6]|3 e [4-6]|4 e [56]|5 e 6)$",
}


class Catalogo(TesteIsolado):
    def preparar_site(self, nome):
        if nome == "loteria_federal":
            premios = [f"{n:05d}" for n in range(0, 100_000, 400)]
            self.site.html = pagina_federal(
                {i + 1: premios[i * 5:i * 5 + 5] for i in range(40)}
            )
        elif nome == "super_sete":
            self.site.html = pagina_de_bolas(
                {i: [int(d) for d in f"{i * 12345:07d}"] for i in range(1, 41)}
            )
        elif nome == "mais_milionaria":
            self.site.html = pagina_de_bolas(dict(enumerate(sortear_resultados(50, 6, 40), 1)))
        else:
            _, _, _, maior, _, por_concurso = PLANILHAS[nome]
            self.site.html = None
            self.site.resultados = {}
            for concurso in range(1, 41):
                if nome == "dupla_sena":
                    a, b = sortear_resultados(50, 6, 2)
                    self.site.resultados[concurso] = a + b
                else:
                    [numeros] = sortear_resultados(maior, por_concurso, 1)
                    self.site.resultados[concurso] = [n % 100 for n in numeros]
            if nome == "timemania":
                times = {i: "CUIABA           /MT" for i in range(1, 41)}
                times[40] = "SAMP CORREA/MA."
                self.site.conteudo = planilha(self.site.resultados, times)

    def test_todas_as_loterias_do_inicio_ao_fim(self):
        oficiais = {**PLANILHAS, **PAGINAS}
        self.assertEqual(set(LOTERIAS), set(oficiais))
        for nome, (codigo, pagina, menor, maior, marcados, _) in oficiais.items():
            with self.subTest(nome):
                self.site.paginas, self.site.downloads, self.site.conteudo = [], [], None
                self.preparar_site(nome)
                regras = LOTERIAS[nome]
                primeiros = asloterias.gerar(regras, 13)
                segundos = asloterias.gerar(regras, 13)

                self.assertEqual(self.site.paginas[0], asloterias.SITE + pagina)
                downloads = [f"l={codigo}&t=t&o=c&f1=&f2="] if codigo else []
                self.assertEqual(self.site.downloads, downloads)
                self.assertEqual(regras.arquivo.exists(), bool(codigo))
                self.assertEqual(list(historico.ler_resultados(nome)), list(range(1, 41)))
                # O histórico usa o mesmo nome do comando e guarda tudo para o concurso 41.
                self.assertEqual(historico.listar(nome), (41, primeiros + segundos))
                self.assertEqual(len({jogo for jogo, _, _ in primeiros + segundos}), 26)
                for jogo, _, extra in primeiros + segundos:
                    self.assertEqual(len(jogo), marcados)
                    self.assertTrue(menor <= min(jogo) and max(jogo) <= maior, jogo)
                    if menor == 1:
                        self.assertEqual(len(set(jogo)), marcados)
                    self.assertRegex(extra, EXTRAS.get(nome, "^$"))

    def test_timemania_sem_a_coluna_de_times_gera_sem_o_time(self):
        self.site.resultados = dict(enumerate(sortear_resultados(80, 7, 40), 1))
        [(_, _, extra)] = asloterias.gerar(LOTERIAS["timemania"], 1)
        self.assertEqual(extra, "")

    def test_timemania_so_usa_times_dos_ultimos_100_concursos(self):
        sorteados = ["ATUAL/SP"] * 100 + ["ANTIGO/RJ"]
        self.assertEqual(set(LOTERIAS["timemania"].extra(sorteados, 50)), {"time: ATUAL/SP"})

    def test_volante_da_lotofacil_tem_5_colunas(self):
        self.assertEqual({n for n, x in LOTERIAS.items() if x.colunas != 10}, {"lotofacil"})
        self.assertEqual(LOTERIAS["lotofacil"].colunas, 5)
