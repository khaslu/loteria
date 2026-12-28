const assert = require("node:assert");
const test = require("node:test");
const Jogos = require("../jogos.js");

const antigo = "Mega-Sena\nJogo 1: 04 - 08 - 15 - 16 - 23 - 42  (mais sorteados)\nJogo 2: 01 - 02 - 03 - 04 - 05 - 60  (primos)";

test("lê linhas só com números, também as escritas por outras pessoas", () => {
  const texto = "03-13-15-31-55-56\n\n1, 2, 3, 4, 5, 6\r\n 07 08 09 10 11 12 ";
  assert.deepEqual(Jogos.possiveis(texto), ["mega_sena"]);
  const { jogos, erros } = Jogos.ler("mega_sena", texto);
  assert.deepEqual(erros, []);
  assert.deepEqual(jogos.map((j) => j.numeros), [[3, 13, 15, 31, 55, 56], [1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]]);
});

test("aceita linhas com número do jogo, algoritmo e título", () => {
  assert.deepEqual(Jogos.possiveis(antigo), ["mega_sena"]);
  const { jogos, erros } = Jogos.ler("mega_sena", `${antigo}\n07-08-09-10-11-12`);
  assert.deepEqual(erros, []);
  assert.deepEqual(jogos.map((j) => j.numeros), [[4, 8, 15, 16, 23, 42], [1, 2, 3, 4, 5, 60], [7, 8, 9, 10, 11, 12]]);
});

test("não adivinha quando há dúvida", () => {
  assert.deepEqual(Jogos.possiveis("01-02-03-04-05-50"), ["mega_sena", "dupla_sena"]);
  assert.deepEqual(Jogos.possiveis("Dupla Sena\n01-02-03-04-05-50"), ["dupla_sena"]);
  assert.deepEqual(Jogos.possiveis("01-02-03-04-05-60\n01-02-03"), []);
  assert.deepEqual(Jogos.possiveis("01234\n54321"), ["loteria_federal"]);
  assert.deepEqual(Jogos.possiveis(""), []);
});

test("lê os complementos", () => {
  const extra = (loteria, linha) => Jogos.ler(loteria, linha).jogos[0].extra;
  assert.equal(extra("dia_de_sorte", "Jogo 1: 01 - 02 - 03 - 04 - 05 - 06 - 07 + mês: Março  (casais)"), "Março");
  assert.equal(
    extra("timemania", "Jogo 1: 01 - 02 - 03 - 04 - 05 - 06 - 07 - 08 - 09 - 10 + time: ATLETICO/MG  (aleatório)"),
    "ATLETICO/MG",
  );
  assert.deepEqual(extra("mais_milionaria", "Jogo 1: 01 - 02 - 03 - 04 - 05 - 06 + trevos: 2 e 5  (primos)"), [2, 5]);
});

test("aceita dígitos repetidos na Super Sete e o 00 na Lotomania", () => {
  assert.deepEqual(Jogos.ler("super_sete", "Jogo 1: 0 - 0 - 3 - 9 - 9 - 1 - 2  (x)").jogos[0].numeros, [0, 0, 3, 9, 9, 1, 2]);
  const numeros = Array.from({ length: 50 }, (_, i) => String((i + 1) * 2 % 100).padStart(2, "0"));
  assert.equal(Jogos.ler("lotomania", numeros.join(" - ")).jogos[0].numeros.at(-1), 0);
});

test("recusa jogos errados", () => {
  const erro = (loteria, linha) => Jogos.ler(loteria, linha).erros.join();
  assert.match(erro("mega_sena", "01 - 02 - 03 - 04 - 05"), /tem 5 números/);
  assert.match(erro("mega_sena", "01 - 02 - 03 - 04 - 05 - 61"), /de 1 a 60/);
  assert.match(erro("mega_sena", "01 - 02 - 03 - 04 - 05 - 05"), /repetido/);
  assert.match(erro("mega_sena", "olá"), /não parece/);
  assert.match(erro("dia_de_sorte", "01 - 02 - 03 - 04 - 05 - 06 - 07"), /falta o complemento/);
  assert.match(erro("mega_sena", "01 - 02 - 03 - 04 - 05 - 06 + trevos: 1 e 2"), /não tem complemento/);
});

test("acha apostas repetidas em outra ordem", () => {
  const repetidos = (loteria, texto) => Jogos.repetidos(loteria, Jogos.ler(loteria, texto).jogos).map((j) => j.linha);
  assert.deepEqual(repetidos("mega_sena", "01-02-03-04-05-60\n07-08-09-10-11-12\n60-05-04-03-02-01"), ["60-05-04-03-02-01"]);
  assert.deepEqual(repetidos("super_sete", "0-9-3-3-7-1-5\n9-0-3-3-7-1-5"), []);
  const numeros = "01-02-03-04-05-06";
  assert.deepEqual(repetidos("mais_milionaria", `${numeros} + trevos: 1 e 2\n${numeros} + trevos: 1 e 3`), []);
  assert.equal(repetidos("mais_milionaria", `${numeros} + trevos: 1 e 2\n${numeros} + trevos: 2 e 1`).length, 1);
});
