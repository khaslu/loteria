const assert = require("node:assert");
const test = require("node:test");
const Jogos = require("../jogos.js");

const mega = "Mega-Sena\nJogo 1: 04 - 08 - 15 - 16 - 23 - 42  (mais sorteados)\nJogo 2: 01 - 02 - 03 - 04 - 05 - 60  (primos)";

test("lê o texto do botão Copiar", () => {
  assert.equal(Jogos.detectar(mega), "mega_sena");
  const { jogos, erros } = Jogos.ler("mega_sena", mega);
  assert.deepEqual(erros, []);
  assert.deepEqual(jogos.map((j) => j.numeros), [[4, 8, 15, 16, 23, 42], [1, 2, 3, 4, 5, 60]]);
});

test("sem o título, a loteria não é adivinhada", () => {
  const texto = mega.split("\n").slice(1).join("\r\n");
  assert.equal(Jogos.detectar(texto), null);
  assert.equal(Jogos.ler("mega_sena", texto).jogos.length, 2);
});

test("reconhece o título de todas as loterias", () => {
  for (const [nome, { titulo }] of Object.entries(Jogos.LOTERIAS)) assert.equal(Jogos.detectar(titulo), nome);
  assert.equal(Jogos.detectar("Loteria Federal\nJogo 1: 12345"), "loteria_federal");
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
