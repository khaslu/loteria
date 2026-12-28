// Lê e confere os jogos: os copiados do programa, os do loteria-cli ou os escritos por alguém.
// As regras são as mesmas do catalogo.py; tests/test_extensao.py confere se batem.
const Jogos = (() => {
  const MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho",
    "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
  ];

  // min e max: menor e maior número. extra: complemento obrigatório do jogo.
  const LOTERIAS = {
    mega_sena: { titulo: "Mega-Sena", porJogo: 6, min: 1, max: 60 },
    quina: { titulo: "Quina", porJogo: 5, min: 1, max: 80 },
    lotofacil: { titulo: "Lotofácil", porJogo: 15, min: 1, max: 25 },
    dia_de_sorte: { titulo: "Dia de Sorte", porJogo: 7, min: 1, max: 31, extra: "mês" },
    lotomania: { titulo: "Lotomania", porJogo: 50, min: 0, max: 99 },
    dupla_sena: { titulo: "Dupla Sena", porJogo: 6, min: 1, max: 50 },
    timemania: { titulo: "Timemania", porJogo: 10, min: 1, max: 80, extra: "time" },
    super_sete: { titulo: "Super Sete", porJogo: 7, min: 0, max: 9, digitos: true },
    mais_milionaria: { titulo: "+Milionária", porJogo: 6, min: 1, max: 50, extra: "trevos" },
  };

  // "Lotofácil" e "LOTOFACIL" viram "lotofacil".
  const simplificar = (texto) =>
    texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");

  function lerExtra(tipo, texto) {
    const achado = /^(mês|time|trevos):\s*(.+)$/i.exec((texto || "").normalize("NFC").trim());
    if (!achado || achado[1].toLowerCase() !== tipo) throw new Error(`falta o complemento (${tipo})`);
    const valor = achado[2].trim();
    if (tipo === "mês") {
      const mes = MESES.find((nome) => simplificar(nome) === simplificar(valor));
      if (!mes) throw new Error(`mês "${valor}" não existe`);
      return mes;
    }
    if (tipo === "trevos") {
      const trevos = (valor.match(/\d+/g) || []).map(Number);
      if (trevos.length !== 2 || trevos[0] === trevos[1] || trevos.some((t) => t < 1 || t > 6)) {
        throw new Error("os trevos devem ser 2 números diferentes de 1 a 6");
      }
      return trevos;
    }
    return valor;
  }

  function lerJogo(loteria, linha) {
    const regras = LOTERIAS[loteria];
    const corpo = linha.replace(/^\s*jogo\s+\d+\s*:/i, "").replace(/\s*\([^()]*\)\s*$/, "").trim();
    const [numerosTexto, ...resto] = corpo.split(/\s\+\s/);
    if (!/^\d+(?:[\s,;.|-]+\d+)*$/.test(numerosTexto)) throw new Error("não parece um jogo");
    const numeros = numerosTexto.match(/\d+/g).map(Number);
    if (numeros.length !== regras.porJogo) {
      throw new Error(`tem ${numeros.length} números, e a ${regras.titulo} usa ${regras.porJogo}`);
    }
    if (numeros.some((n) => n < regras.min || n > regras.max)) {
      throw new Error(`os números da ${regras.titulo} vão de ${regras.min} a ${regras.max}`);
    }
    if (!regras.digitos && new Set(numeros).size !== numeros.length) throw new Error("tem número repetido");
    if (!regras.extra && resto.length) throw new Error(`a ${regras.titulo} não tem complemento`);
    const extra = regras.extra ? lerExtra(regras.extra, resto.join(" + ")) : null;
    return { linha: linha.trim(), numeros, extra };
  }

  // Loteria escrita na primeira linha do texto, ou null. O título é opcional.
  function lerTitulo(texto) {
    const primeira = simplificar(texto.split(/\r?\n/).find((linha) => linha.trim()) || "");
    const achada = Object.entries(LOTERIAS).find(([, regras]) => simplificar(regras.titulo) === primeira);
    if (achada) return achada[0];
    return primeira === "loteriafederal" ? "loteria_federal" : null;
  }

  // Loterias em que todas as linhas são jogos válidos. A Mega-Sena e a Dupla Sena se confundem
  // quando nenhum número passa de 50: aí voltam as duas, e a pessoa escolhe.
  function possiveis(texto) {
    const titulo = lerTitulo(texto);
    if (titulo) return [titulo];
    const linhas = texto.split(/\r?\n/).filter((linha) => linha.trim());
    if (linhas.length && linhas.every((linha) => /^\s*\d{5}\s*$/.test(linha))) return ["loteria_federal"];
    return Object.keys(LOTERIAS).filter((loteria) => {
      const { jogos, erros } = ler(loteria, texto);
      return jogos.length > 0 && !erros.length;
    });
  }

  // Devolve {jogos, erros}. Um erro diz a linha e o motivo.
  function ler(loteria, texto) {
    const jogos = [];
    const erros = [];
    const temTitulo = lerTitulo(texto) !== null;
    texto.split(/\r?\n/).filter((linha) => linha.trim()).slice(temTitulo ? 1 : 0).forEach((linha, i) => {
      try {
        jogos.push(lerJogo(loteria, linha));
      } catch (erro) {
        erros.push(`Jogo da linha ${i + 1}: ${erro.message}.`);
      }
    });
    return { jogos, erros };
  }

  // Jogos com os mesmos números, em qualquer ordem, e o mesmo complemento de outro anterior.
  function repetidos(loteria, jogos) {
    const vistos = new Set();
    return jogos.filter(({ numeros, extra }) => {
      const ordem = LOTERIAS[loteria].digitos ? numeros : [...numeros].sort((a, b) => a - b);
      const complemento = Array.isArray(extra) ? [...extra].sort().join() : simplificar(extra || "");
      const chave = `${ordem.join()}+${complemento}`;
      if (vistos.has(chave)) return true;
      vistos.add(chave);
      return false;
    });
  }

  return { LOTERIAS, MESES, simplificar, possiveis, ler, repetidos };
})();

if (typeof module !== "undefined") module.exports = Jogos;
