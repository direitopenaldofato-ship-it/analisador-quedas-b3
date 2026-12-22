"""Ranking de quedas: período escolhido, raridade da queda no histórico da própria ação, o que aconteceu
depois de quedas parecidas e comparação com o Ibovespa."""
from __future__ import annotations

import numpy as np
import pandas as pd

# rótulo -> (coluna da tabela, pregões da janela, pregões mostrados no minigráfico)
PERIODOS = {
    "Hoje": ("Dia %", 1, 22),
    "5 dias": ("5 dias %", 5, 22),
    "1 mês": ("1 mês %", 21, 63),
    "3 meses": ("3 meses %", 63, 126),
    "6 meses": ("6 meses %", 126, 252),
    "12 meses": ("12 meses %", 252, 504),
    "Da máxima": ("Da máx. 52s %", None, 252),
    "Pontuação": ("Pontuação de queda", None, 63),
}
DA_COLUNA = {v[0]: k for k, v in PERIODOS.items()}
NOME_LONGO = {"Hoje": "hoje", "5 dias": "em 5 dias", "1 mês": "em 1 mês", "3 meses": "em 3 meses",
              "6 meses": "em 6 meses", "12 meses": "em 12 meses", "Da máxima": "desde a máxima de 52 semanas",
              "Pontuação": "pontuação de queda"}
NOME_JANELA = {1: "dias", 5: "semanas", 21: "meses", 63: "trimestres", 126: "semestres", 252: "anos"}


def _serie_periodo(close: pd.Series, n: int | None) -> pd.Series:
    """Variação em % de cada janela de n pregões (ou distância da máxima de 52 semanas)."""
    c = close.dropna()
    if n is None:
        return (c / c.rolling(252, min_periods=126).max() - 1).dropna() * 100
    return c.pct_change(n).dropna() * 100


def raridade(close: pd.Series, n: int | None) -> dict:
    """Em que fração das janelas do histórico a ação caiu menos do que agora."""
    s = _serie_periodo(close, n)
    if len(s) < 120:
        return {}
    atual = float(s.iloc[-1])
    pct = float((s > atual).mean() * 100)          # % de janelas com resultado melhor que o atual
    return {"atual": atual, "pior_que": pct, "desde": s.index[0], "pior": float(s.min()),
            "data_pior": s.idxmin()}


def depois(close: pd.Series, n: int | None, horizonte: int = 63) -> dict:
    """Quedas iguais ou maiores que a atual no passado e o retorno nos `horizonte` pregões seguintes.
    Eventos a menos de max(n, 10) pregões um do outro contam uma vez só."""
    c = close.dropna()
    s = _serie_periodo(c, n)
    if len(s) < 200:
        return {}
    atual = float(s.iloc[-1])
    if atual >= 0:
        return {}
    pos = {d: i for i, d in enumerate(c.index)}
    espaco = max(n or 21, 10)
    eventos, ult = [], -10**9
    for d, v in s.iloc[:-1].items():
        i = pos[d]
        if v <= atual and i - ult >= espaco:
            if i + horizonte < len(c) - 1:
                eventos.append((d, float(c.iloc[i + horizonte] / c.iloc[i] - 1) * 100))
            ult = i
    if len(eventos) < 3:
        return {"n": len(eventos), "atual": atual}
    r = np.array([x for _, x in eventos])
    return {"n": len(eventos), "atual": atual, "mediana": float(np.median(r)), "positivos": int((r > 0).sum()),
            "melhor": float(r.max()), "pior": float(r.min()), "ultimo": eventos[-1]}


def ibov_periodo(ibov: pd.Series | None, n: int | None) -> float:
    if ibov is None or not len(ibov):
        return np.nan
    s = _serie_periodo(ibov, n)
    return float(s.iloc[-1]) if len(s) else np.nan


def filtrar(base: pd.DataFrame, filtros: list[str], setor: str | None) -> pd.DataFrame:
    t = base
    if setor:
        t = t[t["Setor"] == setor]
    if "Aprovadas pelos livros" in filtros:
        t = t[t["Aprovada"]]
    if "Sobrevendidas" in filtros:
        t = t[t["RSI 14"] < 30]
    if "Abaixo da MM200" in filtros:
        t = t[t["vs MM200 %"] < 0]
    if "Volume alto" in filtros:
        t = t[t["Volume x média"] >= 1.5]
    if "Perto da mínima" in filtros:
        t = t[t["Preço (R$)"] <= t["Mín. 52s (R$)"] * 1.05]
    return t


def ordenar(t: pd.DataFrame, periodo: str) -> pd.DataFrame:
    col = PERIODOS[periodo][0]
    return t.sort_values(col, ascending=(periodo != "Pontuação"), na_position="last")


def selos(r) -> list[tuple[str, str]]:
    """Sinais técnicos curtos para os cartões."""
    out = []
    if pd.notna(r["RSI 14"]) and r["RSI 14"] < 30:
        out.append((f"Sobrevendida (RSI {r['RSI 14']:.0f})", "#c23b3b"))
    if pd.notna(r["vs MM200 %"]) and r["vs MM200 %"] < 0:
        out.append(("Abaixo da MM200", "#6b7280"))
    if pd.notna(r["Volume x média"]) and r["Volume x média"] >= 1.5 and r["Dia %"] < 0:
        out.append((f"Queda com volume {r['Volume x média']:.1f}x".replace(".", ","), "#b7791f"))
    if r["Dias em queda"] >= 3:
        out.append((f"{int(r['Dias em queda'])} pregões seguidos em queda", "#6b7280"))
    if pd.notna(r["Mín. 52s (R$)"]) and r["Preço (R$)"] <= r["Mín. 52s (R$)"] * 1.02:
        out.append(("Na mínima de 52 semanas", "#c23b3b"))
    return out


def recuperacao(queda: float) -> float:
    """Quanto precisa subir para voltar ao ponto de partida depois de cair `queda`%."""
    return (1 / (1 + queda / 100) - 1) * 100 if queda > -100 else np.inf
