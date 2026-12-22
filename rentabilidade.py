"""Rentabilidade da carteira contra o CDI e o Ibovespa, com o mesmo dinheiro aplicado nas mesmas datas.

Cada posição tem quantidade, preço médio e a data média da compra (pesada pelo dinheiro). O resultado soma a
variação do preço e os proventos com data com a partir da compra. O CDI vem da série 12 do Banco Central
(taxa diária); sem ela, usa uma taxa fixa informada.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import date, timedelta

import numpy as np
import pandas as pd

SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial={i}&dataFinal={f}"


# ---------------------------------------------------------------- CDI
def cdi_bcb(inicio: date, fim: date, timeout: int = 20) -> pd.Series | None:
    """Taxa diária do CDI (% ao dia) da série 12 do SGS. O Banco Central limita cada pedido a 10 anos."""
    partes: list[dict] = []
    ini = inicio
    while ini <= fim:
        ate = min(fim, ini + timedelta(days=365 * 10 - 5))
        url = SGS.format(i=ini.strftime("%d/%m/%Y"), f=ate.strftime("%d/%m/%Y"))
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            partes += json.loads(r.read().decode("utf-8"))
        ini = ate + timedelta(days=1)
    return serie_de_lista([(x["data"], x["valor"]) for x in partes])


def serie_de_lista(itens: list) -> pd.Series | None:
    """[(data dd/mm/aaaa ou aaaa-mm-dd, taxa % ao dia)] -> série ordenada."""
    d: dict[pd.Timestamp, float] = {}
    for dt, v in itens:
        try:
            ts = pd.Timestamp(dt) if "-" in str(dt) else pd.to_datetime(dt, dayfirst=True)
            d[ts.normalize()] = float(str(v).replace(",", "."))
        except (ValueError, TypeError):
            continue
    s = pd.Series(d, dtype=float).sort_index()
    return s if len(s) else None


def cdi_fixo(taxa_aa: float, inicio: date, fim: date) -> pd.Series:
    """Série diária com taxa constante (dias úteis), para quando o Banco Central não responde."""
    dias = pd.bdate_range(inicio, fim)
    r = ((1 + taxa_aa / 100) ** (1 / 261) - 1) * 100   # bdate_range não tira feriados: ~261 dias por ano
    return pd.Series(r, index=dias)


def indice(taxas: pd.Series) -> pd.Series:
    """Valor de R$ 1 depois de render cada dia da série (taxa do dia t vale de t para o dia útil seguinte)."""
    return (1 + taxas / 100).cumprod()


def _valor_em(idx: pd.Series, d: pd.Timestamp) -> float:
    """Valor do índice no começo do dia d (o que rendeu até o dia anterior)."""
    antes = idx[idx.index < d]
    return float(antes.iloc[-1]) if len(antes) else 1.0


def fator(idx: pd.Series, d0: pd.Timestamp, d1: pd.Timestamp) -> float:
    """Quanto R$ 1 aplicado no dia d0 vira no fim do dia d1."""
    return _valor_em(idx, d1 + pd.Timedelta(days=1)) / _valor_em(idx, d0)


# ---------------------------------------------------------------- carteira
def _divs_desde(divs: list, d: pd.Timestamp, ate: pd.Timestamp) -> float:
    """Proventos por ação com data com entre a compra (inclusive: quem compra na data com recebe) e `ate`."""
    tot = 0.0
    for dc, v in divs or []:
        try:
            t = pd.Timestamp(str(dc)[:10])
        except ValueError:
            continue
        if d <= t <= ate:
            tot += float(v)
    return tot


def tir(fluxos: list[tuple[pd.Timestamp, float]]) -> float:
    """Taxa interna de retorno anual (pesada pelo dinheiro e pelo tempo), por bisseção. NaN se não houver."""
    if not fluxos or not any(v < 0 for _, v in fluxos) or not any(v > 0 for _, v in fluxos):
        return np.nan
    t0 = min(d for d, _ in fluxos)
    anos = [((d - t0).days / 365.25, v) for d, v in fluxos]
    vpl = lambda r: sum(v / (1 + r) ** a for a, v in anos)
    lo, hi = -0.99, 10.0
    if vpl(lo) * vpl(hi) > 0:
        return np.nan
    for _ in range(200):
        m = (lo + hi) / 2
        if vpl(lo) * vpl(m) <= 0:
            hi = m
        else:
            lo = m
    return (lo + hi) / 2 * 100


def calcular(cart: list[dict], preco_hoje: dict, closes: dict, divs: dict, idx_cdi: pd.Series,
             ibov: pd.Series | None, hoje: pd.Timestamp) -> dict:
    """Compara cada posição com o CDI e o Ibovespa desde a data da compra.

    closes: {ticker: série de fechamentos}; divs: {ticker: [(data com, valor por ação)]}.
    Devolve {"pos": DataFrame, "tot": dict, "serie": DataFrame, "sem_data": [...]}.
    """
    hoje = pd.Timestamp(hoje).normalize()
    linhas, sem_data = [], []
    for c in cart:
        p = preco_hoje.get(c["t"])
        if not c.get("d"):
            sem_data.append(c["t"])
            continue
        if p is None or not np.isfinite(p) or p <= 0:
            continue
        d = pd.Timestamp(c["d"])
        if d > hoje:
            continue
        v0 = c["q"] * c["pm"]
        prov = c["q"] * _divs_desde(divs.get(c["t"]), d, hoje)
        atual = c["q"] * p
        f_cdi = fator(idx_cdi, d, hoje)
        f_ib = np.nan
        if ibov is not None and len(ibov) and d >= ibov.index[0]:
            b0 = ibov.asof(d)
            f_ib = float(ibov.iloc[-1] / b0) if pd.notna(b0) and b0 > 0 else np.nan
        linhas.append({"Ticker": c["t"], "Desde": d, "Investido": v0, "Valor hoje": atual, "Proventos": prov,
                       "Total": atual + prov, "Ação %": ((atual + prov) / v0 - 1) * 100,
                       "Preço %": (atual / v0 - 1) * 100, "CDI %": (f_cdi - 1) * 100,
                       "Ibovespa %": (f_ib - 1) * 100 if pd.notna(f_ib) else np.nan,
                       "CDI (R$)": v0 * f_cdi, "Ibovespa (R$)": v0 * f_ib if pd.notna(f_ib) else np.nan,
                       "Dias": (hoje - d).days})
    pos = pd.DataFrame(linhas)
    if pos.empty:
        return {"pos": pos, "tot": {}, "serie": pd.DataFrame(), "sem_data": sem_data}

    inv, tot = pos["Investido"].sum(), pos["Total"].sum()
    cdi_r = pos["CDI (R$)"].sum()
    ib_ok = pos["Ibovespa (R$)"].notna().all()
    ib_r = pos["Ibovespa (R$)"].sum() if ib_ok else np.nan
    ganho, ganho_cdi = tot - inv, cdi_r - inv
    idade = float((pos["Dias"] * pos["Investido"]).sum() / inv) if inv else 0.0
    fl = [(r["Desde"], -r["Investido"]) for _, r in pos.iterrows()] + [(hoje, tot)]
    fl_cdi = [(r["Desde"], -r["Investido"]) for _, r in pos.iterrows()] + [(hoje, cdi_r)]
    t_ = {"investido": inv, "total": tot, "valor": pos["Valor hoje"].sum(), "proventos": pos["Proventos"].sum(),
          "ganho": ganho, "pct": ganho / inv * 100 if inv else np.nan,
          "cdi_r": cdi_r, "cdi_pct": ganho_cdi / inv * 100 if inv else np.nan,
          "ib_r": ib_r, "ib_pct": (ib_r / inv - 1) * 100 if ib_ok and inv else np.nan,
          "pct_cdi": ganho / ganho_cdi * 100 if ganho_cdi > 0 else np.nan,
          "tir": tir(fl) if idade >= 365 else np.nan, "tir_cdi": tir(fl_cdi) if idade >= 365 else np.nan,
          "idade_dias": idade, "inicio": pos["Desde"].min()}

    # evolução: mesmo dinheiro em cada alternativa, entrando na data de cada compra
    datas = pd.bdate_range(pos["Desde"].min(), hoje)
    serie = pd.DataFrame(0.0, index=datas, columns=["Sua carteira", "CDI", "Ibovespa", "Investido"])
    sem_hist = []
    for _, r in pos.iterrows():
        cl = closes.get(r["Ticker"])
        if cl is None or len(cl) == 0 or cl.index[0] > r["Desde"] + pd.Timedelta(days=7):
            sem_hist.append(r["Ticker"])          # fica fora do gráfico (nas três linhas), mas entra no resumo
            continue
        q = r["Investido"] / next(c["pm"] for c in cart if c["t"] == r["Ticker"])
        m = datas >= r["Desde"]
        serie.loc[m, "Investido"] += r["Investido"]
        base_cdi = _valor_em(idx_cdi, r["Desde"])
        v_idx = idx_cdi.reindex(idx_cdi.index.union(datas)).ffill().reindex(datas)
        serie.loc[m, "CDI"] += r["Investido"] * (v_idx[m].fillna(1.0) / base_cdi).values
        if ibov is not None and pd.notna(r["Ibovespa (R$)"]):
            b = ibov.reindex(ibov.index.union(datas)).ffill().reindex(datas)
            serie.loc[m, "Ibovespa"] += r["Investido"] * (b[m] / ibov.asof(r["Desde"])).values
        px = cl.reindex(cl.index.union(datas)).ffill().reindex(datas)
        px.iloc[-1] = preco_hoje[r["Ticker"]]
        cum = pd.Series([_divs_desde(divs.get(r["Ticker"]), r["Desde"], t) for t in datas], index=datas)
        serie.loc[m, "Sua carteira"] += (q * (px[m] + cum[m])).values
    if not ib_ok or ibov is None:
        serie = serie.drop(columns="Ibovespa")
    serie = serie[serie["Investido"] > 0]
    return {"pos": pos, "tot": t_, "serie": serie, "sem_data": sem_data, "sem_hist": sem_hist}
