"""Lê apostas digitadas ou coladas, como as de outras pessoas, e acha as repetidas."""
import re
import unicodedata

from catalogo import MESES

ORIGEM = "externa"  # aparece no lugar do algoritmo
EXEMPLOS = {"dia_de_sorte": "Março", "timemania": "SANTOS/SP", "mais_milionaria": "2 e 5"}


def _simplificar(texto):
    """"Lotofácil" e "LOTOFACIL" viram "lotofacil"."""
    sem_acento = unicodedata.normalize("NFD", texto).lower()
    return "".join(letra for letra in sem_acento if letra.isascii() and letra.isalnum())


def exemplo(regras):
    """Uma aposta válida, para mostrar como escrever."""
    jogo = (0, 9, 3, 3, 7, 1, 5)[:regras.por_jogo] if regras.digitos else range(1, regras.por_jogo + 1)
    numeros = regras.formatar(jogo).replace(" ", "")
    complemento = EXEMPLOS.get(regras.nome)
    return f"{numeros} + {complemento}" if complemento else numeros


def _ler_complemento(regras, texto):
    """Devolve o complemento escrito como o do programa, como "mês: Março"."""
    valor = re.sub(r"^\s*(mês|mes|time|trevos?)\s*:", "", texto, flags=re.IGNORECASE).strip()
    if not regras.extra:
        if valor:
            raise ValueError(f"a {regras.titulo} não tem complemento")
        return ""
    if not valor:
        raise ValueError(f"falta o complemento, como em \"+ {EXEMPLOS[regras.nome]}\"")
    if regras.nome == "dia_de_sorte":
        for mes in MESES:
            if _simplificar(mes) == _simplificar(valor):
                return f"mês: {mes}"
        raise ValueError(f"o mês \"{valor}\" não existe")
    if regras.nome == "mais_milionaria":
        trevos = sorted({int(n) for n in re.findall(r"\d+", valor)})
        if len(trevos) != 2 or trevos[0] < 1 or trevos[1] > 6:
            raise ValueError("os trevos devem ser 2 números diferentes de 1 a 6")
        return f"trevos: {trevos[0]} e {trevos[1]}"
    return f"time: {valor.upper()}"


def _ler_numeros(regras, texto):
    if not re.fullmatch(r"\d+(?:[\s,;.|-]+\d+)*", texto):
        raise ValueError("não parece uma aposta")
    if regras.digitos and texto.isdigit():
        textos = list(texto)  # 12345, como nos bilhetes da Federal
    else:
        textos = re.findall(r"\d+", texto)
    numeros = [int(n) for n in textos]
    if len(numeros) != regras.por_jogo:
        raise ValueError(f"tem {len(numeros)} número(s), e a aposta deve ter {regras.por_jogo}")
    menor, maior = (0, 9) if regras.digitos else (0, 99) if regras.total == 100 else (1, regras.total)
    if not all(menor <= n <= maior for n in numeros):
        raise ValueError(f"os números vão de {menor} a {maior}")
    if regras.digitos:
        return tuple(numeros)
    if len(set(numeros)) != len(numeros):
        raise ValueError("tem número repetido")
    # Na Lotomania, o programa guarda o 00 como 100.
    return tuple(sorted(n or 100 for n in numeros))


def ler(regras, texto):
    """Devolve ([(jogo, ORIGEM, complemento), ...], [erro, ...]), com uma aposta por linha."""
    jogos, erros = [], []
    for i, linha in enumerate(texto.splitlines(), 1):
        # Aceita também o formato do terminal: "Jogo 1: 01 - 02 …  (algoritmo)".
        limpa = re.sub(r"^\s*jogo\s+\d+\s*:|\([^()]*\)\s*$", "", linha, flags=re.IGNORECASE).strip()
        if not limpa or _simplificar(limpa) == _simplificar(regras.titulo):
            continue
        numeros, _, complemento = limpa.partition("+")
        try:
            jogos.append((_ler_numeros(regras, numeros.strip()), ORIGEM,
                          _ler_complemento(regras, complemento)))
        except ValueError as erro:
            erros.append(f"Linha {i}: {erro}.")
    return jogos, erros


def _aposta(item):
    jogo, _, complemento = item
    return jogo, _simplificar(complemento)


def separar_repetidas(jogos, existentes=()):
    """Divide em (novas, repetidas). Repetida é a que tem os mesmos números e complemento de
    uma existente ou de outra anterior em `jogos`."""
    vistas = {_aposta(item) for item in existentes}
    novas, repetidas = [], []
    for item in jogos:
        (repetidas if _aposta(item) in vistas else novas).append(item)
        vistas.add(_aposta(item))
    return novas, repetidas
