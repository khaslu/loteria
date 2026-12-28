import unittest

import externas
from catalogo import LOTERIAS


class Externas(unittest.TestCase):
    def ler(self, nome, texto):
        jogos, erros = externas.ler(LOTERIAS[nome], texto)
        self.assertEqual(erros, [])
        return [(jogo, extra) for jogo, _, extra in jogos]

    def test_o_exemplo_de_cada_loteria_e_valido(self):
        for nome, regras in LOTERIAS.items():
            with self.subTest(nome):
                self.assertEqual(len(self.ler(nome, externas.exemplo(regras))), 1)

    def test_formatos_aceitos(self):
        esperado = (3, 13, 15, 31, 55, 56)
        for texto in ("03-13-15-31-55-56", "56 55 31 15 13 3", "3, 13, 15, 31, 55, 56",
                      "Jogo  7: 03 - 13 - 15 - 31 - 55 - 56  (primos)", "Mega-Sena\n\n03-13-15-31-55-56\n"):
            with self.subTest(texto):
                self.assertEqual(self.ler("mega_sena", texto), [(esperado, "")])

    def test_complementos(self):
        self.assertEqual(self.ler("dia_de_sorte", "1-2-3-4-5-6-7 + marco")[0][1], "mês: Março")
        self.assertEqual(self.ler("dia_de_sorte", "1-2-3-4-5-6-7 + mês: Março")[0][1], "mês: Março")
        self.assertEqual(self.ler("timemania", "1-2-3-4-5-6-7-8-9-10 + Santos/SP")[0][1], "time: SANTOS/SP")
        self.assertEqual(self.ler("mais_milionaria", "1-2-3-4-5-6 + 5 e 2")[0][1], "trevos: 2 e 5")

    def test_digitos_e_lotomania(self):
        self.assertEqual(self.ler("loteria_federal", "01234"), [((0, 1, 2, 3, 4), "")])
        self.assertEqual(self.ler("super_sete", "9-0-3-3-7-1-5"), [((9, 0, 3, 3, 7, 1, 5), "")])
        jogo = self.ler("lotomania", "-".join(f"{n:02d}" for n in range(50)))[0][0]
        self.assertEqual((jogo[0], jogo[-1]), (1, 100))

    def test_erros(self):
        for nome, texto, erro in (
            ("mega_sena", "01-02-03-04-05", "tem 5"),
            ("mega_sena", "01-02-03-04-05-61", "de 1 a 60"),
            ("mega_sena", "01-02-03-04-05-05", "repetido"),
            ("mega_sena", "oi", "não parece"),
            ("mega_sena", "01-02-03-04-05-06 + Março", "não tem complemento"),
            ("dia_de_sorte", "01-02-03-04-05-06-07", "falta o complemento"),
            ("dia_de_sorte", "01-02-03-04-05-06-07 + Marte", "não existe"),
            ("mais_milionaria", "01-02-03-04-05-06 + 2 e 7", "de 1 a 6"),
        ):
            with self.subTest(texto):
                jogos, erros = externas.ler(LOTERIAS[nome], texto)
                self.assertEqual(jogos, [])
                self.assertIn(erro, erros[0])

    def test_mesmos_numeros_com_outro_complemento_nao_e_repetida(self):
        jogos, _ = externas.ler(
            LOTERIAS["dia_de_sorte"], "1-2-3-4-5-6-7 + Março\n1-2-3-4-5-6-7 + Abril\n7-6-5-4-3-2-1 + março"
        )
        novas, repetidas = externas.separar_repetidas(jogos)
        self.assertEqual((novas, repetidas), (jogos[:2], jogos[2:]))


if __name__ == "__main__":
    unittest.main()
