"""Combina análise de quedas + Graham + Bazin. Usado pelo app e pelo alerta automático (alertas.py),
para que os dois classifiquem as ações exatamente da mesma forma."""
from __future__ import annotations

import pandas as pd

import bazin as bz
import graham as g

BZ_CURTO = {"Bazin: aprovada": "Bazin ✓", "Bazin: faixa aceitável (5–6%)": "Aceitável",
            "Sem dividendos: 'não existe'": "Sem dividendos", "Bazin: reprovada": "Reprovada"}

# Parâmetros padrão (os mesmos do menu lateral do app ao abrir). O alerta automático usa estes.
TAXA_RF, RECEITA_MIN, DY_MIN = 12.0, 4e9, 6.0


def combinar(tab: pd.DataFrame, dados: dict, fund: dict, taxa_rf: float = TAXA_RF,
             receita_min: float = RECEITA_MIN, dy_min: float = DY_MIN):
    tab = tab.copy()
    aval = {r["Ticker"]: g.avaliar(fund.get(r["Ticker"], {}), r["Preço (R$)"], r["Setor"], taxa_rf, receita_min)
            for _, r in tab.iterrows()}
    for c in ["Nº de Graham (R$)", "Margem de Graham %", "P/L", "P/L médio 3a", "P/VPA", "Rendimento dos lucros %",
              "Prêmio sobre renda fixa %", "Liquidez corrente", "Capital de giro líq./ação (R$)",
              "Anos seguidos de dividendos", "Critérios defensivos", "Classificação de Graham"]:
        tab[c] = tab["Ticker"].map(lambda t: aval[t][c])

    avb = {}
    for _, r in tab.iterrows():
        lucro_ok = not r["Classificação de Graham"].startswith(("Especulação", "Dados"))
        avb[r["Ticker"]] = bz.avaliar(fund.get(r["Ticker"], {}), r["Preço (R$)"], dados[r["Ticker"]]["Close"],
                                      r["Setor"], lucro_ok, dy_min)
    for c in ["DY 12m %", "DY médio 3a %", "Dividendo médio 3a (R$)", "Preço teto Bazin (R$)", "Margem Bazin %",
              "Classificação Bazin", "Bazin aprovada"]:
        tab[c] = tab["Ticker"].map(lambda t: avb[t][c])
    tab["Bazin"] = tab["Classificação Bazin"].map(lambda c: BZ_CURTO.get(c, "Yield baixo"))

    tab["Sr. Mercado"] = [g.leitura_sr_mercado(r["Da máx. 52s %"], r["Pontuação de queda"],
                                               r["Classificação de Graham"], r["Margem de Graham %"],
                                               r["Bazin aprovada"]) for _, r in tab.iterrows()]
    tab["Aprovada Graham"] = tab["Classificação de Graham"].isin(g.APROVADAS)
    tab["Aprovada"] = tab["Aprovada Graham"] | tab["Bazin aprovada"]
    tab["Graham"] = tab["Classificação de Graham"].map(g.CURTO)
    tab["Selo"] = [("Graham + Bazin" if a_ and b_ else "Graham" if a_ else "Bazin" if b_ else "")
                   for a_, b_ in zip(tab["Aprovada Graham"], tab["Bazin aprovada"])]
    return tab, aval, avb


def deprimidas(tab: pd.DataFrame) -> pd.DataFrame:
    """A lista do Sr. Mercado deprimido, na ordem do app (Graham + Bazin primeiro)."""
    dep = tab[tab["Sr. Mercado"].str.startswith("Sr. Mercado deprimido")].copy()
    dep["_o"] = dep["Selo"].map({"Graham + Bazin": 0, "Graham": 1, "Bazin": 1})
    return dep.sort_values(["_o", "Margem de Graham %"], ascending=[True, False]).drop(columns="_o")
