// O botão da extensão só abre o site: o painel aparece dentro da página.
chrome.action.onClicked.addListener(() => {
  chrome.tabs.create({ url: "https://www.loteriasonline.caixa.gov.br/silce-web/" });
});
