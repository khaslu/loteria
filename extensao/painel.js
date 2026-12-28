// Painel no canto da página: recebe os jogos copiados e mostra o andamento.
(() => {
  const host = document.createElement("div");
  host.id = "loteria-painel";
  const raiz = host.attachShadow({ mode: "open" });
  raiz.innerHTML = `
    <style>
      :host { all: initial; position: fixed; right: 16px; bottom: 16px; z-index: 2147483647; }
      * { box-sizing: border-box; font: 14px/1.4 system-ui, sans-serif; }
      [hidden] { display: none !important; }
      section { width: 330px; max-height: 85vh; overflow: auto; padding: 14px; color: #1c2b25;
        background: #fff; border-radius: 12px; box-shadow: 0 4px 24px #0005; }
      header { display: flex; justify-content: space-between; align-items: center; }
      h2 { margin: 0; font-size: 16px; font-weight: 700; }
      label { display: block; margin-top: 10px; font-weight: 600; }
      select, textarea { width: 100%; margin-top: 4px; padding: 6px; color: inherit; background: #fff;
        border: 1px solid #8a9a93; border-radius: 6px; }
      textarea { height: 110px; font: 12px/1.4 monospace; white-space: pre; resize: vertical; }
      button { padding: 8px 12px; border: 1px solid #14734a; border-radius: 6px; color: #14734a;
        background: #fff; font-weight: 600; cursor: pointer; }
      button:disabled { opacity: .5; cursor: default; }
      button.principal { color: #fff; background: #14734a; }
      button.discreto { padding: 2px 8px; border-color: transparent; }
      .acoes { display: flex; gap: 8px; margin-top: 10px; }
      p { margin: 10px 0 0; white-space: pre-line; }
      .erro { color: #a61324; }
    </style>
    <button class="principal" id="abrir">Adicionar jogos</button>
    <section hidden aria-label="Adicionar jogos ao carrinho">
      <header><h2>Jogos no carrinho</h2>
        <button class="discreto" id="fechar" aria-label="Fechar">✕</button></header>
      <label>Jogos copiados<textarea id="texto" spellcheck="false"
        placeholder="No programa, clique em Copiar. Aqui, clique em Colar."></textarea></label>
      <label>Loteria<select id="loteria"><option value="">Escolha…</option></select></label>
      <p id="aviso" role="status"></p>
      <div class="acoes">
        <button id="colar">Colar</button>
        <button class="principal" id="adicionar" disabled>Adicionar ao carrinho</button>
        <button id="parar" hidden>Parar</button>
      </div>
    </section>`;
  const $ = (id) => raiz.getElementById(id);
  const secao = raiz.querySelector("section");
  const plural = (n) => (n === 1 ? "1 jogo" : `${n} jogos`);
  let jogos = [];
  let parar = false;

  for (const [nome, regras] of Object.entries(Jogos.LOTERIAS)) {
    $("loteria").add(new Option(regras.titulo, nome));
  }

  function avisar(texto, erro = false) {
    $("aviso").textContent = texto;
    $("aviso").classList.toggle("erro", erro);
  }

  function conferir() {
    jogos = [];
    $("adicionar").disabled = true;
    const texto = $("texto").value;
    if (!texto.trim()) return avisar("");
    if (Jogos.detectar(texto) === "loteria_federal") {
      return avisar("A Loteria Federal é vendida por bilhete, então não dá para adicionar o palpite.", true);
    }
    if (!$("loteria").value) return avisar("Escolha a loteria destes jogos.");
    const lido = Jogos.ler($("loteria").value, texto);
    if (lido.erros.length) {
      const resto = lido.erros.length > 3 ? `\n… e mais ${lido.erros.length - 3}.` : "";
      return avisar(lido.erros.slice(0, 3).join("\n") + resto, true);
    }
    if (!lido.jogos.length) return avisar("Nenhum jogo no texto.", true);
    jogos = lido.jogos;
    $("adicionar").disabled = false;
    avisar(`${plural(jogos.length)} da ${Jogos.LOTERIAS[$("loteria").value].titulo}.`);
  }

  function mudouTexto() {
    const loteria = Jogos.detectar($("texto").value);
    if (loteria) $("loteria").value = loteria in Jogos.LOTERIAS ? loteria : "";
    conferir();
  }

  function colar() {
    $("texto").focus();
    $("texto").select();
    // Com a permissão clipboardRead, funciona sem o Chrome perguntar nada.
    if (!document.execCommand("paste")) avisar("Não consegui colar. Use Ctrl+V no campo acima.", true);
  }

  function ocupado(sim) {
    for (const id of ["texto", "loteria", "colar", "adicionar", "fechar"]) $(id).disabled = sim;
    $("parar").hidden = !sim;
    $("adicionar").hidden = sim;
  }

  async function adicionar() {
    const loteria = $("loteria").value;
    const { titulo } = Jogos.LOTERIAS[loteria];
    const lista = jogos;
    let feitos = 0;
    let falha = null;
    parar = false;
    ocupado(true);
    try {
      avisar(`Abrindo a ${titulo}…`);
      const nome = await Caixa.abrir(loteria);
      for (const jogo of lista) {
        if (parar) break;
        avisar(`${nome}: adicionando o jogo ${feitos + 1} de ${lista.length}…`);
        await Caixa.adicionar(loteria, jogo);
        feitos += 1;
      }
    } catch (erro) {
      falha = erro;
    }
    ocupado(false);
    // Só ficam no campo os que faltam, para tentar de novo sem repetir jogo no carrinho.
    const faltam = lista.slice(feitos);
    $("texto").value = faltam.length ? [titulo, ...faltam.map((jogo) => jogo.linha)].join("\n") : "";
    conferir();
    if (falha) {
      avisar(`${plural(feitos)} no carrinho. Parei no seguinte: ${falha.message}\n`
        + "Confira o carrinho. Os que faltam continuam no campo acima.", true);
    } else if (faltam.length) {
      avisar(`Parado. ${plural(feitos)} no carrinho; faltam ${faltam.length}, que continuam no campo.`);
    } else {
      avisar(`Pronto: ${plural(feitos)} no carrinho. Confira antes de pagar.`);
    }
  }

  $("abrir").addEventListener("click", () => {
    secao.hidden = false;
    $("abrir").hidden = true;
    if (!$("texto").value) colar();
  });
  $("fechar").addEventListener("click", () => {
    secao.hidden = true;
    $("abrir").hidden = false;
  });
  $("texto").addEventListener("input", mudouTexto);
  $("loteria").addEventListener("change", conferir);
  $("colar").addEventListener("click", colar);
  $("adicionar").addEventListener("click", adicionar);
  $("parar").addEventListener("click", () => {
    parar = true;
    avisar("Parando…");
  });
  document.documentElement.append(host);
})();
