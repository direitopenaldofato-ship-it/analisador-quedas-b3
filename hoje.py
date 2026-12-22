"""Tela "O que fazer hoje": junta o que pede ação ou atenção, da carteira do usuário e das listas do app.

Cada item: {"grupo", "icone", "titulo", "linhas": [(ticker ou None, texto)], "dica", "aba"}.
Grupos, nesta ordem: "atencao" (suas ações), "agenda" (datas com e pagamentos) e "oportunidade".
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

GRUPOS = {"atencao": "🔴 Suas ações pedem atenção", "agenda": "📅 Agenda dos próximos dias",
          "oportunidade": "🟢 Oportunidades"}


def _dm(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}"


def _br(v: float, d: int = 2) -> str:
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _sinal(s) -> str:
    return s[1] if isinstance(s, (tuple, list)) and len(s) > 1 else str(s)


def montar(pos: pd.DataFrame | None, prov: dict | None, ind: pd.DataFrame, novas: set, mira: pd.DataFrame,
           sairam: pd.DataFrame, agenda: pd.DataFrame, hoje: date, queda_forte: float = -4.0,
           dias_data_com: int = 10, dias_pagto: int = 30) -> list[dict]:
    itens: list[dict] = []
    meus = set(pos["Ticker"]) if pos is not None and not pos.empty else set()
    hoje_iso = hoje.isoformat()

    # ---------------- suas ações ----------------
    if meus:
        vd = pos[pos["Veredito"] == "Avaliar venda"]
        if len(vd):
            itens.append({"grupo": "atencao", "icone": "🔴", "titulo": "Avaliar venda, segundo os livros",
                          "linhas": [(r["Ticker"], _sinal((r["Sinais"] or ["sinal de venda"])[0])) for _, r in vd.iterrows()],
                          "dica": "Não é ordem de venda: abra a análise e confira o motivo antes de decidir.",
                          "aba": "Minha carteira"})
        if sairam is not None and not sairam.empty:
            s_ = sairam[sairam["Ticker"].isin(meus)]
            if len(s_):
                itens.append({"grupo": "atencao", "icone": "🚪", "titulo": "Saíram da lista de compras",
                              "linhas": [(r["Ticker"], f"em {r['Data']:%d/%m}: {r['Motivo']}") for _, r in s_.iterrows()],
                              "dica": "Sair da lista quer dizer não comprar mais, não necessariamente vender.",
                              "aba": "Ações em promoção"})
        if "Dia %" in pos:
            q_ = pos[pos["Dia %"].notna() & (pos["Dia %"] <= queda_forte)].sort_values("Dia %")
            if len(q_):
                itens.append({"grupo": "atencao", "icone": "📉", "titulo": "Caíram forte hoje",
                              "linhas": [(r["Ticker"], f"{_br(r['Dia %'], 1)}% hoje · resultado "
                                          f"{'+' if r['Resultado %'] >= 0 else ''}{_br(r['Resultado %'], 0)}% desde a compra")
                                         for _, r in q_.iterrows()],
                              "dica": "Veja “Por que caiu” na análise. Queda com a empresa sã é o Sr. Mercado deprimido: "
                                      "hora de comprar, não de vender.", "aba": None})
        at_ = pos[pos["Veredito"] == "Atenção"]
        if len(at_):
            itens.append({"grupo": "atencao", "icone": "🟠", "titulo": "Pedem atenção",
                          "linhas": [(r["Ticker"], _sinal((r["Sinais"] or ["ponto de atenção"])[0])) for _, r in at_.iterrows()],
                          "dica": "Nada urgente: vale acompanhar os próximos resultados.", "aba": "Minha carteira"})

    # ---------------- agenda ----------------
    if prov:
        lim_dc = (hoje + timedelta(days=dias_data_com)).isoformat()
        g_ = [x for x in prov.get("garantir", []) if hoje_iso <= x["data_com"] <= lim_dc]
        if g_:
            itens.append({"grupo": "agenda", "icone": "💰", "titulo": "Data com chegando nas suas ações",
                          "linhas": [(x["t"], f"tenha as ações no fim de {_dm(x['data_com'])}: R$ {_br(x['total'])}"
                                      + (f" ({x['tipo']})" if x.get("tipo") else "")) for x in g_],
                          "dica": "Quem vende antes do fim da data com perde o provento.", "aba": "Minha carteira"})
        lim_pg = (hoje + timedelta(days=dias_pagto)).isoformat()
        r_ = [x for x in prov.get("receber", []) if x.get("pagamento") and x["pagamento"] <= lim_pg]
        if r_:
            tot = sum(x["total"] for x in r_)
            itens.append({"grupo": "agenda", "icone": "🏦", "titulo": f"Caem na sua conta: R$ {_br(tot)}",
                          "linhas": [(x["t"], f"{_dm(x['pagamento'])}: R$ {_br(x['total'])}") for x in r_],
                          "dica": "Valores brutos; o JCP tem 15% de imposto retido na fonte.", "aba": "Minha carteira"})

    # ---------------- oportunidades ----------------
    if ind is not None and not ind.empty:
        nv = ind[ind["Ticker"].isin(novas)]
        if len(nv):
            itens.append({"grupo": "oportunidade", "icone": "🆕", "titulo": "Entraram na lista de promoções",
                          "linhas": [(r["Ticker"], f"{r['Selo']} · folga {_br(r['Folga %'], 0)}%"
                                      + (f" · nota {r['Nota']:.0f}" if pd.notna(r.get("Nota", np.nan)) else "")
                                      + (" · 📂 você já tem" if r["Ticker"] in meus else ""))
                                     for _, r in nv.sort_values("Folga %", ascending=False).iterrows()],
                          "dica": "Folga: quanto o preço ainda pode subir até o máximo de compra.",
                          "aba": "Ações em promoção"})
    if meus:
        cm = pos[pos["Veredito"] == "Pode comprar mais"]
        if len(cm):
            itens.append({"grupo": "oportunidade", "icone": "➕", "titulo": "Suas ações que ainda estão baratas",
                          "linhas": [(r["Ticker"], f"R$ {_br(r['Preço (R$)'])}, comprar até R$ {_br(r['Comprar até (R$)'])}"
                                      + f" · {_br(r['Peso %'], 0)}% da carteira")
                                     for _, r in cm.sort_values("Peso %").iterrows()],
                          "dica": "Bons candidatos para o próximo aporte, começando pela de menor peso.",
                          "aba": "Minha carteira"})
    if mira is not None and not mira.empty:
        qs = mira[mira["Falta cair %"] <= 5]
        if len(qs):
            itens.append({"grupo": "oportunidade", "icone": "🎯", "titulo": "Quase entrando na lista",
                          "linhas": [(r["Ticker"], f"falta cair {_br(r['Falta cair %'], 1)}% (até R$ {_br(r['Comprar até (R$)'])})")
                                     for _, r in qs.iterrows()],
                          "dica": "Aprovadas pelos livros que estão um pouco acima do preço máximo de compra.",
                          "aba": "Ações em promoção"})
    if agenda is not None and not agenda.empty:
        lim7 = hoje + timedelta(days=7)
        ag = agenda[agenda["Ainda dá tempo"] & ~agenda["Ticker"].isin(meus)]
        ag = ag[ag["Data com"] <= lim7]
        if len(ag):
            itens.append({"grupo": "oportunidade", "icone": "⏳", "titulo": "Ainda dá tempo de receber",
                          "linhas": [(r["Ticker"], f"data com {r['Data com']:%d/%m}: R$ {_br(r['Valor (R$)'], 4).rstrip('0').rstrip(',')}"
                                      f" por ação ({_br(r['Yield %'], 2)}% do preço)") for _, r in ag.iterrows()],
                          "dica": "Aprovadas por Bazin com provento anunciado. Bazin não comprava só pela data com: "
                                  "o que importa é o yield de todo ano.", "aba": "Dividendos (Bazin)"})
    return itens
