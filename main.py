#!/usr/bin/env python3
"""Tela do gerador de jogos de loteria."""
import sys
import threading
from pathlib import Path

try:
    from PyQt6.QtCore import (
        QAbstractTableModel, QItemSelection, QItemSelectionModel, QObject, Qt, QTimer,
        pyqtSignal,
    )
    from PyQt6.QtGui import QColor, QIcon, QKeySequence, QPixmap, QShortcut
    from PyQt6.QtWidgets import (
        QApplication, QCheckBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QListWidget,
        QListWidgetItem, QMainWindow, QMessageBox, QProgressBar, QPushButton, QSpinBox,
        QTableView, QTabWidget, QToolButton, QVBoxLayout, QWidget,
    )
except ImportError:
    sys.exit("Erro: a tela precisa do PyQt6. Instale com:\n"
             "  pip install -r requirements.txt\n"
             "ou, no Debian e no Ubuntu:\n"
             "  sudo apt install python3-pyqt6")

import algoritmos
import asloterias
import historico
from catalogo import LOTERIAS
from cli import MAX_JOGOS, linhas

CORES = {
    "mega_sena": "#209869", "quina": "#4b2a9b", "lotofacil": "#930089",
    "dia_de_sorte": "#cb852b", "lotomania": "#f78100", "dupla_sena": "#a61324",
    "timemania": "#e8c500", "loteria_federal": "#1d5fb4", "super_sete": "#a8cf45",
    "mais_milionaria": "#5566a8",
}
ALGORITMOS_POR_LINHA = 5
ICONE = Path(__file__).resolve().parent / "packaging" / "icone.png"
NUMEROS_POR_LINHA = 25  # quebra os jogos da Lotomania em duas linhas


def formatar(regras, jogo):
    """Números do jogo para a tabela, quebrados em linhas se forem muitos."""
    partes = (jogo[i:i + NUMEROS_POR_LINHA] for i in range(0, len(jogo), NUMEROS_POR_LINHA))
    return "\n".join(regras.formatar(parte) for parte in partes)


def data_br(data):
    return "/".join(reversed(data.split("-")))


def plural(quantidade, singular, no_plural):
    return f"{quantidade} {singular if quantidade == 1 else no_plural}"


class Tabela(QAbstractTableModel):
    """Linhas de texto, somente para leitura."""

    def __init__(self, titulos, linhas):
        super().__init__()
        self.titulos, self.linhas = titulos, linhas

    def rowCount(self, _pai=None):
        return len(self.linhas)

    def columnCount(self, _pai=None):
        return len(self.titulos)

    def data(self, indice, papel=Qt.ItemDataRole.DisplayRole):
        if papel == Qt.ItemDataRole.DisplayRole:
            return str(self.linhas[indice.row()][indice.column()])
        return None

    def headerData(self, secao, orientacao, papel=Qt.ItemDataRole.DisplayRole):
        if papel == Qt.ItemDataRole.DisplayRole and orientacao == Qt.Orientation.Horizontal:
            return self.titulos[secao]
        if papel == Qt.ItemDataRole.TextAlignmentRole:
            return Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        return None


class Tarefa(QObject):
    """Roda uma função fora da tela, para ela não travar durante os downloads."""

    progresso = pyqtSignal(str)
    terminou = pyqtSignal(object, object)  # resultado, erro

    def iniciar(self, funcao):
        threading.Thread(target=self._rodar, args=(funcao,), daemon=True).start()

    def _rodar(self, funcao):
        resultado = erro = None
        try:
            resultado = funcao(self.progresso.emit)
        except Exception as excecao:  # qualquer erro precisa liberar os botões da tela
            erro = excecao
        try:
            self.terminou.emit(resultado, erro)
        except RuntimeError:
            pass  # a janela foi fechada antes de terminar


class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gerador de jogos de loteria")
        self.resize(1080, 680)
        self.tarefa = None
        self.concurso, self.jogos = None, []

        self.lista = QListWidget()
        self.lista.setFixedWidth(190)
        self.lista.setSpacing(2)
        for nome, regras in LOTERIAS.items():
            cor = QPixmap(14, 14)
            cor.fill(QColor(CORES.get(nome, "#888888")))
            item = QListWidgetItem(QIcon(cor), regras.titulo or nome)
            item.setData(Qt.ItemDataRole.UserRole, nome)
            self.lista.addItem(item)
        self.botao_atualizar = QPushButton("Atualizar resultados")
        self.botao_atualizar.setToolTip("Busca os resultados de todas as loterias, sem mexer nos jogos")

        self.faixa = QLabel()
        self.faixa.setFixedWidth(8)
        self.titulo = QLabel()
        self.titulo.setStyleSheet("font-size: 20pt; font-weight: bold")
        self.resumo = QLabel()
        self.aviso = QLabel()
        self.aviso.setWordWrap(True)
        self.quantidade = QSpinBox()
        self.quantidade.setRange(1, MAX_JOGOS)
        self.quantidade.setValue(algoritmos.QUANTIDADE_GRANDE)
        self.grupo_algoritmos = QGroupBox("Algoritmos (os jogos são divididos entre os marcados)")
        self.grade = QGridLayout(self.grupo_algoritmos)
        self.todos = QCheckBox("Selecionar todos")
        self.grade.addWidget(self.todos, 0, 0)
        self.opcoes = {}  # {algoritmo: caixa de seleção}
        self.ajudas = {}  # {algoritmo: botão "?"}
        self.desmarcados = set()  # vale para todas as loterias
        self.loteria_das_opcoes = None
        self.botao_gerar = QPushButton("Gerar jogos")
        self.botao_gerar.setDefault(True)
        self.dica = QLabel()
        self.botao_copiar = QPushButton("Copiar")
        self.botao_copiar.setToolTip("Copia os jogos selecionados ou, sem seleção, todos")
        self.botao_salvar = QPushButton("Salvar…")
        self.botao_limpar = QPushButton("Apagar jogos…")
        self.tabela_jogos = self._criar_tabela()
        self.tabela_resultados = self._criar_tabela()
        self.abas = QTabWidget()
        self.progresso = QProgressBar()
        self.progresso.setRange(0, 0)
        self.progresso.setFixedWidth(160)
        self.progresso.hide()
        self.statusBar().addPermanentWidget(self.progresso)
        self._montar()

        self.lista.currentItemChanged.connect(lambda *_: self.mostrar())
        self.todos.clicked.connect(lambda: self.marcar_todos())
        self.botao_atualizar.clicked.connect(lambda: self.atualizar())
        self.botao_gerar.clicked.connect(lambda: self.gerar())
        self.botao_copiar.clicked.connect(lambda: self.copiar())
        self.botao_salvar.clicked.connect(lambda: self.salvar())
        self.botao_limpar.clicked.connect(lambda: self.limpar())
        atalho = QShortcut(QKeySequence.StandardKey.Copy, self.tabela_jogos)
        atalho.setContext(Qt.ShortcutContext.WidgetShortcut)
        atalho.activated.connect(self.copiar)
        self.lista.setCurrentRow(0)

    @staticmethod
    def _criar_tabela():
        tabela = QTableView()
        tabela.setAlternatingRowColors(True)
        tabela.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        tabela.verticalHeader().hide()
        tabela.horizontalHeader().setStretchLastSection(True)
        tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        return tabela

    def _montar(self):
        esquerda = QVBoxLayout()
        esquerda.addWidget(self.lista)
        esquerda.addWidget(self.botao_atualizar)

        acoes = QHBoxLayout()
        acoes.addWidget(QLabel("Quantidade:"))
        acoes.addWidget(self.quantidade)
        acoes.addWidget(self.botao_gerar)
        acoes.addSpacing(12)
        acoes.addWidget(self.dica, 1)

        aba_jogos = QWidget()
        jogos = QVBoxLayout(aba_jogos)
        jogos.addWidget(self.tabela_jogos)
        botoes = QHBoxLayout()
        botoes.addWidget(self.botao_copiar)
        botoes.addWidget(self.botao_salvar)
        botoes.addStretch()
        botoes.addWidget(self.botao_limpar)
        jogos.addLayout(botoes)
        self.abas.addTab(aba_jogos, "Meus jogos")
        self.abas.addTab(self.tabela_resultados, "Resultados")

        direita = QVBoxLayout()
        topo = QHBoxLayout()
        topo.addWidget(self.faixa)
        topo.addWidget(self.titulo, 1)
        direita.addLayout(topo)
        direita.addWidget(self.resumo)
        direita.addLayout(acoes)
        direita.addWidget(self.grupo_algoritmos)
        direita.addWidget(self.aviso)
        direita.addWidget(self.abas, 1)

        centro = QWidget()
        tudo = QHBoxLayout(centro)
        tudo.addLayout(esquerda)
        tudo.addLayout(direita, 1)
        self.setCentralWidget(centro)

    @property
    def regras(self):
        return LOTERIAS[self.lista.currentItem().data(Qt.ItemDataRole.UserRole)]

    def mostrar(self):
        """Mostra os jogos e os resultados guardados da loteria escolhida."""
        regras = self.regras
        try:
            resultados = historico.ler_resultados(regras.nome)
            self.concurso, self.jogos = historico.listar(regras.nome)
        except RuntimeError as erro:
            resultados, self.concurso, self.jogos = {}, None, []
            self._erro(erro)

        cor = CORES.get(regras.nome, "#888888")
        self.titulo.setText(regras.titulo or regras.nome)
        self.faixa.setStyleSheet(f"background-color: {cor}")
        if resultados:
            ultimo = max(resultados)
            self.resumo.setText(
                f"Último resultado: concurso {ultimo}, {data_br(resultados[ultimo].data)}"
                f"  ·  {plural(len(resultados), 'concurso', 'concursos')} no banco"
            )
        else:
            self.resumo.setText("Nenhum resultado no banco ainda. Eles são baixados ao gerar jogos.")
        saiu = bool(self.jogos) and self.concurso in resultados
        self.aviso.setText(
            f"⚠ O resultado do concurso {self.concurso} já saiu. Confira seus jogos antes de "
            "gerar novos, porque estes serão apagados." if saiu else ""
        )
        self.aviso.setVisible(saiu)
        self._criar_opcoes(regras)
        self._preencher_jogos(regras)
        self._preencher_resultados(regras, resultados)
        self._liberar_botoes()

    def _criar_opcoes(self, regras):
        """Cria uma caixa e um "?" para cada algoritmo que serve para a loteria."""
        if self.loteria_das_opcoes == regras.nome:
            return
        self.loteria_das_opcoes = regras.nome
        for widget in (*self.opcoes.values(), *self.ajudas.values()):
            self.grade.removeWidget(widget)
            widget.hide()
            widget.deleteLater()
        self.opcoes, self.ajudas = {}, {}

        explicacoes = algoritmos.explicacoes(asloterias.criar_loteria(regras))
        for i, (nome, explicacao) in enumerate(explicacoes.items()):
            caixa = QCheckBox(nome.capitalize())
            caixa.setToolTip(explicacao)
            caixa.setChecked(nome not in self.desmarcados)
            caixa.toggled.connect(lambda marcado, nome=nome: self._marcar(nome, marcado))
            ajuda = QToolButton()
            ajuda.setText("?")
            ajuda.setAutoRaise(True)
            ajuda.setToolTip(explicacao)
            ajuda.setAccessibleName(f"Explicar {nome}")
            ajuda.clicked.connect(
                lambda _=False, nome=nome, explicacao=explicacao: self.explicar(nome, explicacao)
            )
            linha, coluna = divmod(i, ALGORITMOS_POR_LINHA)
            self.grade.addWidget(caixa, linha + 1, coluna * 2)
            self.grade.addWidget(
                ajuda, linha + 1, coluna * 2 + 1, alignment=Qt.AlignmentFlag.AlignLeft
            )
            self.opcoes[nome], self.ajudas[nome] = caixa, ajuda
        for coluna in range(ALGORITMOS_POR_LINHA):
            self.grade.setColumnStretch(coluna * 2 + 1, 1)  # mantém o "?" junto da caixa

    @property
    def escolhidos(self):
        return [nome for nome, caixa in self.opcoes.items() if caixa.isChecked()]

    def _marcar(self, nome, marcado):
        if marcado:
            self.desmarcados.discard(nome)
        else:
            self.desmarcados.add(nome)
        self._liberar_botoes()

    def marcar_todos(self):
        """Marca todos ou, se já estiverem todos marcados, desmarca."""
        marcar = len(self.escolhidos) < len(self.opcoes)
        for caixa in self.opcoes.values():
            caixa.setChecked(marcar)
        self._liberar_botoes()

    def explicar(self, nome, explicacao):
        titulo = nome.capitalize()
        QMessageBox.information(
            self,
            f"{titulo} – {self.regras.titulo}",
            f"<h3>{titulo}</h3><p>{explicacao}</p>"
            "<p><i>Nenhum algoritmo aumenta a chance de ganhar: é só uma brincadeira.</i></p>",
        )

    def _preencher(self, tabela, titulos, linhas_da_tabela, linhas_de_texto):
        tabela.setModel(Tabela(titulos, linhas_da_tabela))
        altura = tabela.fontMetrics().lineSpacing() * linhas_de_texto + 10
        tabela.verticalHeader().setDefaultSectionSize(altura)

    def _preencher_jogos(self, regras):
        dados = [
            (i, formatar(regras, jogo), *([extra] if regras.extra else []), algoritmo)
            for i, (jogo, algoritmo, extra) in enumerate(self.jogos, 1)
        ]
        titulos = ["Jogo", "Números", *(["Complemento"] if regras.extra else []), "Algoritmo"]
        altura = -(-regras.por_jogo // NUMEROS_POR_LINHA)
        self._preencher(self.tabela_jogos, titulos, dados, altura)
        nome = "Meus jogos"
        if self.jogos:
            nome += f" ({len(self.jogos)} para o concurso {self.concurso})"
        self.abas.setTabText(0, nome)

    def _preencher_resultados(self, regras, resultados):
        varios = regras.sorteios > 1
        dados = [
            (
                concurso,
                data_br(resultados[concurso].data),
                *([i] if varios else []),
                formatar(regras, numeros) if numeros else "(erro no site)",
                resultados[concurso].extra,
            )
            for concurso in sorted(resultados, reverse=True)
            for i, numeros in enumerate(resultados[concurso].sorteios, 1)
        ]
        posicao = ["Prêmio" if regras.digitos else "Sorteio"] if varios else []
        titulos = ["Concurso", "Data", *posicao, "Números", ""]
        if any(linha[-1] for linha in dados):
            titulos[-1] = "Complemento"
        self._preencher(self.tabela_resultados, titulos, dados, 1)

    def _liberar_botoes(self):
        livre = self.tarefa is None
        for widget in (self.quantidade, self.grupo_algoritmos, self.botao_atualizar, self.lista):
            widget.setEnabled(livre)
        marcados = len(self.escolhidos)
        self.botao_gerar.setEnabled(livre and marcados > 0)
        self.dica.setText("" if marcados else "Marque pelo menos um algoritmo.")
        if marcados == len(self.opcoes):
            self.todos.setCheckState(Qt.CheckState.Checked)
        elif marcados:
            self.todos.setCheckState(Qt.CheckState.PartiallyChecked)
        else:
            self.todos.setCheckState(Qt.CheckState.Unchecked)
        for botao in (self.botao_copiar, self.botao_salvar, self.botao_limpar):
            botao.setEnabled(livre and bool(self.jogos))
        self.progresso.setVisible(not livre)

    def _executar(self, mensagem, funcao, ao_terminar):
        """Roda funcao(progresso) em segundo plano e depois ao_terminar(resultado) na tela."""
        def terminou(resultado, erro):
            self.tarefa = None
            self.statusBar().clearMessage()
            self.mostrar()
            if erro:
                self._erro(erro)
            else:
                ao_terminar(resultado)

        self.tarefa = Tarefa()
        self.tarefa.progresso.connect(self.statusBar().showMessage)
        self.tarefa.terminou.connect(terminou)
        self.statusBar().showMessage(mensagem)
        self._liberar_botoes()
        self.tarefa.iniciar(funcao)

    def _erro(self, erro):
        QMessageBox.critical(self, "Erro", str(erro))

    def _confirmar(self, pergunta, botao):
        caixa = QMessageBox(QMessageBox.Icon.Warning, "Confirmar", pergunta, parent=self)
        sim = caixa.addButton(botao, QMessageBox.ButtonRole.DestructiveRole)
        nao = caixa.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        caixa.setDefaultButton(nao)
        caixa.exec()
        return caixa.clickedButton() is sim

    def atualizar(self):
        def buscar(progresso):
            novos, falhas = 0, []
            for i, regras in enumerate(LOTERIAS.values(), 1):
                progresso(f"Atualizando {regras.titulo} ({i} de {len(LOTERIAS)})…")
                _, quantos, erro = asloterias.atualizar(regras)
                novos += quantos
                if erro:
                    falhas.append(f"{regras.titulo}: {erro}")
            return novos, falhas

        def pronto(resultado):
            novos, falhas = resultado
            self.statusBar().showMessage(f"{plural(novos, 'concurso novo', 'concursos novos')}.")
            if falhas:
                QMessageBox.warning(
                    self, "Atualização incompleta", "Não foi possível atualizar:\n\n" + "\n".join(falhas)
                )

        self._executar("Atualizando…", buscar, pronto)

    def gerar(self):
        """Atualiza os resultados e gera os jogos, confirmando antes se algum for ser apagado."""
        regras, quantidade = self.regras, self.quantidade.value()
        escolhidos = self.escolhidos

        def buscar(_progresso):
            resultados, _, erro = asloterias.atualizar(regras)
            if not resultados:
                raise RuntimeError(f"Não foi possível baixar os resultados: {erro}")
            return resultados, erro

        def com_resultados(resposta):
            resultados, erro = resposta
            if self.jogos and self.concurso <= max(resultados) and not self._confirmar(
                f"O resultado do concurso {self.concurso} já saiu. Gerar novos jogos apaga "
                f"{plural(len(self.jogos), 'jogo guardado', 'jogos guardados')} dele.",
                "Apagar e gerar",
            ):
                return
            self._executar(
                "Gerando jogos…",
                lambda _progresso: asloterias.gerar(regras, quantidade, resultados, escolhidos),
                lambda novos: pronto(novos, erro),
            )

        def pronto(novos, erro):
            mensagem = f"{plural(len(novos), 'jogo gerado', 'jogos gerados')}."
            if erro:
                mensagem += " Sem acesso ao site: usei os resultados já guardados."
            self.statusBar().showMessage(mensagem)
            self.abas.setCurrentIndex(0)
            primeiro = len(self.jogos) - len(novos)
            if primeiro:  # destaca os novos, que ficam depois dos que já existiam
                self._selecionar(primeiro, len(self.jogos) - 1)

        self._executar("Buscando resultados…", buscar, com_resultados)

    def _selecionar(self, primeira, ultima):
        modelo = self.tabela_jogos.model()
        faixa = QItemSelection(
            modelo.index(primeira, 0), modelo.index(ultima, modelo.columnCount() - 1)
        )
        self.tabela_jogos.selectionModel().select(
            faixa, QItemSelectionModel.SelectionFlag.ClearAndSelect
        )
        self.tabela_jogos.doItemsLayout()  # a tabela acabou de ser preenchida
        self.tabela_jogos.scrollTo(
            modelo.index(primeira, 0), QTableView.ScrollHint.PositionAtTop
        )

    def copiar(self):
        texto = list(linhas(self.regras.nome, self.jogos))
        selecao = sorted(i.row() for i in self.tabela_jogos.selectionModel().selectedRows())
        texto = [texto[i] for i in selecao] or texto
        # A extensão do Chrome usa o título para saber de qual loteria são os jogos.
        QApplication.clipboard().setText("\n".join([self.regras.titulo, *texto]))
        self.statusBar().showMessage(f"{plural(len(texto), 'jogo copiado', 'jogos copiados')}.")

    def salvar(self):
        sugestao = Path.home() / f"{self.regras.nome}_{self.concurso}.txt"
        arquivo, _ = QFileDialog.getSaveFileName(
            self, "Salvar jogos", str(sugestao), "Texto (*.txt)"
        )
        if not arquivo:
            return
        try:
            texto = "\n".join(linhas(self.regras.nome, self.jogos)) + "\n"
            Path(arquivo).write_text(texto, encoding="utf-8")
        except OSError as erro:
            self._erro(erro)
        else:
            self.statusBar().showMessage(f"Jogos salvos em {arquivo}")

    def limpar(self):
        quantos = plural(len(self.jogos), "jogo guardado", "jogos guardados")
        if not self._confirmar(
            f"Apagar {quantos} da {self.regras.titulo}? Não dá para desfazer.", "Apagar"
        ):
            return
        try:
            historico.limpar(self.regras.nome)
        except RuntimeError as erro:
            self._erro(erro)
        self.mostrar()


def main():
    app = QApplication(sys.argv)
    app.setDesktopFileName("loteria")  # no Wayland, liga a janela ao atalho loteria.desktop
    app.setWindowIcon(QIcon(str(ICONE)))
    janela = Janela()
    janela.show()
    if "--testar" in sys.argv:  # usado no CI: confere se o pacote abre e fecha em seguida
        asloterias.certificados()
        if app.windowIcon().pixmap(32).isNull():
            sys.exit("Erro: o ícone não está no pacote.")
        QTimer.singleShot(0, app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
