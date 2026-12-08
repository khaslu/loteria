"""Onde ficam o banco e as planilhas baixadas."""
import os
import sys
from pathlib import Path

EMPACOTADO = getattr(sys, "frozen", False)  # True no programa gerado pelo PyInstaller


def pasta_de_dados(empacotado=EMPACOTADO, sistema=sys.platform):
    """Pasta do projeto ou, no programa empacotado, a pasta de dados do usuário.

    O pacote pode estar em um lugar sem permissão de escrita ou ser trocado por uma versão
    nova, então os dados não podem ficar dentro dele.
    """
    if not empacotado:
        return Path(__file__).resolve().parent
    if sistema == "win32":
        base = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
    elif sistema == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "loteria"
