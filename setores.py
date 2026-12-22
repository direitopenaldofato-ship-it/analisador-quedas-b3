"""Quedas por setor: índice de cada setor (média igual das ações), comparação com o Ibovespa, quantas ações
do setor estão caindo, rotação setorial e o que Graham e Bazin encontram em cada setor."""
from __future__ import annotations

import numpy as np
import pandas as pd

# rótulo -> (coluna da tabela, pregões)
PERIODOS = {"Hoje": ("Dia %", 1), "5 dias": ("5 dias %", 5), "1 mês": ("1 mês %", 21),
            "3 meses": ("3 meses %", 63), "6 meses": ("6 meses %", 126), "12 meses": ("12 meses %", 252),
            "Da máxima": ("Da máx. 52s %", 252)}
NOME_LONGO = {"Hoje": "hoje", "5 dias": "em 5 dias", "1 mês": "em 1 mês", "3 meses": "em 3 meses",
              "6 meses": "em 6 meses", "12 meses": "em 12 meses", "Da máxima": "desde a máxima de 52 semanas"}


def grupos(tab: pd.DataFrame, besst: dict | None) -> pd.Series:
    """Setor de cada ação. No modo BESST usa os 5 setores do método (Bancos e Seguros separados)."""
    if besst:
        m = {t: nome for nome, d in besst.items() for t in d["tickers"]}
        return tab["Ticker"].map(m).fillna(tab["Setor"])
    return tab["Setor"]


def _ret(s: pd.Series, n: int) -> float:
    s = s.dropna()
    return float(s.iloc[-1] / s.iloc[-1 - n] - 1) * 100 if len(s) > n else np.nan


def indice(px: pd.DataFrame, tickers: list[str], dias: int) -> pd.Series:
    """Índice do setor com peso igual, base 100 no início da janela."""
    cols = [t for t in tickers if t in px]
    if not cols:
        return pd.Series(dtype=float)
    j = px[cols].iloc[-dias - 1:]
    j = j.loc[:, j.iloc[0].notna()]
    if j.empty:
        return pd.Series(dtype=float)
    return (j / j.iloc[0]).mean(axis=1) * 100


def ibov_base(ibov: pd.Series | None, idx: pd.Index) -> pd.Series:
    if ibov is None or not len(ibov) or not len(idx):
        return pd.Series(dtype=float)
    ib = ibov.copy()
    ib.index = pd.to_datetime(ib.index).normalize()
    ib = ib[~ib.index.duplicated()].reindex(idx).ffill().bfill()
    return ib / ib.iloc[0] * 100


def resumo(tab: pd.DataFrame, grupo: pd.Series, col: str, ib_var: float, px: pd.DataFrame, dias: int) -> pd.DataFrame:
    """Uma linha por setor, do mais castigado para o menos."""
    t = tab.assign(_g=grupo.values)
    linhas = []
    for g, d in t.groupby("_g"):
        idx = indice(px, list(d["Ticker"]), dias) if col != "Da máx. 52s %" else pd.Series(dtype=float)
        var = float(d[col].median())
        pl_ = d["P/L"].where(d["P/L"] > 0)
        linhas.append({
            "Setor": g, "n": len(d), "var": var,
            "indice": float(idx.iloc[-1] - 100) if len(idx) else np.nan,
            "vs_ibov": var - ib_var if pd.notna(ib_var) else np.nan,
            "caindo": float((d[col] < 0).mean() * 100),
            "abaixo_mm200": float((d["vs MM200 %"] < 0).mean() * 100),
            "pior": d.loc[d[col].idxmin(), "Ticker"], "pior_v": float(d[col].min()),
            "melhor": d.loc[d[col].idxmax(), "Ticker"], "melhor_v": float(d[col].max()),
            "aprovadas": list(d.loc[d["Aprovada"], "Ticker"]),
            "deprimidas": list(d.loc[d["Sr. Mercado"].str.startswith("Sr. Mercado deprimido"), "Ticker"]),
            "dy": float(d["DY médio 3a %"].median()) if d["DY médio 3a %"].notna().any() else np.nan,
            "pl": float(pl_.median()) if pl_.notna().any() else np.nan,
            "pvpa": float(d["P/VPA"].median()) if d["P/VPA"].notna().any() else np.nan,
            "margem": float(d["Margem de Graham %"].median()) if d["Margem de Graham %"].notna().any() else np.nan,
            "acoes": d.sort_values(col)[["Ticker", col, "Selo"]].values.tolist(),
        })
    return pd.DataFrame(linhas).sort_values("var").reset_index(drop=True)


def leitura(r, nome_periodo: str, dy_min: float) -> str:
    """Frase curta sobre o setor pela ótica dos livros."""
    partes = []
    if r["var"] < 0 and r["caindo"] >= 75:
        partes.append(f"queda generalizada ({r['caindo']:.0f}% das ações caíram {nome_periodo}): o motivo "
                      "costuma ser o setor ou o mercado, não uma empresa")
    elif r["var"] < 0 and r["caindo"] <= 50:
        partes.append("a queda se concentra em poucas empresas: vale olhar o que aconteceu com elas")
    elif r["var"] >= 0:
        partes.append("setor em alta no período: promoções são raras")
    if r["aprovadas"]:
        partes.append(f"{len(r['aprovadas'])} aprovada{'s' if len(r['aprovadas']) > 1 else ''} pelos livros")
    if pd.notna(r["dy"]) and r["dy"] >= dy_min:
        partes.append(f"yield mediano de {r['dy']:.1f}%, acima do mínimo de Bazin".replace(".", ","))
    if pd.notna(r["margem"]) and r["margem"] > 0:
        partes.append(f"preço mediano {r['margem']:.0f}% abaixo do nº de Graham")
    if not partes:
        return ""
    txt = "; ".join(partes) + "."
    return txt[0].upper() + txt[1:]


def rotacao(px: pd.DataFrame, tab: pd.DataFrame, grupo: pd.Series, ibov: pd.Series | None) -> pd.DataFrame:
    """Força relativa de cada setor contra o Ibovespa em 3 meses (tendência) e 1 mês (momento)."""
    ib3 = _ret(ibov, 63) if ibov is not None else np.nan
    ib1 = _ret(ibov, 21) if ibov is not None else np.nan
    t = tab.assign(_g=grupo.values)
    out = []
    for g, d in t.groupby("_g"):
        r3, r1 = float(d["3 meses %"].median()), float(d["1 mês %"].median())
        out.append({"Setor": g, "n": len(d), "rel3": r3 - (ib3 if pd.notna(ib3) else 0),
                    "rel1": r1 - (ib1 if pd.notna(ib1) else 0), "r3": r3, "r1": r1})
    df = pd.DataFrame(out)

    def quad(r):
        if r["rel3"] >= 0 and r["rel1"] >= 0:
            return "Liderando"
        if r["rel3"] >= 0:
            return "Perdendo força"
        if r["rel1"] >= 0:
            return "Melhorando"
        return "Ficando para trás"
    if len(df):
        df["Fase"] = df.apply(quad, axis=1)
    return df


def barras_acoes(acoes: list, link, cor_neg="#c23b3b", cor_pos="#1f8a4c") -> str:
    """Mini barras horizontais de cada ação do setor (HTML), com o ticker clicável."""
    from html import escape as esc
    vals = [abs(v) for _, v, _ in acoes if pd.notna(v)]
    mx = max(vals) if vals else 1
    h = ""
    for tk, v, selo in acoes:
        if pd.isna(v):
            continue
        w = abs(v) / mx * 50
        lado = (f'right:50%;width:{w:.1f}%;background:{cor_neg}' if v < 0 else
                f'left:50%;width:{w:.1f}%;background:{cor_pos}')
        estrela = " ★" if selo else ""
        h += (f'<div style="display:flex;align-items:center;gap:6px;margin:3px 0;font-size:.85rem">'
              f'<a class="tk" href="{link(tk)}" target="_self" style="width:74px"><b>{esc(tk)}</b>{estrela}</a>'
              f'<span style="flex:1;position:relative;height:10px;background:rgba(128,128,128,.12);border-radius:5px">'
              f'<span style="position:absolute;top:0;height:10px;border-radius:5px;{lado}"></span>'
              f'<span style="position:absolute;left:50%;top:-2px;width:1px;height:14px;background:#8a8f98"></span>'
              f'</span><span style="width:56px;text-align:right">{f"{v:+.1f}%".replace(".", ",")}</span></div>')
    return h


def linhas_svg(a: pd.Series, b: pd.Series, w: int = 300, h: int = 50) -> str:
    """Duas linhas (setor e Ibovespa) na mesma escala."""
    if a.empty:
        return ""
    vals = list(a.values) + (list(b.values) if len(b) else [])
    lo, hi = float(np.nanmin(vals)), float(np.nanmax(vals))
    rng = (hi - lo) or 1.0

    def pts(s):
        xs = np.linspace(2, w - 2, len(s))
        ys = h - 3 - (s.values - lo) / rng * (h - 6)
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    cor = "#c23b3b" if a.iloc[-1] < a.iloc[0] else "#1f8a4c"
    svg = f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" style="width:100%;height:{h}px;display:block">'
    if len(b):
        svg += f'<polyline points="{pts(b)}" fill="none" stroke="#3b6fd6" stroke-width="1.2" stroke-dasharray="3 2"/>'
    svg += f'<polyline points="{pts(a)}" fill="none" stroke="{cor}" stroke-width="1.8"/></svg>'
    return svg
