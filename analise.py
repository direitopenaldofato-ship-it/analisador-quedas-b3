"""Cálculos do Analisador de Quedas B3 (sem dependência do Streamlit)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import yfinance as yf

# Composição aproximada do Ibovespa. Edite à vontade: tickers que não
# existirem mais no Yahoo Finance são ignorados automaticamente.
SETORES: dict[str, list[str]] = {
    "Bancos e financeiro": ["ITUB4", "BBDC4", "BBDC3", "BBAS3", "SANB11", "BPAC11", "ABCB4", "ITSA4",
                            "B3SA3", "BBSE3", "CXSE3", "PSSA3", "IRBR3"],
    "Petróleo e gás": ["PETR4", "PETR3", "PRIO3", "BRAV3", "RECV3", "CSAN3", "UGPA3", "VBBR3", "RAIZ4"],
    "Mineração e siderurgia": ["VALE3", "CMIN3", "BRAP4", "GGBR4", "GOAU4", "CSNA3", "USIM5"],
    "Energia elétrica": ["EQTL3", "CMIG4", "EGIE3", "ENGI11",
                         "TAEE11", "CPFE3", "ENEV3", "ISAE4"],
    "Saneamento": ["SBSP3", "SAPR11", "CSMG3"],
    "Varejo e consumo": ["MGLU3", "LREN3", "AZZA3", "ASAI3", "PCAR3", "VIVA3",
                         "NATU3", "ABEV3", "CVCB3", "SMFT3"],
    "Alimentos e agro": ["BEEF3", "MBRF3", "SLCE3", "SMTO3"],
    "Saúde": ["RDOR3", "HAPV3", "FLRY3", "RADL3", "HYPE3"],
    "Construção e imóveis": ["CYRE3", "MRVE3", "DIRR3", "MULT3", "IGTI11", "ALOS3"],
    "Transporte e logística": ["RAIL3", "MOTV3", "RENT3", "VAMO3", "POMO4"],
    "Papel e celulose / químicos": ["SUZB3", "KLBN11", "BRKM5"],
    "Tecnologia e telecom": ["TOTS3", "VIVT3", "TIMS3"],
    "Educação": ["COGN3", "YDUQ3"],
    "Indústria": ["WEGE3"],
}

SETOR_DE = {t: s for s, ts in SETORES.items() for t in ts}
TICKERS_PADRAO = list(SETOR_DE)

# Nome de cada empresa (sem depender de internet). Tickers extras usam o nome vindo do Yahoo/Investidor10.
NOMES: dict[str, str] = {
    "ITUB4": "Itaú Unibanco", "BBDC4": "Bradesco", "BBDC3": "Bradesco", "BBAS3": "Banco do Brasil",
    "SANB11": "Santander Brasil", "BPAC11": "BTG Pactual", "ABCB4": "Banco ABC Brasil", "ITSA4": "Itaúsa",
    "B3SA3": "B3", "BBSE3": "BB Seguridade", "CXSE3": "Caixa Seguridade", "PSSA3": "Porto Seguro",
    "IRBR3": "IRB Re", "PETR4": "Petrobras", "PETR3": "Petrobras", "PRIO3": "PRIO", "BRAV3": "Brava Energia",
    "RECV3": "PetroRecôncavo", "CSAN3": "Cosan", "UGPA3": "Ultrapar", "VBBR3": "Vibra Energia",
    "RAIZ4": "Raízen", "VALE3": "Vale", "CMIN3": "CSN Mineração", "BRAP4": "Bradespar", "GGBR4": "Gerdau",
    "GOAU4": "Metalúrgica Gerdau", "CSNA3": "CSN (Siderúrgica Nacional)", "USIM5": "Usiminas",
    "EQTL3": "Equatorial", "CMIG4": "Cemig", "EGIE3": "Engie Brasil", "ENGI11": "Energisa", "TAEE11": "Taesa",
    "CPFE3": "CPFL Energia", "ENEV3": "Eneva", "ISAE4": "ISA Energia (antiga Transmissão Paulista)",
    "SBSP3": "Sabesp", "SAPR11": "Sanepar", "CSMG3": "Copasa", "MGLU3": "Magazine Luiza",
    "LREN3": "Lojas Renner", "AZZA3": "Azzas 2154 (Arezzo e Soma)", "ASAI3": "Assaí Atacadista",
    "PCAR3": "GPA (Pão de Açúcar)", "VIVA3": "Vivara", "NATU3": "Natura", "ABEV3": "Ambev", "CVCB3": "CVC",
    "SMFT3": "Smart Fit", "BEEF3": "Minerva", "MBRF3": "MBRF (Marfrig e BRF)", "SLCE3": "SLC Agrícola",
    "SMTO3": "São Martinho", "RDOR3": "Rede D'Or", "HAPV3": "Hapvida", "FLRY3": "Fleury",
    "RADL3": "Raia Drogasil", "HYPE3": "Hypera", "CYRE3": "Cyrela", "MRVE3": "MRV", "DIRR3": "Direcional",
    "MULT3": "Multiplan", "IGTI11": "Iguatemi", "ALOS3": "Allos", "RAIL3": "Rumo", "MOTV3": "Motiva (antiga CCR)",
    "RENT3": "Localiza", "VAMO3": "Vamos", "POMO4": "Marcopolo", "SUZB3": "Suzano", "KLBN11": "Klabin",
    "BRKM5": "Braskem", "TOTS3": "Totvs", "VIVT3": "Vivo (Telefônica Brasil)", "TIMS3": "TIM",
    "COGN3": "Cogna", "YDUQ3": "Yduqs", "WEGE3": "WEG",
}

# Os 5 setores do BESST: Bancos, Energia elétrica, Saneamento, Seguros e Telecomunicações.
BESST: dict[str, dict] = {
    "Bancos": {"desc": "serviços financeiros e crédito com demanda recorrente.",
               "tickers": ["ITUB4", "BBDC4", "BBDC3", "BBAS3", "SANB11", "BPAC11", "ABCB4", "ITSA4"]},
    "Energia elétrica": {"desc": "geração, transmissão e distribuição de energia.",
                         "tickers": SETORES["Energia elétrica"]},
    "Seguros": {"desc": "proteção patrimonial, de vida e previdência, geralmente com boa geração de caixa.",
                "tickers": ["BBSE3", "CXSE3", "PSSA3", "IRBR3"]},
    "Saneamento": {"desc": "água e esgoto, com contratos de longo prazo e baixa elasticidade da demanda.",
                   "tickers": SETORES["Saneamento"]},
    "Telecomunicações": {"desc": "internet, telefonia móvel e conectividade.",
                         "tickers": ["VIVT3", "TIMS3"]},
}


def _separar(bruto: pd.DataFrame | None, simbolos: list[str]) -> dict[str, pd.DataFrame]:
    """Separa por ação o que o Yahoo devolveu, só com quem tem histórico suficiente."""
    dados: dict[str, pd.DataFrame] = {}
    if bruto is None:
        return dados
    for s in simbolos:
        try:
            df = bruto[s] if isinstance(bruto.columns, pd.MultiIndex) else bruto
        except KeyError:
            continue
        if "Close" not in df:
            continue
        df = df.dropna(subset=["Close"])
        if len(df) >= 30:
            df.attrs["fonte"] = "Yahoo"
            dados[s.removesuffix(".SA")] = df
    return dados


def baixar(tickers: list[str], periodo: str = "2y") -> dict[str, pd.DataFrame]:
    """Baixa candles diários do Yahoo Finance. Devolve {ticker: DataFrame OHLCV}."""
    simbolos = [f"{t.strip().upper()}.SA" for t in tickers if t.strip()]
    if not simbolos:
        return {}
    try:
        bruto = yf.download(simbolos, period=periodo, interval="1d", group_by="ticker",
                            auto_adjust=False, progress=False, threads=True)
    except Exception:
        bruto = pd.DataFrame()
    dados = _separar(bruto, simbolos)

    # Falha pontual (ex.: "database is locked" no cache do yfinance): tenta de novo só essas, uma de cada vez.
    # Se faltar muita coisa, é bloqueio do Yahoo: vai direto para a reserva.
    de_novo = [s for s in simbolos if s.removesuffix(".SA") not in dados]
    if de_novo and len(de_novo) <= 5:
        try:
            dados.update(_separar(yf.download(de_novo, period=periodo, interval="1d", group_by="ticker",
                                              auto_adjust=False, progress=False, threads=False), de_novo))
        except Exception:
            pass

    # Reserva: o que o Yahoo não entregou (limite de acesso, erro) vem do Investidor10.
    faltam = [s.removesuffix(".SA") for s in simbolos if s.removesuffix(".SA") not in dados]
    if faltam:
        import investidor10 as i10
        dias = {"1y": 365, "2y": 730, "5y": 1825}.get(periodo, 1825)
        with ThreadPoolExecutor(max_workers=3) as ex:
            for t, df in zip(faltam, ex.map(lambda t: i10.precos(t, dias), faltam)):
                if df is not None and len(df) >= 30:
                    dados[t] = df
    return dados


def fontes(dados: dict[str, pd.DataFrame]) -> dict[str, int]:
    """Quantas ações vieram de cada fonte de cotações."""
    cont: dict[str, int] = {}
    for df in dados.values():
        f = df.attrs.get("fonte", "Yahoo")
        cont[f] = cont.get(f, 0) + 1
    return cont


def rsi(fech: pd.Series, n: int = 14) -> pd.Series:
    delta = fech.diff()
    ganho = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    perda = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = ganho / perda.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(100)


def _var(fech: pd.Series, dias: int) -> float:
    if len(fech) <= dias:
        return np.nan
    return (fech.iloc[-1] / fech.iloc[-1 - dias] - 1) * 100


def indicadores(ticker: str, df: pd.DataFrame) -> dict:
    f, v = df["Close"], df["Volume"]
    ult = f.iloc[-1]
    janela_52s = f.iloc[-252:]
    maxima_52s = janela_52s.max()
    mm50 = f.rolling(50).mean().iloc[-1]
    mm200 = f.rolling(200).mean().iloc[-1] if len(f) >= 200 else np.nan
    vol_med20 = v.iloc[-21:-1].mean()
    ret = f.pct_change().dropna()
    vol_anual = ret.iloc[-60:].std() * np.sqrt(252) * 100

    # Sequência de pregões consecutivos em queda
    seq = 0
    for r in reversed(ret.values):
        if r < 0:
            seq += 1
        else:
            break

    linha = {
        "Ticker": ticker,
        "Setor": SETOR_DE.get(ticker, "Outros"),
        "Preço (R$)": ult,
        "Dia %": _var(f, 1),
        "5 dias %": _var(f, 5),
        "1 mês %": _var(f, 21),
        "3 meses %": _var(f, 63),
        "6 meses %": _var(f, 126),
        "12 meses %": _var(f, 252),
        "Da máx. 52s %": (ult / maxima_52s - 1) * 100,
        "Máx. 52s (R$)": maxima_52s,
        "Mín. 52s (R$)": janela_52s.min(),
        "vs MM50 %": (ult / mm50 - 1) * 100 if pd.notna(mm50) else np.nan,
        "vs MM200 %": (ult / mm200 - 1) * 100 if pd.notna(mm200) else np.nan,
        "RSI 14": rsi(f).iloc[-1],
        "Volume x média": v.iloc[-1] / vol_med20 if vol_med20 else np.nan,
        "Volatilidade %": vol_anual,
        "Dias em queda": seq,
        "Data": f.index[-1].date(),
    }
    linha["Sinais"] = ", ".join(sinais(linha))
    linha["Pontuação de queda"] = pontuacao(linha)
    return linha


def sinais(l: dict) -> list[str]:
    s = []
    if l["RSI 14"] < 30:
        s.append("Sobrevendida (RSI<30)")
    if l["Da máx. 52s %"] <= -30:
        s.append("Bear market (−30% da máx.)")
    elif l["Da máx. 52s %"] <= -20:
        s.append("Correção forte (−20%)")
    if pd.notna(l["vs MM200 %"]) and l["vs MM200 %"] < 0:
        s.append("Abaixo da MM200")
    if l["Dia %"] < 0 and pd.notna(l["Volume x média"]) and l["Volume x média"] >= 1.5:
        s.append("Queda com volume alto")
    if l["Dias em queda"] >= 4:
        s.append(f"{l['Dias em queda']} pregões seguidos em queda")
    if pd.notna(l["Mín. 52s (R$)"]) and l["Preço (R$)"] <= l["Mín. 52s (R$)"] * 1.02:
        s.append("Perto da mínima de 52s")
    return s


def pontuacao(l: dict) -> float:
    """0–100: quanto maior, mais intensa a queda (combina horizonte curto e longo)."""
    def norm(x, pior):  # 0 quando x>=0, 1 quando x<=pior
        return 0.0 if pd.isna(x) else float(np.clip(x / pior, 0, 1))
    p = (0.15 * norm(l["Dia %"], -5) + 0.15 * norm(l["5 dias %"], -10)
         + 0.2 * norm(l["1 mês %"], -20) + 0.2 * norm(l["Da máx. 52s %"], -50)
         + 0.15 * float(np.clip((50 - l["RSI 14"]) / 30, 0, 1))
         + 0.15 * norm(l["vs MM200 %"], -30))
    return round(p * 100, 1)


def tabela(dados: dict[str, pd.DataFrame]) -> pd.DataFrame:
    linhas = [indicadores(t, df) for t, df in dados.items()]
    if not linhas:
        return pd.DataFrame()
    return pd.DataFrame(linhas).sort_values("Pontuação de queda", ascending=False)


def recuperacao_necessaria(queda_pct: float) -> float:
    """Quanto a ação precisa subir para voltar ao topo após cair queda_pct%."""
    return (1 / (1 + queda_pct / 100) - 1) * 100
