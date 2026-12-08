"""Base dos testes: sem internet e sem tocar nos arquivos reais do projeto."""
import contextlib
import io
import random
import string
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import asloterias
import historico

COLUNAS = string.ascii_uppercase[2:]  # as bolas começam na coluna C


def sortear_resultados(total, por_jogo, quantidade):
    """Resultados fictícios, do concurso mais antigo ao mais novo."""
    return [tuple(sorted(random.sample(range(1, total + 1), por_jogo))) for _ in range(quantidade)]


def planilha(resultados, textos=()):
    """Monta um .xlsx no formato do site (mais novo primeiro).

    resultados: {concurso: números}; textos: {concurso: texto} da coluna após os números.
    """
    textos = dict(textos)
    strings = ["Concurso", "01/01/2026", *textos.values()]
    linhas = ['<row r="7"><c r="A7" t="s"><v>0</v></c><c r="C7" t="s"><v>0</v></c></row>']
    for r, concurso in enumerate(sorted(resultados, reverse=True), 8):
        numeros = resultados[concurso]
        celulas = [f'<c r="A{r}"><v>{concurso}</v></c><c r="B{r}" t="s"><v>1</v></c>']
        celulas += [f'<c r="{COLUNAS[i]}{r}"><v>{n}</v></c>' for i, n in enumerate(numeros)]
        if concurso in textos:
            indice = strings.index(textos[concurso])
            celulas.append(f'<c r="{COLUNAS[len(numeros)]}{r}" t="s"><v>{indice}</v></c>')
        linhas.append(f'<row r="{r}">{"".join(celulas)}</row>')

    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    itens = "".join(f"<si><t>{texto}</t></si>" for texto in strings)
    arquivo = io.BytesIO()
    with zipfile.ZipFile(arquivo, "w") as z:
        dados = f"<sheetData>{''.join(linhas)}</sheetData>"
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}>{dados}</worksheet>")
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}>{itens}</sst>")
    return arquivo.getvalue()


def pagina_de_bolas(resultados):
    """Página das loterias sem planilha, com {concurso: números}."""
    return "".join(
        f"Concurso: <strong>{concurso}</strong> - 07/12/2026 - Acumulou<br />"
        + "".join(f'<span class="dezenas dezenas_x  " title="n">{n:02d}</span> ' for n in numeros)
        for concurso, numeros in sorted(resultados.items(), reverse=True)
    )


def pagina_federal(resultados):
    """Página da Loteria Federal, com {concurso: [prêmio de 5 dígitos, ...]}."""
    return "".join(
        f"Concurso (Extração): <strong>{concurso}</strong> - 06/12/2026<br />"
        + "".join(
            f'<span class="premio"><span class="sem_bold">{i}&ordm; Prêmio</span> {premio}</span>'
            for i, premio in enumerate(premios, 1)
        )
        for concurso, premios in sorted(resultados.items(), reverse=True)
    )


class SiteFalso:
    """Substitui o urlopen: responde a página e a planilha, e anota os pedidos."""

    def __init__(self):
        self.resultados = {}
        self.conteudo = None  # planilha a devolver no lugar da montada com os resultados
        self.html = None  # página a devolver no lugar da normal
        self.fora_do_ar = False
        self.downloads = []  # formulários enviados
        self.paginas = []

    def __call__(self, req, timeout=None, context=None):
        if self.fora_do_ar:
            raise OSError("sem internet")
        if req.full_url == asloterias.URL_DOWNLOAD:
            self.downloads.append(req.data.decode())
            return io.BytesIO(self.conteudo or planilha(self.resultados))
        self.paginas.append(req.full_url)
        html = self.html or f"atualizado até o concurso <strong>{max(self.resultados)}</strong>"
        return io.BytesIO(html.encode())


class TesteIsolado(unittest.TestCase):
    def setUp(self):
        estado = random.getstate()
        self.addCleanup(random.setstate, estado)
        random.seed(1)  # mesmos sorteios em toda execução

        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.site = SiteFalso()
        self._trocar(historico, "ARQUIVO", self.pasta / "jogos.db")
        self._trocar(asloterias, "PASTA", self.pasta / "data")
        self._trocar(asloterias.urllib.request, "urlopen", self.site)

        self.saida, self.avisos = io.StringIO(), io.StringIO()
        for troca in (
            contextlib.redirect_stdout(self.saida),
            contextlib.redirect_stderr(self.avisos),
        ):
            troca.__enter__()
            self.addCleanup(troca.__exit__, None, None, None)

    def _trocar(self, alvo, nome, valor):
        troca = mock.patch.object(alvo, nome, valor)
        troca.start()
        self.addCleanup(troca.stop)
