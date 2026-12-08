import os
import unittest
from pathlib import Path
from unittest import mock

import historico
import pastas
from pastas import pasta_de_dados


class PastaDeDados(unittest.TestCase):
    def test_no_projeto_fica_junto_do_codigo(self):
        projeto = Path(pastas.__file__).resolve().parent
        self.assertEqual(pasta_de_dados(), projeto)
        self.assertEqual(historico.ARQUIVO, projeto / "jogos.db")

    def test_empacotado_fica_na_pasta_do_usuario(self):
        casa = Path.home()
        with mock.patch.dict(os.environ):
            os.environ.pop("XDG_DATA_HOME", None)
            os.environ.pop("LOCALAPPDATA", None)
            esperados = {
                "win32": casa / "AppData" / "Local" / "loteria",
                "darwin": casa / "Library" / "Application Support" / "loteria",
                "linux": casa / ".local" / "share" / "loteria",
            }
            for sistema, esperado in esperados.items():
                self.assertEqual(pasta_de_dados(True, sistema), esperado)

    def test_empacotado_respeita_as_pastas_configuradas(self):
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": "x", "LOCALAPPDATA": "w"}):
            self.assertEqual(pasta_de_dados(True, "linux"), Path("x", "loteria"))
            self.assertEqual(pasta_de_dados(True, "win32"), Path("w", "loteria"))
