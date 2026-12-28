#!/usr/bin/env python3
"""Gerador de jogos de loteria, na linha de comando. Execute sem argumentos para ver a ajuda."""
import sys
import textwrap

import algoritmos
import algoritmos_digitos
import asloterias
import historico
from catalogo import LOTERIAS
from pastas import EMPACOTADO

MAX_JOGOS = 10_000
PROGRAMA = "loteria-cli" if EMPACOTADO else "./cli.py"


def _lista(nomes):
    """Nomes separados por vírgula, sem quebrar um nome entre duas linhas."""
    texto = ", ".join(nome.replace(" ", "\0") for nome in nomes)
    linhas = textwrap.wrap(texto, 76, break_on_hyphens=False)
    return "\n".join("  " + linha.replace("\0", " ") for linha in linhas)


AJUDA = f"""\
Gerador de jogos de loteria

Uso:
  {PROGRAMA} <loteria> <quantidade>   gera novos jogos (de 1 a {MAX_JOGOS})
  {PROGRAMA} <loteria> listar         mostra os jogos já gerados
  {PROGRAMA} <loteria> limpar         apaga os jogos gerados, não os resultados (sem volta)
  {PROGRAMA} atualizar                busca os resultados de todas, sem gerar jogos
  {PROGRAMA}                          mostra esta ajuda

Loterias:
{_lista(LOTERIAS)}

Exemplos:
  {PROGRAMA} mega_sena 10
  {PROGRAMA} quina 20
  {PROGRAMA} mega_sena listar
  {PROGRAMA} mega_sena limpar

Até {algoritmos.QUANTIDADE_GRANDE - 1} jogos, usa só o algoritmo "{algoritmos.PADRAO}". A partir de {algoritmos.QUANTIDADE_GRANDE}, reveza entre:
{_lista(algoritmos.ALGORITMOS)}
Na loteria_federal e na super_sete, que usam dígitos, reveza entre:
{_lista(algoritmos_digitos.ALGORITMOS)}
O algoritmo usado aparece ao lado de cada jogo.

Os jogos nunca repetem um resultado guardado no banco nem um jogo guardado.
Os jogos guardados são apagados na primeira geração depois que sai o resultado do concurso."""


def linhas(loteria, jogos):
    """Uma linha de texto por jogo."""
    largura = len(str(len(jogos)))
    for i, (jogo, algoritmo, extra) in enumerate(jogos, 1):
        numeros = LOTERIAS[loteria].formatar(jogo)
        if extra:
            numeros += f" + {extra}"
        yield f"Jogo {i:>{largura}}: {numeros}  ({algoritmo})"


def linhas_simples(regras, jogos):
    """Só os números, um jogo por linha: fácil de ler e de juntar com jogos de outras pessoas.

    O complemento (mês, time ou trevos) continua, porque faz parte da aposta.
    """
    for jogo, _algoritmo, extra in jogos:
        numeros = regras.formatar(jogo).replace(" ", "")
        yield f"{numeros} + {extra}" if extra else numeros


def mostrar(loteria, jogos):
    for linha in linhas(loteria, jogos):
        print(linha)


def listar(loteria):
    concurso, jogos = historico.listar(loteria)
    if jogos:
        print(f"Concurso {concurso}: {len(jogos)} jogo(s) gerado(s).", file=sys.stderr)
        mostrar(loteria, jogos)
    else:
        print("Nenhum jogo gerado ainda.", file=sys.stderr)


def limpar(loteria):
    print(f"{historico.limpar(loteria)} jogo(s) apagado(s).", file=sys.stderr)


def atualizar():
    """Atualiza todas as loterias. Se alguma falhar, segue com as outras e sai com código 1."""
    falhas = 0
    for nome, regras in LOTERIAS.items():
        resultados, novos, erro = asloterias.atualizar(regras)
        if erro:
            falhas += 1
            print(f"{nome}: falha ao atualizar ({erro})", file=sys.stderr)
        else:
            print(f"{nome}: {novos} concurso(s) novo(s), {len(resultados)} no banco, "
                  f"até o {max(resultados)}")
    if falhas:
        sys.exit(f"Erro: {falhas} loteria(s) não atualizada(s).")


def gerar(loteria, texto):
    try:
        quantidade = int(texto)
    except ValueError:
        quantidade = 0
    if not 1 <= quantidade <= MAX_JOGOS:
        erro_de_uso(f"'{texto}' não é válido: use listar, limpar ou um número de 1 a {MAX_JOGOS}.")
    mostrar(loteria, asloterias.gerar(LOTERIAS[loteria], quantidade))


def erro_de_uso(mensagem):
    print(f"Erro: {mensagem}\nExecute {PROGRAMA} para ver a ajuda.", file=sys.stderr)
    sys.exit(2)


def executar(args):
    """Executa <loteria> <ação>."""
    loteria = args[0]
    if loteria not in LOTERIAS:
        erro_de_uso(f"loteria '{loteria}' não existe. Disponíveis: {', '.join(LOTERIAS)}.")
    if len(args) != 2:
        erro_de_uso("informe a loteria e uma ação (quantidade, listar ou limpar).")

    acao = args[1]
    if acao == "listar":
        listar(loteria)
    elif acao == "limpar":
        limpar(loteria)
    else:
        gerar(loteria, acao)


def main():
    args = sys.argv[1:]
    if not args or "-h" in args or "--help" in args:
        print(AJUDA)
        return
    try:
        if args == ["atualizar"]:
            atualizar()
        else:
            executar(args)
    except RuntimeError as erro:
        sys.exit(f"Erro: {erro}")


if __name__ == "__main__":
    main()
