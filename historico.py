"""Banco SQLite com os resultados dos sorteios e os jogos, gerados ou externos.

Os resultados ficam para sempre. Os jogos, só até sair o resultado do concurso deles.
"""
import sqlite3
from contextlib import closing, contextmanager
from typing import NamedTuple

from pastas import pasta_de_dados

ARQUIVO = pasta_de_dados() / "jogos.db"
_COLUNAS_JOGOS = "loteria TEXT, concurso INTEGER, numeros TEXT, algoritmo TEXT, extra TEXT"


class Concurso(NamedTuple):
    sorteios: list  # uma tupla de números por sorteio, ou None se veio inválido do site
    data: str = ""  # AAAA-MM-DD
    extra: str = ""  # mês da sorte ou time do coração


@contextmanager
def _transacao():
    """Abre o banco em uma transação; se der erro no bloco, nada é gravado."""
    try:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    except OSError as erro:
        raise RuntimeError(f"não foi possível criar a pasta de dados: {erro}") from erro
    try:
        with closing(sqlite3.connect(ARQUIVO, timeout=30, isolation_level=None)) as con:
            # Trava já na leitura, para duas execuções simultâneas não repetirem jogos.
            con.execute("BEGIN IMMEDIATE")
            con.execute(f"CREATE TABLE IF NOT EXISTS jogos ({_COLUNAS_JOGOS})")
            info = con.execute("PRAGMA table_info(jogos)").fetchall()
            colunas = [coluna[1] for coluna in info]
            if "algoritmo" not in colunas:
                # Banco antigo: na época só existia o algoritmo "mais sorteados".
                con.execute("ALTER TABLE jogos ADD COLUMN algoritmo TEXT DEFAULT 'mais sorteados'")
            if "extra" not in colunas:
                con.execute("ALTER TABLE jogos ADD COLUMN extra TEXT DEFAULT ''")
            if any(coluna[5] for coluna in info):
                # Banco antigo: a chave primária impedia guardar uma aposta externa repetida.
                nomes = "loteria, concurso, numeros, algoritmo, extra"
                con.execute(f"CREATE TABLE jogos_novo ({_COLUNAS_JOGOS})")
                con.execute(f"INSERT INTO jogos_novo ({nomes}) SELECT {nomes} FROM jogos ORDER BY rowid")
                con.execute("DROP TABLE jogos")
                con.execute("ALTER TABLE jogos_novo RENAME TO jogos")
            con.execute(
                "CREATE TABLE IF NOT EXISTS resultados ("
                " loteria TEXT, concurso INTEGER, sorteio INTEGER, data TEXT, numeros TEXT,"
                " extra TEXT, PRIMARY KEY (loteria, concurso, sorteio))"
            )
            yield con
            con.execute("COMMIT")
    except sqlite3.Error as erro:
        raise RuntimeError(f"falha no banco de jogos ({ARQUIVO.name}): {erro}") from erro


def _ler(numeros):
    return tuple(map(int, numeros.split("-")))


def _escrever(numeros):
    return "-".join(f"{n:02d}" for n in numeros)


def ler_resultados(loteria):
    """Devolve {concurso: Concurso}, do mais antigo ao mais novo."""
    with _transacao() as con:
        linhas = con.execute(
            "SELECT concurso, data, numeros, extra FROM resultados WHERE loteria = ?"
            " ORDER BY concurso, sorteio",
            (loteria,),
        ).fetchall()
    resultados = {}
    for concurso, data, numeros, extra in linhas:
        sorteios = resultados.setdefault(concurso, Concurso([], data, extra)).sorteios
        sorteios.append(_ler(numeros) if numeros else None)
    return resultados


def guardar_resultados(loteria, resultados):
    """Inclui ou corrige os concursos de {concurso: Concurso}, sem apagar nenhum."""
    linhas = [
        (loteria, concurso, i, dados.data, _escrever(numeros) if numeros else None, dados.extra)
        for concurso, dados in resultados.items()
        for i, numeros in enumerate(dados.sorteios, 1)
    ]
    with _transacao() as con:
        # Um sorteio que veio inválido do site não substitui um válido já guardado.
        con.executemany(
            "INSERT INTO resultados (loteria, concurso, sorteio, data, numeros, extra)"
            " VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET"
            " data = excluded.data, numeros = excluded.numeros, extra = excluded.extra"
            " WHERE excluded.numeros IS NOT NULL",
            linhas,
        )


def listar(loteria):
    """Devolve (concurso, [(jogo, algoritmo, extra), ...]), na ordem em que foram incluídos."""
    with _transacao() as con:
        linhas = con.execute(
            "SELECT concurso, numeros, algoritmo, extra FROM jogos WHERE loteria = ?1 AND concurso ="
            " (SELECT MAX(concurso) FROM jogos WHERE loteria = ?1) ORDER BY rowid",
            (loteria,),
        ).fetchall()
    concurso = linhas[0][0] if linhas else None
    return concurso, [(_ler(numeros), *resto) for _, numeros, *resto in linhas]


def limpar(loteria):
    """Apaga os jogos guardados da loteria, não os resultados, e devolve quantos eram."""
    with _transacao() as con:
        return con.execute("DELETE FROM jogos WHERE loteria = ?", (loteria,)).rowcount


@contextmanager
def jogos_do_concurso(loteria, concurso):
    """Entrega (anteriores, novos): os jogos já gerados para o concurso e uma
    lista vazia. Os itens (jogo, algoritmo, extra) postos em `novos` são gravados
    ao sair do bloco. Jogos de concursos passados são apagados.
    """
    with _transacao() as con:
        con.execute("DELETE FROM jogos WHERE loteria = ? AND concurso < ?", (loteria, concurso))
        linhas = con.execute(
            "SELECT numeros FROM jogos WHERE loteria = ? AND concurso = ?", (loteria, concurso)
        )
        anteriores = {_ler(numeros) for (numeros,) in linhas}
        novos = []
        yield anteriores, novos
        con.executemany(
            "INSERT INTO jogos (loteria, concurso, numeros, algoritmo, extra)"
            " VALUES (?, ?, ?, ?, ?)",
            [
                (loteria, concurso, _escrever(jogo), algoritmo, extra)
                for jogo, algoritmo, extra in novos
            ],
        )
