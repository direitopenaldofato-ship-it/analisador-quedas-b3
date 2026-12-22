"""Resumo dos dados oficiais de cada ação: último balanço e documentos entregues à CVM, proventos anunciados na B3.

Usado na aba Ações em promoção (cartões, filtros e o feed de novidades) e reaproveitável nas outras abas.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np

import queda as qd


def _bi(v: float) -> str:
    """Valor em reais, curto: R$ 2,3 bi / R$ 850 mi."""
    a = abs(v)
    if a >= 1e9:
        s = f"{a / 1e9:,.1f} bi"
    elif a >= 1e6:
        s = f"{a / 1e6:,.0f} mi"
    else:
        s = f"{a:,.0f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if v < 0 else "") + "R$ " + s


def _var(a: float | None, b: float | None) -> float:
    """Variação % de b para a; NaN quando a base é zero, negativa ou falta."""
    if a is None or b is None or not np.isfinite(a) or not np.isfinite(b) or b <= 0:
        return np.nan
    return (a / b - 1) * 100


def balanco(fund_tk: dict) -> dict:
    """Último trimestre entregue à CVM: lucro do trimestre contra o mesmo do ano anterior e lucro de 12 meses."""
    lr = qd.lucro_recente(fund_tk or {})
    if not lr or "3m" not in lr:
        return {}
    out = {"trimestre": lr["nome"], "fim": lr["fim"], "lucro_3m": lr["3m"], "nome_ant": lr.get("nome_ant"),
           "var_3m": _var(lr["3m"], lr.get("3m_ant")), "lucro_ttm": lr.get("ttm"),
           "var_ttm": _var(lr.get("ttm"), lr.get("ttm_ant")), "prejuizo": lr["3m"] < 0}
    v = out["var_3m"]
    if out["prejuizo"]:
        out["tom"] = "ruim"
    elif np.isfinite(v):
        out["tom"] = "bom" if v >= 5 else "ruim" if v <= -15 else "neutro"
    else:
        out["tom"] = "neutro"
    out["alta"] = bool(np.isfinite(v) and v >= 5 and not out["prejuizo"])
    return out


def documentos(docs: list[dict], hoje: date, dias: int = 30) -> dict:
    """Documentos não rotineiros dos últimos `dias`, com assunto e tom; o mais importante primeiro."""
    ini = (hoje - timedelta(days=dias)).isoformat()
    ordem = {"ruim": 0, "atencao": 1, "bom": 2, "neutro": 3}
    rec = []
    for d in docs or []:
        if d["data"] < ini or qd._rotina(d):
            continue
        nome, tom = qd.tema(d)
        rec.append(dict(d, tema=nome, tom=tom))
    rec.sort(key=lambda x: x["data"], reverse=True)          # mais novo primeiro…
    rec.sort(key=lambda x: ordem[x["tom"]])                   # …dentro de cada tom (o que pesa mais vem antes)
    n = {t: sum(1 for x in rec if x["tom"] == t) for t in ordem}
    return {"itens": rec, "n": len(rec), "ruins": n["ruim"], "atencao": n["atencao"], "bons": n["bom"],
            "alerta": n["ruim"] > 0}


def proventos_b3(prov: dict, preco: float, hoje: date) -> dict:
    """Último anúncio de provento na B3 e a próxima data com (somando as parcelas do mesmo dia)."""
    itens = [i for i in (prov or {}).get("itens") or [] if len(i) >= 3]
    if not itens:
        return {}
    hoje_iso = hoje.isoformat()
    out: dict = {"desde": (prov or {}).get("desde")}
    anunc = [i for i in itens if len(i) > 4 and i[4]]
    if anunc:
        ult = max(anunc, key=lambda i: (i[4], i[0]))
        mesmo = [i for i in anunc if i[4] == ult[4] and i[0] == ult[0]]
        out["ultimo"] = {"anuncio": ult[4], "data_com": ult[0], "pagamento": ult[3] if len(ult) > 3 else None,
                         "valor": sum(float(i[1]) for i in mesmo),
                         "tipo": " e ".join(dict.fromkeys(i[2] for i in mesmo))}
    fut = sorted({i[0] for i in itens if i[0] > hoje_iso})
    if fut:
        dc = fut[0]
        mesmo = [i for i in itens if i[0] == dc]
        v = sum(float(i[1]) for i in mesmo)
        out["proxima"] = {"data_com": dc, "valor": v, "pagamento": next((i[3] for i in mesmo if len(i) > 3 and i[3]), None),
                          "tipo": " e ".join(dict.fromkeys(i[2] for i in mesmo)),
                          "yield": v / preco * 100 if preco else np.nan}
    return out


def resumo(tk: str, fund_tk: dict, docs: list[dict], prov: dict, preco: float, hoje: date) -> dict:
    return {"balanco": balanco(fund_tk), "docs": documentos(docs, hoje), "b3": proventos_b3(prov, preco, hoje)}


def novidades(resumos: dict[str, dict], hoje: date, dias: int = 15) -> list[dict]:
    """Feed das novidades oficiais das ações: documentos da CVM e anúncios de proventos na B3 dos últimos dias."""
    ini = (hoje - timedelta(days=dias)).isoformat()
    ev = []
    for tk, r in resumos.items():
        for d in r["docs"]["itens"]:
            if d["data"] >= ini:
                ev.append({"data": d["data"], "ticker": tk, "fonte": "CVM", "tema": d["tema"], "tom": d["tom"],
                           "texto": d["assunto"] or d["tipo"], "link": d["link"], "categoria": d["categoria"],
                           "resumo": d.get("resumo") or ""})
        u = (r["b3"] or {}).get("ultimo")
        if u and u["anuncio"] >= ini:
            ev.append({"data": u["anuncio"], "ticker": tk, "fonte": "B3", "tema": "Dividendos e JCP", "tom": "bom",
                       "texto": f'{u["tipo"]}: R$ {u["valor"]:.4f}'.rstrip("0").rstrip(".").replace(".", ",")
                                + f' por ação, data com {u["data_com"][8:10]}/{u["data_com"][5:7]}'
                                + (f', paga {u["pagamento"][8:10]}/{u["pagamento"][5:7]}' if u.get("pagamento") else ""),
                       "link": None, "categoria": "Proventos"})
    return sorted(ev, key=lambda x: (x["data"], x["ticker"]), reverse=True)


def da_carteira(itens: list[dict], ofi: dict[str, dict]) -> dict:
    """Balanços da carteira pela ótica de dono (Graham): o lucro das empresas que cabe a você.

    itens: [{"t", "q", "custo", "divs", "lpa"}] com divs = dividendos/ano estimados da posição e lpa = lucro por ação
    de 12 meses. Devolve linhas por ação e o resumo da temporada de balanços.
    """
    linhas, seu, seu_div, custo_c = [], 0.0, 0.0, 0.0
    subiu = caiu = prej = 0
    tri = None
    for it in itens:
        r = ofi.get(it["t"]) or {}
        b, d, p = r.get("balanco") or {}, r.get("docs") or {}, r.get("b3") or {}
        lpa = it.get("lpa")
        lucro = it["q"] * lpa if lpa is not None and np.isfinite(lpa) else np.nan
        if np.isfinite(lucro):
            seu += lucro
            seu_div += it.get("divs") or 0.0
            custo_c += it["custo"]
        if b:
            tri = max(tri or b["trimestre"], b["trimestre"], key=lambda x: (x[-2:], x[0]))
            if b["prejuizo"]:
                prej += 1
            elif np.isfinite(b["var_3m"]):
                subiu += b["var_3m"] >= 0
                caiu += b["var_3m"] < 0
        prox = p.get("proxima")
        linhas.append({"t": it["t"], "balanco": b, "lucro_seu": lucro,
                       "lucro_custo": lucro / it["custo"] * 100 if it["custo"] and np.isfinite(lucro) else np.nan,
                       "docs": d, "proxima": prox,
                       "voce_recebe": prox["valor"] * it["q"] if prox else None})
    return {"linhas": linhas, "lucro_seu": seu, "dividendos": seu_div, "reinvestido": seu - seu_div,
            "lucro_custo": seu / custo_c * 100 if custo_c else np.nan, "trimestre": tri,
            "subiu": subiu, "caiu": caiu, "prejuizo": prej, "com_balanco": subiu + caiu + prej,
            "alertas": [l["t"] for l in linhas if (l["docs"] or {}).get("alerta")]}
