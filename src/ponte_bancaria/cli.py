import argparse
import json
import sys
from pathlib import Path

from . import core
from .server import servir

AJUDA = """ARA 630 Ponte Bancária — extratos e saldos de vários bancos num cofre só.

Uso: ara630 <comando> [opções]

Comandos:
  demo                          demonstração offline (simulação local rotulada)
  analisar ARQ [ARQ ...]        lê extratos OFX/CSV/JSON locais e consolida
                                [--saldo-inicial "CONTA=VALOR" ...] (reais)
  exportar ARQ [ARQ ...]        CSV consolidado e categorizado (stdout)
  open-finance [--instituicao NOME] [--credencial SEGREDO]
                                SIMULAÇÃO local do consentimento Open Finance:
                                nenhuma conexão real; credencial mascarada
  grafico [ARQUIVO]             gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]             interface web em 127.0.0.1:6300
  --version / --help

Nada sai da máquina: sem rede, sem nuvem, sem telemetria.
"""


def _ler_fontes(caminhos):
    fontes = {}
    for caminho in caminhos:
        p = Path(caminho)
        fontes[p.name] = p.read_text(encoding="utf-8", errors="replace")
    return fontes


def _saldos(valores):
    saldos = {}
    for item in valores or []:
        if "=" not in item:
            raise core.ErroBanco(
                f'--saldo-inicial espera "CONTA=VALOR", recebi {item!r}')
        conta, valor = item.rsplit("=", 1)
        saldos[conta.strip()] = core.parse_valor_centavos(valor)
    return saldos


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "version"):
        print(f"ara630 {core.VERSAO}")
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara630 {comando}")
    try:
        if comando == "demo":
            print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
        elif comando in ("analisar", "exportar"):
            p.add_argument("--saldo-inicial", action="append", default=[])
            p.add_argument("arquivos", nargs="+")
            a = p.parse_args(resto)
            fontes = _ler_fontes(a.arquivos)
            lancamentos = []
            for nome in sorted(fontes):
                lancamentos.extend(core.parse_extrato(fontes[nome], nome))
            if comando == "exportar":
                sys.stdout.write(core.exportar_csv(
                    lancamentos, _saldos(a.saldo_inicial)))
            else:
                print(json.dumps(core.analisar(
                    lancamentos, _saldos(a.saldo_inicial)),
                    ensure_ascii=False, indent=2))
        elif comando == "open-finance":
            p.add_argument("--instituicao", default="Banco Aurora")
            p.add_argument("--credencial", default="")
            a = p.parse_args(resto)
            print(json.dumps(core.simular_open_finance(
                a.instituicao, a.credencial), ensure_ascii=False, indent=2))
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            destino = Path(a.arquivo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(core.grafico_svg(), encoding="utf-8")
            print(f"gráfico em {destino}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=6300)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
            return 2
    except (core.ErroBanco, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0
