"""Por que a ação caiu: separa a parte do mercado, do setor e da própria empresa, e cruza a queda com
dividendos, resultados e os documentos entregues à CVM (fatos relevantes, comunicados e avisos).

Graham pede para separar a queda passageira (o humor do Sr. Mercado) da queda com motivo no valor da empresa.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

RELEVANCIA = {"Fato Relevante": 0, "Informações de Companhias em Recuperação Judicial ou Extrajudicial": 0,
              "Comunicado ao Mercado": 1, "Aviso aos Acionistas": 2, "Dados Econômico-Financeiros": 2}
ICONE_DOC = {"Fato Relevante": "📢", "Comunicado ao Mercado": "📄", "Aviso aos Acionistas": "💵",
             "Dados Econômico-Financeiros": "📊",
             "Informações de Companhias em Recuperação Judicial ou Extrajudicial": "🚨"}
# Tipos burocráticos que quase nunca explicam uma queda
TIPOS_ROTINA = ("valores mobiliários negociados", "demonstrações financeiras adicionais", "versão em inglês",
                "apresentações a analistas", "período de silêncio", "periodo de silencio", "teleconferência",
                "videoconferência", "webcast", "calendário", "agenda de", "liquidação das debêntures",
                "formulário de referência")


def _rotina(d: dict) -> bool:
    txt = f'{d["tipo"]} {d["assunto"]}'.lower()
    return any(x in txt for x in TIPOS_ROTINA)


def _br(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _ret(s: pd.Series, ini: pd.Timestamp) -> float:
    s = s.dropna()
    s = s[s.index >= ini]
    return float(s.iloc[-1] / s.iloc[0] - 1) * 100 if len(s) > 1 else np.nan


def janela(fech: pd.Series) -> tuple[pd.Timestamp, str]:
    """De onde medir a queda: da máxima de 52 semanas, se a ação caiu 10% ou mais dela; senão, do último mês."""
    f = fech.dropna().iloc[-252:]
    i_max = f.idxmax()
    if f.iloc[-1] / f.max() - 1 <= -0.10 and i_max < f.index[-1]:
        return i_max, f"desde a máxima de 52 semanas ({i_max:%d/%m/%Y})"
    ini = f.index[max(len(f) - 22, 0)]
    return ini, f"no último mês (desde {ini:%d/%m/%Y})"


def explicar(tk: str, fech: pd.Series, ibov: pd.Series | None, pares: dict[str, pd.Series], fund: dict,
             docs: list[dict], b: dict, aprovada_graham: bool, aprovada_bazin: bool, setor: str) -> dict:
    f = fech.dropna()
    if len(f) < 30:
        return {}
    ini, txt_jan = janela(f)
    q_acao = _ret(f, ini)
    q_ibov = _ret(ibov, ini) if ibov is not None and len(ibov) else np.nan
    rets_pares = [r for r in (_ret(s, ini) for t, s in pares.items() if t != tk) if pd.notna(r)]
    q_setor = float(np.median(rets_pares)) if len(rets_pares) >= 2 else np.nan

    # decomposição aditiva: mercado + setor além do mercado + empresa além do setor
    base_m = q_ibov if pd.notna(q_ibov) else 0.0
    base_s = q_setor if pd.notna(q_setor) else base_m
    partes = {"Ibovespa": base_m, "Setor": base_s - base_m, "Própria empresa": q_acao - base_s}

    # dividendos que saíram do preço na janela (data ex/com dentro dela)
    divs = [(pd.Timestamp(d), v) for d, v in (fund.get("div_datas") or []) if pd.Timestamp(d) >= ini]
    p_ini = float(f[f.index >= ini].iloc[0])
    div_pct = sum(v for _, v in divs) / p_ini * 100 if p_ini else 0.0
    div_recente = [(d, v) for d, v in divs if d >= f.index[-1] - pd.Timedelta(days=12) and v / float(f.iloc[-1]) >= 0.02]

    # piores pregões da janela e os documentos entregues perto deles
    r = f[f.index >= ini].pct_change().dropna() * 100
    ib_r = ibov.pct_change() * 100 if ibov is not None else None
    piores = []
    docs_ok = [d for d in docs if not _rotina(d)]
    for dia, v in r.nsmallest(3).items():
        if v > -3:
            continue
        perto = [d for d in docs_ok if dia - pd.Timedelta(days=4) <= pd.Timestamp(d["data"]) <= dia + pd.Timedelta(days=1)]
        ib_dia = float(ib_r.get(dia, np.nan)) if ib_r is not None else np.nan
        ex = [v_ for d_, v_ in divs if abs((d_ - dia).days) <= 1]
        piores.append({"dia": dia, "queda": float(v), "ibov": ib_dia, "docs": perto[:3],
                       "dividendo": ex[0] / float(f[f.index < dia].iloc[-1]) * 100 if ex and len(f[f.index < dia]) else None})
    piores.sort(key=lambda x: x["dia"])

    # documentos da janela, os mais importantes primeiro
    na_jan = sorted((d for d in docs_ok if pd.Timestamp(d["data"]) >= ini), key=lambda d: d["data"], reverse=True)
    na_jan.sort(key=lambda d: RELEVANCIA.get(d["categoria"], 3))          # estável: mais novo primeiro em cada nível
    na_jan = sorted(na_jan[:8], key=lambda d: d["data"], reverse=True)
    fatos = [d for d in na_jan if RELEVANCIA.get(d["categoria"], 3) == 0]

    # os números da empresa mudaram?
    numeros = []
    lucros, anos = fund.get("lucros") or [], fund.get("anos_lucros") or []
    if len(lucros) >= 2:
        a1 = anos[-1] if len(anos) == len(lucros) else "último ano"
        a0 = anos[-2] if len(anos) == len(lucros) else "ano anterior"
        if lucros[-1] <= 0:
            numeros.append(("ruim", f"Prejuízo no último balanço anual ({a1}): sem lucro, Graham não vê valor a proteger"))
        elif lucros[-2] > 0 and lucros[-1] < lucros[-2] * 0.8:
            numeros.append(("ruim", f"Lucro caiu {(1 - lucros[-1] / lucros[-2]) * 100:.0f}% no último balanço anual "
                                    f"({a1} contra {a0})"))
        elif lucros[-2] > 0 and lucros[-1] > lucros[-2] * 1.1:
            numeros.append(("bom", f"Lucro cresceu {(lucros[-1] / lucros[-2] - 1) * 100:.0f}% no último balanço anual ({a1})"))
        else:
            numeros.append(("bom", f"Lucro estável no último balanço anual ({a1})"))
    dv = b.get("_divs") or []
    an_d = b.get("_anos") or []
    if len(dv) >= 2 and dv[-2] > 0:
        if dv[-1] < dv[-2] * 0.7:
            numeros.append(("ruim", f"Dividendos caíram {(1 - dv[-1] / dv[-2]) * 100:.0f}% em {an_d[-1]}"))
        elif dv[-1] >= dv[-2]:
            numeros.append(("bom", f"Dividendos mantidos ou maiores em {an_d[-1]}"))
    ruins = [t for c, t in numeros if c == "ruim"]

    # veredito: primeiro, quanto da queda é só da empresa; depois, se os números explicam
    propria = partes["Própria empresa"]
    aprovada = aprovada_graham or aprovada_bazin
    origem = "o mercado todo" if partes["Setor"] > -5 else "o setor"
    if pd.isna(q_acao) or q_acao > -5:
        tom, titulo = "neutro", "A ação não caiu de forma relevante"
        resumo = f"Variação de {_br(q_acao)}% {txt_jan}."
    elif propria > -8 and not ruins and aprovada:
        tom, titulo = "bom", "Parece o Sr. Mercado deprimido"
        resumo = (f"A queda acompanha {origem}, e a empresa continua passando nos critérios dos livros. "
                  "É o tipo de queda que Graham via como oportunidade: o preço caiu, o valor não.")
    elif propria > -8 and ruins:
        tom, titulo = "atencao", f"Caiu junto com {origem}, mas os números pioraram"
        resumo = (f"Quase toda a queda veio {'do mercado todo' if origem == 'o mercado todo' else 'do setor'}, "
                  "não da empresa. Mesmo assim, " + "; ".join(
            r_[0].lower() + r_[1:] for r_ in ruins) + ". Confira se o preço baixo compensa resultados menores.")
    elif propria > -8:
        tom, titulo = "neutro", "Queda do mercado ou do setor"
        resumo = (f"A ação caiu junto com {origem}, sem queda própria relevante. Mas ela não passa hoje nos critérios "
                  "dos livros: preço menor não basta para ser promoção.")
    elif ruins:
        tom, titulo = "ruim", "A queda tem motivo nos números da empresa"
        resumo = (f"A ação caiu {_br(abs(propria))} pontos a mais que o setor, e os resultados pioraram: "
                  + "; ".join(r_[0].lower() + r_[1:] for r_ in ruins) + ". Para Graham, quando o valor da empresa "
                  "cai junto com o preço, não há promoção: confira se a margem de segurança ainda existe.")
    elif fatos or any(p["docs"] for p in piores):
        tom, titulo = "atencao", "Queda própria, com comunicado da empresa: leia antes de comprar"
        resumo = (f"A ação caiu {_br(abs(propria))} pontos a mais que o setor, e a empresa publicou documentos na CVM "
                  "perto das piores quedas. Leia-os: Graham pede para entender se o problema é passageiro ou permanente.")
    else:
        tom, titulo = "atencao", "Queda própria, sem comunicado oficial"
        resumo = (f"A ação caiu {_br(abs(propria))} pontos a mais que o setor e não há fato relevante no período. "
                  "Pode ser notícia na imprensa, expectativa de resultado pior ou só o humor do mercado: confira os "
                  "últimos resultados antes de decidir.")
    if div_pct >= 2 and pd.notna(q_acao) and q_acao <= -5:
        resumo += (f" Parte da queda ({_br(div_pct)}% do preço) é só o dividendo que saiu da cotação: "
                   "esse dinheiro foi para os acionistas.")
    if tom == "atencao":
        curto = "mercado, mas números piores" if propria > -8 else "queda própria, investigue"
    else:
        curto = {"bom": "parece o Sr. Mercado", "ruim": "motivo nos números",
                 "neutro": "queda do mercado" if "mercado" in titulo else "sem queda relevante"}[tom]
    return {"janela": txt_jan, "inicio": ini, "acao": q_acao, "ibov": q_ibov, "setor": q_setor, "setor_nome": setor,
            "n_pares": len(rets_pares), "partes": partes, "div_pct": div_pct, "divs": divs,
            "div_recente": div_recente, "piores": piores, "docs": na_jan, "fatos": fatos, "numeros": numeros,
            "tom": tom, "titulo": titulo, "resumo": resumo, "curto": curto}
