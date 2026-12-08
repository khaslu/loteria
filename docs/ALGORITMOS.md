# Como cada algoritmo escolhe os números

> Todas as combinações têm a mesma chance em cada sorteio. Nenhum algoritmo aumenta a probabilidade de ganhar: é só uma brincadeira.

Na tela, o botão **?** ao lado de cada algoritmo mostra a explicação com os números da loteria escolhida.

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

## Como um jogo é gerado

1. O programa busca os resultados novos em [asloterias.com.br](https://asloterias.com.br) e os guarda no computador.
2. Calcula quantas vezes cada número saiu, há quanto tempo não sai e com quais outros costuma sair.
3. Divide os jogos igualmente entre os algoritmos marcados, em ordem sorteada.
4. Descarta combinações que já saíram ou que você já gerou para o próximo concurso.

Na Lotomania e na Timemania, saem menos números do que se marca, então não há como um jogo repetir um resultado inteiro.
