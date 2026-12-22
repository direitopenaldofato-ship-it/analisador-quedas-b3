"""Ficha da ação: raio-X em notas de 0 a 100 (comparado ao setor), posição entre os pares, histórico na lista
de alertas e links para ir além."""
from __future__ import annotations

import numpy as np
import pandas as pd

# eixo -> explicação curta
EIXOS = {
    "Margem de Graham": "preço em relação ao nº de Graham (−50% a +50%)",
    "Qualidade": "critérios defensivos de Graham cumpridos (0 a 7)",
    "Lucro × renda fixa": "rendimento dos lucros (L/P) em relação à taxa da renda fixa",
    "Yield": "dividend yield médio de 3 anos em relação ao mínimo de Bazin",
    "Preço × teto": "preço em relação ao teto de Bazin (−50% a +50%)",
    "Desconto": "distância da máxima de 52 semanas (0 a −50%)",
}


def _c(v):
    return float(np.clip(v, 0, 100)) if pd.notna(v) else 0.0


def notas_linha(r: pd.Series, taxa_rf: float, dy_min: float) -> dict[str, float]:
    pl_ = r.get("P/L")
    lp = 100 / pl_ if pd.notna(pl_) and pl_ > 0 else 0.0
    return {
        "Margem de Graham": _c((r.get("Margem de Graham %", np.nan) + 50)),
        "Qualidade": _c(r.get("Critérios defensivos", 0) / 7 * 100),
        "Lucro × renda fixa": _c(lp / (2 * taxa_rf) * 100) if taxa_rf > 0 else 0.0,
        "Yield": _c(r.get("DY médio 3a %", np.nan) / (2 * dy_min) * 100) if dy_min > 0 else 0.0,
        "Preço × teto": _c((r.get("Margem Bazin %", np.nan) + 50)),
        "Desconto": _c(-r.get("Da máx. 52s %", 0) * 2),
    }


def nota_geral(n: dict[str, float]) -> float:
    # o desconto pesa metade: queda sem valor não é virtude
    pesos = {k: (0.5 if k == "Desconto" else 1.0) for k in n}
    return sum(n[k] * pesos[k] for k in n) / sum(pesos.values())


def tabela_notas(tab: pd.DataFrame, taxa_rf: float, dy_min: float) -> pd.DataFrame:
    linhas = []
    for _, r in tab.iterrows():
        n = notas_linha(r, taxa_rf, dy_min)
        linhas.append({"Ticker": r["Ticker"], **n, "Nota": nota_geral(n)})
    return pd.DataFrame(linhas).set_index("Ticker")


def pares(tab: pd.DataFrame, grupo: pd.Series, tk: str, notas: pd.DataFrame) -> pd.DataFrame:
    g = grupo[tab["Ticker"] == tk].iloc[0]
    t = tab[grupo.values == g].copy()
    t["Nota"] = t["Ticker"].map(notas["Nota"])
    return t.sort_values("Nota", ascending=False).reset_index(drop=True)


def leitura_notas(n: dict[str, float], med: dict[str, float]) -> tuple[list[str], list[str]]:
    """Eixos em que a ação se destaca e em que fica atrás do setor."""
    melhor = [k for k in n if n[k] - med.get(k, 0) >= 15]
    pior = [k for k in n if med.get(k, 0) - n[k] >= 15]
    return melhor, pior


def historico(alertas: pd.DataFrame, tk: str, preco_atual: float) -> list[dict]:
    if alertas is None or alertas.empty or "ticker" not in alertas:
        return []
    h = alertas[alertas["ticker"] == tk].sort_values("data")
    out = []
    for _, r in h.iterrows():
        ent = str(r["evento"]).startswith(("entrou", "na lista"))
        p = r.get("preco")
        out.append({"data": r["data"], "evento": "Entrou na lista" if ent else "Saiu da lista",
                    "selo": r.get("selo") if isinstance(r.get("selo"), str) else "",
                    "preco": p, "desde": (preco_atual / p - 1) * 100 if ent and pd.notna(p) and p else np.nan})
    return out


def links(tk: str, nome: str = "") -> list[tuple[str, str]]:
    from urllib.parse import quote_plus
    t = tk.lower()
    q = quote_plus(f"{tk} {nome}".strip())
    return [
        ("Investidor10", f"https://investidor10.com.br/acoes/{t}/"),
        ("Fatos relevantes (CVM)", "https://www.rad.cvm.gov.br/ENET/frmConsultaExternaCVM.aspx"),
        ("Notícias", f"https://news.google.com/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
        ("Yahoo Finanças", f"https://br.financas.yahoo.com/quote/{tk}.SA"),
    ]
