# Gerador de jogos de loteria

Programa com tela e linha de comando que gera jogos de dez loterias a partir do histórico de resultados. Os jogos são divididos entre vários algoritmos, como números mais sorteados, atrasados ou primos. Os jogos nunca repetem um resultado conhecido nem um jogo já gerado para o mesmo concurso.

> **Aviso:** todas as combinações têm a mesma chance em cada sorteio. Nenhum dos algoritmos aumenta a probabilidade de ganhar: é só uma brincadeira.

## Instalação

Baixe o programa na [página de releases](https://github.com/khaslu/loteria/releases). `main` é a tela e `cli` é a linha de comando.

| Sistema | Arquivos | Como abrir |
| --- | --- | --- |
| Windows | `main.exe`, `cli.exe` | Se o SmartScreen avisar, clique em "Mais informações" e "Executar assim mesmo" |
| Linux (x86_64) | `main.AppImage`, `cli.AppImage` | Dê permissão de execução: `chmod +x main.AppImage` |
| macOS (Apple Silicon) | `main.dmg`, `cli.dmg` | Se o sistema bloquear, libere em Ajustes > Privacidade e Segurança |

Os avisos do Windows e do macOS aparecem porque os programas não são assinados.

O programa instalado guarda o banco e as planilhas na pasta do usuário, que continua lá ao trocar de versão:

| Sistema | Pasta |
| --- | --- |
| Windows | `%LOCALAPPDATA%\loteria` |
| Linux | `~/.local/share/loteria` |
| macOS | `~/Library/Application Support/loteria` |

O restante deste arquivo mostra como rodar pelo código, em que os dados ficam na pasta do projeto. No programa instalado, troque `./cli.py` por `cli.exe`, `./cli.AppImage` ou `./cli`.

## Requisitos

- Python 3 (testado com a versão 3.13)
- PyQt6, só para a tela: `pip install -r requirements.txt` ou, no Debian e no Ubuntu, `sudo apt install python3-pyqt6`
- Internet para buscar resultados novos; sem conexão, o programa usa os resultados já guardados

## Tela

```bash
./main.py
```

Escolha a loteria à esquerda, informe a quantidade, marque os algoritmos e clique em **Gerar jogos**.

| Opção | O que faz |
| --- | --- |
| Gerar jogos | Busca os resultados novos e gera os jogos. Se isso for apagar jogos de um concurso que já saiu, pede confirmação |
| Algoritmos | Os jogos são divididos igualmente entre os marcados, em ordem sorteada e em qualquer quantidade. Todos vêm marcados, e o **?** explica a lógica de cada um |
| Meus jogos | Jogos guardados, com o algoritmo de cada um. Dá para copiar, salvar em texto ou apagar |
| Resultados | Histórico de resultados guardado no banco |
| Atualizar resultados | Busca os resultados de todas as loterias, sem mexer nos jogos |

A tela e os comandos usam o mesmo banco.

## Linha de comando

| Comando | O que faz |
| --- | --- |
| `./cli.py mega_sena 10` | Gera 10 jogos da Mega-Sena (de 1 a 10.000 por vez) |
| `./cli.py mega_sena listar` | Mostra os jogos já gerados |
| `./cli.py mega_sena limpar` | Apaga os jogos já gerados, **sem confirmação e sem volta** (os resultados ficam) |
| `./cli.py atualizar` | Busca os resultados de todas as loterias, sem gerar nem apagar jogos |
| `./cli.py` | Mostra a ajuda |

Troque `mega_sena` pela loteria desejada. `listar` e `limpar` valem só para a loteria informada.

| Loteria | Cada jogo tem | Resultados usados |
| --- | --- | --- |
| `mega_sena` | 6 números de 01 a 60 | Todos |
| `quina` | 5 números de 01 a 80 | Todos |
| `lotofacil` | 15 números de 01 a 25 | Todos |
| `dia_de_sorte` | 7 números de 01 a 31 e o mês da sorte | Todos |
| `lotomania` | 50 números de 00 a 99 | Todos |
| `dupla_sena` | 6 números de 01 a 50 | Todos, dos dois sorteios |
| `timemania` | 10 números de 01 a 80 e o time do coração | Todos |
| `loteria_federal` | Um bilhete de 5 dígitos | A partir dos últimos 40 concursos (5 prêmios cada) |
| `super_sete` | 7 colunas com um dígito de 0 a 9 | A partir dos últimos 40 concursos |
| `mais_milionaria` | 6 números de 01 a 50 e 2 trevos de 1 a 6 | A partir dos últimos 40 concursos |

- **A partir dos últimos 40 concursos:** o site não oferece planilha dessas três loterias, só os 40 concursos mais recentes. O histórico começa neles e cresce no banco a cada geração ou `atualizar`. Se passarem mais de 40 concursos sem isso, os do meio ficam de fora; rodar `atualizar` uma vez por mês é suficiente.
- **Mês, time e trevos:** são sorteados ao acaso. O time sai entre os que apareceram nos últimos 100 concursos.
- **Loteria Federal:** o número é só um palpite; é preciso achar o bilhete à venda.
- **Lotomania e Timemania:** saem menos números do que se marca, então a regra de não repetir resultados não se aplica.

Formato da saída (números ilustrativos):

```text
Jogo  1: 26 - 35 - 36 - 37 - 46 - 49  (desenho no volante)
Jogo  2: 38 - 42 - 45 - 51 - 54 - 56  (anti-aniversário)
Jogo  3: 01 - 17 - 22 - 52 - 53 - 56  (equilibrado)
Jogo  4: 04 - 19 - 27 - 36 - 51 - 52  (casais)
...
```

Os avisos vão para a saída de erro, então dá para salvar só os jogos em um arquivo:

```bash
./cli.py mega_sena 10 > jogos.txt
```

## Como funciona

1. Consulta o último concurso em [asloterias.com.br](https://asloterias.com.br). Se houver concurso novo, baixa os resultados e os inclui no banco `jogos.db`, sem apagar os antigos.
2. Lê os resultados do banco e calcula as estatísticas de cada número: quantas vezes saiu, há quanto tempo não sai e com quais outros costuma sair.
3. Monta cada jogo com um dos algoritmos abaixo. Na tela, usa os que você marcar. Nos comandos, até 9 jogos usa só o "mais sorteados"; a partir de 10, divide os jogos igualmente entre todos, em ordem sorteada. Pedidos menores que o número de algoritmos deixam alguns de fora.
4. Descarta combinações que já saíram ou já geradas para o próximo concurso.
5. Guarda os jogos novos em `jogos.db`, com o algoritmo de cada um.

| Algoritmo | Como escolhe os 6 números da Mega-Sena |
| --- | --- |
| mais sorteados | Entre os 30 que mais saíram, com peso maior para os mais frequentes |
| menos sorteados | Entre os 30 que menos saíram, com peso maior para os mais raros |
| aleatório | Entre os 60, todos com a mesma chance |
| menos sequenciais | Espalhados, com diferença de pelo menos 5 entre um e outro |
| mais sequenciais | Pelo menos 4 seguidos (como 05, 06, 07, 08) e o resto aleatório |
| atrasados | Entre os 30 há mais concursos sem sair, com peso maior para os mais atrasados |
| quentes do momento | Entre os 30 que mais saíram nos últimos 50 concursos, com peso maior para os mais frequentes |
| casais | Um número qualquer e mais 5 entre os 12 que mais saíram junto com ele |
| equilibrado | 3 pares e 3 ímpares, 3 baixos (01 a 30) e 3 altos (31 a 60) |
| primos | Só números primos |
| fibonacci | Pelo menos 4 da sequência de Fibonacci (1, 2, 3, 5, 8, 13, 21, 34, 55) e o resto aleatório |
| desenho no volante | Formam uma diagonal, uma cruz ou um quadrado no bilhete; o que faltar é aleatório |
| anti-aniversário | Só acima de 31, já que muita gente joga datas |

Nas outras loterias de números, as regras se ajustam ao tamanho do jogo. Na Quina, por exemplo, os grupos têm 40 números em vez de 30, e "menos sequenciais" usa diferença de pelo menos 8. Algoritmos que não servem saem do revezamento sozinhos:

| Loteria | Algoritmos que ficam de fora |
| --- | --- |
| Lotofácil | menos sequenciais, primos, anti-aniversário |
| Lotomania | menos sequenciais, primos |
| Dia de Sorte | anti-aniversário |

A Super Sete e a Loteria Federal usam dígitos, em que a ordem importa e pode haver repetição. Por isso têm algoritmos próprios:

| Algoritmo | Como escolhe os dígitos |
| --- | --- |
| mais sorteados, menos sorteados, atrasados, quentes do momento | Em cada posição, entre os 5 dígitos que mais se encaixam |
| aleatório | Qualquer dígito |
| menos sequenciais | Vizinhos com diferença de pelo menos 3 |
| mais sequenciais | Pelo menos 4 em sequência na Super Sete e 3 na Federal, como 4, 5, 6 |
| equilibrado | Metade pares e metade ímpares, metade de 0 a 4 e metade de 5 a 9 (com um de diferença) |
| primos | Só 2, 3, 5 e 7 |
| fibonacci | Só 0, 1, 2, 3, 5 e 8 |
| espelho | Igual de trás para frente, como 67276 |
| todos diferentes | Sem repetir dígito |

Os jogos guardados valem para um único concurso: são apagados na primeira geração depois que sai o resultado. Para conferi-los, use `listar` antes de gerar novos.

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

**Faça cópias do `jogos.db`:** o histórico acumulado da Federal, da Super Sete e da +Milionária só existe nele.

Para atualizar sozinho toda segunda-feira às 9h, com o computador ligado, inclua esta linha no `crontab -e`, trocando o caminho pelo da sua pasta:

```text
0 9 * * 1 /caminho/para/loteria/cli.py atualizar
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
| `pastas.py` | Define onde ficam o banco e as planilhas |
| `historico.py` | Guarda os resultados e os jogos gerados em SQLite |
| `data/` | Planilhas baixadas. Só são lidas de novo se o banco for apagado |
| `jogos.db` | Banco com os resultados e os jogos gerados |
| `requirements.txt` | Dependência da tela |
| `packaging/` | Arquivos para gerar os pacotes |
| `.github/workflows/` | Testes e releases automáticos no GitHub |
| `tests/` | Testes automáticos |

## Testes

Rode na pasta do projeto depois de qualquer alteração:

```bash
python3 -m unittest
```

Os testes não abrem janelas, não usam a internet nem tocam em `jogos.db` ou em `data/`. Se você mudar uma regra de propósito (por exemplo, `QUANTIDADE_GRANDE`), ajuste também o teste correspondente.

O GitHub também roda os testes no Linux, no Windows e no macOS a cada envio para a `main`.

## Publicar uma versão

Envie uma tag começando com `v`. O GitHub testa, gera os arquivos e publica a release. Cada sistema entra assim que fica pronto; o macOS costuma demorar mais:

```bash
git tag v1.0.0
```

```bash
git push origin v1.0.0
```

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

## Licença

[GPL-3.0](LICENSE).
