"""Núcleo do ARA 630 — Ponte Bancária.

Lê extratos locais (OFX, CSV e JSON), normaliza lançamentos de várias
contas/bancos, deduplica, categoriza e consolida saldo e fluxo por
período. Tudo offline e determinístico: a integração Open Finance aqui
é apenas simulada/local (consentimento fictício, credencial mascarada);
nenhuma conexão real com banco é feita por este agente.
"""

import csv
import hashlib
import io
import json
import re
import unicodedata
from collections import defaultdict
from datetime import date

VERSAO = "1.0.0"
DATA_REFERENCIA = "2026-12-15"


class ErroBanco(ValueError):
    """Extrato inválido ou comando malformado."""


# ---------------------------------------------------------------- valores

def parse_valor_centavos(bruto):
    """Converte '1.234,56', '-250,00', '1234.56', 'R$ 89,90' ou número
    (reais) para centavos inteiros. Erro descritivo se não der."""
    if isinstance(bruto, bool):
        raise ErroBanco(f"valor inválido: {bruto!r}")
    if isinstance(bruto, (int, float)):
        return int(round(bruto * 100))
    texto = str(bruto).strip().replace("R$", "").replace("\xa0", " ").strip()
    if not texto:
        raise ErroBanco("valor vazio")
    negativo = texto.startswith("-") or (texto.startswith("(") and texto.endswith(")"))
    texto = texto.strip("()").lstrip("+-").strip()
    if "," in texto:                       # formato brasileiro 1.234,56
        texto = texto.replace(".", "").replace(",", ".")
    if not re.fullmatch(r"\d+(\.\d{1,2})?", texto):
        raise ErroBanco(f"valor inválido: {bruto!r}")
    centavos = int(round(float(texto) * 100))
    return -centavos if negativo else centavos


def formatar_brl(centavos):
    sinal = "-" if centavos < 0 else ""
    reais, cent = divmod(abs(int(centavos)), 100)
    inteiro = f"{reais:,}".replace(",", ".")
    return f"{sinal}R$ {inteiro},{cent:02d}"


def mascarar(texto):
    """Mascara segredos e números longos antes de qualquer saída."""
    saida = []
    palavras = str(texto).split(" ")
    i = 0
    while i < len(palavras):
        p = palavras[i]
        baixa = p.lower()
        if baixa == "bearer" and i + 1 < len(palavras):
            saida.extend([p, "••••"])
            i += 2
            continue
        if any(k in baixa for k in ("token=", "senha=", "password=",
                                    "apikey=", "api_key=", "client_secret=")):
            saida.append(p[:p.index("=") + 1] + "••••")
        else:
            digitos = re.sub(r"\D", "", p)
            if len(digitos) >= 8 and re.fullmatch(r"[\d.\-/]+", p):
                saida.append("••••" + digitos[-4:])
            else:
                saida.append(p)
        i += 1
    return " ".join(saida)


def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", str(texto))
                   if not unicodedata.combining(c)).lower()


_REGRAS_CATEGORIA = [
    ("Renda", ("salario", "rendimento", "provento", "aposentadoria", "beneficio")),
    ("Moradia", ("aluguel", "condominio", "financiamento imobiliario")),
    ("Alimentação", ("supermercado", "mercado", "restaurante", "padaria",
                     "ifood", "lanchonete", "hortifruti")),
    ("Contas", ("energia", "internet", "telefone", "celular", "agua",
                "conta de luz", "fibra", "streaming")),
    ("Saúde", ("farmacia", "plano de saude", "dentista", "medico", "exame")),
    ("Transporte", ("uber", "combustivel", "posto", "onibus", "metro",
                    "estacionamento", "pedagio")),
    ("Tarifas", ("tarifa", "taxa de servico", "anuidade", "juros", "iof")),
    ("Transferências", ("pix", "ted", "doc", "transferencia")),
    ("Compras", ("loja", "compra", "amazon", "mercado livre")),
]


def categorizar(descricao):
    texto = _sem_acento(descricao)
    for categoria, palavras in _REGRAS_CATEGORIA:
        if any(p in texto for p in palavras):
            return categoria
    return "Outros"


# ---------------------------------------------------------------- parsers

def _data_iso(bruto):
    texto = str(bruto).strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", texto)
    if m:
        ano, mes, dia = map(int, m.groups())
    else:
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", texto)
        if not m:
            raise ErroBanco(f"data inválida: {bruto!r} (use AAAA-MM-DD ou DD/MM/AAAA)")
        dia, mes, ano = map(int, m.groups())
    try:
        return date(ano, mes, dia)
    except ValueError as e:
        raise ErroBanco(f"data inválida: {bruto!r}") from e


def _lancamento(data_, descricao, valor_centavos, conta, banco, ident=""):
    descricao = mascarar(str(descricao).strip()) or "(sem descrição)"
    if not ident:
        base = f"{conta}|{data_.isoformat()}|{valor_centavos}|{_sem_acento(descricao)}"
        ident = "h" + hashlib.sha256(base.encode()).hexdigest()[:12]
    return {
        "id": str(ident),
        "data": data_.isoformat(),
        "descricao": descricao,
        "valor_centavos": int(valor_centavos),
        "valor": formatar_brl(valor_centavos),
        "conta": conta,
        "banco": banco,
        "categoria": categorizar(descricao),
    }


def _tag_ofx(bloco, nome):
    m = re.search(rf"<{nome}>([^<\r\n]+)", bloco, re.IGNORECASE)
    return m.group(1).strip() if m else ""


def parse_ofx(texto, conta_padrao="Conta OFX", banco_padrao="Banco (OFX)"):
    banco = _tag_ofx(texto, "ORG") or banco_padrao
    numero = re.sub(r"\D", "", _tag_ofx(texto, "ACCTID"))
    conta = (f"{banco} ••••{numero[-4:]}" if numero else conta_padrao)
    lancamentos = []
    for bloco in re.findall(r"<STMTTRN>(.*?)</STMTTRN>", texto,
                            re.IGNORECASE | re.DOTALL):
        bruto_data = _tag_ofx(bloco, "DTPOSTED")[:8]
        if not re.fullmatch(r"\d{8}", bruto_data):
            raise ErroBanco(f"OFX com DTPOSTED inválido: {bruto_data!r}")
        data_ = date(int(bruto_data[:4]), int(bruto_data[4:6]), int(bruto_data[6:]))
        descricao = _tag_ofx(bloco, "MEMO") or _tag_ofx(bloco, "NAME")
        valor = parse_valor_centavos(_tag_ofx(bloco, "TRNAMT"))
        lancamentos.append(_lancamento(data_, descricao, valor, conta, banco,
                                       _tag_ofx(bloco, "FITID")))
    if not lancamentos:
        raise ErroBanco("nenhum lançamento <STMTTRN> no OFX")
    return lancamentos


def parse_csv(texto, conta_padrao="Conta CSV", banco_padrao="Banco (CSV)"):
    linhas = [l for l in texto.splitlines() if l.strip()]
    if not linhas:
        raise ErroBanco("CSV vazio")
    delimitador = ";" if linhas[0].count(";") >= linhas[0].count(",") else ","
    leitor = csv.DictReader(io.StringIO(texto), delimiter=delimitador)
    if not leitor.fieldnames:
        raise ErroBanco("CSV sem cabeçalho")
    campos = {_sem_acento(c).strip(): c for c in leitor.fieldnames if c}

    def campo(linha, *nomes):
        for nome in nomes:
            if nome in campos and linha.get(campos[nome]):
                return linha[campos[nome]].strip()
        return ""

    lancamentos = []
    for n, linha in enumerate(leitor, start=2):
        if not any((v or "").strip() for v in linha.values()):
            continue
        try:
            banco = campo(linha, "banco") or banco_padrao
            conta = campo(linha, "conta") or conta_padrao
            if conta == conta_padrao and banco != banco_padrao:
                conta = banco
            lancamentos.append(_lancamento(
                _data_iso(campo(linha, "data")),
                campo(linha, "descricao", "historico", "memo"),
                parse_valor_centavos(campo(linha, "valor", "amount")),
                mascarar(conta), banco,
                campo(linha, "id", "fitid", "identificador")))
        except ErroBanco as e:
            raise ErroBanco(f"linha {n} do CSV: {e}") from e
    if not lancamentos:
        raise ErroBanco("nenhum lançamento no CSV")
    return lancamentos


def parse_json(texto, conta_padrao="Conta JSON", banco_padrao="Banco (JSON)"):
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as e:
        raise ErroBanco(f"JSON inválido: {e}") from e
    if isinstance(dados, dict):
        itens = dados.get("lancamentos") or dados.get("transactions") or []
        conta_padrao = dados.get("conta", conta_padrao)
        banco_padrao = dados.get("banco", banco_padrao)
    else:
        itens = dados
    if not isinstance(itens, list) or not itens:
        raise ErroBanco("JSON sem lista de lançamentos")
    lancamentos = []
    for n, item in enumerate(itens, start=1):
        if not isinstance(item, dict):
            raise ErroBanco(f"item {n} do JSON não é um objeto")
        valor = item.get("valor_centavos")
        if valor is None:
            if "valor" not in item:
                raise ErroBanco(f"item {n} do JSON sem valor")
            valor = parse_valor_centavos(item["valor"])
        banco = str(item.get("banco", banco_padrao))
        conta = str(item.get("conta", conta_padrao))
        lancamentos.append(_lancamento(
            _data_iso(item.get("data", "")),
            item.get("descricao", item.get("memo", "")),
            int(valor), mascarar(conta), banco,
            item.get("id", item.get("fitid", ""))))
    return lancamentos


def parse_extrato(texto, nome="extrato"):
    """Detecta OFX/CSV/JSON pelo conteúdo (e pela extensão, se houver)."""
    if not str(texto).strip():
        raise ErroBanco("extrato vazio")
    nome_baixo = str(nome).lower()
    if "<ofx" in texto.lower() or "<stmttrn>" in texto.lower() or nome_baixo.endswith(".ofx"):
        return parse_ofx(texto)
    if texto.lstrip()[:1] in "[{" or nome_baixo.endswith(".json"):
        return parse_json(texto)
    return parse_csv(texto)


# ---------------------------------------------------------------- análise

def analisar(lancamentos, saldos_iniciais=None):
    """Deduplica (mesmo id na mesma conta), categoriza e consolida."""
    saldos_iniciais = dict(saldos_iniciais or {})
    vistos, unicos, duplicados = set(), [], 0
    for lanc in lancamentos:
        chave = (lanc["conta"], lanc["id"])
        if chave in vistos:
            duplicados += 1
        else:
            vistos.add(chave)
            unicos.append(lanc)
    unicos.sort(key=lambda l: (l["data"], l["conta"], l["id"]))

    por_conta = {}
    for lanc in unicos:
        conta = por_conta.setdefault(lanc["conta"], {
            "conta": lanc["conta"], "banco": lanc["banco"], "lancamentos": 0,
            "entradas_centavos": 0, "saidas_centavos": 0})
        conta["lancamentos"] += 1
        if lanc["valor_centavos"] >= 0:
            conta["entradas_centavos"] += lanc["valor_centavos"]
        else:
            conta["saidas_centavos"] += -lanc["valor_centavos"]
    contas = []
    for nome in sorted(por_conta):
        c = por_conta[nome]
        inicial = int(saldos_iniciais.get(nome, 0))
        periodo = c["entradas_centavos"] - c["saidas_centavos"]
        contas.append({**c,
                       "saldo_inicial_centavos": inicial,
                       "saldo_periodo_centavos": periodo,
                       "saldo_final_centavos": inicial + periodo,
                       "saldo_final": formatar_brl(inicial + periodo)})
    # contas só com saldo inicial (sem movimento) também entram no cofre
    for nome in sorted(set(saldos_iniciais) - set(por_conta)):
        inicial = int(saldos_iniciais[nome])
        contas.append({"conta": nome, "banco": nome, "lancamentos": 0,
                       "entradas_centavos": 0, "saidas_centavos": 0,
                       "saldo_inicial_centavos": inicial,
                       "saldo_periodo_centavos": 0,
                       "saldo_final_centavos": inicial,
                       "saldo_final": formatar_brl(inicial)})
    contas.sort(key=lambda c: c["conta"])

    fluxo = defaultdict(lambda: {"entradas_centavos": 0, "saidas_centavos": 0})
    categorias = defaultdict(lambda: {"total_centavos": 0, "quantidade": 0})
    for lanc in unicos:
        mes = fluxo[lanc["data"][:7]]
        if lanc["valor_centavos"] >= 0:
            mes["entradas_centavos"] += lanc["valor_centavos"]
        else:
            mes["saidas_centavos"] += -lanc["valor_centavos"]
        cat = categorias[lanc["categoria"]]
        cat["total_centavos"] += lanc["valor_centavos"]
        cat["quantidade"] += 1

    entradas = sum(c["entradas_centavos"] for c in contas)
    saidas = sum(c["saidas_centavos"] for c in contas)
    consolidado = sum(c["saldo_final_centavos"] for c in contas)
    return {
        "simulacao_local": True,
        "data_referencia": DATA_REFERENCIA,
        "total_lancamentos": len(unicos),
        "duplicados_removidos": duplicados,
        "total_contas": len(contas),
        "entradas_centavos": entradas,
        "saidas_centavos": saidas,
        "liquido_periodo_centavos": entradas - saidas,
        "saldo_consolidado_centavos": consolidado,
        "saldo_consolidado": formatar_brl(consolidado),
        "contas": contas,
        "fluxo_por_mes": [
            {"mes": mes, **fluxo[mes],
             "liquido_centavos": fluxo[mes]["entradas_centavos"]
             - fluxo[mes]["saidas_centavos"]}
            for mes in sorted(fluxo)],
        "por_categoria": [
            {"categoria": nome, **dados,
             "total": formatar_brl(dados["total_centavos"])}
            for nome, dados in sorted(
                categorias.items(),
                key=lambda kv: (-abs(kv[1]["total_centavos"]), kv[0]))],
        "lancamentos": unicos,
    }


def analisar_fontes(fontes, saldos_iniciais=None):
    """fontes: dict nome -> texto do extrato (OFX/CSV/JSON)."""
    lancamentos = []
    for nome in sorted(fontes):
        lancamentos.extend(parse_extrato(fontes[nome], nome))
    return analisar(lancamentos, saldos_iniciais)


def exportar_csv(lancamentos, saldos_iniciais=None):
    resultado = analisar(lancamentos, saldos_iniciais)
    saida = io.StringIO()
    escritor = csv.writer(saida, lineterminator="\n")
    escritor.writerow(["data", "conta", "banco", "descricao", "categoria",
                       "valor_centavos"])
    for lanc in resultado["lancamentos"]:
        escritor.writerow([lanc["data"], lanc["conta"], lanc["banco"],
                           lanc["descricao"], lanc["categoria"],
                           lanc["valor_centavos"]])
    return saida.getvalue()


def simular_open_finance(instituicao="Banco Aurora", credencial=""):
    """Simulação local e rotulada de consentimento Open Finance.

    NÃO conecta em banco nenhum: devolve o retrato fictício da demo com
    a credencial mascarada, para você conferir o fluxo sem risco.
    """
    resultado = demo()
    return {
        "simulacao_local": True,
        "aviso": "simulação local — nenhuma conexão real foi feita; "
                 "para dados reais, exporte o extrato (OFX/CSV/JSON) do "
                 "seu banco e use o comando analisar",
        "instituicao": instituicao,
        "credencial": "••••" if credencial else "(nenhuma informada)",
        "consentimento": "fictício (demo)",
        "contas": resultado["contas"],
        "saldo_consolidado": resultado["saldo_consolidado"],
    }


# ---------------------------------------------------------------- demo

DEMO_OFX = """OFXHEADER:100
DATA:OFXSGML
VERSION:102
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS>
<BANKACCTFROM><BANKID>001<BRAID>0001<ACCTID>12345-1234<ACCTTYPE>CHECKING</BANKACCTFROM>
<BANKTRANLIST>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261201<TRNAMT>8500.00<FITID>A1<MEMO>SALARIO EMPRESA EXEMPLO</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261202<TRNAMT>-2200.00<FITID>A2<MEMO>ALUGUEL APARTAMENTO</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261203<TRNAMT>-486.35<FITID>A3<MEMO>SUPERMERCADO BOM PRECO</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20261205<TRNAMT>-212.40<FITID>A4<MEMO>CONTA DE ENERGIA</STMTTRN>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20261210<TRNAMT>350.00<FITID>A5<MEMO>PIX RECEBIDO MARINA</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1>
<SIGNONMSGSRSV1><SONRS><FI><ORG>Banco Aurora</ORG></FI></SONRS></SIGNONMSGSRSV1></OFX>
"""

DEMO_CSV = """data;descricao;valor;conta;banco;id
2026-12-04;RESTAURANTE SABOR;-128,90;Banco Serra ••••9876;Banco Serra;B1
2026-12-06;FARMACIA SAUDE;-89,90;Banco Serra ••••9876;Banco Serra;B2
2026-12-08;UBER TRANSPORTE;-42,50;Banco Serra ••••9876;Banco Serra;B3
2026-12-12;RENDIMENTO POUPANCA;37,25;Banco Serra ••••9876;Banco Serra;B4
"""

DEMO_JSON = """{"conta": "Banco Aurora ••••1234", "banco": "Banco Aurora",
 "lancamentos": [
  {"id": "A3", "data": "2026-12-03", "descricao": "SUPERMERCADO BOM PRECO",
   "valor": -486.35},
  {"id": "A6", "data": "2026-12-13", "descricao": "INTERNET FIBRA",
   "valor": -119.90},
  {"id": "A7", "data": "2026-12-14", "descricao": "TARIFA PACOTE SERVICOS",
   "valor": -24.90}
 ]}
"""

DEMO_FONTES = {
    "banco-aurora.ofx": DEMO_OFX,
    "banco-serra.csv": DEMO_CSV,
    "banco-aurora.json": DEMO_JSON,
}

DEMO_SALDOS = {"Banco Aurora ••••1234": 200000, "Banco Serra ••••9876": 50000}


def demo():
    return analisar_fontes(DEMO_FONTES, DEMO_SALDOS)


# ---------------------------------------------------------------- gráfico

_CORES_CATEGORIA = {
    "Renda": "#2e7d6b", "Moradia": "#8a5a33", "Alimentação": "#b5533c",
    "Contas": "#3a6ea5", "Saúde": "#6b4e8e", "Transporte": "#c9932b",
    "Tarifas": "#7a4a3a", "Transferências": "#4e7f8c", "Outros": "#557",
    "Compras": "#a05a7a",
}


def grafico_svg():
    d = demo()
    cats = d["por_categoria"][:7]
    maior = max(abs(c["total_centavos"]) for c in cats) or 1
    barras, y = [], 108
    for c in cats:
        largura = 400 * abs(c["total_centavos"]) // maior
        cor = _CORES_CATEGORIA.get(c["categoria"], "#557")
        barras.append(
            f'<text x="40" y="{y + 16}" font-size="15" fill="#2e1d12">'
            f'{c["categoria"]}</text>\n'
            f'<rect x="190" y="{y}" width="{largura}" height="22" rx="4" '
            f'fill="{cor}"/>\n'
            f'<text x="{202 + largura}" y="{y + 16}" font-size="15" '
            f'fill="#2e1d12">{c["total"]}</text>\n')
        y += 38
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="430" '
        'viewBox="0 0 760 430" font-family="Georgia, serif">\n'
        '<rect width="760" height="430" fill="#f3e9d2"/>\n'
        '<rect x="14" y="14" width="732" height="402" fill="none" '
        'stroke="#b08d4f" stroke-width="4"/>\n'
        '<text x="40" y="50" font-size="24" fill="#2e1d12">'
        'ARA 630 — Ponte Bancária</text>\n'
        f'<text x="40" y="78" font-size="15" fill="#6a5138">demo local: '
        f'{d["total_lancamentos"]} lançamentos · {d["total_contas"]} contas · '
        f'{d["duplicados_removidos"]} duplicado removido · saldo consolidado '
        f'{d["saldo_consolidado"]}</text>\n'
        + "".join(barras)
        + f'<text x="40" y="{y + 22}" font-size="14" fill="#6a5138">'
          'totais por categoria no período (dez/2026, dados fictícios)</text>\n'
          '</svg>\n')
