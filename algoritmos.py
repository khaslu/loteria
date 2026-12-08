"""Algoritmos que escolhem os números de um jogo, para qualquer loteria de números.

Serve para loterias em que se marcam números de 1 a N (Mega-Sena, Quina, Lotofácil...).
Para as de dígitos (Super Sete e Federal), veja algoritmos_digitos.py. Nenhum dos dois
serve para a Loteca, em que se aposta no resultado de partidas.
"""
import random
from collections import Counter, deque
from functools import cached_property, lru_cache

# A partir desta quantidade, os jogos são divididos entre todos os ALGORITMOS.
QUANTIDADE_GRANDE = 10
# "quentes do momento": quantos concursos recentes contam.
CONCURSOS_RECENTES = 50
# "anti-aniversário": só entram números acima deste.
MAIOR_DIA = 31
# Repetições seguidas até considerar que um algoritmo não tem mais jogos inéditos.
MAX_TENTATIVAS = 10_000


class Loteria:
    """Regras e resultados de uma loteria, com as estatísticas que os algoritmos usam."""

    def __init__(self, total, por_jogo, resultados, colunas=10, sorteios=1):
        self.total = total  # os números vão de 1 a total
        self.por_jogo = por_jogo
        self.resultados = list(resultados)  # do concurso mais antigo ao mais novo
        self.colunas = colunas  # números por linha no volante
        self.recentes = self.resultados[-CONCURSOS_RECENTES * sorteios:]
        self.algoritmos = ALGORITMOS
        self.numeros = range(1, total + 1)
        # Tamanho do grupo nos algoritmos de estatística: metade dos números
        # (30 na Mega-Sena), ou mais se o jogo for grande, como na Lotofácil.
        self.faixa = max(total // 2, por_jogo * 4 // 3)
        # Quanto do jogo segue a regra nos algoritmos que completam com aleatórios.
        self.dois_tercos = por_jogo * 2 // 3
        self._companheiros = {}

    def montar(self, numeros):
        return tuple(sorted(numeros))

    def descricoes(self):
        return _descricoes(self)

    def _contar(self, resultados):
        """Devolve [(número, vezes que saiu), ...], do que mais saiu ao que menos saiu."""
        vezes = Counter(n for jogo in resultados for n in jogo)
        return sorted(((n, vezes[n]) for n in self.numeros), key=lambda par: -par[1])

    @cached_property
    def ranking(self):
        return self._contar(self.resultados)

    @cached_property
    def ranking_recente(self):
        return self._contar(self.recentes)

    @cached_property
    def atrasos(self):
        """[(número, sorteios sem sair), ...], do mais atrasado ao menos atrasado."""
        atraso = dict.fromkeys(self.numeros, len(self.resultados))
        for i, jogo in enumerate(self.resultados, 1):
            for n in jogo:
                atraso[n] = len(self.resultados) - i
        return sorted(atraso.items(), key=lambda par: -par[1])

    def companheiros(self, numero):
        """[(outro número, vezes que saíram juntos), ...], do mais ao menos frequente."""
        if numero not in self._companheiros:
            juntos = self._contar(jogo for jogo in self.resultados if numero in jogo)
            self._companheiros[numero] = [par for par in juntos if par[0] != numero]
        return self._companheiros[numero]


def _sortear_com_pesos(pares, quantidade):
    """Sorteia entre pares (número, peso): quanto maior o peso, maior a chance."""
    numeros = [n for n, _ in pares]
    pesos = [peso + 1 for _, peso in pares]  # + 1 para nenhum ficar sem chance
    escolhidos = set()
    while len(escolhidos) < quantidade:
        escolhidos.add(random.choices(numeros, pesos)[0])
    return escolhidos


def _completar(loteria, escolhidos):
    """Completa o jogo com números aleatórios."""
    outros = [n for n in loteria.numeros if n not in escolhidos]
    return [*escolhidos, *random.sample(outros, loteria.por_jogo - len(escolhidos))]


def _mais_sorteados(loteria):
    return _sortear_com_pesos(loteria.ranking[:loteria.faixa], loteria.por_jogo)


def _menos_sorteados(loteria):
    # Inverte os pesos: quanto menos o número saiu, maior a chance.
    soma = loteria.ranking[0][1] + loteria.ranking[-1][1]
    pares = [(n, soma - vezes) for n, vezes in loteria.ranking[-loteria.faixa:]]
    return _sortear_com_pesos(pares, loteria.por_jogo)


def _aleatorio(loteria):
    return random.sample(loteria.numeros, loteria.por_jogo)


def _distancia_minima(loteria):
    """Diferença mínima entre dois números em "menos sequenciais": 5 na Mega-Sena."""
    return loteria.total // loteria.por_jogo // 2


def _menos_sequenciais(loteria):
    distancia = _distancia_minima(loteria)
    if distancia < 2:
        return None  # não há espaço para afastar os números
    # Sorteia em uma faixa menor e depois afasta os números uns dos outros.
    folga = distancia - 1
    maior = loteria.total - folga * (loteria.por_jogo - 1)
    base = sorted(random.sample(range(1, maior + 1), loteria.por_jogo))
    return [n + i * folga for i, n in enumerate(base)]


def _mais_sequenciais(loteria):
    inicio = random.randint(1, loteria.total - loteria.dois_tercos + 1)
    return _completar(loteria, range(inicio, inicio + loteria.dois_tercos))


def _atrasados(loteria):
    return _sortear_com_pesos(loteria.atrasos[:loteria.faixa], loteria.por_jogo)


def _quentes(loteria):
    return _sortear_com_pesos(loteria.ranking_recente[:loteria.faixa], loteria.por_jogo)


def _grupo_de_companheiros(loteria):
    return min(loteria.por_jogo * 2, loteria.faixa)


def _casais(loteria):
    primeiro = random.choice(loteria.numeros)
    proximos = loteria.companheiros(primeiro)[:_grupo_de_companheiros(loteria)]
    return {primeiro} | _sortear_com_pesos(proximos, loteria.por_jogo - 1)


def _equilibrado(loteria):
    def metade(quantidade):
        return abs(2 * quantidade - loteria.por_jogo) <= 1

    while True:
        jogo = _aleatorio(loteria)
        pares = sum(n % 2 == 0 for n in jogo)
        baixos = sum(n <= loteria.total // 2 for n in jogo)
        if metade(pares) and metade(baixos):
            return jogo


@lru_cache
def _lista_primos(total):
    return [n for n in range(2, total + 1) if all(n % d for d in range(2, int(n**0.5) + 1))]


def _primos(loteria):
    primos = _lista_primos(loteria.total)
    if len(primos) < loteria.por_jogo:
        return None
    return random.sample(primos, loteria.por_jogo)


@lru_cache
def _lista_fibonacci(total):
    fibonacci = [1, 2]
    while fibonacci[-1] + fibonacci[-2] <= total:
        fibonacci.append(fibonacci[-1] + fibonacci[-2])
    return fibonacci


def _fibonacci(loteria):
    fibonacci = _lista_fibonacci(loteria.total)
    quantidade = min(loteria.dois_tercos, len(fibonacci))
    return _completar(loteria, random.sample(fibonacci, quantidade))


def _desenho(loteria):
    colunas, linhas = loteria.colunas, loteria.total // loteria.colunas
    diagonal = min(linhas, colunas, loteria.por_jogo)
    formas = [
        [(i, i) for i in range(diagonal)],
        [(i, diagonal - 1 - i) for i in range(diagonal)],
        [(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)],  # cruz
        [(0, 0), (0, 1), (1, 0), (1, 1)],  # quadrado
    ]

    def forma_no_volante():
        forma = random.choice(formas)
        linha = random.randint(0, linhas - 1 - max(y for y, _ in forma))
        coluna = random.randint(0, colunas - 1 - max(x for _, x in forma))
        return {(linha + y) * colunas + coluna + x + 1 for y, x in forma}

    # Põe desenhos enquanto couberem no jogo e completa o que faltar.
    jogo = set()
    while len(novo := jogo | forma_no_volante()) <= loteria.por_jogo:
        jogo = novo
    return _completar(loteria, jogo)


def _anti_aniversario(loteria):
    altos = range(MAIOR_DIA + 1, loteria.total + 1)
    if len(altos) < loteria.por_jogo:
        return None
    return random.sample(altos, loteria.por_jogo)


# Cada função recebe a Loteria e devolve os números de um jogo, ou None se o
# algoritmo não serve para ela (por exemplo, não há 15 primos na Lotofácil).
ALGORITMOS = {
    "mais sorteados": _mais_sorteados,
    "menos sorteados": _menos_sorteados,
    "aleatório": _aleatorio,
    "menos sequenciais": _menos_sequenciais,
    "mais sequenciais": _mais_sequenciais,
    "atrasados": _atrasados,
    "quentes do momento": _quentes,
    "casais": _casais,
    "equilibrado": _equilibrado,
    "primos": _primos,
    "fibonacci": _fibonacci,
    "desenho no volante": _desenho,
    "anti-aniversário": _anti_aniversario,
}


def _descricoes(loteria):
    """Explica cada algoritmo com os números da loteria."""
    total, por_jogo, faixa = loteria.total, loteria.por_jogo, loteria.faixa
    meio, parte = total // 2, loteria.dois_tercos
    fibonacci = _lista_fibonacci(total)
    metade = f"{por_jogo // 2}" if por_jogo % 2 == 0 else f"{por_jogo // 2} ou {por_jogo // 2 + 1}"
    return {
        "mais sorteados": f"Escolhe entre os {faixa} números que mais saíram nos resultados. "
                          "Quanto mais o número saiu, maior a chance de entrar no jogo.",
        "menos sorteados": f"Escolhe entre os {faixa} números que menos saíram nos resultados. "
                           "Quanto menos o número saiu, maior a chance de entrar no jogo.",
        "aleatório": "Todos os números têm a mesma chance, sem olhar os resultados.",
        "menos sequenciais": "Espalha os números: a diferença entre um e o seguinte é de pelo "
                             f"menos {_distancia_minima(loteria)}.",
        "mais sequenciais": f"Põe pelo menos {parte} números seguidos no jogo e completa com "
                            "aleatórios.",
        "atrasados": f"Escolhe entre os {faixa} números que estão há mais tempo sem sair. "
                     "Quanto maior o atraso, maior a chance de entrar no jogo.",
        "quentes do momento": f"Escolhe entre os {faixa} números que mais saíram nos últimos "
                              f"{CONCURSOS_RECENTES} concursos, com mais chance para os que mais "
                              "saíram.",
        "casais": "Sorteia um número qualquer e completa o jogo com alguns dos "
                  f"{_grupo_de_companheiros(loteria)} que mais saíram junto com ele.",
        "equilibrado": f"Divide o jogo ao meio: {metade} pares e o resto ímpares; {metade} "
                       f"baixos (até {meio}) e o resto altos.",
        "primos": "Usa só números primos, que se dividem apenas por 1 e por eles mesmos "
                  "(2, 3, 5, 7, 11...).",
        "fibonacci": f"Usa pelo menos {min(parte, len(fibonacci))} números da sequência de "
                     "Fibonacci, em que cada um é a soma dos dois anteriores "
                     f"({', '.join(map(str, fibonacci))}), e completa com aleatórios.",
        "desenho no volante": "Os números formam diagonais, cruzes ou quadrados no bilhete. "
                              "O que faltar é aleatório.",
        "anti-aniversário": f"Usa só números acima de {MAIOR_DIA}. Muita gente joga datas, então "
                            "não aumenta a chance de ganhar, mas pode reduzir a de dividir o "
                            "prêmio.",
    }


# O único usado em quantidades pequenas.
PADRAO = "mais sorteados"


def _jogo_inedito(algoritmo, loteria, usados):
    """Devolve um jogo fora de `usados`, ou None se o algoritmo não serve ou se esgotou."""
    for _ in range(MAX_TENTATIVAS):
        numeros = loteria.algoritmos[algoritmo](loteria)
        if numeros is None:
            return None
        jogo = loteria.montar(numeros)
        if jogo not in usados:
            return jogo
    return None


def explicacoes(loteria):
    """Devolve {algoritmo: explicação} só com os que servem para a loteria."""
    textos = loteria.descricoes()
    return {
        nome: textos[nome]
        for nome, algoritmo in loteria.algoritmos.items()
        if algoritmo(loteria) is not None
    }


def gerar_jogos(loteria, quantidade, usados, escolhidos=None):
    """Devolve pares (jogo, algoritmo), sem repetir nenhum jogo de `usados`.

    Reveza entre os algoritmos `escolhidos`. Sem eles, usa só o PADRAO em quantidades
    pequenas e todos nas grandes.
    """
    usados = set(usados)
    if escolhidos is None:
        escolhidos = [PADRAO] if quantidade < QUANTIDADE_GRANDE else loteria.algoritmos
    # Os algoritmos se revezam, para dividir os jogos igualmente. A ordem é
    # sorteada para que, em pedidos menores que a lista, todos tenham sua vez.
    fila = deque(random.sample(list(escolhidos), len(escolhidos)))

    jogos = []
    while len(jogos) < quantidade:
        if not fila:
            raise RuntimeError(
                f"só encontrei {len(jogos)} dos {quantidade} jogos inéditos pedidos. "
                "Nenhum foi guardado; peça menos ou marque mais algoritmos."
            )
        atual = fila.popleft()
        jogo = _jogo_inedito(atual, loteria, usados)
        if jogo is None:
            continue  # sai do revezamento
        fila.append(atual)
        usados.add(jogo)
        jogos.append((jogo, atual))
    return jogos
