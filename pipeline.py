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


def _brl(v, d=2):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def indicadas(tab: pd.DataFrame) -> pd.DataFrame:
    """Ações indicadas para compra pela leitura conjunta dos dois livros.

    Entra quem passa nos critérios de Graham (defensivo, empreendedor ou net-net) ou de Bazin (dividendos
    de pelo menos 6% por 3 anos, preço abaixo do teto, sem dívida excessiva) **e** ainda está abaixo do
    preço máximo de compra: o número de Graham, o preço teto de Bazin ou o menor dos dois quando ambos aprovam.
    """
    t = tab[tab["Aprovada"] & ~tab["Classificação de Graham"].str.startswith("Dados")].copy()
    if t.empty:
        return t.assign(**{"Nível": [], "Comprar até (R$)": [], "Folga %": [], "Em promoção": [], "Motivos": []})

    def teto(r):
        limites = []
        if r["Aprovada Graham"] and pd.notna(r["Nº de Graham (R$)"]):
            limites.append(r["Nº de Graham (R$)"])
        if r["Bazin aprovada"] and pd.notna(r["Preço teto Bazin (R$)"]):
            limites.append(r["Preço teto Bazin (R$)"])
        return min(limites) if limites else float("nan")

    def motivos(r):
        m = []
        if r["Aprovada Graham"]:
            perfil = {"Defensivo: aprovada": "aprovada no perfil defensivo",
                      "Empreendedor: aprovada": "aprovada no perfil empreendedor"}.get(
                r["Classificação de Graham"], "net-net, abaixo do capital de giro")
            m.append(f"Graham: {perfil}, {int(r['Critérios defensivos'])} de 7 "
                     f"critérios defensivos, nº de Graham de R$ {_brl(r['Nº de Graham (R$)'])} "
                     f"({r['Margem de Graham %']:.0f}% acima do preço)")
        if r["Bazin aprovada"]:
            m.append(f"Bazin: dividendos médios de {_brl(r['DY médio 3a %'], 1)}% ao ano nos últimos 3 anos, "
                     f"preço teto de R$ {_brl(r['Preço teto Bazin (R$)'])} ({r['Margem Bazin %']:.0f}% acima do preço)")
        if r["Em promoção"]:
            m.append(f"Sr. Mercado deprimido: {r['Da máx. 52s %']:.0f}% desde a máxima de 52 semanas")
        return m

    t["Comprar até (R$)"] = t.apply(teto, axis=1)
    # Graham empreendedor e net-net não exigem preço abaixo do nº de Graham; aqui exigimos dos dois livros
    # que o preço ainda deixe margem de segurança.
    t = t[t["Comprar até (R$)"].notna() & (t["Preço (R$)"] <= t["Comprar até (R$)"])].copy()
    t["Folga %"] = (t["Comprar até (R$)"] / t["Preço (R$)"] - 1) * 100
    t["Nível"] = t["Selo"].map({"Graham + Bazin": "Os dois livros aprovam"}).fillna("Um livro aprova")
    t["Em promoção"] = t["Sr. Mercado"].str.startswith("Sr. Mercado deprimido")
    t["Motivos"] = t.apply(motivos, axis=1)
    t["_n"] = (t["Nível"] != "Os dois livros aprovam").astype(int)
    return t.sort_values(["_n", "Em promoção", "Folga %"], ascending=[True, False, False]).drop(columns="_n")
