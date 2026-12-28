<div align="center">

<img src="packaging/icone.png" alt="Logo: trevo de quatro folhas sorridente" width="120">

# Loteria

Gere jogos para dez loterias da Caixa, usando o histórico de resultados e algoritmos divertidos.

[![Versão](https://img.shields.io/github/v/release/khaslu/loteria?label=vers%C3%A3o&color=209869)](https://github.com/khaslu/loteria/releases/latest)
[![Testes](https://github.com/khaslu/loteria/actions/workflows/testes.yml/badge.svg?branch=main)](https://github.com/khaslu/loteria/actions/workflows/testes.yml)
[![Downloads](https://img.shields.io/github/downloads/khaslu/loteria/total?label=downloads&color=1d5fb4)](https://github.com/khaslu/loteria/releases)
![Sistemas](https://img.shields.io/badge/sistemas-Windows%20%7C%20Linux%20%7C%20macOS-4b2a9b)
[![Licença](https://img.shields.io/github/license/khaslu/loteria?label=licen%C3%A7a&color=f78100)](LICENSE)

**[⬇ Baixar a versão mais recente](https://github.com/khaslu/loteria/releases/latest)**

<img src="docs/tela.png" alt="Tela do programa: lista de loterias à esquerda, algoritmos marcados e dez jogos gerados da Mega-Sena" width="850">

</div>

> **É só uma brincadeira.** Todas as combinações têm a mesma chance em cada sorteio, e nenhum algoritmo aumenta a probabilidade de ganhar.

## Instalar

Baixe o arquivo do seu sistema na [página de downloads](https://github.com/khaslu/loteria/releases/latest). Não precisa instalar mais nada.

| Sistema | Baixe | Como abrir |
| --- | --- | --- |
| **Windows** | `loteria-gui.exe` | Dê dois cliques. Se aparecer um aviso azul, clique em **Mais informações** e em **Executar assim mesmo** |
| **Linux** (x86_64) | `loteria-gui.AppImage` | Nas propriedades do arquivo, permita a execução e dê dois cliques |
| **macOS** (M1 ou mais novo) | `loteria-gui.dmg` | Abra e arraste o `loteria-gui` para Applications. Se for bloqueado, libere em **Ajustes > Privacidade e Segurança** |

Os avisos do Windows e do macOS aparecem porque o programa não tem assinatura digital paga.

## Usar

1. Escolha a loteria à esquerda.
2. Informe a quantidade de jogos.
3. Deixe marcados os algoritmos que quiser. O **?** explica cada um.
4. Clique em **Gerar jogos**.

Na primeira vez, o programa baixa os resultados, então precisa de internet. Depois, funciona até sem conexão.

| Botão | O que faz |
| --- | --- |
| **Copiar** | Copia os jogos selecionados ou, sem seleção, todos. Sai só o jogo, um por linha: `03-13-15-31-55-56` |
| **Salvar…** | Salva os jogos em um arquivo de texto |
| **Adicionar apostas…** | Inclui apostas de fora do programa, como as de outras pessoas, uma por linha. Alerta se alguma for repetida |
| **Apagar jogos…** | Apaga os jogos guardados da loteria, depois de confirmar |
| **Atualizar resultados** | Busca os resultados de todas as loterias, sem mexer nos jogos |

Na aba **Resultados**, você vê os sorteios anteriores.

> **Confira antes de gerar de novo.** Os jogos ficam guardados até você gerar outros depois do sorteio. O programa avisa e pede confirmação antes de apagá-los.

## Colocar os jogos no carrinho da Caixa

A extensão do Chrome marca os jogos copiados no site [Loterias Online](https://www.loteriasonline.caixa.gov.br) e coloca cada um no carrinho. Ela para aí: quem confere e paga é você.

**Instalar:**

1. Baixe o `loteria-chrome-extensao.zip` na [página de downloads](https://github.com/khaslu/loteria/releases/latest) e extraia em uma pasta que você não vá apagar.
2. No Chrome, abra `chrome://extensions` e ligue o **Modo do desenvolvedor**.
3. Clique em **Carregar sem compactação** e escolha a pasta extraída.

**Usar:**

1. No programa, clique em **Copiar**.
2. Entre na sua conta no Loterias Online. O botão da extensão abre o site.
3. No canto da página, clique em **Adicionar jogos** e em **Adicionar ao carrinho**.
4. Confira o carrinho antes de pagar.

- Se o site recusar um jogo, a extensão para e mantém no campo só os que faltam.
- O campo do painel também aceita apostas de outras pessoas, uma por linha, e alerta se houver repetidas. Números separados por hífen, espaço ou vírgula funcionam.
- A loteria é reconhecida pelos números. Se nenhum passar de 50, um jogo de 6 números serve para a Mega-Sena e para a Dupla Sena, e o painel pede para você escolher.
- Perto da Mega da Virada, os jogos da Mega-Sena vão para ela, porque é o único concurso que o site oferece.
- A Loteria Federal fica de fora: nela se compra bilhete.
- Se a Caixa mudar o site, a extensão pode parar de funcionar até ser atualizada.

## Loterias

| Loteria | Cada jogo tem | Nome no terminal |
| --- | --- | --- |
| Mega-Sena | 6 números de 01 a 60 | `mega_sena` |
| Quina | 5 números de 01 a 80 | `quina` |
| Lotofácil | 15 números de 01 a 25 | `lotofacil` |
| Dia de Sorte | 7 números de 01 a 31 e o mês da sorte | `dia_de_sorte` |
| Lotomania | 50 números de 00 a 99 | `lotomania` |
| Dupla Sena | 6 números de 01 a 50 | `dupla_sena` |
| Timemania | 10 números de 01 a 80 e o time do coração | `timemania` |
| Loteria Federal | Um número de 5 dígitos, como palpite de bilhete | `loteria_federal` |
| Super Sete | 7 colunas com um dígito de 0 a 9 | `super_sete` |
| +Milionária | 6 números de 01 a 50 e 2 trevos | `mais_milionaria` |

O mês, o time e os trevos são sorteados ao acaso.

## Algoritmos

Mais sorteados, menos sorteados, aleatório, atrasados, quentes do momento, casais, primos, Fibonacci, desenho no volante, anti-aniversário e outros. Veja [como cada um escolhe os números](docs/ALGORITMOS.md).

## Usar pelo terminal

Se preferir comandos, baixe o `loteria-cli` na mesma página. No macOS, abra o `loteria-cli.dmg` e copie o `loteria-cli` para uma pasta sua.

| Para | Windows | Linux | macOS |
| --- | --- | --- | --- |
| Gerar 10 jogos | `.\loteria-cli.exe mega_sena 10` | `./loteria-cli.AppImage mega_sena 10` | `./loteria-cli mega_sena 10` |
| Ver os jogos | `.\loteria-cli.exe mega_sena listar` | `./loteria-cli.AppImage mega_sena listar` | `./loteria-cli mega_sena listar` |
| Apagar os jogos | `.\loteria-cli.exe mega_sena limpar` | `./loteria-cli.AppImage mega_sena limpar` | `./loteria-cli mega_sena limpar` |
| Atualizar os resultados | `.\loteria-cli.exe atualizar` | `./loteria-cli.AppImage atualizar` | `./loteria-cli atualizar` |
| Ver a ajuda | `.\loteria-cli.exe` | `./loteria-cli.AppImage` | `./loteria-cli` |

- No Linux, antes do primeiro uso, rode `chmod +x loteria-cli.AppImage`.
- No terminal, `limpar` apaga **sem pedir confirmação**, e gerar depois do sorteio apaga os jogos antigos sem avisar.
- Até 9 jogos, o terminal usa só o algoritmo "mais sorteados". A partir de 10, usa todos.

## Perguntas frequentes

**Onde ficam meus jogos?** Na pasta abaixo, que continua lá quando você troca de versão. A tela e o terminal usam os mesmos dados.

| Sistema | Pasta |
| --- | --- |
| Windows | `%LOCALAPPDATA%\loteria` |
| Linux | `~/.local/share/loteria` |
| macOS | `~/Library/Application Support/loteria` |

**Como faço uma cópia de segurança?** Copie o arquivo `jogos.db` dessa pasta.

**Por que a Federal, a Super Sete e a +Milionária têm poucos resultados?** O site só mostra os últimos 40 concursos delas. O histórico cresce conforme você usa: clique em **Atualizar resultados** uma vez por mês para não perder nenhum.

**Não achei o arquivo do macOS.** Ele costuma ficar pronto depois dos outros. Tente de novo mais tarde.

**De onde vêm os resultados?** Do site [asloterias.com.br](https://asloterias.com.br). Este projeto não tem ligação com ele nem com a Caixa. Confira sempre o resultado oficial.

## Para desenvolvedores

Veja [como rodar pelo código, testar e publicar versões](docs/DESENVOLVIMENTO.md).

## Licença

[GPL-3.0](LICENSE).
