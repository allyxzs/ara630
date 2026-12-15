# ARA 630 — Ponte Bancária

![Demonstração do ARA 630](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="Logo: porta redonda de cofre de banco antigo, em latão">

**Extratos e saldos de vários bancos num cofre só — sem mandar seu dinheiro para a nuvem de ninguém.**

O ARA 630 lê extratos locais nos formatos que os bancos exportam
(**OFX, CSV e JSON**), normaliza os lançamentos de várias contas,
remove duplicados, categoriza cada movimento e consolida saldo e fluxo
por período. É uma ferramenta local e determinística em Python (só
biblioteca padrão): nenhum dado sai da sua máquina.

> **Ressalva honesta:** isto é um organizador de extratos, não um banco
> nem um consultor. Não recomenda investimento, não movimenta dinheiro
> e não substitui contador ou consultor financeiro. A integração
> Open Finance aqui é **apenas simulada/local** (consentimento fictício,
> credencial mascarada) — para dados reais, exporte o extrato do seu
> banco e use o comando `analisar`.

## O que ele faz

- **Três formatos de verdade** — OFX (SGML dos bancos, com `FITID`,
  conta mascarada `••••1234`), CSV (`;` ou `,`, valores `1.234,56`,
  datas ISO ou `DD/MM/AAAA`) e JSON (lista ou objeto com `lancamentos`).
- **Deduplicação** — o mesmo lançamento presente em dois extratos
  (mesmo id na mesma conta) entra uma vez só.
- **Categorias automáticas** — Renda, Moradia, Alimentação, Contas,
  Saúde, Transporte, Tarifas, Transferências, Compras e Outros, por
  palavras-chave do histórico (sem acento, sem caixa).
- **Saldo consolidado** — por conta (com saldo inicial opcional) e
  somado no cofre inteiro, sempre em centavos inteiros.
- **Fluxo por período** — entradas, saídas e líquido por mês, e totais
  por categoria.
- **Exportação CSV** consolidada e categorizada.
- **Open Finance simulado** — o comando `open-finance` mostra o fluxo
  de consentimento de forma local e rotulada, com a credencial sempre
  mascarada (`••••`). Nenhuma conexão real é feita; demo, testes e CI
  são 100% offline.

## Demonstração (valores conferidos)

A demo embutida unifica três extratos fictícios de dezembro/2026
(`exemplo/banco-aurora.ofx`, `exemplo/banco-serra.csv` e
`exemplo/banco-aurora.json`), com saldos iniciais de R$ 2.000,00
(Aurora) e R$ 500,00 (Serra):

```console
$ ./bin/ara630 demo
```

Resultado: **11 lançamentos** em **2 contas**, **1 duplicado removido**
(o supermercado estava no OFX e no JSON), entradas de **R$ 8.887,25**,
saídas de **R$ 3.304,85** e **saldo consolidado de R$ 8.082,40**
(Banco Aurora ••••1234: R$ 7.806,45; Banco Serra ••••9876: R$ 275,95).
Maior categoria: Renda, R$ 8.537,25; Moradia, −R$ 2.200,00;
Alimentação, −R$ 615,25.

![Interface: cofre de banco antigo com gavetas de contas e fita de somadora](assets/print.png)

![Gráfico da demo](assets/grafico.svg)

## Como rodar

Pré-requisito: Python 3.10+. Sem dependências externas.

```bash
./bin/ara630 demo                                   # simulação local offline
./bin/ara630 analisar exemplo/banco-aurora.ofx exemplo/banco-serra.csv exemplo/banco-aurora.json
./bin/ara630 analisar --saldo-inicial "Banco Aurora ••••1234=2000,00" exemplo/*.ofx
./bin/ara630 exportar exemplo/banco-aurora.ofx exemplo/banco-serra.csv > consolidado.csv
./bin/ara630 open-finance --instituicao "Banco Aurora"   # simulação, nada conecta
./bin/ara630 grafico                                # regenera assets/grafico.svg
./bin/ara630 serve                                  # http://127.0.0.1:6300
./bin/ara630 --version
```

## Interface web

`./bin/ara630 serve` abre o balcão do banco antigo em
**http://127.0.0.1:6300** (somente localhost): a porta redonda do cofre
em latão gira ao clique e guarda o saldo consolidado, cada conta mora
numa **gaveta de fichas** (clique para filtrar) e os lançamentos saem
impressos na **fita da somadora**, com carimbo de conferido. Dá para
colar um extrato OFX/CSV/JSON e guardar no cofre na hora.

API JSON local:

| Rota | O que devolve |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ara630", "porta": 6300}` |
| `GET /api/demo` | a análise completa da demo (simulação local) |
| `POST /api/analisar` | corpo `{"texto": "..."}` ou `{"extratos": [{"nome": "...", "texto": "..."}]}` → contas, categorias, fluxo e lançamentos |

## Testes

```bash
make test    # unittest: valores, parsers OFX/CSV/JSON, dedup, CLI e servidor
make check   # testes + grafico byte a byte
```

## Privacidade

Local e privado por construção: os extratos são lidos do seu disco, a
interface escuta só em `127.0.0.1`, números de conta e credenciais
aparecem mascarados (`••••1234`) e **não há comando com rede** — nem
o `open-finance`, que é simulação rotulada. Sem contas, sem
telemetria, sem nuvem.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
