"""Ações em promoção: régua de preço, ações na mira (aprovadas que ainda precisam cair), novidades da lista de
alertas e divisão da carteira."""
from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd

ORDENS = ["Melhor nota", "Maior folga", "Maior dividend yield", "Maior queda desde a máxima",
          "Lucro crescendo mais (CVM)"]
FILTROS = ["Os dois livros", "Graham aprova", "Bazin aprova", "Sr. Mercado deprimido", "Novas na semana",
           "Lucro em alta (CVM)", "Sem alerta na CVM", "Provento anunciado (B3)"]


def limite(r) -> float:
    lim = []
    if r["Aprovada Graham"] and pd.notna(r["Nº de Graham (R$)"]):
        lim.append(r["Nº de Graham (R$)"])
    if r["Bazin aprovada"] and pd.notna(r["Preço teto Bazin (R$)"]):
        lim.append(r["Preço teto Bazin (R$)"])
    return min(lim) if lim else np.nan


def na_mira(tab: pd.DataFrame) -> pd.DataFrame:
    """Aprovadas por algum livro, mas acima do preço máximo de compra: quanto precisam cair."""
    t = tab[tab["Aprovada"] & ~tab["Classificação de Graham"].str.startswith("Dados")].copy()
    if t.empty:
        return t.assign(**{"Comprar até (R$)": [], "Falta cair %": []})
    t["Comprar até (R$)"] = t.apply(limite, axis=1)
    t = t[t["Comprar até (R$)"].notna() & (t["Preço (R$)"] > t["Comprar até (R$)"])].copy()
    t["Falta cair %"] = (1 - t["Comprar até (R$)"] / t["Preço (R$)"]) * 100
    return t.sort_values("Falta cair %")


def novas(alertas: pd.DataFrame, dias: int = 7) -> set[str]:
    if alertas is None or alertas.empty or "evento" not in alertas:
        return set()
    lim = alertas["data"].max() - timedelta(days=dias)
    e = alertas[(alertas["data"] >= lim) & alertas["evento"].astype(str).str.startswith("entrou")]
    return set(e["ticker"])


def filtrar(ind: pd.DataFrame, filtros: list[str], setor: str | None, novas_: set[str],
            ofi: dict | None = None) -> pd.DataFrame:
    """ofi: {ticker: resumo de oficiais.resumo} para os filtros da CVM e da B3."""
    t = ind
    ofi = ofi or {}
    if "Lucro em alta (CVM)" in filtros:
        t = t[t["Ticker"].map(lambda x: bool((ofi.get(x) or {}).get("balanco", {}).get("alta")))]
    if "Sem alerta na CVM" in filtros:
        t = t[t["Ticker"].map(lambda x: not (ofi.get(x) or {}).get("docs", {}).get("alerta", False))]
    if "Provento anunciado (B3)" in filtros:
        t = t[t["Ticker"].map(lambda x: bool((ofi.get(x) or {}).get("b3", {}).get("proxima")))]
    if "Os dois livros" in filtros:
        t = t[t["Selo"] == "Graham + Bazin"]
    if "Graham aprova" in filtros:
        t = t[t["Aprovada Graham"]]
    if "Bazin aprova" in filtros:
        t = t[t["Bazin aprovada"]]
    if "Sr. Mercado deprimido" in filtros:
        t = t[t["Em promoção"]]
    if "Novas na semana" in filtros:
        t = t[t["Ticker"].isin(novas_)]
    if setor:
        t = t[t["Setor"] == setor]
    return t


def ordenar(t: pd.DataFrame, ordem: str, notas: pd.Series) -> pd.DataFrame:
    t = t.assign(Nota=t["Ticker"].map(notas))
    col, asc = {"Melhor nota": ("Nota", False), "Maior folga": ("Folga %", False),
                "Maior dividend yield": ("DY médio 3a %", False),
                "Maior queda desde a máxima": ("Da máx. 52s %", True),
                "Lucro crescendo mais (CVM)": ("Lucro tri %", False)}[ordem]
    if col not in t:
        return t
    return t.sort_values(col, ascending=asc, na_position="last")


def regua(preco: float, ate: float, minimo: float, maximo: float) -> dict:
    """Posições (0–100%) na régua de preço: mínima e máxima de 52 semanas, limite de compra e preço atual."""
    vals = [v for v in (preco, ate, minimo, maximo) if pd.notna(v) and v > 0]
    lo, hi = min(vals) * 0.95, max(vals) * 1.03
    pos = lambda v: float(np.clip((v - lo) / (hi - lo) * 100, 0, 100)) if pd.notna(v) and hi > lo else np.nan
    return {"preco": pos(preco), "ate": pos(ate), "min": pos(minimo), "max": pos(maximo)}


def dividir(cart: pd.DataFrame, valor: float, modo: str, tenho: dict | None = None) -> pd.DataFrame:
    """Cotas iguais (Bazin), peso proporcional à nota, ou "Completar minha carteira": o aporte vai primeiro para as
    ações da lista em que você tem menos, até todas ficarem com o mesmo valor (tenho = {ticker: quantidade})."""
    c = cart.copy()
    if modo.startswith("Completar"):
        tenho = tenho or {}
        c["Já tenho (R$)"] = c["Ticker"].map(lambda t: tenho.get(t, 0)).astype(float) * c["Preço (R$)"]
        atual = c["Já tenho (R$)"].to_numpy()
        # nível de água: o maior alvo comum que o aporte consegue pagar
        lo, hi = 0.0, float(atual.max() + valor)
        for _ in range(60):
            m = (lo + hi) / 2
            if np.clip(m - atual, 0, None).sum() <= valor:
                lo = m
            else:
                hi = m
        c["Cota (R$)"] = np.clip(lo - atual, 0, None)
        c["Peso %"] = c["Cota (R$)"] / valor * 100 if valor else 0.0
        c["Ações"] = (c["Cota (R$)"] // c["Preço (R$)"]).astype(int)
        c["Investido (R$)"] = c["Ações"] * c["Preço (R$)"]
        c["Dividendos/ano (R$)"] = c["Ações"] * c["Dividendo médio 3a (R$)"].fillna(0)
        return c
    if modo.startswith("Cotas") or c["Nota"].fillna(0).sum() <= 0:
        c["Peso %"] = 100 / len(c)
    else:
        c["Peso %"] = c["Nota"].fillna(0) / c["Nota"].fillna(0).sum() * 100
    c["Cota (R$)"] = valor * c["Peso %"] / 100
    c["Ações"] = (c["Cota (R$)"] // c["Preço (R$)"]).astype(int)
    c["Investido (R$)"] = c["Ações"] * c["Preço (R$)"]
    c["Dividendos/ano (R$)"] = c["Ações"] * c["Dividendo médio 3a (R$)"].fillna(0)
    return c


def desde_quando(alertas: pd.DataFrame) -> dict[str, tuple]:
    """Para cada ação na lista, a data e o preço da última entrada (evento "entrou" ou início do histórico)."""
    out: dict[str, tuple] = {}
    if alertas is None or alertas.empty or "evento" not in alertas:
        return out
    for _, r in alertas.sort_values("data").iterrows():
        ev = str(r["evento"])
        if ev.startswith("entrou") or ev.startswith("na lista"):
            out[r["ticker"]] = (r["data"], float(r["preco"]), ev.startswith("na lista"))
        elif ev.startswith("saiu"):
            out.pop(r["ticker"], None)
    return out


def sairam(alertas: pd.DataFrame, tab: pd.DataFrame, na_lista: set[str], dias: int = 30) -> pd.DataFrame:
    """Ações que saíram da lista nos últimos dias e não voltaram, com o motivo provável."""
    if alertas is None or alertas.empty or "evento" not in alertas:
        return pd.DataFrame()
    lim = alertas["data"].max() - timedelta(days=dias)
    s = alertas[(alertas["data"] >= lim) & alertas["evento"].astype(str).str.startswith("saiu")]
    s = s[~s["ticker"].isin(na_lista)].sort_values("data").drop_duplicates("ticker", keep="last")
    t_ = tab.set_index("Ticker")
    linhas = []
    for _, r in s.iterrows():
        tk = r["ticker"]
        if tk not in t_.index:
            continue
        l = t_.loc[tk]
        lim_ = limite(l.to_dict() | {"Ticker": tk})
        preco = float(l["Preço (R$)"])
        if not l.get("Aprovada"):
            motivo = "deixou de passar nos critérios dos livros"
        elif pd.notna(lim_) and preco > lim_:
            motivo = f"o preço passou do máximo de compra (R$ {lim_:.2f})".replace(".", ",")
        else:
            motivo = "saiu no último alerta; pode voltar no próximo"
        linhas.append({"Ticker": tk, "Data": r["data"], "Preço na saída": float(r["preco"]), "Preço hoje": preco,
                       "Desde a saída %": (preco / float(r["preco"]) - 1) * 100, "Motivo": motivo})
    return pd.DataFrame(linhas)
