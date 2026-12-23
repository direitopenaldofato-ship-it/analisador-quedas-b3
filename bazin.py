"""Sistema de Décio Bazin (Faça Fortuna com Ações, Antes que Seja Tarde) aplicado à B3.

O que o livro propõe e como o app usa:
  * Cash-yield (dividend yield) = dividendo anual ÷ preço × 100. "Ação sem dividendo é como se
    não existisse." É o índice mais importante do sistema.
  * Pré-qualificação: cash-yield ≥ 6% ao ano ("qualquer ativo financeiro deve render no mínimo
    6% anuais para ser considerado investimento remunerativo").
  * Qualificação: os TRÊS últimos dividendos anuais com cash-yield ≥ 6%, pagos com regularidade;
    eliminar empresas com endividamento excessivo ou dados suspeitos.
  * Preço justo: no máximo 16,67 vezes o dividendo anual (100 ÷ 6). Entre 16,67 e 20 vezes
    (yield de 6% a 5%) ainda é aceitável.
  * Venda: quando o cash-yield fica abaixo de 6% em dois períodos consecutivos, ou quando
    notícias negativas ameaçam o lucro e os dividendos.
  * Diversificação: comprar as aprovadas em cotas iguais de dinheiro (ex.: 10 empresas, 1/10 cada).
  * Crashes são "salutares": derrubam as ações até preços remunerativos.

Adaptações (ditas também no app):
  * O livro não dá um número para "endividamento excessivo"; usamos dívida de longo prazo maior
    que o patrimônio líquido como sinal de alerta (bancos ficam de fora desse teste).
  * O yield de cada ano usa o preço médio daquele ano (o livro usa o preço na data de seleção).
"""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

FATOR = 100 / 6          # 16,67 vezes o dividendo


def anos_completos(n: int = 3) -> list[int]:
    hoje = date.today()
    ultimo = hoje.year - 1           # o ano corrente ainda não fechou
    return list(range(ultimo - n + 1, ultimo + 1))


def avaliar(f: dict, preco: float, precos: pd.Series, setor: str, lucro_ok: bool,
            dy_min: float = 6.0) -> dict:
    """f: fundamentos (precisa de 'div_ano', 'dlp', 'pl'). precos: série de fechamentos diários."""
    div_ano: dict[int, float] = f.get("div_ano") or {}
    anos = anos_completos(3)
    divs = [div_ano.get(a, 0.0) for a in anos]

    # Yield de cada um dos 3 anos sobre o preço médio do próprio ano.
    ys = []
    for a, d in zip(anos, divs):
        p = precos[precos.index.year == a]
        ys.append(d / p.mean() * 100 if len(p) and p.mean() > 0 else np.nan)

    ult12 = 0.0
    if f.get("div_datas"):
        corte = pd.Timestamp(date.today()) - pd.Timedelta(days=365)
        ult12 = sum(v for d_, v in f["div_datas"] if pd.Timestamp(d_) >= corte)
    dy_atual = ult12 / preco * 100 if preco else np.nan
    div_medio = float(np.mean(divs)) if divs else 0.0
    dy_medio = div_medio / preco * 100 if preco else np.nan

    fator = 100 / dy_min
    preco_teto = div_medio * fator if div_medio > 0 else np.nan
    margem = (preco_teto / preco - 1) * 100 if pd.notna(preco_teto) else np.nan
    teto_20x = div_medio * 20 if div_medio > 0 else np.nan

    fin = setor == "Bancos e financeiro"
    dlp, pl = f.get("dlp", np.nan), f.get("pl", np.nan)
    div_pl = dlp / pl if pd.notna(dlp) and pd.notna(pl) and pl > 0 else (np.inf if pd.notna(dlp) and dlp > 0 else np.nan)
    endiv_ok = None if fin else (bool(div_pl <= 1) if pd.notna(div_pl) else None)

    regular = all(d > 0 for d in divs)
    tres_ok = all(pd.notna(y) and y >= dy_min for y in ys)
    dois_ult_abaixo = all(pd.notna(y) and y < dy_min for y in ys[-2:])

    _v = lambda x, d=1: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    criterios = [
        (f"Cash-yield ≥ {dy_min:g}% (12 meses)", bool(pd.notna(dy_atual) and dy_atual >= dy_min),
         f"{_v(dy_atual)}% sobre o preço atual" if pd.notna(dy_atual) else "sem dados"),
        (f"3 últimos anos ≥ {dy_min:g}%", tres_ok,
         " · ".join(f"{a}: {_v(y)}%" if pd.notna(y) else f"{a}: —" for a, y in zip(anos, ys))),
        ("Dividendos regulares", regular,
         " · ".join(f"{a}: R$ {_v(d, 2)}" for a, d in zip(anos, divs))),
        ("Preço abaixo do preço teto", bool(pd.notna(preco_teto) and preco <= preco_teto),
         f"teto R$ {_v(preco_teto, 2)} = dividendo médio × {_v(fator, 2)}" if pd.notna(preco_teto) else "sem dividendos"),
        ("Endividamento não excessivo", endiv_ok,
         "não se aplica a bancos" if fin else
         (f"dívida LP / patrimônio = {'∞' if np.isinf(div_pl) else f'{div_pl:.2f}'} (alerta acima de 1)"
          if pd.notna(div_pl) else "sem dados")),
        ("Empresa com lucro", lucro_ok, "dividendo sólido só sai de lucro"),
    ]
    aprovada = all(v is not False for _, v, _ in criterios)

    if div_medio <= 0 and ult12 <= 0:
        classe = "Sem dividendos: 'não existe'"
    elif aprovada:
        classe = "Bazin: aprovada"
    elif pd.notna(dy_medio) and dy_min * 5 / 6 <= dy_medio < dy_min and regular and lucro_ok:
        classe = "Bazin: faixa aceitável (5–6%)"
    elif dois_ult_abaixo and regular:
        classe = f"Abaixo de {dy_min:g}% há 2 anos"
    else:
        classe = "Bazin: reprovada"

    return {
        "DY 12m %": dy_atual, "DY médio 3a %": dy_medio, "Dividendo médio 3a (R$)": div_medio,
        "Preço teto Bazin (R$)": preco_teto, "Teto 20x (R$)": teto_20x, "Margem Bazin %": margem,
        "Classificação Bazin": classe, "Bazin aprovada": classe == "Bazin: aprovada",
        "_bazin": criterios, "_anos": anos, "_ys": ys, "_divs": divs,
    }
