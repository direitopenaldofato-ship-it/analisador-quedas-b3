"""Critérios de Benjamin Graham (O Investidor Inteligente) aplicados às ações da B3.

Referências aos capítulos do livro:
  cap. 8  – o Sr. Mercado: a queda só importa como oportunidade de comprar barato.
  cap. 14 – os sete critérios do investidor defensivo.
  cap. 15 – critérios mais brandos do investidor empreendedor e as ações abaixo do
            capital de giro ("net-nets").
  cap. 20 – a margem de segurança como conceito central.

Fontes dos fundamentos:
  * CVM (data/cvm_fundamentos.json): 10 anos de lucros, receita e o balanço mais recente,
    em reais, direto das demonstrações entregues pelas companhias.
  * B3 (data/proventos_b3.json): proventos dos últimos meses, com data com e valor por ação.
  * Yahoo Finance: LPA, VPA, liquidez e o histórico longo de dividendos; também cobre
    o que faltar na CVM. Investidor10: reserva quando o Yahoo falha.
"""
from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import numpy as np
import pandas as pd
import yfinance as yf

FINANCEIRAS = {"Bancos e financeiro"}                      # cap. 14, item 7: tratadas à parte
CONCESSIONARIAS = {"Energia elétrica", "Saneamento"}        # cap. 14: regra própria de dívida


def _linha(df: pd.DataFrame, *nomes):
    for n in nomes:
        if df is not None and not df.empty and n in df.index:
            s = df.loc[n].dropna()
            if len(s):
                return s.sort_index()          # do mais antigo para o mais recente
    return pd.Series(dtype=float)


def _um(ticker: str) -> dict:
    t = yf.Ticker(f"{ticker}.SA")
    out = {"Ticker": ticker}
    try:
        info = t.info or {}
    except Exception:
        info = {}
    out["nome"] = info.get("longName") or info.get("shortName")
    out["lpa"] = info.get("trailingEps")
    out["vpa"] = info.get("bookValue")
    out["receita"] = info.get("totalRevenue")
    out["liquidez_info"] = info.get("currentRatio")
    try:
        inc = t.income_stmt
    except Exception:
        inc = None
    try:
        bs = t.balance_sheet
    except Exception:
        bs = None
    ll = _linha(inc, "Net Income Common Stockholders", "Net Income")
    out["lucros"] = [float(x) for x in ll.values]
    ac = _linha(bs, "Current Assets")
    pc = _linha(bs, "Current Liabilities")
    dlp = _linha(bs, "Long Term Debt", "Long Term Debt And Capital Lease Obligation")
    pt = _linha(bs, "Total Liabilities Net Minority Interest")
    pl = _linha(bs, "Stockholders Equity", "Common Stock Equity")
    ult = lambda s: float(s.iloc[-1]) if len(s) else np.nan
    out.update(ac=ult(ac), pc=ult(pc), dlp=ult(dlp), pt=ult(pt), pl=ult(pl))
    div_falhou = False
    try:
        d = t.dividends
        out["anos_div"] = sorted({int(y) for y in d.index.year})
        out["div_ano"] = {int(k): float(v) for k, v in d.groupby(d.index.year).sum().items()}
        out["div_datas"] = [(ix.tz_localize(None).date().isoformat() if ix.tzinfo else ix.date().isoformat(), float(v))
                            for ix, v in d.items()]
    except Exception:
        out["anos_div"], out["div_ano"], out["div_datas"] = [], {}, []
        div_falhou = True
    fontes = ["Yahoo"] if info or out["lucros"] or not div_falhou else []

    # Fontes oficiais (arquivos em data/, atualizados todo dia pelo GitHub Actions):
    # CVM para lucros, receita e balanço; B3 para os proventos recentes.
    try:
        import dados_oficiais as do
        c = do.cvm(ticker)
    except Exception:
        do, c = None, {}
    if c:
        out.update(c)
        fontes.append("CVM")

    # Reserva: se o Yahoo limitou o acesso ou deixou dados essenciais faltando, completa com o Investidor10.
    if not info or _vazio(out["lpa"]) or _vazio(out["vpa"]) or not out["lucros"] or div_falhou:
        try:
            import investidor10 as i10
            extra = i10.fundamentos(ticker)
        except Exception:
            extra = {}
        usados = [k for k, v in extra.items() if not _vazio(v) and _vazio(out.get(k))]
        if div_falhou and extra.get("div_datas"):
            usados += [k for k in ("anos_div", "div_ano", "div_datas") if k not in usados]
        for k in usados:
            out[k] = extra[k]
        out["complementos"] = sorted(set(usados))
        if usados:
            fontes.append("Investidor10")

    if do is not None:
        try:
            datas, usou_b3 = do.mesclar_proventos(list(out.get("div_datas") or []), ticker)
        except Exception:
            usou_b3 = False
        if usou_b3:
            out["div_datas"] = datas
            out["anos_div"] = sorted({int(d[:4]) for d, _ in datas})
            div_ano: dict[int, float] = {}
            for d, v in datas:
                div_ano[int(d[:4])] = div_ano.get(int(d[:4]), 0.0) + v
            out["div_ano"] = div_ano
            fontes.append("B3")
    out["fontes"] = fontes
    out["fonte"] = " + ".join(fontes) or "—"
    return out


def _vazio(v) -> bool:
    if v is None:
        return True
    if isinstance(v, float) and np.isnan(v):
        return True
    return isinstance(v, (list, dict)) and len(v) == 0


def baixar_fundamentos(tickers: list[str]) -> dict[str, dict]:
    with ThreadPoolExecutor(max_workers=6) as ex:
        return {r["Ticker"]: r for r in ex.map(_um, tickers)}


def anos_seguidos_dividendos(anos: list[int]) -> int:
    """Anos consecutivos com dividendo, terminando no último ano completo (ou no atual)."""
    if not anos:
        return 0
    s = set(anos)
    ano = date.today().year
    if ano not in s:                 # o ano corrente pode ainda não ter pago
        ano -= 1
    n = 0
    while ano in s:
        n += 1
        ano -= 1
    return n


def historico_truncado(anos: list[int], seguidos: int) -> bool:
    """True se a sequência de dividendos começa no primeiro ano das fontes e tem de 15 a 19 anos: a sequência
    real provavelmente é maior, mas as fontes (Yahoo e B3) só guardam o histórico desde cerca de 2008."""
    if not anos or not 15 <= seguidos < 20:
        return False
    ano_fim = date.today().year if date.today().year in set(anos) else date.today().year - 1
    return ano_fim - seguidos + 1 == min(anos)


def avaliar(f: dict, preco: float, setor: str, taxa_rf: float, receita_min: float) -> dict:
    """Devolve indicadores, checklist defensivo/empreendedor e classificação de Graham."""
    lpa, vpa = f.get("lpa"), f.get("vpa")
    # Checagem de sanidade: LPA que dá P/L < 1 é quase sempre erro de unidade no Yahoo.
    suspeito = bool(lpa and lpa > 0 and preco / lpa < 1)
    if suspeito:
        lpa = None
    lucros = f.get("lucros") or []
    fin = setor in FINANCEIRAS
    conc = setor in CONCESSIONARIAS

    # P/L sobre o lucro médio de 3 anos (cap. 14, critério 6), sem misturar moedas:
    # LPA em reais × (lucro médio dos 3 últimos anos / lucro do último ano).
    pl3 = np.nan
    if lpa and len(lucros) >= 1 and lucros[-1] > 0:
        lpa3 = lpa * np.mean(lucros[-3:]) / lucros[-1]
        pl3 = preco / lpa3 if lpa3 > 0 else np.nan
    pl_atual = preco / lpa if lpa and lpa > 0 else np.nan
    pvpa = preco / vpa if vpa and vpa > 0 else np.nan
    num_graham = math.sqrt(22.5 * lpa * vpa) if lpa and vpa and lpa > 0 and vpa > 0 else np.nan
    margem_graham = (num_graham / preco - 1) * 100 if pd.notna(num_graham) else np.nan
    rend_lucros = 100 / pl_atual if pd.notna(pl_atual) else np.nan        # "poder de lucro", cap. 20

    ac, pc, dlp, pt, pl = (f.get(k, np.nan) for k in ("ac", "pc", "dlp", "pt", "pl"))
    liquidez = ac / pc if pc and pd.notna(ac) and pc > 0 else (f.get("liquidez_info") or np.nan)
    capital_giro = ac - pc if pd.notna(ac) and pd.notna(pc) else np.nan
    divida_cg = dlp / capital_giro if pd.notna(dlp) and pd.notna(capital_giro) and capital_giro > 0 else (
        np.inf if pd.notna(dlp) and dlp > 0 else 0.0)
    divida_pl = dlp / pl if pd.notna(dlp) and pl and pl > 0 else np.nan
    # Capital de giro líquido por ação (AC − passivo total), convertido em reais via VPA.
    ncav_acao = vpa * (ac - pt) / pl if vpa and pd.notna(ac) and pd.notna(pt) and pl and pl > 0 else np.nan

    anos_div = anos_seguidos_dividendos(f.get("anos_div", []))
    paga_div = anos_div >= 1
    sem_prejuizo = bool(lucros) and all(x > 0 for x in lucros)
    sem_prejuizo_5 = bool(lucros) and all(x > 0 for x in lucros[-5:])        # cap. 15: últimos 5 anos
    # Cap. 14: crescimento de pelo menos 1/3 em 10 anos, comparando médias de 3 anos no início e no fim.
    if len(lucros) >= 6:
        ini, fim_ = float(np.mean(lucros[:3])), float(np.mean(lucros[-3:]))
        cresc_txt = "média de 3 anos, início × fim"
    else:
        ini, fim_ = (lucros[0], lucros[-1]) if len(lucros) >= 2 else (np.nan, np.nan)
        cresc_txt = "primeiro × último ano"
    cresc = (fim_ / ini - 1) * 100 if pd.notna(ini) and ini > 0 else np.nan
    cresc_simples = (lucros[-1] / lucros[0] - 1) * 100 if len(lucros) >= 2 and lucros[0] > 0 else np.nan
    receita = f.get("receita") or np.nan

    def ok(cond):
        return None if cond is None else bool(cond)

    # ---- Investidor defensivo: os 7 critérios (cap. 14) ----
    if fin:
        cond_fin, txt_fin = None, "não se aplica a bancos e seguradoras (cap. 14)"
    elif conc:
        cond_fin = pd.notna(divida_pl) and divida_pl <= 2
        txt_fin = f"dívida LP / patrimônio = {divida_pl:.2f} (máx. 2)" if pd.notna(divida_pl) else "sem dados"
    else:
        cond_fin = pd.notna(liquidez) and liquidez >= 2 and divida_cg <= 1
        txt_fin = (f"liquidez {liquidez:.2f} (mín. 2) · dívida LP / capital de giro "
                   f"{'∞' if np.isinf(divida_cg) else f'{divida_cg:.2f}'} (máx. 1)") if pd.notna(liquidez) else "sem dados"
    defensivo = [
        ("1. Tamanho adequado", ok(pd.notna(receita) and receita >= receita_min),
         f"receita R$ {receita / 1e9:.1f} bi (mín. R$ {receita_min / 1e9:.0f} bi)" if pd.notna(receita) else "sem dados"),
        ("2. Condição financeira forte", ok(cond_fin) if cond_fin is not None else None, txt_fin),
        ("3. Estabilidade de lucros", ok(sem_prejuizo) if lucros else None,
         f"lucro em todos os {len(lucros)} anos disponíveis (Graham: 10)" if sem_prejuizo
         else f"houve prejuízo nos {len(lucros)} anos disponíveis" if lucros else "sem dados"),
        ("4. Histórico de dividendos",
         None if historico_truncado(f.get("anos_div", []), anos_div) else ok(anos_div >= 20),
         f"{anos_div} anos seguidos, em todo o histórico das fontes (desde {min(f.get('anos_div'))}): "
         "não dá para confirmar os 20" if historico_truncado(f.get("anos_div", []), anos_div)
         else f"{anos_div} anos seguidos (mín. 20)"),
        ("5. Crescimento dos lucros", ok(pd.notna(cresc) and cresc >= 100 / 3) if pd.notna(cresc) else None,
         f"{cresc:+.0f}% em {len(lucros)} anos, {cresc_txt} (Graham: +33% em 10)" if pd.notna(cresc) else "sem dados"),
        ("6. P/L moderado", ok(pd.notna(pl3) and pl3 <= 15),
         f"P/L sobre lucro médio de 3 anos = {pl3:.1f} (máx. 15)" if pd.notna(pl3) else "sem lucro"),
        ("7. Preço/patrimônio moderado",
         ok(pd.notna(pvpa) and (pvpa <= 1.5 or (pd.notna(pl3) and pl3 * pvpa <= 22.5))),
         f"P/VPA {pvpa:.2f} (máx. 1,5) · P/L×P/VPA {pl3 * pvpa:.1f} (máx. 22,5)"
         if pd.notna(pvpa) and pd.notna(pl3) else f"P/VPA {pvpa:.2f} (máx. 1,5)" if pd.notna(pvpa)
         else "patrimônio negativo ou sem dados"),
    ]

    # ---- Investidor empreendedor: critérios mais brandos (cap. 15) ----
    if fin:
        cond_fin_e = None
    elif conc:
        cond_fin_e = pd.notna(divida_pl) and divida_pl <= 2
    else:
        cond_fin_e = pd.notna(liquidez) and liquidez >= 1.5 and divida_cg <= 1.1
    empreendedor = [
        ("P/L baixo (≤ 9)", ok(pd.notna(pl_atual) and pl_atual <= 9),
         f"P/L atual {pl_atual:.1f}" if pd.notna(pl_atual) else "sem lucro"),
        ("Condição financeira", ok(cond_fin_e) if cond_fin_e is not None else None,
         "liquidez ≥ 1,5 e dívida LP ≤ 110% do capital de giro" if not (fin or conc)
         else "não se aplica" if fin else "dívida LP ≤ 2× patrimônio"),
        ("Sem prejuízo recente", ok(sem_prejuizo_5) if lucros else None,
         f"últimos {min(len(lucros), 5)} anos (Graham: 5)"),
        ("Paga dividendos", ok(paga_div), "algum dividendo atual"),
        ("Lucro maior que no início do período",
         ok(pd.notna(cresc_simples) and cresc_simples > 0) if pd.notna(cresc_simples) else None,
         f"{cresc_simples:+.0f}% em {len(lucros)} anos" if pd.notna(cresc_simples) else "sem dados"),
        ("Preço ≤ 120% do patrimônio", ok(pd.notna(pvpa) and pvpa <= 1.2),
         f"P/VPA {pvpa:.2f}" if pd.notna(pvpa) else "sem dados"),
    ]

    passa = lambda lst: all(v is not False for _, v, _ in lst) and any(v for _, v, _ in lst)
    net_net = pd.notna(ncav_acao) and ncav_acao > 0 and preco <= ncav_acao and sem_prejuizo
    if suspeito:
        classe = "Dados inconsistentes no Yahoo"
    elif net_net:
        classe = "Net-net (abaixo do capital de giro)"
    elif passa(defensivo):
        classe = "Defensivo: aprovada"
    elif passa(empreendedor):
        classe = "Empreendedor: aprovada"
    elif not lpa or lpa <= 0 or (lucros and lucros[-1] <= 0):
        classe = "Especulação: sem lucro"
    elif pd.notna(margem_graham) and margem_graham > 0:
        classe = "Abaixo do nº de Graham, mas reprovada"
    else:
        classe = "Sem margem de segurança"

    return {
        "Preço (R$)": preco, "LPA (R$)": lpa, "VPA (R$)": vpa,
        "Nº de Graham (R$)": num_graham, "Margem de Graham %": margem_graham,
        "P/L": pl_atual, "P/L médio 3a": pl3, "P/VPA": pvpa,
        "Rendimento dos lucros %": rend_lucros,
        "Prêmio sobre renda fixa %": rend_lucros - taxa_rf if pd.notna(rend_lucros) else np.nan,
        "Liquidez corrente": liquidez, "Capital de giro líq./ação (R$)": ncav_acao,
        "Anos seguidos de dividendos": anos_div,
        "Critérios defensivos": sum(1 for _, v, _ in defensivo if v),
        "Classificação de Graham": classe,
        "_defensivo": defensivo, "_empreendedor": empreendedor,
    }


CURTO = {"Net-net (abaixo do capital de giro)": "Net-net", "Defensivo: aprovada": "Defensivo ✓",
         "Empreendedor: aprovada": "Empreendedor ✓", "Abaixo do nº de Graham, mas reprovada": "Barata, reprovada",
         "Sem margem de segurança": "Sem margem", "Especulação: sem lucro": "Especulação",
         "Dados inconsistentes no Yahoo": "Dados ruins"}

APROVADAS = ("Net-net (abaixo do capital de giro)", "Defensivo: aprovada", "Empreendedor: aprovada")


def leitura_sr_mercado(queda_max: float, pontuacao: float, classe: str, margem: float,
                       bazin_ok: bool = False) -> str:
    """Cap. 8: a queda só tem significado como oportunidade quando há valor por trás.
    Bazin: crashes são salutares quando derrubam as ações até preços remunerativos (yield ≥ 6%)."""
    caiu = queda_max <= -20 or pontuacao >= 50
    if classe.startswith("Dados"):
        return "Dados do Yahoo inconsistentes: conferir no RI da empresa"
    if classe.startswith("Especulação"):
        return "Evitar: queda sem lucro por trás" if caiu else "Especulativa"
    if classe in APROVADAS or bazin_ok:
        return "Sr. Mercado deprimido: oportunidade a estudar" if caiu else "Boa empresa a preço razoável"
    if pd.notna(margem) and margem > 0:
        return "Queda com algum valor: estudar com cuidado" if caiu else "Barata pelo nº de Graham"
    return "Caiu, mas ainda sem margem de segurança" if caiu else "Preço cheio"
