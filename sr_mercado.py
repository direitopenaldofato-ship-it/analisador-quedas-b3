"""Sr. Mercado (O Investidor Inteligente, cap. 8): o humor do mercado e as ações que ele vende barato.

Três perguntas, na ordem em que Graham as faria:
  1. Como está o humor do Sr. Mercado hoje?          -> humor(), humor_historico()
  2. Por que esta ação caiu: mercado, setor ou empresa? -> diagnostico()["origem"]
  3. O preço caiu, mas o valor caiu junto?            -> diagnostico()["valor"]
Com isso a nota de oportunidade junta margem de segurança, qualidade, intensidade da queda e valor intacto.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

FAIXAS = [(20, "Eufórico", "#c23b3b"), (40, "Otimista", "#d07a00"), (60, "Indeciso", "#8a8f98"),
          (80, "Pessimista", "#3b6fd6"), (101, "Deprimido", "#1f8a4c")]

LEITURA_HUMOR = {
    "Eufórico": "O Sr. Mercado está eufórico: quase tudo subiu e poucas ações estão em queda. Graham pede o "
                "contrário da multidão: é hora de cautela, não de comprar com pressa.",
    "Otimista": "O Sr. Mercado está otimista. Promoções são raras; compre só o que já estiver abaixo do preço "
                "máximo de compra e guarde o resto para quando ele mudar de humor.",
    "Indeciso": "O Sr. Mercado está indeciso: parte do mercado sobe, parte cai. As oportunidades aparecem "
                "ação por ação, não no mercado inteiro.",
    "Pessimista": "O Sr. Mercado está pessimista: muitas ações abaixo da média de 200 dias e longe das máximas. "
                  "É quando começam a aparecer boas empresas a preço de liquidação.",
    "Deprimido": "O Sr. Mercado está deprimido: a maior parte do mercado caiu forte. Para Graham, é o melhor "
                 "momento para o investidor que tem caixa e sabe o valor do que compra.",
}


def faixa(v: float) -> tuple[str, str]:
    for lim, nome, cor in FAIXAS:
        if v < lim:
            return nome, cor
    return FAIXAS[-1][1], FAIXAS[-1][2]


def _norm(x, pior):
    """0 quando x >= 0; 1 quando x <= pior (pior < 0). Funciona com escalares e séries."""
    return np.clip(x / pior, 0, 1)


def _precos(dados: dict) -> pd.DataFrame:
    px = pd.DataFrame({t: df["Close"] for t, df in dados.items() if df is not None and len(df)})
    if getattr(px.index, "tz", None) is not None:
        px.index = px.index.tz_localize(None)
    px.index = pd.to_datetime(px.index).normalize()
    return px.sort_index().ffill(limit=5)


# ---------------------------------------------------------------- 1. humor do mercado
def humor_historico(dados: dict, ibov: pd.Series | None) -> pd.DataFrame:
    """Índice diário 0–100 (0 = eufórico, 100 = deprimido) a partir de três medidas:
    40% fatia das ações abaixo da média de 200 dias; 35% queda mediana desde a máxima de 52 semanas
    (−40% ou pior = máximo); 25% queda do Ibovespa desde a máxima de 52 semanas (−30% ou pior = máximo)."""
    px = _precos(dados)
    mm200 = px.rolling(200, min_periods=200).mean()
    valido = mm200.notna()
    abaixo = ((px < mm200) & valido).sum(axis=1) / valido.sum(axis=1).replace(0, np.nan) * 100
    dd = (px / px.rolling(252, min_periods=126).max() - 1) * 100
    dd_med = dd.median(axis=1)
    h = pd.DataFrame({"Abaixo da MM200 %": abaixo, "Queda mediana %": dd_med})
    if ibov is not None and len(ibov):
        ib = ibov.copy()
        ib.index = pd.to_datetime(ib.index).normalize()
        ib = ib[~ib.index.duplicated()].reindex(h.index).ffill()
        h["Ibovespa"] = ib
        h["Ibovespa da máx. %"] = (ib / ib.rolling(252, min_periods=126).max() - 1) * 100
    else:
        h["Ibovespa"] = np.nan
        h["Ibovespa da máx. %"] = np.nan
    ib_part = _norm(h["Ibovespa da máx. %"].fillna(h["Queda mediana %"] * 0.75), -30)
    h["Humor"] = (0.40 * h["Abaixo da MM200 %"] + 35 * _norm(h["Queda mediana %"], -40) + 25 * ib_part)
    return h.dropna(subset=["Humor"])


def humor(hist: pd.DataFrame, tab: pd.DataFrame, taxa_rf: float) -> dict:
    """Retrato de hoje: índice, faixa, componentes, comparação com o passado e o prêmio dos lucros."""
    if hist.empty:
        return {}
    ult = hist.iloc[-1]
    v = float(ult["Humor"])
    nome, cor = faixa(v)
    ref = hist["Humor"]
    pct = float((ref < v).mean() * 100)                  # mais deprimido que em X% dos dias
    um_mes = float(ref.iloc[-22]) if len(ref) > 22 else np.nan
    # Graham (cap. 3): o rendimento dos lucros das ações deve superar o da renda fixa.
    pl = tab["P/L"].where(tab["P/L"] > 0)
    ey = float((1 / pl).median() * 100) if pl.notna().any() else np.nan
    return {"valor": v, "faixa": nome, "cor": cor, "leitura": LEITURA_HUMOR[nome],
            "percentil": pct, "um_mes": um_mes, "dias": len(ref), "desde": ref.index[0],
            "abaixo_mm200": float(ult["Abaixo da MM200 %"]), "queda_mediana": float(ult["Queda mediana %"]),
            "ibov_da_max": float(ult["Ibovespa da máx. %"]) if pd.notna(ult["Ibovespa da máx. %"]) else np.nan,
            "rend_lucros": ey, "premio_rf": ey - taxa_rf if pd.notna(ey) else np.nan,
            "maximo": (ref.idxmax(), float(ref.max())), "minimo": (ref.idxmin(), float(ref.min()))}


def depois(hist: pd.DataFrame) -> pd.DataFrame:
    """O que o Ibovespa fez 6 e 12 meses depois de cada faixa de humor (mediana e fração de vezes em alta)."""
    if hist.empty or hist["Ibovespa"].isna().all():
        return pd.DataFrame()
    ib = hist["Ibovespa"]
    f6 = (ib.shift(-126) / ib - 1) * 100
    f12 = (ib.shift(-252) / ib - 1) * 100
    fx = hist["Humor"].map(lambda v: faixa(v)[0])
    linhas = []
    for _, nome, cor in FAIXAS:
        m = fx == nome
        a6, a12 = f6[m].dropna(), f12[m].dropna()
        linhas.append({"faixa": nome, "cor": cor, "dias": int(m.sum()), "n6": len(a6), "n12": len(a12),
                       "med6": float(a6.median()) if len(a6) else np.nan,
                       "med12": float(a12.median()) if len(a12) else np.nan,
                       "alta12": float((a12 > 0).mean() * 100) if len(a12) else np.nan,
                       "alta6": float((a6 > 0).mean() * 100) if len(a6) else np.nan})
    return pd.DataFrame(linhas)


def setores(tab: pd.DataFrame) -> pd.DataFrame:
    """Onde o Sr. Mercado está mais deprimido: queda mediana por setor."""
    g = tab.groupby("Setor").agg(queda=("Da máx. 52s %", "median"), n=("Ticker", "size"),
                                 abaixo=("vs MM200 %", lambda s: float((s < 0).mean() * 100)),
                                 aprovadas=("Aprovada", "sum"))
    return g.sort_values("queda")


# ---------------------------------------------------------------- 2 e 3. diagnóstico por ação
def limite_compra(r) -> float:
    """O mesmo preço máximo de compra da aba Ações em promoção."""
    lim = []
    if r.get("Aprovada Graham") and pd.notna(r.get("Nº de Graham (R$)")):
        lim.append(float(r["Nº de Graham (R$)"]))
    if r.get("Bazin aprovada") and pd.notna(r.get("Preço teto Bazin (R$)")):
        lim.append(float(r["Preço teto Bazin (R$)"]))
    return min(lim) if lim else np.nan


def _origem(tk: str, setor: str, px: pd.DataFrame, setor_de: dict, ibov: pd.Series | None) -> dict:
    """Decompõe a queda desde a máxima de 52 semanas em mercado, setor e empresa."""
    s = px[tk].dropna()
    jan = s.iloc[-252:]
    if jan.empty:
        return {}
    d0 = jan.idxmax()
    queda = float(jan.iloc[-1] / jan.max() - 1) * 100

    def ret(serie):
        serie = serie.dropna()
        serie = serie[serie.index >= d0]
        return float(serie.iloc[-1] / serie.iloc[0] - 1) * 100 if len(serie) > 1 else np.nan

    r_ibov = np.nan
    if ibov is not None and len(ibov):
        ib = ibov.copy()
        ib.index = pd.to_datetime(ib.index).normalize()
        r_ibov = ret(ib)
    pares = [t for t in px.columns if t != tk and setor_de.get(t) == setor]
    r_setor = float(np.nanmedian([ret(px[t]) for t in pares])) if pares else np.nan
    q = -queda
    if q <= 0:
        return {"data_max": d0, "queda": queda, "ibov": r_ibov, "setor": r_setor, "n_pares": len(pares),
                "mercado": 0.0, "do_setor": 0.0, "empresa": 0.0, "tipo": "Sem queda"}
    p_merc = float(np.clip(-r_ibov, 0, q)) if pd.notna(r_ibov) else 0.0
    p_set = float(np.clip(-r_setor, 0, q) - p_merc) if pd.notna(r_setor) else 0.0
    p_set = max(p_set, 0.0)
    p_emp = max(q - p_merc - p_set, 0.0)
    partes = {"do mercado": p_merc, "do setor": p_set, "da própria empresa": p_emp}
    tipo = max(partes, key=partes.get)
    return {"data_max": d0, "queda": queda, "ibov": r_ibov, "setor": r_setor, "n_pares": len(pares),
            "mercado": p_merc, "do_setor": p_set, "empresa": p_emp, "tipo": "Queda " + tipo}


def _valor(f: dict, queda_preco: float) -> dict:
    """O preço caiu; e o valor? Lucro do último ano contra a média dos 3 anteriores, e dividendos
    dos últimos 12 meses contra os 12 meses anteriores."""
    lucros, anos = list(f.get("lucros") or []), list(f.get("anos_lucros") or [])
    v_lucro, txt_l = np.nan, None
    if len(lucros) >= 2:
        ult = lucros[-1]
        base = float(np.mean(lucros[-4:-1]))
        ano = f" de {anos[-1]}" if anos else ""
        if ult <= 0:
            v_lucro, txt_l = -100.0, f"Prejuízo no último ano{ano}"
        elif base > 0:
            v_lucro = (ult / base - 1) * 100
            txt_l = f"Lucro{ano} {v_lucro:+.0f}% sobre a média dos {min(3, len(lucros) - 1)} anos anteriores"
    hoje = date.today()
    d12, d24 = 0.0, 0.0
    for d, v in f.get("div_datas") or []:
        try:
            dd = date.fromisoformat(str(d)[:10])
        except ValueError:
            continue
        if hoje - timedelta(days=365) < dd <= hoje:
            d12 += float(v)
        elif hoje - timedelta(days=730) < dd <= hoje - timedelta(days=365):
            d24 += float(v)
    v_div, txt_d = np.nan, None
    if d24 > 0:
        v_div = (d12 / d24 - 1) * 100
        txt_d = f"dividendos dos últimos 12 meses {v_div:+.0f}% sobre os 12 anteriores"
    elif d12 > 0:
        txt_d = "voltou a pagar dividendos nos últimos 12 meses"

    if pd.isna(v_lucro):
        estado, nota = "Sem dados", 0.5
    elif v_lucro <= -30:
        estado, nota = "Valor em queda", 0.0
    elif v_lucro <= -10 or (pd.notna(v_div) and v_div <= -40):
        estado, nota = "Valor caiu um pouco", 0.5
    else:
        estado, nota = "Valor intacto", 1.0
    if estado == "Sem dados":
        leitura = "Sem lucros anuais suficientes para saber se o valor da empresa caiu junto com o preço."
    elif estado == "Valor em queda":
        leitura = ("O lucro caiu junto com o preço: a queda pode ter motivo. Graham pede para separar o problema "
                   "passageiro do permanente antes de comprar.")
    elif pd.notna(v_lucro) and queda_preco < 0 and v_lucro > queda_preco + 10:
        leitura = ("O preço caiu bem mais que o lucro: é o Sr. Mercado exagerando no pessimismo, o caso que "
                   "Graham considera oportunidade.")
    else:
        leitura = "Preço e lucro andaram na mesma direção: a queda reflete, em parte, a empresa."
    partes = [x for x in (txt_l, txt_d) if x]
    return {"estado": estado, "nota": nota, "lucro": v_lucro, "div": v_div, "texto": "; ".join(partes),
            "leitura": leitura}


def diagnostico(r, f: dict, px: pd.DataFrame, setor_de: dict, ibov: pd.Series | None) -> dict:
    tk = r["Ticker"]
    s = px[tk].dropna() if tk in px else pd.Series(dtype=float)
    origem = _origem(tk, r["Setor"], px, setor_de, ibov) if len(s) else {}
    valor = _valor(f, float(r["Da máx. 52s %"]))
    # Contexto de 5 anos: onde o preço está entre a mínima e a máxima do período.
    pos5 = max5 = np.nan
    if len(s) > 250:
        lo, hi = float(s.min()), float(s.max())
        pos5 = (float(s.iloc[-1]) - lo) / (hi - lo) * 100 if hi > lo else np.nan
        max5 = (float(s.iloc[-1]) / hi - 1) * 100
    lim = limite_compra(r)
    folga = (lim / r["Preço (R$)"] - 1) * 100 if pd.notna(lim) else np.nan
    # Nota de oportunidade (0–100)
    margens = [x for x in (r.get("Margem de Graham %"), r.get("Margem Bazin %")) if pd.notna(x)]
    margem = max(margens) if margens else np.nan
    n_margem = float(np.clip(margem, 0, 100)) / 100 if pd.notna(margem) else 0.0
    crit = r.get("Critérios defensivos")
    n_qual = (float(crit) / 7 if pd.notna(crit) else 0.3) * 0.75 + (0.25 if r.get("Bazin aprovada") else 0)
    n_queda = float(np.clip(r.get("Pontuação de queda", 0) / 70, 0, 1)) * 0.5 + \
        float(np.clip(-r["Da máx. 52s %"] / 50, 0, 1)) * 0.5
    nota = round(100 * (0.35 * n_margem + 0.25 * min(n_qual, 1) + 0.20 * n_queda + 0.20 * valor["nota"]))
    comps = {"Margem de segurança": 0.35 * n_margem, "Qualidade": 0.25 * min(n_qual, 1),
             "Intensidade da queda": 0.20 * n_queda, "Valor intacto": 0.20 * valor["nota"]}
    return {"origem": origem, "valor": valor, "pos5": pos5, "max5": max5, "limite": lim, "folga": folga,
            "nota": nota, "componentes": comps, "margem": margem}


# ---------------------------------------------------------------- listas
def na_fila(tab: pd.DataFrame) -> pd.DataFrame:
    """Boas empresas (aprovadas por Graham ou Bazin) que o Sr. Mercado ainda não pôs em promoção."""
    t = tab[tab["Aprovada"] & ~tab["Sr. Mercado"].str.startswith("Sr. Mercado deprimido")].copy()
    if t.empty:
        return t.assign(**{"Limite": [], "Falta cair %": []})
    t["Limite"] = t.apply(limite_compra, axis=1)
    t["Falta cair %"] = np.where(t["Limite"].notna(), (t["Limite"] / t["Preço (R$)"] - 1) * 100, np.nan)
    return t.sort_values("Falta cair %", ascending=False, na_position="last")


def armadilhas(tab: pd.DataFrame) -> pd.DataFrame:
    """Caíram forte, mas sem valor por trás: especulação ou sem margem de segurança."""
    caiu = (tab["Da máx. 52s %"] <= -20) | (tab["Pontuação de queda"] >= 50)
    t = tab[caiu & ~tab["Aprovada"]].copy()
    return t.sort_values("Da máx. 52s %")


def motivo_armadilha(r) -> str:
    c = r["Classificação de Graham"]
    if c.startswith("Dados"):
        return "Dados inconsistentes: não dá para saber se há valor."
    if c.startswith("Especulação"):
        return "Sem lucro consistente: para Graham é especulação, por mais que tenha caído."
    if pd.notna(r.get("Margem de Graham %")) and r["Margem de Graham %"] > 0:
        return ("Barata pelo nº de Graham, mas reprovada nos critérios de qualidade "
                f"({int(r['Critérios defensivos']) if pd.notna(r['Critérios defensivos']) else 0} de 7).")
    return "Mesmo depois da queda, o preço ainda está acima do valor pelos dois livros."


def historico_lista(hist: pd.DataFrame, tickers) -> dict:
    """Para cada ação da lista: quando entrou pela última vez e a que preço (do robô de alertas)."""
    out = {}
    if hist is None or hist.empty:
        return out
    h = hist[hist["evento"].isin(["entrou", "na lista (início)"])].sort_values("data")
    for tk in tickers:
        e = h[h["ticker"] == tk]
        if len(e):
            u = e.iloc[-1]
            out[tk] = {"data": u["data"], "preco": float(u["preco"]) if pd.notna(u.get("preco")) else np.nan,
                       "vezes": len(e)}
    return out


def sparkline(s: pd.Series, limite: float = np.nan, w: int = 300, h: int = 54) -> tuple[str, str | None]:
    """Mini gráfico SVG de 1 ano, com a linha tracejada do preço máximo de compra."""
    s = s.dropna().iloc[-252:]
    if len(s) < 5:
        return "", None
    vals = s.values.astype(float)
    lo, hi = float(vals.min()), float(vals.max())
    fora = None
    if pd.notna(limite):
        # o limite entra na escala só se não achatar demais o gráfico
        if limite > hi + (hi - lo) * 0.6:
            fora, limite = "acima", np.nan
        elif limite < lo - (hi - lo) * 0.6:
            fora, limite = "abaixo", np.nan
        else:
            lo, hi = min(lo, limite), max(hi, limite)
    rng = (hi - lo) or 1.0
    xs = np.linspace(2, w - 2, len(vals))
    ys = h - 4 - (vals - lo) / rng * (h - 8)
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    i_max = int(vals.argmax())
    cor = "#c23b3b" if vals[-1] < vals[0] else "#1f8a4c"
    svg = (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" style="width:100%;height:{h}px;display:block">'
           f'<polyline points="{pts}" fill="none" stroke="{cor}" stroke-width="1.6"/>'
           f'<circle cx="{xs[i_max]:.1f}" cy="{ys[i_max]:.1f}" r="2.8" fill="#8a8f98"/>'
           f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="3.2" fill="{cor}"/>')
    if pd.notna(limite):
        yl = h - 4 - (limite - lo) / rng * (h - 8)
        svg += (f'<line x1="0" x2="{w}" y1="{yl:.1f}" y2="{yl:.1f}" stroke="#1f8a4c" stroke-width="1.2" '
                f'stroke-dasharray="4 3"/>')
    return svg + "</svg>", fora
