// Preenche o volante do Loterias Online e coloca cada jogo no carrinho, usando os mesmos
// botões que a pessoa usaria. Nunca clica em pagamento nem responde a perguntas do site.
// Se o site mudar, é aqui que se ajusta.
const Caixa = (() => {
  const ROTAS = {
    mega_sena: "mega-sena",
    quina: "quina",
    lotofacil: "lotofacil",
    dia_de_sorte: "dia-de-sorte",
    lotomania: "lotomania",
    dupla_sena: "dupla-sena",
    timemania: "timemania",
    super_sete: "super-sete",
    mais_milionaria: "mais-milionaria",
  };
  const ESPERA = 20000; // ms
  const COLUNAS_SUPER_SETE = 7;
  // Fechar uma propaganda e pular a apresentação da +Milionária.
  const FECHAR_PROPAGANDA = ".btn-fechar-notificacao, .btnPularApresentacao";

  const todos = (seletor) => [...document.querySelectorAll(seletor)];
  const visivel = (elemento) => elemento.getClientRects().length > 0;
  const texto = (elemento) => elemento.textContent.replace(/\s+/g, " ").trim();
  const dormir = (ms) => new Promise((pronto) => { setTimeout(pronto, ms); });

  // Espera condicao() devolver algo verdadeiro e devolve esse valor.
  async function esperar(condicao, mensagem) {
    const fim = Date.now() + ESPERA;
    for (;;) {
      const valor = condicao();
      if (valor) return valor;
      if (Date.now() > fim) throw new Error(mensagem);
      await dormir(50);
    }
  }

  const botao = (id) => document.getElementById(id);
  const marcados = () => todos(".selected").filter((casa) => /^(n|trevo)\d+$/.test(casa.id));
  const carregando = () => todos(".spinner-loading").some(visivel);
  const noCarrinho = () => Number.parseInt(texto(botao("carrinho")), 10) || 0;

  // Aviso do site que impede de continuar, como "Sua aposta está incompleta".
  function avisoDoSite() {
    const aviso = todos(".modal").find((m) => visivel(m) && !m.querySelector(FECHAR_PROPAGANDA));
    if (!aviso) return null;
    return texto(aviso.querySelector(".modal-body") || aviso) || "aviso sem texto";
  }

  function conferirAviso() {
    const aviso = avisoDoSite();
    if (aviso) throw new Error(`o site avisou: "${aviso}"`);
  }

  // As propagandas que o site mostra ao trocar de página deixam a tela escura se não forem fechadas.
  async function fecharPropaganda() {
    for (let i = 0; i < 5; i += 1) {
      const fechar = todos(FECHAR_PROPAGANDA).find(visivel);
      if (!fechar) return;
      fechar.click();
      await dormir(500);
    }
  }

  // Abre a página da loteria e devolve o nome que está no menu. Perto dos concursos especiais,
  // o menu troca a loteria comum pela especial: a Mega-Sena vira a Mega da Virada.
  async function abrir(loteria) {
    conferirAviso();
    const rota = `#/${ROTAS[loteria]}`;
    const link = await esperar(
      () => document.querySelector(`a[href="${rota}"]`) || document.querySelector(`a[href="${rota}/especial"]`),
      "não achei esta loteria no menu do site",
    );
    const destino = link.getAttribute("href");
    await fecharPropaganda();
    // Passar pelo início zera a quantidade de números e a teimosinha escolhidas antes.
    window.location.hash = "#/home";
    await esperar(() => !botao("colocarnocarrinho"), "o site não saiu da página atual");
    await dormir(500);
    await fecharPropaganda();
    window.location.hash = destino;
    await esperar(
      () => window.location.hash === destino && botao("colocarnocarrinho")
        && (botao("n01") || botao("n1")) && !carregando(),
      "o volante não abriu. As apostas podem estar encerradas",
    );
    await dormir(1000);
    await fecharPropaganda();
    return texto(link);
  }

  async function limpar() {
    if (!marcados().length) return;
    botao("limparvolante").click();
    await esperar(() => !marcados().length, "não consegui limpar o volante");
  }

  // Na Super Sete, os ids seguem linha por linha: n1 a n7 são o 0 de cada coluna, n8 a n14 o 1…
  function casas(loteria, jogo) {
    const ids = loteria === "super_sete"
      ? jogo.numeros.map((digito, coluna) => `n${digito * COLUNAS_SUPER_SETE + coluna + 1}`)
      : jogo.numeros.map((n) => {
        const comZero = `n${String(n).padStart(2, "0")}`;
        return botao(comZero) ? comZero : `n${n}`;
      });
    return loteria === "mais_milionaria" ? [...ids, ...jogo.extra.map((t) => `trevo${t}`)] : ids;
  }

  // "MARINGÁ SAF/PR" e "MARINGA/PR" são o mesmo time.
  const nomeDoTime = (nome) => Jogos.simplificar(nome.replace(/\b(SAF|FC)\b/gi, ""));

  // Marca o mês ou o time, que ficam em uma lista de <li>.
  async function marcarComplemento(loteria, valor) {
    let itens;
    if (loteria === "dia_de_sorte") {
      itens = todos('li[ng-click*="configurarMes"]')
        .filter((li) => Jogos.simplificar(texto(li)).endsWith(Jogos.simplificar(valor)));
    } else {
      itens = todos('[ng-click*="configurarTime"]').map((alvo) => alvo.closest("li"))
        .filter((li) => nomeDoTime(texto(li)) === nomeDoTime(valor));
    }
    if (itens.length !== 1) throw new Error(`não achei "${valor}" na lista do site`);
    const [item] = itens;
    // Clica mesmo se já parecer marcado: o destaque de antes continua na tela, mas o site o esquece.
    (item.querySelector("[ng-click]") || item).click();
    await esperar(() => item.classList.contains("active"), `não consegui marcar "${valor}"`);
  }

  async function adicionar(loteria, jogo) {
    conferirAviso();
    await limpar();
    const ids = casas(loteria, jogo);
    for (const id of ids) {
      const casa = botao(id);
      if (!casa) throw new Error("um número do jogo não existe no volante");
      casa.click();
    }
    await esperar(() => {
      conferirAviso();
      const atuais = marcados().map((casa) => casa.id);
      return atuais.length === ids.length && ids.every((id) => atuais.includes(id));
    }, "os números marcados no volante não batem com o jogo");
    if (loteria === "dia_de_sorte" || loteria === "timemania") await marcarComplemento(loteria, jogo.extra);

    const antes = noCarrinho();
    botao("colocarnocarrinho").click();
    await esperar(() => {
      conferirAviso();
      return noCarrinho() > antes;
    }, "o site não confirmou. Veja se este jogo entrou no carrinho antes de tentar de novo");
    await esperar(() => !carregando() && !marcados().length, "o volante não ficou livre para o próximo jogo");
  }

  return { abrir, adicionar };
})();
