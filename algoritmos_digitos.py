"""Algoritmos para loterias de dígitos: um de 0 a 9 por posição (Super Sete e Federal).

A ordem importa e os dígitos podem se repetir, então as estatísticas são por posição.
"""
import random
from functools import cached_property

import algoritmos

DIGITOS = range(10)
# "mais/menos sorteados", "atrasados" e "quentes": quantos dígitos entram em cada posição.
FAIXA = 5
# "menos sequenciais": diferença mínima entre dígitos vizinhos.
DISTANCIA_MINIMA = 3


class Digitos:
    """Resultados de uma loteria de dígitos, com as estatísticas de cada posição."""

    def __init__(self, por_jogo, resultados, sorteios=1):
        self.por_jogo = por_jogo
        self.resultados = list(resultados)  # do concurso mais antigo ao mais novo
        self.recentes = self.resultados[-algoritmos.CONCURSOS_RECENTES * sorteios:]
        self.algoritmos = ALGORITMOS

    def montar(self, digitos):
        return tuple(digitos)

    def descricoes(self):
        return _descricoes(self)

    def _contar(self, resultados):
        """Para cada posição, [(dígito, vezes), ...], do que mais saiu ao que menos saiu."""
        posicoes = ([jogo[i] for jogo in resultados] for i in range(self.por_jogo))
        return [
            sorted(((d, saidas.count(d)) for d in DIGITOS), key=lambda par: -par[1])
            for saidas in posicoes
        ]

    @cached_property
    def rankings(self):
        return self._contar(self.resultados)

    @cached_property
    def rankings_recentes(self):
        return self._contar(self.recentes)

    @cached_property
    def atrasos(self):
        """Para cada posição, [(dígito, sorteios sem sair), ...], do mais atrasado ao menos."""
        posicoes = ([jogo[i] for jogo in reversed(self.resultados)] for i in range(self.por_jogo))
        return [
            sorted(
                ((d, saidas.index(d) if d in saidas else len(saidas)) for d in DIGITOS),
                key=lambda par: -par[1],
            )
            for saidas in posicoes
        ]


def _um_por_posicao(posicoes):
    """Em cada posição, sorteia um dos primeiros dígitos: quanto maior o peso, maior a chance."""
    return [
        random.choices([d for d, _ in pares[:FAIXA]], [peso + 1 for _, peso in pares[:FAIXA]])[0]
        for pares in posicoes
    ]


def _mais_sorteados(loteria):
    return _um_por_posicao(loteria.rankings)


def _menos_sorteados(loteria):
    # Inverte a ordem e os pesos: quanto menos o dígito saiu, maior a chance.
    return _um_por_posicao(
        [(d, pares[0][1] - vezes) for d, vezes in reversed(pares)] for pares in loteria.rankings
    )


def _aleatorio(loteria):
    return random.choices(DIGITOS, k=loteria.por_jogo)


def _menos_sequenciais(loteria):
    jogo = [random.choice(DIGITOS)]
    while len(jogo) < loteria.por_jogo:
        jogo.append(random.choice([d for d in DIGITOS if abs(d - jogo[-1]) >= DISTANCIA_MINIMA]))
    return jogo


def _tamanho_da_sequencia(loteria):
    """Dois terços do jogo: 4 na Super Sete e 3 na Federal."""
    return loteria.por_jogo * 2 // 3


def _mais_sequenciais(loteria):
    tamanho = _tamanho_da_sequencia(loteria)
    jogo = _aleatorio(loteria)
    posicao = random.randint(0, loteria.por_jogo - tamanho)
    inicio = random.randint(0, 10 - tamanho)
    jogo[posicao:posicao + tamanho] = range(inicio, inicio + tamanho)
    return jogo


def _atrasados(loteria):
    return _um_por_posicao(loteria.atrasos)


def _quentes(loteria):
    return _um_por_posicao(loteria.rankings_recentes)


def _equilibrado(loteria):
    while True:
        jogo = _aleatorio(loteria)
        pares = sum(d % 2 == 0 for d in jogo)
        baixos = sum(d <= 4 for d in jogo)
        if all(abs(2 * quantos - loteria.por_jogo) <= 1 for quantos in (pares, baixos)):
            return jogo


def _primos(loteria):
    return random.choices((2, 3, 5, 7), k=loteria.por_jogo)


def _fibonacci(loteria):
    return random.choices((0, 1, 2, 3, 5, 8), k=loteria.por_jogo)


def _espelho(loteria):
    metade = random.choices(DIGITOS, k=(loteria.por_jogo + 1) // 2)
    return metade + metade[:loteria.por_jogo // 2][::-1]


def _todos_diferentes(loteria):
    return random.sample(DIGITOS, loteria.por_jogo)


ALGORITMOS = {
    "mais sorteados": _mais_sorteados,
    "menos sorteados": _menos_sorteados,
    "aleatório": _aleatorio,
    "menos sequenciais": _menos_sequenciais,
    "mais sequenciais": _mais_sequenciais,
    "atrasados": _atrasados,
    "quentes do momento": _quentes,
    "equilibrado": _equilibrado,
    "primos": _primos,
    "fibonacci": _fibonacci,
    "espelho": _espelho,
    "todos diferentes": _todos_diferentes,
}


def _descricoes(loteria):
    """Explica cada algoritmo com os números da loteria."""
    menor = loteria.por_jogo // 2
    metade = f"{menor} ou {menor + 1}"
    return {
        "mais sorteados": f"Em cada posição, escolhe entre os {FAIXA} dígitos que mais saíram ali. "
                          "Quanto mais o dígito saiu, maior a chance.",
        "menos sorteados": f"Em cada posição, escolhe entre os {FAIXA} dígitos que menos saíram "
                           "ali. Quanto menos o dígito saiu, maior a chance.",
        "aleatório": "Todos os dígitos têm a mesma chance, sem olhar os resultados.",
        "menos sequenciais": "Dígitos vizinhos têm diferença de pelo menos "
                             f"{DISTANCIA_MINIMA}, como 1, 7, 3.",
        "mais sequenciais": f"Põe pelo menos {_tamanho_da_sequencia(loteria)} dígitos em "
                            "sequência, como 4, 5, 6, e completa com aleatórios.",
        "atrasados": f"Em cada posição, escolhe entre os {FAIXA} dígitos que estão há mais tempo "
                     "sem sair ali. Quanto maior o atraso, maior a chance.",
        "quentes do momento": f"Em cada posição, escolhe entre os {FAIXA} dígitos que mais saíram "
                              f"ali nos últimos {algoritmos.CONCURSOS_RECENTES} concursos.",
        "equilibrado": f"Divide o jogo ao meio: {metade} pares e o resto ímpares; {metade} "
                       "baixos (0 a 4) e o resto altos (5 a 9).",
        "primos": "Usa só os dígitos primos: 2, 3, 5 e 7.",
        "fibonacci": "Usa só os dígitos da sequência de Fibonacci: 0, 1, 2, 3, 5 e 8.",
        "espelho": "O jogo é igual de trás para frente, como 67276.",
        "todos diferentes": "Nenhum dígito se repete no jogo.",
    }
