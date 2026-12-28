import os
import unittest
from unittest import mock

import algoritmos
import asloterias
import historico
from catalogo import LOTERIAS
from historico import Concurso
from tests.base import TesteIsolado, sortear_resultados

os.environ["QT_QPA_PLATFORM"] = "offscreen"  # não abre janela de verdade
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
except ImportError:
    raise unittest.SkipTest("PyQt6 não instalado") from None

import main

APP = QApplication.instance() or QApplication([])


class Tela(TesteIsolado):
    def setUp(self):
        super().setUp()
        # Roda as tarefas na hora, sem outra thread, e anota as mensagens de erro.
        self._trocar(main.Tarefa, "iniciar", main.Tarefa._rodar)
        self.erros = []
        self._trocar(main.Janela, "_erro", lambda _, erro: self.erros.append(str(erro)))
        self.alerta = mock.Mock()
        self._trocar(main.QMessageBox, "warning", self.alerta)
        self.confirmar = mock.Mock(return_value=True)
        self._trocar(main.Janela, "_confirmar", self.confirmar)

        self.mega = dict(enumerate(sortear_resultados(60, 6, 5), 1))
        self.site.resultados = self.mega
        self.janela = main.Janela()
        self.addCleanup(self.janela.deleteLater)

    def escolher(self, nome):
        self.janela.lista.setCurrentRow(list(LOTERIAS).index(nome))

    def gerar(self, quantidade):
        self.janela.quantidade.setValue(quantidade)
        self.janela.botao_gerar.click()

    def celulas(self, tabela):
        modelo = tabela.model()
        return [
            [modelo.data(modelo.index(i, j)) for j in range(modelo.columnCount())]
            for i in range(modelo.rowCount())
        ]

    def test_icone_existe(self):
        self.assertFalse(main.QIcon(str(main.ICONE)).pixmap(32).isNull())

    def test_lista_todas_as_loterias_pelo_titulo(self):
        itens = [self.janela.lista.item(i).text() for i in range(self.janela.lista.count())]
        self.assertEqual(itens, [regras.titulo for regras in LOTERIAS.values()])
        self.assertTrue(all(itens))
        self.assertEqual(set(main.CORES), set(LOTERIAS))

    def test_sem_jogos_os_botoes_ficam_desligados(self):
        for botao in (self.janela.botao_copiar, self.janela.botao_salvar, self.janela.botao_limpar):
            self.assertFalse(botao.isEnabled())
        self.assertTrue(self.janela.botao_gerar.isEnabled())
        self.assertIn("Nenhum resultado", self.janela.resumo.text())

    def test_gerar_mostra_os_jogos_guardados(self):
        self.gerar(12)
        concurso, jogos = historico.listar("mega_sena")
        self.assertEqual((concurso, len(jogos)), (6, 12))
        regras = LOTERIAS["mega_sena"]
        self.assertEqual(
            self.celulas(self.janela.tabela_jogos),
            [[str(i), regras.formatar(j), a] for i, (j, a, _) in enumerate(jogos, 1)],
        )
        self.assertIn("5 concursos no banco", self.janela.resumo.text())
        self.assertIn("12 para o concurso 6", self.janela.abas.tabText(0))
        self.assertTrue(self.janela.botao_gerar.isEnabled() and self.janela.botao_limpar.isEnabled())
        self.assertEqual(self.erros, [])

        self.gerar(3)
        novos = [i.row() for i in self.janela.tabela_jogos.selectionModel().selectedRows()]
        self.assertEqual(novos, [12, 13, 14])
        self.confirmar.assert_not_called()

    def test_pede_confirmacao_antes_de_apagar_jogos_de_concurso_que_saiu(self):
        self.gerar(2)
        antigos = historico.listar("mega_sena")
        self.mega[6] = (1, 2, 3, 4, 5, 6)

        self.confirmar.return_value = False
        self.gerar(3)
        self.confirmar.assert_called_once()
        self.assertEqual(historico.listar("mega_sena"), antigos)
        self.assertIn("concurso 6 já saiu", self.janela.aviso.text())

        self.confirmar.return_value = True
        self.gerar(3)
        concurso, jogos = historico.listar("mega_sena")
        self.assertEqual((concurso, len(jogos)), (7, 3))
        self.assertEqual(self.janela.aviso.text(), "")

    def test_sem_internet(self):
        self.site.fora_do_ar = True
        self.gerar(1)
        self.assertIn("Não foi possível baixar", self.erros[0])
        self.assertTrue(self.janela.botao_gerar.isEnabled())

        historico.guardar_resultados("mega_sena", {1: Concurso([(1, 2, 3, 4, 5, 6)], "2026-12-07")})
        self.gerar(1)
        self.assertEqual((len(self.erros), len(self.janela.jogos)), (1, 1))
        self.assertIn("Sem acesso ao site", self.janela.statusBar().currentMessage())

    def test_apagar_so_com_confirmacao(self):
        self.gerar(2)
        self.confirmar.return_value = False
        self.janela.botao_limpar.click()
        self.assertEqual(len(historico.listar("mega_sena")[1]), 2)
        self.confirmar.return_value = True
        self.janela.botao_limpar.click()
        self.assertEqual(historico.listar("mega_sena"), (None, []))
        self.assertEqual(self.celulas(self.janela.tabela_jogos), [])

    def test_copiar_selecionados_ou_todos(self):
        self.gerar(3)
        self.janela.botao_copiar.click()
        todos = APP.clipboard().text().splitlines()
        self.assertEqual(len(todos), 3)
        self.assertRegex(todos[0], r"^(\d\d-){5}\d\d$")
        self.janela.tabela_jogos.selectRow(1)
        self.janela.botao_copiar.click()
        self.assertEqual(APP.clipboard().text(), todos[1])

    def externas(self, texto, repetidas=None):
        """Adiciona as apostas do texto; `repetidas` é a resposta ao alerta."""
        dialogo = main.DialogoExternas(self.janela.regras)
        self.addCleanup(dialogo.deleteLater)
        dialogo.texto.setPlainText(texto)
        self.assertTrue(dialogo.adicionar.isEnabled(), dialogo.situacao.text())
        alerta = mock.Mock(return_value=repetidas)
        with mock.patch.object(self.janela, "_pedir_externas", return_value=dialogo.jogos), \
                mock.patch.object(self.janela, "_alertar_repetidas", alerta):
            self.janela.botao_externas.click()
        self.assertEqual(self.erros, [])
        return alerta

    def test_apostas_externas_entram_na_lista_e_na_copia(self):
        self.gerar(2)
        alerta = self.externas("56 55 31 15 13 03\n01,02,03,04,05,06")
        alerta.assert_not_called()
        self.assertEqual([linha[1:] for linha in self.celulas(self.janela.tabela_jogos)[2:]],
                         [["03 - 13 - 15 - 31 - 55 - 56", "externa"], ["01 - 02 - 03 - 04 - 05 - 06", "externa"]])
        self.janela.tabela_jogos.clearSelection()
        self.janela.botao_copiar.click()
        self.assertEqual(APP.clipboard().text().splitlines()[2:], ["03-13-15-31-55-56", "01-02-03-04-05-06"])

    def test_alerta_de_aposta_repetida(self):
        self.gerar(1)
        gerada = self.janela.jogos[0][0]
        invertida = "-".join(map(str, reversed(gerada)))
        texto = f"{invertida}\n01-02-03-04-05-06\n06-05-04-03-02-01"

        alerta = self.externas(texto, repetidas=None)
        repetidas, tem_novas = alerta.call_args.args
        self.assertEqual([jogo for jogo, *_ in repetidas], [gerada, (1, 2, 3, 4, 5, 6)])
        self.assertTrue(tem_novas)
        self.assertEqual(len(self.janela.jogos), 1)

        self.externas(texto, repetidas="novas")
        self.assertEqual([jogo for jogo, *_ in self.janela.jogos], [gerada, (1, 2, 3, 4, 5, 6)])

        self.externas(invertida, repetidas="todas")
        self.assertEqual(len(self.janela.jogos), 3)
        self.janela.tabela_jogos.clearSelection()
        self.janela.botao_copiar.click()
        self.assertIn("1 aposta repetida", self.janela.statusBar().currentMessage())

    def test_apostas_externas_sem_jogos_antes(self):
        self.externas("01-02-03-04-05-06")
        self.assertEqual(historico.listar("mega_sena"), (6, [((1, 2, 3, 4, 5, 6), "externa", "")]))

    def test_dialogo_de_externas_mostra_o_erro(self):
        dialogo = main.DialogoExternas(LOTERIAS["mega_sena"])
        self.addCleanup(dialogo.deleteLater)
        self.assertFalse(dialogo.adicionar.isEnabled())
        dialogo.texto.setPlainText("01-02-03-04-05-06\n01-02-03")
        self.assertFalse(dialogo.adicionar.isEnabled())
        self.assertIn("Linha 2: tem 3 número(s)", dialogo.situacao.text())

    def test_salvar(self):
        self.gerar(2)
        arquivo = self.pasta / "jogos.txt"
        with mock.patch.object(main.QFileDialog, "getSaveFileName", return_value=(str(arquivo), "")):
            self.janela.botao_salvar.click()
        salvos = arquivo.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(salvos), 2)
        self.assertRegex(salvos[0], r"^(\d\d-){5}\d\d$")

    def test_texto_exportado_mantem_o_complemento(self):
        def texto(nome, jogo, extra=""):
            return list(main.linhas_simples(LOTERIAS[nome], [(jogo, "primos", extra)]))

        self.assertEqual(texto("mais_milionaria", (1, 2, 3, 4, 5, 50), "trevos: 2 e 5"),
                         ["01-02-03-04-05-50 + trevos: 2 e 5"])
        self.assertEqual(texto("super_sete", (0, 9, 3, 3, 7, 1, 5)), ["0-9-3-3-7-1-5"])
        self.assertEqual(texto("loteria_federal", (0, 1, 2, 3, 4)), ["01234"])

    def test_atualizar_todas_informa_as_falhas(self):
        def atualizar(regras):
            erro = OSError("fora do ar") if regras.nome == "quina" else None
            return {}, 1, erro

        with mock.patch.object(asloterias, "atualizar", atualizar):
            self.janela.botao_atualizar.click()
        self.assertEqual(self.alerta.call_args.args[2].splitlines()[2:], ["Quina: fora do ar"])
        self.assertIn("10 concursos novos", self.janela.statusBar().currentMessage())

    def test_resultados_do_mais_novo_ao_mais_antigo(self):
        historico.guardar_resultados("dupla_sena", {
            1: Concurso([(1, 2, 3, 4, 5, 6), None], "2026-12-04"),
            2: Concurso([(7, 8, 9, 10, 11, 12)] * 2, "2026-12-07"),
        })
        self.escolher("dupla_sena")
        self.assertEqual(self.celulas(self.janela.tabela_resultados), [
            ["2", "07/12/2026", "1", "07 - 08 - 09 - 10 - 11 - 12", ""],
            ["2", "07/12/2026", "2", "07 - 08 - 09 - 10 - 11 - 12", ""],
            ["1", "04/12/2026", "1", "01 - 02 - 03 - 04 - 05 - 06", ""],
            ["1", "04/12/2026", "2", "(erro no site)", ""],
        ])

    def test_lotomania_em_duas_linhas_e_complemento(self):
        for nome, jogo, extra in (
            ("lotomania", tuple(range(51, 101)), ""),
            ("dia_de_sorte", (1, 2, 3, 4, 5, 6, 7), "mês: Maio"),
        ):
            with historico.jogos_do_concurso(nome, 1) as (_, novos):
                novos.append((jogo, "casais", extra))
        self.escolher("lotomania")
        [[_, numeros, _]] = self.celulas(self.janela.tabela_jogos)
        self.assertEqual([len(linha.split(" - ")) for linha in numeros.split("\n")], [25, 25])
        self.escolher("dia_de_sorte")
        [linha] = self.celulas(self.janela.tabela_jogos)
        self.assertEqual(linha[2:], ["mês: Maio", "casais"])

    def marcar_so(self, *nomes):
        for nome, caixa in self.janela.opcoes.items():
            caixa.setChecked(nome in nomes)

    def usados(self):
        return {algoritmo for _, algoritmo, _ in self.janela.jogos}

    def test_todos_os_algoritmos_vem_marcados(self):
        self.assertEqual(self.janela.escolhidos, list(algoritmos.ALGORITMOS))
        self.assertEqual(self.janela.todos.checkState(), Qt.CheckState.Checked)
        self.gerar(5)  # mesmo em quantidades pequenas, usa os marcados
        self.assertEqual(len(self.usados()), 5)

    def test_gera_so_com_os_marcados(self):
        self.marcar_so("primos", "casais")
        self.assertEqual(self.janela.todos.checkState(), Qt.CheckState.PartiallyChecked)
        self.gerar(12)
        self.assertEqual(self.usados(), {"primos", "casais"})
        self.assertEqual(self.janela.escolhidos, ["casais", "primos"])  # continua após gerar

    def test_selecionar_todos(self):
        self.marcar_so("primos")
        self.janela.todos.click()
        self.assertEqual(len(self.janela.escolhidos), 13)
        self.assertTrue(self.janela.botao_gerar.isEnabled())
        self.janela.todos.click()
        self.assertEqual(self.janela.escolhidos, [])
        self.assertEqual(self.janela.todos.checkState(), Qt.CheckState.Unchecked)
        self.assertFalse(self.janela.botao_gerar.isEnabled())
        self.assertIn("pelo menos um", self.janela.dica.text())
        self.janela.todos.click()
        self.assertEqual(len(self.janela.escolhidos), 13)

    def test_trocar_de_loteria_mantem_a_selecao_e_mostra_so_os_que_servem(self):
        self.janela.opcoes["primos"].setChecked(False)
        self.janela.opcoes["casais"].setChecked(False)
        self.escolher("lotofacil")
        self.assertNotIn("primos", self.janela.opcoes)
        self.assertFalse(self.janela.opcoes["casais"].isChecked())
        self.escolher("super_sete")
        self.assertTrue(self.janela.opcoes["espelho"].isChecked())
        self.assertFalse(self.janela.opcoes["primos"].isChecked())
        self.escolher("mega_sena")
        self.assertEqual(len(self.janela.escolhidos), 11)

    def test_cada_algoritmo_tem_sua_explicacao(self):
        textos = algoritmos.Loteria(60, 6, []).descricoes()
        self.assertEqual(list(self.janela.ajudas), list(textos))
        with mock.patch.object(main.QMessageBox, "information") as ajuda:
            for nome, botao in self.janela.ajudas.items():
                botao.click()
                self.assertIn(textos[nome], ajuda.call_args.args[2])
