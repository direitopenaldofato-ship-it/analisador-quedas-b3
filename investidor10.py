"""Fonte reserva: Investidor10 (investidor10.com.br).

O app continua usando o Yahoo Finance como fonte principal. Este módulo só é chamado para as ações que o
Yahoo não entregou (limite de acesso, erro ou dado faltando):

* cotações diárias (abertura, máxima, mínima, fechamento e volume, sem ajuste por proventos);
* fundamentos: LPA, VPA, liquidez corrente, balanço, receita e lucro por ano e histórico de dividendos.

Para não sobrecarregar o site: poucas conexões simultâneas, a página de cada ação é lida no máximo uma vez
por dia por processo, e o app ainda guarda os resultados em cache.
"""
from __future__ import annotations

import html
import json
import re
import threading
import time
from collections import defaultdict
from datetime import datetime

import numpy as np
import pandas as pd
import requests

BASE = "https://investidor10.com.br"
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
       "Chrome/124.0 Safari/537.36")
_sessao = requests.Session()
_sessao.headers.update({"User-Agent": _UA, "Accept-Language": "pt-BR,pt;q=0.9"})
_limite = threading.Semaphore(3)          # no máximo 3 pedidos ao mesmo tempo
_paginas: dict[str, tuple[float, dict]] = {}
_TTL_PAGINA = 24 * 3600


def _get(caminho: str, json_: bool = False):
    with _limite:
        for tentativa in range(2):
            try:
                r = _sessao.get(BASE + caminho, timeout=20)
                if r.status_code == 200:
                    return r.json() if json_ else r.text
                if r.status_code == 404:
                    return None
            except (requests.RequestException, ValueError):
                pass
            time.sleep(1.5 * (tentativa + 1))
    return None


def _num_br(txt: str) -> float:
    """'1.234,56' -> 1234.56; '-' ou vazio -> nan."""
    t = (txt or "").strip().replace("R$", "").replace("%", "").strip()
    if not t or t in {"-", "—"}:
        return np.nan
    try:
        return float(t.replace(".", "").replace(",", "."))
    except ValueError:
        return np.nan


def _float(v) -> float:
    try:
        x = float(v)
        return x if np.isfinite(x) else np.nan
    except (TypeError, ValueError):
        return np.nan


def pagina(ticker: str) -> dict:
    """Lê a página da ação: ids internos, indicadores e histórico de dividendos."""
    t = ticker.upper()
    agora = time.time()
    if t in _paginas and agora - _paginas[t][0] < _TTL_PAGINA:
        return _paginas[t][1]
    s = _get(f"/acoes/{t.lower()}/")
    if not s:
        return {}
    out: dict = {"ticker": t}
    m = re.search(r"tickerId\s*=\s*'?(\d+)", s)
    out["ticker_id"] = m.group(1) if m else None
    m = re.search(r"companyId\s*=\s*'?(\d+)", s)
    out["company_id"] = m.group(1) if m else None
    m = re.search(r"<title>\s*([^<]+?)\s*</title>", s)
    out["nome"] = html.unescape(m.group(1)).split(" - ")[1].strip() if m and " - " in m.group(1) else None
    out["indicadores"] = {html.unescape(k): _float(v) for k, v in
                          re.findall(r'data-indicator="([^"]+)"\s+data-current-value="([^"]*)"', s)}
    divs = []
    i = s.find("table-dividends-history")
    if i >= 0:
        corpo = s[i:s.find("</table>", i)]
        for linha in re.findall(r"<tr[^>]*>(.*?)</tr>", corpo, re.S):
            cel = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                   for c in re.findall(r"<td[^>]*>(.*?)</td>", linha, re.S)]
            if len(cel) >= 4:
                try:
                    data_com = datetime.strptime(cel[1], "%d/%m/%Y").date()
                except ValueError:
                    continue
                v = _num_br(cel[3])
                if v > 0:
                    divs.append((data_com.isoformat(), v))
    out["dividendos"] = sorted(divs)
    _paginas[t] = (agora, out)
    return out


def precos(ticker: str, dias: int = 1825) -> pd.DataFrame | None:
    """Candles diários (sem ajuste por proventos), no mesmo formato do Yahoo."""
    p = pagina(ticker)
    if not p.get("ticker_id"):
        return None
    dados = _get(f"/api/cotacoes/volume/ticker/{p['ticker_id']}/{dias}/", json_=True)
    if not dados:
        return None
    df = pd.DataFrame(dados)
    if df.empty or "close" not in df:
        return None
    df.index = pd.to_datetime(df["date"], format="%d/%m/%Y")
    df = df.rename(columns={"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"})
    df = df[["Open", "High", "Low", "Close", "Volume"]].astype(float)
    df["Adj Close"] = df["Close"]
    df = df[~df.index.duplicated(keep="last")].sort_index().dropna(subset=["Close"])
    df.index.name = "Date"
    df.attrs["fonte"] = "Investidor10"
    return df


def fundamentos(ticker: str) -> dict:
    """Fundamentos no formato usado por graham.py (todos em reais)."""
    p = pagina(ticker)
    if not p:
        return {}
    ind = p.get("indicadores", {})
    out: dict = {"nome": p.get("nome"), "lpa": ind.get("LPA"), "vpa": ind.get("VPA"), "liquidez_info": ind.get("Liquidez Corrente")}

    cid = p.get("company_id")
    if cid:
        # Receita e lucro trimestrais dos últimos 10 anos -> soma por ano (só anos com 4 trimestres).
        tri = _get(f"/api/balancos/receitaliquida/chart/{cid}/10/false/", json_=True) or []
        por_ano: dict[int, list] = defaultdict(list)
        for q in tri:
            try:
                por_ano[int(q["year"])].append((_float(q.get("net_revenue")), _float(q.get("net_profit"))))
            except (KeyError, TypeError, ValueError):
                continue
        completos = sorted(a for a, v in por_ano.items() if len(v) == 4)
        out["lucros"] = [float(np.nansum([x[1] for x in por_ano[a]])) for a in completos]
        if tri:
            ult4 = [_float(q.get("net_revenue")) for q in tri[-4:]]
            out["receita"] = float(np.nansum(ult4)) if len(ult4) == 4 else None

        # Balanço: valor do trimestre mais recente de cada linha.
        bp = _get(f"/api/balancos/balancopatrimonial/chart/{cid}/1/", json_=True) or []
        linhas = {}
        for r in bp[1:] if isinstance(bp, list) else []:
            if isinstance(r, list) and len(r) > 1:
                rot = str(r[0]).split(" - ")[0].strip()
                v = r[1][1] if isinstance(r[1], list) and len(r[1]) > 1 else r[1]
                linhas[rot] = _num_br(str(v))
        pc = linhas.get("Passivo Circulante", np.nan)
        pnc = linhas.get("Passivo Não Circulante", np.nan)
        out.update(ac=linhas.get("Ativo Circulante", np.nan), pc=pc,
                   # Sem a dívida de longo prazo separada, usa todo o passivo não circulante (mais conservador).
                   dlp=pnc,
                   pt=pc + pnc if pd.notna(pc) and pd.notna(pnc) else np.nan,
                   pl=linhas.get("Patrimônio Líquido Consolidado", linhas.get("Patrimônio Líquido", np.nan)))

    divs = p.get("dividendos", [])
    out["div_datas"] = divs
    div_ano: dict[int, float] = defaultdict(float)
    for d, v in divs:
        div_ano[int(d[:4])] += v
    out["div_ano"] = dict(div_ano)
    out["anos_div"] = sorted(div_ano)
    return out


if __name__ == "__main__":
    import sys
    for t in sys.argv[1:] or ["PETR4"]:
        df = precos(t)
        print(t, "cotações:", None if df is None else (len(df), df.index[0].date(), df.index[-1].date(),
                                                         df["Close"].iloc[-1]))
        f = fundamentos(t)
        print({k: (v if not isinstance(v, (list, dict)) else f"{len(v)} itens") for k, v in f.items()})
        print(" lucros:", [round(x / 1e9, 1) for x in f.get("lucros", [])][-5:], "div 2025:", f["div_ano"].get(2025))
