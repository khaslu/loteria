# Desenvolvimento

## Rodar pelo código

Requer Python 3 (testado com a versão 3.13). A tela também precisa do PyQt6:

```bash
pip install -r requirements.txt
```

No Debian e no Ubuntu, use `sudo apt install python3-pyqt6`.

| Programa | Pelo código | Executável na release |
| --- | --- | --- |
| Tela | `./main.py` | `loteria-gui` |
| Linha de comando | `./cli.py` | `loteria-cli` |

Pelo código, o banco e as planilhas ficam na pasta do projeto. No programa instalado, ficam na pasta do usuário.

## Resultados no banco

Os resultados ficam na tabela `resultados` do `jogos.db`, com uma linha por sorteio:

| Coluna | Conteúdo |
| --- | --- |
| `loteria` | Nome usado no comando, como `super_sete` |
| `concurso` | Número do concurso |
| `sorteio` | 1, ou de 1 a 2 na Dupla Sena e de 1 a 5 na Federal (o prêmio) |
| `data` | Data no formato AAAA-MM-DD |
| `numeros` | Números separados por hífen; vazio (`NULL`) se vieram errados do site. Na Lotomania, o 00 é guardado como 100 |
| `extra` | Mês da sorte ou time do coração. Os trevos da +Milionária não aparecem na lista do site |

Exemplo de consulta, com os últimos resultados da Super Sete:

```sql
SELECT concurso, data, numeros FROM resultados
WHERE loteria = 'super_sete' ORDER BY concurso DESC LIMIT 10;
```

## Arquivos

| Arquivo | Função |
| --- | --- |
| `main.py` | Tela |
| `cli.py` | Linha de comando |
| `catalogo.py` | Regras e endereço de cada loteria |
| `asloterias.py` | Baixa os resultados e gera os jogos |
| `algoritmos.py` | Algoritmos das loterias de números |
| `algoritmos_digitos.py` | Algoritmos da Super Sete e da Loteria Federal |
| `externas.py` | Lê as apostas de fora do programa e acha as repetidas |
| `pastas.py` | Define onde ficam o banco e as planilhas |
| `historico.py` | Guarda os resultados e os jogos em SQLite |
| `data/` | Planilhas baixadas. Só são lidas de novo se o banco for apagado |
| `jogos.db` | Banco com os resultados e os jogos gerados |
| `requirements.txt` | Dependência da tela |
| `extensao/` | Extensão do Chrome que coloca os jogos no carrinho da Caixa |
| `packaging/` | Logo e arquivos para gerar os pacotes |
| `docs/` | Documentação e imagem do README |
| `.github/workflows/` | Testes e releases automáticos no GitHub |
| `tests/` | Testes automáticos |

## Extensão do Chrome

Em `chrome://extensions`, com o Modo do desenvolvedor ligado, use **Carregar sem compactação** e escolha a pasta `extensao/`. Depois de mudar algo, clique em recarregar na extensão e atualize a página da Caixa.

| Arquivo | Função |
| --- | --- |
| `jogos.js` | Lê e confere os jogos copiados. As regras repetem as do `catalogo.py`, e um teste avisa se ficarem diferentes |
| `caixa.js` | Marca o volante e coloca no carrinho. É o único que depende das páginas da Caixa |
| `painel.js` | Painel no canto da página |
| `fundo.js` | Abre o site ao clicar no botão da extensão |

## Testes

Rode na pasta do projeto depois de qualquer alteração:

```bash
python3 -m unittest
```

Os testes da extensão precisam do Node.js 20 ou mais novo e são pulados sem ele. Eles não acessam o site da Caixa: depois de mudar `caixa.js`, teste no site e esvazie o carrinho.

Os testes não abrem janelas, não usam a internet nem tocam em `jogos.db` ou em `data/`. Se você mudar uma regra de propósito (por exemplo, `QUANTIDADE_GRANDE`), ajuste também o teste correspondente.

O GitHub também roda os testes no Linux, no Windows e no macOS a cada envio para a `main`.

## Publicar uma versão

Envie uma tag começando com `v`. O GitHub testa, gera os arquivos e publica a release. Cada sistema entra assim que fica pronto; o macOS costuma demorar mais:

```bash
git tag v1.2.3
```

```bash
git push origin v1.2.3
```

Se o macOS falhar com "The job was not acquired by Runner", faltou máquina no GitHub: abra a execução e use **Re-run failed jobs**.

Para só gerar os pacotes, sem publicar, use Actions > Release > Run workflow.

## Personalização

**Ajustar os algoritmos:** altere as constantes no início de `algoritmos.py`.

| Constante | Padrão | O que controla |
| --- | --- | --- |
| `QUANTIDADE_GRANDE` | 10 | Nos comandos, a partir de quantos jogos todos os algoritmos são usados |
| `CONCURSOS_RECENTES` | 50 | Quantos concursos contam em "quentes do momento" |
| `MAIOR_DIA` | 31 | Números até este ficam fora do "anti-aniversário" |

Os outros valores, como o grupo de 30 números ou a diferença mínima de 5, são calculados pelo tamanho de cada loteria.

**Adicionar um algoritmo:** crie em `algoritmos.py` (ou `algoritmos_digitos.py`) uma função que recebe a loteria e devolve os números de um jogo, ou `None` se não servir para aquela loteria. Depois, registre-a em `ALGORITMOS` e explique a lógica em `_descricoes`, que a tela mostra no botão **?**.

**Adicionar uma loteria:**

1. Inclua as regras em `LOTERIAS`, no `catalogo.py`. Os campos estão explicados na classe `Regras`, em `asloterias.py`.
2. Se o site tiver planilha, o `codigo` é o campo `l` do formulário na página de download (`ms` na Mega-Sena).
3. Adicione a loteria em `tests/test_catalogo.py`.

A Loteca precisa de código próprio, porque nela se aposta no resultado de partidas, não em números.
