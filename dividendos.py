"""Aba de dividendos (Faça Fortuna com Ações, Décio Bazin): consistência, nota, agenda de proventos,
renda mês a mês da carteira e o efeito bola de neve do reinvestimento."""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


# ---------------------------------------------------------------- consistência dos dividendos
def consistencia(f: dict) -> dict:
    """Histórico anual: anos seguidos pagando, crescimento e tendência dos últimos 12 meses."""
    div_ano = {int(k): float(v) for k, v in (f.get("div_ano") or {}).items()}
    hoje = date.today()
    ult = hoje.year - 1
    seguidos = 0
    a = ult
    while div_ano.get(a, 0) > 0:
        seguidos += 1
        a -= 1
    janela = list(range(ult - 9, ult + 1))
    pagos10 = sum(1 for x in janela if div_ano.get(x, 0) > 0)
    # Crescimento anual em 5 anos, comparando médias de 3 anos (um ano atípico não distorce a conta)
    cagr = np.nan
    ini = [div_ano.get(x, 0) for x in range(ult - 7, ult - 4)]
    fim = [div_ano.get(x, 0) for x in range(ult - 2, ult + 1)]
    if all(v > 0 for v in ini + fim):
        cagr = ((np.mean(fim) / np.mean(ini)) ** (1 / 5) - 1) * 100
    d12 = d24 = 0.0
    for d, v in f.get("div_datas") or []:
        try:
            dd = date.fromisoformat(str(d)[:10])
        except ValueError:
            continue
        if hoje - timedelta(days=365) < dd <= hoje:
            d12 += float(v)
        elif hoje - timedelta(days=730) < dd <= hoje - timedelta(days=365):
            d24 += float(v)
    var12 = (d12 / d24 - 1) * 100 if d24 > 0 else np.nan
    if pd.isna(var12):
        tend = "Sem comparação"
    elif var12 >= 10:
        tend = "Dividendos crescendo"
    elif var12 <= -20:
        tend = "Dividendos caindo"
    else:
        tend = "Dividendos estáveis"
    serie = [(x, div_ano.get(x, 0.0)) for x in range(ult - 7, hoje.year + 1)]
    cortes = sum(1 for x in range(ult - 8, ult + 1)
                 if div_ano.get(x - 1, 0) > 0 and div_ano.get(x, 0) < div_ano.get(x - 1, 0) * 0.7)
    return {"seguidos": seguidos, "pagos10": pagos10, "cagr5": cagr, "d12": d12, "d24": d24, "var12": var12,
            "tendencia": tend, "serie": serie, "cortes": cortes, "ano_atual": hoje.year}


def payout(f: dict, d12: float, ticker: str) -> float:
    """Dividendos dos últimos 12 meses sobre o lucro por ação (não vale para units, que somam várias ações)."""
    lpa = f.get("lpa")
    if ticker.endswith("11") or not lpa or lpa <= 0 or d12 <= 0:
        return np.nan
    return d12 / lpa * 100


def nota(r, bv: dict, c: dict, pay: float, dy_min: float) -> tuple[int, dict]:
    """Nota Bazin de 0 a 100: renda (30), constância (25), preço (25) e solidez (20)."""
    dy = r.get("DY médio 3a %")
    n_renda = float(np.clip(dy / (dy_min * 1.5), 0, 1)) if pd.notna(dy) else 0.0
    n_const = min(c["seguidos"] / 8, 1) * 0.6 + (c["pagos10"] / 10) * 0.2 + \
        (0.2 if pd.notna(c["cagr5"]) and c["cagr5"] > 0 else 0.1 if pd.isna(c["cagr5"]) else 0) - 0.1 * c["cortes"]
    n_const = float(np.clip(n_const, 0, 1))
    m = r.get("Margem Bazin %")
    n_preco = float(np.clip((m + 20) / 70, 0, 1)) if pd.notna(m) else 0.0
    est = {nome: ok for nome, ok, _ in bv.get("_bazin", [])}
    s = 0.0
    s += 0.4 if est.get("Empresa com lucro") else 0
    s += 0.3 if est.get("Endividamento não excessivo") is not False else 0
    s += 0.3 if pd.isna(pay) or pay <= 100 else (0.15 if pay <= 130 else 0)
    comp = {"Renda": 30 * n_renda, "Constância": 25 * n_const, "Preço": 25 * n_preco, "Solidez": 20 * s}
    return round(sum(comp.values())), comp


# ---------------------------------------------------------------- listas
def quase_la(tab: pd.DataFrame, dy_min: float) -> pd.DataFrame:
    """Bons pagadores que ainda não passam: faixa aceitável ou preço acima do teto."""
    t = tab[~tab["Bazin aprovada"]].copy()
    regular = t["DY médio 3a %"].notna() & (t["Dividendo médio 3a (R$)"] > 0)
    acima = t["Preço teto Bazin (R$)"].notna() & (t["Preço (R$)"] > t["Preço teto Bazin (R$)"])
    perto = t["DY médio 3a %"] >= dy_min * 0.6
    sem_lucro = t["Classificação de Graham"].str.startswith(("Especulação", "Dados"))
    t = t[(t["Classificação Bazin"].str.startswith("Bazin: faixa") | (regular & acima & perto)) & ~sem_lucro]
    t["Falta cair %"] = (1 - t["Preço teto Bazin (R$)"] / t["Preço (R$)"]) * 100
    return t.sort_values("Falta cair %")


def venderia(tab: pd.DataFrame) -> pd.DataFrame:
    return tab[tab["Classificação Bazin"].str.startswith("Abaixo")].sort_values("DY 12m %")


# ---------------------------------------------------------------- agenda de proventos (B3)
def agenda(proventos: dict[str, dict], hoje: date | None = None) -> pd.DataFrame:
    """Proventos anunciados na B3 com pagamento futuro ou data com ainda por vir."""
    hoje = hoje or date.today()
    linhas = []
    for tk, p in proventos.items():
        for it in p.get("itens") or []:
            dcom, valor, tipo = it[0], float(it[1]), it[2]
            pag = it[3] if len(it) > 3 else None
            try:
                dc = date.fromisoformat(dcom)
                dp = date.fromisoformat(pag) if pag else None
            except (TypeError, ValueError):
                continue
            if dc >= hoje or (dp and dp >= hoje):
                linhas.append({"Ticker": tk, "Tipo": tipo, "Valor (R$)": valor, "Data com": dc, "Pagamento": dp,
                               "Ainda dá tempo": dc >= hoje})
    if not linhas:
        return pd.DataFrame(columns=["Ticker", "Tipo", "Valor (R$)", "Data com", "Pagamento", "Ainda dá tempo"])
    df = pd.DataFrame(linhas)
    # JCP e dividendo no mesmo dia viram uma linha só por tipo; somar parcelas iguais do mesmo evento
    df = df.groupby(["Ticker", "Tipo", "Data com", "Pagamento", "Ainda dá tempo"], dropna=False,
                    as_index=False)["Valor (R$)"].sum()
    df["_ord"] = df["Pagamento"].fillna(date(2100, 1, 1))
    return df.sort_values(["_ord", "Ticker"]).drop(columns="_ord")


# ---------------------------------------------------------------- renda mês a mês
def meses_pagamento(f: dict, prov: dict) -> dict[int, float]:
    """Peso de cada mês (1–12) na renda anual: pela data de pagamento da B3 quando houver, senão pelos
    meses dos proventos dos últimos 24 meses."""
    hoje = date.today()
    pesos: dict[int, float] = {}
    itens = [i for i in (prov.get("itens") or []) if len(i) > 3 and i[3]]
    if itens:
        for i in itens:
            try:
                m = date.fromisoformat(i[3]).month
            except ValueError:
                continue
            pesos[m] = pesos.get(m, 0) + float(i[1])
    else:
        for d, v in f.get("div_datas") or []:
            try:
                dd = date.fromisoformat(str(d)[:10])
            except ValueError:
                continue
            if hoje - timedelta(days=730) < dd <= hoje:
                m = (dd.month % 12) + 1          # o pagamento costuma vir um mês depois da data com
                pesos[m] = pesos.get(m, 0) + float(v)
    tot = sum(pesos.values())
    return {m: v / tot for m, v in pesos.items()} if tot > 0 else {}


def renda_mensal(cart: pd.DataFrame, fund: dict, provs: dict) -> pd.DataFrame:
    """cart: Ticker e Dividendos/ano (R$). Devolve uma linha por mês e uma coluna por ação."""
    df = pd.DataFrame(0.0, index=range(1, 13), columns=list(cart["Ticker"]))
    for _, r in cart.iterrows():
        pesos = meses_pagamento(fund.get(r["Ticker"], {}), provs.get(r["Ticker"], {}))
        if not pesos:
            pesos = {m: 1 / 12 for m in range(1, 13)}
        for m, w in pesos.items():
            df.loc[m, r["Ticker"]] += r["Dividendos/ano (R$)"] * w
    df.index = MESES
    return df


# ---------------------------------------------------------------- bola de neve
def bola_de_neve(inicial: float, aporte: float, dy: float, cresc: float, anos: int) -> pd.DataFrame:
    """Simulação mensal. O preço cresce junto com o dividendo (yield constante sobre o preço)."""
    g = (1 + cresc / 100) ** (1 / 12) - 1
    y = dy / 100 / 12
    linhas = []
    for reinv in (True, False):
        pat, caixa, investido = inicial, 0.0, inicial
        for mes in range(1, anos * 12 + 1):
            pat *= 1 + g
            div = pat * y
            pat += aporte
            investido += aporte
            if reinv:
                pat += div
            else:
                caixa += div
            if mes % 12 == 0:
                linhas.append({"Ano": mes // 12, "Reinveste": reinv, "Patrimônio": pat, "Investido": investido,
                               "Renda mensal": pat * y, "Dividendos sacados": caixa})
    return pd.DataFrame(linhas)


def barras_svg(serie: list[tuple[int, float]], ano_atual: int, w: int = 300, h: int = 46) -> str:
    """Mini gráfico de barras dos dividendos por ano (o ano corrente fica mais claro: ainda não fechou)."""
    vals = [v for _, v in serie]
    mx = max(vals) if vals and max(vals) > 0 else 1
    n = len(serie)
    bw = w / n
    out = [f'<svg viewBox="0 0 {w} {h + 14}" style="width:100%;height:{h + 14}px;display:block">']
    for i, (a, v) in enumerate(serie):
        bh = max(v / mx * (h - 4), 1 if v > 0 else 0)
        cor = "#1f8a4c" if a < ano_atual else "#9fd3b0"
        out.append(f'<rect x="{i * bw + bw * 0.15:.1f}" y="{h - bh:.1f}" width="{bw * 0.7:.1f}" height="{bh:.1f}" '
                   f'rx="2" fill="{cor}"/>')
        out.append(f'<text x="{i * bw + bw / 2:.1f}" y="{h + 11}" font-size="9" text-anchor="middle" '
                   f'fill="currentColor" opacity=".7">{str(a)[2:]}</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- calendário de pagamentos
def calendario(tickers: list[str], fund: dict, provs: dict) -> dict[str, dict[int, float]]:
    """Peso de cada mês (1–12) na renda de cada ação."""
    return {t: meses_pagamento(fund.get(t, {}), provs.get(t, {})) for t in tickers}


def renda_todo_mes(cands: list[str], cal: dict, max_n: int = 10) -> tuple[list[str], set[int]]:
    """Escolha gulosa para cobrir o máximo de meses: na ordem de preferência de `cands`, entra a ação que
    acrescenta mais meses ainda sem pagamento."""
    esc, cob = [], set()
    rest = [t for t in cands if cal.get(t)]
    while rest and len(esc) < max_n and len(cob) < 12:
        melhor = max(rest, key=lambda t: (len(set(cal[t]) - cob), -rest.index(t)))
        if not set(cal[melhor]) - cob:
            break
        esc.append(melhor)
        cob |= set(cal[melhor])
        rest.remove(melhor)
    return esc, cob
