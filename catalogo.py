"""Catálogo das loterias. Para adicionar uma, inclua as regras dela em LOTERIAS."""
import random

from asloterias import Regras

MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
    "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)
# Os times da Timemania mudam de tempos em tempos: só entram os sorteados há pouco.
CONCURSOS_TIMES = 100


def _meses(_sorteados, quantidade):
    return [f"mês: {random.choice(MESES)}" for _ in range(quantidade)]


def _times(sorteados, quantidade):
    times = sorted(set(sorteados[:CONCURSOS_TIMES]))
    if not times:
        return [""] * quantidade  # a planilha mudou: gera os jogos sem o time
    return [f"time: {random.choice(times)}" for _ in range(quantidade)]


def _trevos(_sorteados, quantidade):
    pares = (sorted(random.sample(range(1, 7), 2)) for _ in range(quantidade))
    return [f"trevos: {a} e {b}" for a, b in pares]


LOTERIAS = {
    regras.nome: regras
    for regras in (
        Regras("mega_sena", "download-todos-resultados-mega-sena", codigo="ms",
               titulo="Mega-Sena", total=60, por_jogo=6),
        Regras("quina", "download-todos-resultados-quina", codigo="qi",
               titulo="Quina", total=80, por_jogo=5),
        Regras("lotofacil", "download-todos-resultados-lotofacil", codigo="lf",
               titulo="Lotofácil", total=25, por_jogo=15, colunas=5),
        Regras("dia_de_sorte", "download-todos-resultados-dia-de-sorte", codigo="dd",
               titulo="Dia de Sorte", total=31, por_jogo=7, extra=_meses),
        Regras("lotomania", "download-todos-resultados-lotomania", codigo="lm",
               titulo="Lotomania", total=100, por_jogo=50, sorteados=20),
        Regras("dupla_sena", "download-todos-resultados-dupla-sena", codigo="ds",
               titulo="Dupla Sena", total=50, por_jogo=6, sorteios=2),
        Regras("timemania", "download-todos-resultados-timemania", codigo="tm",
               titulo="Timemania", total=80, por_jogo=10, sorteados=7, extra=_times),
        Regras("loteria_federal", "todos-resultados-loteria-federal",
               titulo="Loteria Federal", por_jogo=5, sorteios=5, digitos=True, separador=""),
        Regras("super_sete", "todos-resultados-super-sete",
               titulo="Super Sete", por_jogo=7, digitos=True),
        Regras("mais_milionaria", "todos-resultados-mais-milionaria",
               titulo="+Milionária", total=50, por_jogo=6, extra=_trevos),
    )
}
