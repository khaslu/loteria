"""Baixa resultados de asloterias.com.br e gera jogos para as loterias do catálogo."""
import io
import os
import re
import ssl
import string
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Optional

import algoritmos
import algoritmos_digitos
import historico
from pastas import EMPACOTADO, pasta_de_dados

SITE = "https://asloterias.com.br/"
URL_DOWNLOAD = SITE + "download_excel.php"
PASTA = pasta_de_dados() / "data"

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


@dataclass(frozen=True)
class Regras:
    """Uma loteria: de onde vêm os resultados e como é o jogo."""

    nome: str  # usado no comando, no arquivo de resultados e no histórico
    pagina: str  # página do site com os resultados
    por_jogo: int  # quantos números se marcam
    total: int = 9  # maior número
    # Campo "l" do formulário de download. Sem ele, a loteria não tem planilha: os
    # resultados vêm da própria página, que só mostra os últimos, e se acumulam no banco.
    codigo: Optional[str] = None
    sorteados: Optional[int] = None  # quantos números saem, se for diferente de por_jogo
    sorteios: int = 1  # sorteios por concurso
    colunas: int = 10  # números por linha no volante
    digitos: bool = False  # um dígito de 0 a 9 por posição, em vez de números distintos
    separador: str = " - "
    titulo: str = ""  # nome mostrado na tela
    # Recebe (extras já sorteados, do mais novo ao mais antigo; quantidade) e devolve o
    # complemento de cada jogo.
    extra: Optional[Callable] = None

    @property
    def arquivo(self):
        return PASTA / f"{self.nome}.xlsx"

    def formatar(self, jogo):
        # Na Lotomania, o 00 é tratado como 100, que é a posição dele no volante.
        textos = (str(n) if self.digitos else f"{n % 100:02d}" for n in jogo)
        return self.separador.join(textos)

    def ler_sorteio(self, numeros):
        """Devolve o sorteio como tupla, ou None se os números forem inválidos."""
        quantos = self.sorteados or self.por_jogo
        if self.digitos:
            valido = len(numeros) == quantos and all(0 <= n <= 9 for n in numeros)
            return tuple(numeros) if valido else None
        if self.total == 100:
            numeros = [100 if n == 0 else n for n in numeros]
        valido = len(set(numeros)) == len(numeros) == quantos
        valido = valido and all(1 <= n <= self.total for n in numeros)
        return tuple(sorted(numeros)) if valido else None


@lru_cache
def certificados():
    """Certificados HTTPS: os do sistema e, no programa empacotado, também os do certifi.

    O Python empacotado pode não achar os certificados da máquina em que está rodando.
    """
    contexto = ssl.create_default_context()
    if EMPACOTADO:
        import certifi

        contexto.load_verify_locations(certifi.where())
    return contexto


def _requisitar(url, pagina, dados=None):
    corpo = urllib.parse.urlencode(dados).encode() if dados else None
    req = urllib.request.Request(url, corpo, {"User-Agent": "Mozilla/5.0", "Referer": pagina})
    with urllib.request.urlopen(req, timeout=30, context=certificados()) as resposta:
        return resposta.read()


def _data_iso(texto):
    """Converte a primeira data DD/MM/AAAA do texto em AAAA-MM-DD."""
    achado = re.search(r"(\d\d)/(\d\d)/(\d{4})", str(texto))
    return "-".join(reversed(achado.groups())) if achado else ""


def _conferir(brutos, regras):
    """Valida {concurso: Concurso}, trocando por None os sorteios inválidos.

    O site tem um ou outro erro de digitação (o concurso 2373 da Dupla Sena repete um
    número). Mais de 1% de erros indica que o formato mudou, e aí nada é aceito.
    """
    resultados, total, invalidos = {}, 0, 0
    for concurso, dados in brutos.items():
        if len(dados.sorteios) != regras.sorteios:
            raise ValueError(f"concurso {concurso} com {len(dados.sorteios)} sorteio(s)")
        lidos = [regras.ler_sorteio(numeros) for numeros in dados.sorteios]
        resultados[concurso] = dados._replace(sorteios=lidos)
        total += len(lidos)
        invalidos += lidos.count(None)
    if not resultados:
        raise ValueError("nenhum resultado encontrado")
    if invalidos * 100 > total:
        raise ValueError(f"{invalidos} sorteio(s) com números inválidos")
    return resultados


def _linhas_da_planilha(conteudo):
    """Gera {coluna: valor} para cada concurso do .xlsx."""
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
            raiz = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
            itens = ET.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{_NS}si")
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as erro:
        raise ValueError("planilha inválida") from erro

    textos = ["".join(t.text or "" for t in item.iter(f"{_NS}t")) for item in itens]
    for linha in raiz.iter(f"{_NS}row"):
        celulas = {}
        for c in linha:
            valor = c.findtext(f"{_NS}v")
            if valor:
                coluna = c.get("r").rstrip("0123456789")
                celulas[coluna] = textos[int(valor)] if c.get("t") == "s" else int(valor)
        if isinstance(celulas.get("A"), int):  # pula o cabeçalho
            yield celulas


def ler_planilha(conteudo, regras):
    """Lê o .xlsx e devolve {concurso: Concurso}."""
    quantos = regras.sorteados or regras.por_jogo
    fim = 2 + quantos * regras.sorteios
    brutos = {}
    for celulas in _linhas_da_planilha(conteudo):
        # Colunas: A = concurso, B = data, C em diante = bolas, um sorteio após o outro.
        # Depois das bolas vem o mês da sorte ou o time do coração, se houver.
        bolas = [celulas.get(c) for c in string.ascii_uppercase[2:fim]]
        bolas = [n if isinstance(n, int) else -1 for n in bolas]  # -1 = inválido
        sorteios = [bolas[i:i + quantos] for i in range(0, len(bolas), quantos)]
        # No site, o time vem como "CUIABA           /MT".
        extra = str(celulas.get(string.ascii_uppercase[fim], ""))
        extra = re.sub(r"\s*/\s*", "/", extra).strip(" .")
        brutos[celulas["A"]] = historico.Concurso(sorteios, _data_iso(celulas.get("B")), extra)
    return _conferir(brutos, regras)


def ler_pagina(html, regras):
    """Lê os últimos resultados da página e devolve {concurso: Concurso}."""
    partes = re.split(r"Concurso[^<]*:\s*<strong>(\d+)</strong>", html)
    brutos = {}
    for concurso, trecho in zip(partes[1::2], partes[2::2]):
        # Loteria Federal: um número de 5 dígitos por prêmio. Nas outras, uma bola por vez.
        premios = re.findall(r"Prêmio</span>\s*(\d+)\s*</span>", trecho)
        bolas = re.findall(r'class="dezenas [^>]*>\s*(\d+)\s*<', trecho)
        sorteios = [[int(n) for n in sorteio] for sorteio in premios or [bolas]]
        brutos[int(concurso)] = historico.Concurso(sorteios, _data_iso(trecho))
    return _conferir(brutos, regras)


def _ler_guardados(regras):
    """Devolve os resultados do banco. Se não houver, aproveita a última planilha baixada."""
    guardados = historico.ler_resultados(regras.nome)
    if not guardados and regras.codigo and regras.arquivo.exists():
        try:
            guardados = ler_planilha(regras.arquivo.read_bytes(), regras)
            historico.guardar_resultados(regras.nome, guardados)
        except ValueError:
            pass  # planilha corrompida: baixa de novo
    return guardados


def _baixar_novos(regras, ultimo_guardado):
    """Devolve os resultados do site, ou {} se não houver concurso novo."""
    pagina = SITE + regras.pagina
    html = _requisitar(pagina, pagina).decode("utf-8", "replace")
    if not regras.codigo:
        novos = ler_pagina(html, regras)
        return novos if max(novos) > ultimo_guardado else {}

    achado = re.search(r"até o concurso\s*<strong>\s*(\d+)", html)
    if not achado:
        raise ValueError("não encontrei o último concurso na página")
    if int(achado.group(1)) <= ultimo_guardado:
        return {}
    formulario = {"l": regras.codigo, "t": "t", "o": "c", "f1": "", "f2": ""}  # todos
    conteudo = _requisitar(URL_DOWNLOAD, pagina, formulario)
    novos = ler_planilha(conteudo, regras)
    _salvar(regras.arquivo, conteudo)
    return novos


def atualizar(regras):
    """Inclui no banco os concursos novos do site.

    Devolve (resultados, quantos são novos, erro): resultados é {concurso: Concurso} com
    tudo o que está no banco, e erro é None ou o motivo de não ter conseguido atualizar.
    """
    guardados = _ler_guardados(regras)
    try:
        novos = _baixar_novos(regras, max(guardados, default=0))
    except (OSError, ValueError) as erro:
        return guardados, 0, erro
    if not novos:
        return guardados, 0, None
    historico.guardar_resultados(regras.nome, novos)
    resultados = historico.ler_resultados(regras.nome)
    return resultados, len(resultados) - len(guardados), None


def carregar_resultados(regras):
    """Devolve {concurso: Concurso}, atualizado se o site responder."""
    resultados, novos, erro = atualizar(regras)
    if not resultados:
        raise RuntimeError(f"não foi possível baixar os resultados: {erro}") from erro
    ultimo = max(resultados)
    if erro:
        print(f"Aviso: falha ao atualizar ({erro}). "
              f"Usando os resultados guardados, até o concurso {ultimo}.", file=sys.stderr)
    else:
        print(f"Resultados até o concurso {ultimo} ({novos} novo(s)).", file=sys.stderr)
    return resultados


def _salvar(arquivo, conteudo):
    # Troca o arquivo de uma vez, para nunca deixar uma planilha pela metade.
    PASTA.mkdir(parents=True, exist_ok=True)
    temporario = arquivo.with_suffix(".tmp")
    temporario.write_bytes(conteudo)
    os.replace(temporario, arquivo)


def criar_loteria(regras, sorteios=()):
    """Monta a loteria que os algoritmos usam, com os sorteios do mais antigo ao mais novo."""
    if regras.digitos:
        return algoritmos_digitos.Digitos(regras.por_jogo, sorteios, regras.sorteios)
    return algoritmos.Loteria(
        regras.total, regras.por_jogo, sorteios, regras.colunas, regras.sorteios
    )


def gerar(regras, quantidade, resultados=None, escolhidos=None):
    """Gera (jogo, algoritmo, extra) inéditos para o próximo concurso.

    Sem `resultados`, atualiza antes pelo site. `escolhidos` são os
    algoritmos a usar; sem eles, a escolha é automática (veja algoritmos.gerar_jogos).
    """
    resultados = resultados or carregar_resultados(regras)
    proximo = max(resultados) + 1
    concursos = [resultados[concurso] for concurso in sorted(resultados)]
    em_ordem = [sorteio for dados in concursos for sorteio in dados.sorteios if sorteio]
    sorteados = [dados.extra for dados in reversed(concursos) if dados.extra]
    loteria = criar_loteria(regras, em_ordem)

    with historico.jogos_do_concurso(regras.nome, proximo) as (anteriores, jogos):
        print(f"Concurso {proximo}: {len(anteriores)} jogo(s) já gerado(s) antes.", file=sys.stderr)
        usados = anteriores.union(em_ordem)
        gerados = algoritmos.gerar_jogos(loteria, quantidade, usados, escolhidos)
        extras = regras.extra(sorteados, quantidade) if regras.extra else [""] * quantidade
        jogos += [(*gerado, extra) for gerado, extra in zip(gerados, extras)]
    return jogos
