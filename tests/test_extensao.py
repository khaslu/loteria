"""Confere se a extensão do Chrome usa as mesmas regras do programa e lê o texto dele."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from catalogo import LOTERIAS, MESES
from cli import linhas, linhas_simples

EXTENSAO = Path(__file__).resolve().parent.parent / "extensao"
EXTRAS = {"dia_de_sorte": "mês: Março", "timemania": "time: SANTOS/SP", "mais_milionaria": "trevos: 2 e 5"}


@unittest.skipUnless(shutil.which("node"), "precisa do Node.js")
class ExtensaoTest(unittest.TestCase):
    def node(self, codigo, entrada=None):
        saida = subprocess.run(
            ["node", "-e", f"const Jogos = require({json.dumps(str(EXTENSAO / 'jogos.js'))});"
             "const entrada = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
             f"console.log(JSON.stringify({codigo}))"],
            input=json.dumps(entrada), capture_output=True, text=True, encoding="utf-8", check=True,
        )
        return json.loads(saida.stdout)

    def test_mesmas_regras_do_catalogo(self):
        regras = self.node("Jogos.LOTERIAS")
        self.assertEqual(set(regras), set(LOTERIAS) - {"loteria_federal"})
        for nome, da_extensao in regras.items():
            with self.subTest(nome):
                do_programa = LOTERIAS[nome]
                self.assertEqual(da_extensao["titulo"], do_programa.titulo)
                self.assertEqual(da_extensao["porJogo"], do_programa.por_jogo)
                self.assertEqual(da_extensao["max"], 99 if nome == "lotomania" else do_programa.total)
                self.assertEqual("extra" in da_extensao, do_programa.extra is not None)
        self.assertEqual(tuple(self.node("Jogos.MESES")), MESES)

    def test_le_os_jogos_do_programa(self):
        for nome, regras in LOTERIAS.items():
            if nome == "loteria_federal":
                continue
            jogo = tuple(range(1, regras.por_jogo)) + (regras.total,)
            jogos = [(jogo, "aleatório", EXTRAS.get(nome, ""))]
            for origem, texto in (("tela", linhas_simples(regras, jogos)),
                                  ("terminal", linhas(nome, jogos))):
                with self.subTest(nome, origem=origem):
                    lido = self.node(f"{{nomes: Jogos.possiveis(entrada), ...Jogos.ler('{nome}', entrada)}}",
                                     "\n".join(texto))
                    esperado = ["mega_sena", "dupla_sena"] if nome == "dupla_sena" else [nome]
                    self.assertEqual((lido["nomes"], lido["erros"]), (esperado, []))
                    self.assertEqual(tuple(n or 100 if nome == "lotomania" else n
                                           for n in lido["jogos"][0]["numeros"]), jogo)

    def test_leitura_no_javascript(self):
        subprocess.run(["node", "--test", str(EXTENSAO / "tests" / "jogos.test.js")],
                       check=True, capture_output=True)
