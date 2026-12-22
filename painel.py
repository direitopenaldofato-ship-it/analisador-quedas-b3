"""Painel do topo: situação do pregão, amplitude do dia, maiores altas e quedas e a frase-resumo do dia."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

SP = ZoneInfo("America/Sao_Paulo")


def pregao(agora: datetime | None = None) -> tuple[str, str]:
    """Situação aproximada do pregão da B3 (10h às 17h55, dias úteis; feriados não são considerados)."""
    a = agora or datetime.now(SP)
    if a.weekday() >= 5:
        return "fechado", "Fim de semana: cotações do último pregão"
    m = a.hour * 60 + a.minute
    if m < 10 * 60:
        return "fechado", "Antes da abertura (10h): cotações de ontem"
    if m <= 17 * 60 + 55:
        return "aberto", "Pregão aberto: cotações com atraso de até 15 min"
    return "fechado", "Pregão encerrado: cotações de fechamento"


def amplitude(tab: pd.DataFrame) -> dict:
    d = tab["Dia %"].dropna()
    sobe, cai = int((d > 0.05).sum()), int((d < -0.05).sum())
    return {"sobem": sobe, "caem": cai, "estaveis": len(d) - sobe - cai, "n": len(d),
            "pct_sobem": sobe / len(d) * 100 if len(d) else 0, "pct_caem": cai / len(d) * 100 if len(d) else 0,
            "mediana": float(d.median()) if len(d) else np.nan}


def extremos(tab: pd.DataFrame, n: int = 3) -> tuple[list, list]:
    t = tab[["Ticker", "Dia %"]].dropna().sort_values("Dia %")
    quedas = [(r.Ticker, r._2) for r in t.head(n).itertuples() if r._2 < 0]
    altas = [(r.Ticker, r._2) for r in t.tail(n).iloc[::-1].itertuples() if r._2 > 0]
    return quedas, altas


def _br(v, d=1):
    return f"{v:+,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def frase(ib_dia: float, amp: dict, humor: dict | None, n_promo: int, destaque: str | None) -> str:
    partes = []
    if pd.notna(ib_dia):
        tipo = "alta" if ib_dia >= 0.3 else "queda" if ib_dia <= -0.3 else "estabilidade"
        partes.append(f"Dia de **{tipo}**: o Ibovespa {'sobe' if ib_dia >= 0 else 'cai'} "
                      f"{_br(abs(ib_dia), 1).lstrip('+')}% e {amp['sobem']} de {amp['n']} ações sobem.")
    if humor:
        partes.append(f"O Sr. Mercado está **{humor['faixa'].lower()}** (humor {humor['valor']:.0f} de 100).")
    if n_promo:
        partes.append(f"**{n_promo}** {'ação está' if n_promo == 1 else 'ações estão'} em promoção pelos livros"
                      + (f"; destaque: **{destaque}**." if destaque else "."))
    else:
        partes.append("Nenhuma ação está em promoção pelos livros: Graham e Bazin esperariam na renda fixa.")
    return " ".join(partes)
