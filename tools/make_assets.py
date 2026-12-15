#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Cena: cofre de banco antigo — porta redonda de latão girando, gavetas
de fichas das contas e fita de somadora crescendo. Dados reais da demo.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from ponte_bancaria import core  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
L, A = 820, 460
MADEIRA = (58, 36, 21)
LATAO = (176, 141, 79)
LATAO_CLARO = (232, 207, 154)
PAPEL = (247, 239, 218)
TINTA = (51, 48, 42)


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf",
             "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for nome in nomes:
        for pasta in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
            caminho = pasta + nome
            if os.path.exists(caminho):
                return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(angulo, linhas_fita):
    d = core.demo()
    img = Image.new("RGB", (L, A), MADEIRA)
    dr = ImageDraw.Draw(img)
    for x in range(0, L, 92):                      # tábuas do balcão
        dr.line([(x, 0), (x, A)], fill=(42, 26, 13), width=3)
    dr.rectangle([0, 392, L, A], fill=(38, 22, 10))  # balcão
    dr.line([(0, 392), (L, 392)], fill=LATAO, width=4)

    # porta redonda do cofre
    cx, cy, r = 168, 238, 128
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(93, 69, 31),
               outline=LATAO, width=10)
    dr.ellipse([cx - r + 26, cy - r + 26, cx + r - 26, cy + r - 26],
               outline=LATAO_CLARO, width=2)
    for k in range(3):                             # roda de três raios
        a = math.radians(angulo + k * 60)
        dr.line([(cx - 56 * math.cos(a), cy - 56 * math.sin(a)),
                 (cx + 56 * math.cos(a), cy + 56 * math.sin(a))],
                fill=LATAO_CLARO, width=11)
    dr.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=LATAO,
               outline=(93, 69, 31), width=3)
    dr.rounded_rectangle([cx - 92, cy + r + 14, cx + 92, cy + r + 48], 5,
                         fill=LATAO, outline=(93, 69, 31), width=2)
    dr.text((cx, cy + r + 31), d["saldo_consolidado"], font=fonte(19, True),
            fill=(46, 29, 18), anchor="mm")

    # gavetas de fichas
    dr.text((452, 96), "GAVETAS DE CONTAS", font=fonte(17, True),
            fill=LATAO_CLARO, anchor="mm")
    y = 116
    for conta in d["contas"]:
        dr.rounded_rectangle([330, y, 574, y + 92], 6, fill=(93, 59, 30),
                             outline=(36, 22, 8), width=3)
        dr.arc([412, y + 8, 492, y + 44], 0, 180, fill=LATAO, width=5)
        dr.rounded_rectangle([348, y + 34, 556, y + 82], 4, fill=PAPEL,
                             outline=LATAO, width=2)
        dr.text((452, y + 50), conta["conta"], font=fonte(15, True),
                fill=TINTA, anchor="mm")
        dr.text((452, y + 70),
                f'{conta["lancamentos"]} lançamentos · {conta["saldo_final"]}',
                font=fonte(13), fill=(106, 81, 56), anchor="mm")
        y += 106
    dr.text((452, y + 16),
            f'{d["total_lancamentos"]} lançamentos · '
            f'{d["duplicados_removidos"]} duplicado removido',
            font=fonte(15), fill=LATAO_CLARO, anchor="mm")

    # fita de somadora
    fx0, fy0, fx1 = 606, 92, 792
    altura = 44 + 21 * linhas_fita + 34
    dr.rectangle([fx0, fy0, fx1, fy0 + altura], fill=PAPEL)
    dr.text(((fx0 + fx1) // 2, fy0 + 16), "*** FITA ***", font=fonte(13, True),
            fill=TINTA, anchor="mm")
    ly = fy0 + 40
    for lanc in d["lancamentos"][-linhas_fita:]:
        cor = (30, 107, 79) if lanc["valor_centavos"] >= 0 else (156, 58, 43)
        dr.text((fx0 + 10, ly), lanc["data"][8:10] + "/" + lanc["data"][5:7],
                font=fonte(12), fill=TINTA)
        dr.text((fx1 - 10, ly), core.formatar_brl(lanc["valor_centavos"]),
                font=fonte(12, True), fill=cor, anchor="ra")
        ly += 21
    dr.line([(fx0 + 10, ly + 4), (fx1 - 10, ly + 4)], fill=TINTA, width=2)
    dr.text((fx1 - 10, ly + 12), core.formatar_brl(d["liquido_periodo_centavos"]),
            font=fonte(14, True), fill=TINTA, anchor="ra")

    dr.text((26, 24), "ARA 630 — Ponte Bancária", font=fonte(29, True),
            fill=LATAO_CLARO)
    dr.text((26, 60), "extratos e saldos de vários bancos num cofre só",
            font=fonte(16), fill=(201, 171, 124))
    dr.text((26, 424), "simulação local · 127.0.0.1:6300 · nada sai da máquina",
            font=fonte(14), fill=(201, 171, 124))
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(25, 8).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(25 + i * 16, 3 + i // 2) for i in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=140, loop=0)
    print("print.png e demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
