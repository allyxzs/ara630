import json
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ponte_bancaria import core
from ponte_bancaria.cli import main as cli_main
from ponte_bancaria.server import fazer_handler


class TestValores(unittest.TestCase):
    def test_parse_formatos(self):
        self.assertEqual(core.parse_valor_centavos("1.234,56"), 123456)
        self.assertEqual(core.parse_valor_centavos("-250,00"), -25000)
        self.assertEqual(core.parse_valor_centavos("1234.56"), 123456)
        self.assertEqual(core.parse_valor_centavos("R$ 89,90"), 8990)
        self.assertEqual(core.parse_valor_centavos(-486.35), -48635)
        self.assertEqual(core.parse_valor_centavos("(10,00)"), -1000)

    def test_parse_invalido(self):
        with self.assertRaises(core.ErroBanco):
            core.parse_valor_centavos("abc")
        with self.assertRaises(core.ErroBanco):
            core.parse_valor_centavos("")

    def test_formatar_brl(self):
        self.assertEqual(core.formatar_brl(808240), "R$ 8.082,40")
        self.assertEqual(core.formatar_brl(-2490), "-R$ 24,90")
        self.assertEqual(core.formatar_brl(5), "R$ 0,05")

    def test_mascarar(self):
        self.assertNotIn("segredo123", core.mascarar("token=<redacted> ok"))
        self.assertIn("••••", core.mascarar("Bearer <redacted>"))
        self.assertEqual(core.mascarar("conta 12345-1234"), "conta ••••1234")


class TestParsers(unittest.TestCase):
    def test_ofx(self):
        lancs = core.parse_ofx(core.DEMO_OFX)
        self.assertEqual(len(lancs), 5)
        self.assertEqual(lancs[0]["conta"], "Banco Aurora ••••1234")
        self.assertEqual(lancs[0]["valor_centavos"], 850000)
        self.assertEqual(lancs[0]["categoria"], "Renda")

    def test_csv_ponto_e_virgula(self):
        lancs = core.parse_csv(core.DEMO_CSV)
        self.assertEqual(len(lancs), 4)
        self.assertEqual(lancs[0]["valor_centavos"], -12890)
        self.assertEqual(lancs[0]["categoria"], "Alimentação")

    def test_csv_virgula_e_data_br(self):
        texto = "data,descricao,valor\n15/12/2026,PIX RECEBIDO,\"10.50\"\n"
        lancs = core.parse_csv(texto)
        self.assertEqual(lancs[0]["data"], "2026-12-15")
        self.assertEqual(lancs[0]["valor_centavos"], 1050)

    def test_json_lista_e_objeto(self):
        self.assertEqual(len(core.parse_json(core.DEMO_JSON)), 3)
        lista = '[{"data":"2026-12-01","descricao":"ALUGUEL","valor":-100}]'
        self.assertEqual(core.parse_json(lista)[0]["categoria"], "Moradia")

    def test_erros(self):
        with self.assertRaises(core.ErroBanco):
            core.parse_extrato("")
        with self.assertRaises(core.ErroBanco):
            core.parse_ofx("<OFX></OFX>")
        with self.assertRaises(core.ErroBanco):
            core.parse_json("{quebrado")
        with self.assertRaises(core.ErroBanco):
            core.parse_csv("data;descricao;valor\n2026-13-01;X;1,00\n")

    def test_categorias(self):
        self.assertEqual(core.categorizar("FARMACIA SAUDE"), "Saúde")
        self.assertEqual(core.categorizar("TARIFA PACOTE"), "Tarifas")
        self.assertEqual(core.categorizar("PIX RECEBIDO"), "Transferências")
        self.assertEqual(core.categorizar("COISA ESTRANHA"), "Outros")


class TestAnalise(unittest.TestCase):
    def test_demo_valores(self):
        d = core.demo()
        self.assertTrue(d["simulacao_local"])
        self.assertEqual(d["total_lancamentos"], 11)
        self.assertEqual(d["duplicados_removidos"], 1)
        self.assertEqual(d["total_contas"], 2)
        self.assertEqual(d["entradas_centavos"], 888725)
        self.assertEqual(d["saidas_centavos"], 330485)
        self.assertEqual(d["liquido_periodo_centavos"], 558240)
        self.assertEqual(d["saldo_consolidado_centavos"], 808240)
        self.assertEqual(d["saldo_consolidado"], "R$ 8.082,40")

    def test_saldos_por_conta(self):
        contas = {c["conta"]: c for c in core.demo()["contas"]}
        self.assertEqual(contas["Banco Aurora ••••1234"]["saldo_final_centavos"],
                         780645)
        self.assertEqual(contas["Banco Serra ••••9876"]["saldo_final"], "R$ 275,95")

    def test_fluxo_e_categorias(self):
        d = core.demo()
        self.assertEqual(d["fluxo_por_mes"], [{
            "mes": "2026-12", "entradas_centavos": 888725,
            "saidas_centavos": 330485, "liquido_centavos": 558240}])
        cats = {c["categoria"]: c["total_centavos"] for c in d["por_categoria"]}
        self.assertEqual(cats["Renda"], 853725)
        self.assertEqual(cats["Alimentação"], -61525)
        self.assertEqual(cats["Contas"], -33230)

    def test_dedup_mesmo_id_outra_conta_nao(self):
        a = core.parse_json('{"conta":"A","lancamentos":[{"id":"1",'
                            '"data":"2026-12-01","descricao":"PIX","valor":10}]}')
        b = core.parse_json('{"conta":"B","lancamentos":[{"id":"1",'
                            '"data":"2026-12-01","descricao":"PIX","valor":10}]}')
        d = core.analisar(a + b)
        self.assertEqual(d["total_lancamentos"], 2)
        self.assertEqual(d["duplicados_removidos"], 0)

    def test_conta_so_saldo_inicial(self):
        d = core.analisar([], {"Poupança ••••0001": 10000})
        self.assertEqual(d["saldo_consolidado_centavos"], 10000)
        self.assertEqual(d["contas"][0]["lancamentos"], 0)

    def test_exportar_csv(self):
        lancs = []
        for nome, texto in core.DEMO_FONTES.items():
            lancs.extend(core.parse_extrato(texto, nome))
        linhas = core.exportar_csv(lancs).splitlines()
        self.assertEqual(linhas[0],
                         "data,conta,banco,descricao,categoria,valor_centavos")
        self.assertEqual(len(linhas), 12)

    def test_open_finance_simulado_mascara(self):
        r = core.simular_open_finance("Banco Aurora", "credencial-secreta")
        self.assertTrue(r["simulacao_local"])
        self.assertNotIn("credencial-secreta", json.dumps(r))
        self.assertEqual(r["credencial"], "••••")

    def test_grafico_deterministico(self):
        self.assertEqual(core.grafico_svg(), core.grafico_svg())
        self.assertIn("11 lançamentos", core.grafico_svg())
        self.assertIn("R$ 8.082,40", core.grafico_svg())


class TestCliServidor(unittest.TestCase):
    def test_cli(self):
        self.assertEqual(cli_main(["demo"]), 0)
        self.assertEqual(cli_main(["--version"]), 0)
        self.assertEqual(cli_main(["open-finance", "--credencial", "x"]), 0)
        self.assertEqual(cli_main(["comando-que-nao-existe"]), 2)
        raiz = Path(__file__).resolve().parents[1]
        self.assertEqual(cli_main(
            ["analisar", str(raiz / "exemplo" / "banco-aurora.ofx"),
             str(raiz / "exemplo" / "banco-serra.csv"),
             str(raiz / "exemplo" / "banco-aurora.json")]), 0)

    def test_servidor(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as r:
                saude = json.load(r)
            self.assertEqual(saude, {"ok": True, "agente": "ara630", "porta": 6300})
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as r:
                self.assertEqual(json.load(r)["total_lancamentos"], 11)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as r:
                pagina = r.read().decode()
            self.assertIn("Ponte Bancária", pagina)
            self.assertIn("gaveta", pagina)
            pedido = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/analisar",
                data=json.dumps({"texto": core.DEMO_CSV}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(pedido) as r:
                self.assertEqual(json.load(r)["total_lancamentos"], 4)
        finally:
            servidor.shutdown()


if __name__ == "__main__":
    unittest.main()
