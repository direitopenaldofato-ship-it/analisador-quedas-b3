"""Painel do topo: situação do pregão, amplitude do dia, maiores altas e quedas e a frase-resumo do dia."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import feriados as fer

SP = ZoneInfo("America/Sao_Paulo")


def pregao(agora: datetime | None = None) -> tuple[str, str]:
    """Situação do pregão da B3: "rótulo: explicação". Abre às 10h (13h na Quarta-feira de Cinzas) e fecha às 17h55,
    com leilão até 18h (16h55 e 17h no horário de verão dos EUA), só nos dias de pregão; feriados, Carnaval, as
    vésperas de Natal e Ano-Novo e a grade de horários vêm de feriados.py."""
    a = agora or datetime.now(SP)
    hoje = a.date()
    ant, prox = fer.pregao_anterior(hoje), fer.proximo_pregao(hoje)
    volta = f"a bolsa volta a abrir {fer.quando(prox, hoje)}, às {fer.abertura(prox).hour}h"
    nome = fer.feriado(hoje)
    if nome:
        rot = "Sem pregão" if nome.startswith("véspera") else "Feriado"
        return "fechado", (f"{rot}: {nome[0].upper() + nome[1:]}, a B3 não abre hoje. Cotações do pregão de "
                           f"{fer.DIAS_SEM[ant.weekday()]}, {ant:%d/%m}; {volta}")
    if a.weekday() >= 5:
        return "fechado", (f"Fim de semana: cotações do pregão de {fer.DIAS_SEM[ant.weekday()]}, {ant:%d/%m}; "
                           f"{volta}")
    m = a.hour * 60 + a.minute
    ab, fim, leilao = fer.horario(hoje)
    if m < ab.hour * 60 + ab.minute:
        return "fechado", (f"Antes da abertura ({ab.hour}h): cotações do pregão de "
                           f"{fer.DIAS_SEM[ant.weekday()]}, {ant:%d/%m}"
                           + (" (hoje é Quarta-feira de Cinzas)" if ab.hour != 10 else ""))
    if m < fim.hour * 60 + fim.minute:
        return "aberto", f"Pregão aberto: cotações com atraso de até 15 min; a negociação vai até {fer.hora_txt(fim)}"
    if m < leilao.hour * 60 + leilao.minute:
        return "aberto", (f"Leilão de fechamento: os preços de fechamento saem às {fer.hora_txt(leilao)}; "
                          "cotações com atraso de até 15 min")
    # se a bolsa pula algum dia útil por feriado (ou véspera de Natal e Ano-Novo), diz qual
    pula = next((fer.feriado(hoje + pd.Timedelta(days=k)) for k in range(1, (prox - hoje).days)
                 if fer.feriado(hoje + pd.Timedelta(days=k))), None)
    return "fechado", ("Pregão encerrado: cotações de fechamento; " + volta + (f" ({pula})" if pula else ""))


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


def frase(ib_dia: float, amp: dict, humor: dict | None, n_promo: int, destaque: str | None,
          ref: str | None = None) -> str:
    """ref: data do último pregão (dd/mm) quando hoje não houve pregão, para falar no passado."""
    partes = []
    if pd.notna(ib_dia) and ref:
        partes.append(f"No último pregão ({ref}), o Ibovespa {'subiu' if ib_dia >= 0 else 'caiu'} "
                      f"{_br(abs(ib_dia), 1).lstrip('+')}% e {amp['sobem']} de {amp['n']} ações subiram.")
    elif pd.notna(ib_dia):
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
