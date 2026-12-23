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


# Assunto de cada documento, pelas palavras do título. A ordem importa: o primeiro que casar vale.
# tom: "ruim" costuma derrubar o preço, "atencao" pede leitura, "bom" costuma ser positivo, "neutro" informativo.
TEMAS = [
    ("Recuperação judicial", "ruim", ("recuperação judicial", "recuperação extrajudicial")),
    ("Oferta de ações (pode diluir)", "ruim", ("oferta pública de distribuição", "follow-on", "aumento de capital",
                                               "emissão de ações", "oferta subsequente", "oferta primária")),
    ("Processo, multa ou investigação", "ruim", ("processo judicial", "processo administrativo", "processo sancionador", "ação judicial",
                                                 "ação civil", "multa", "autuação", "investigação", "leniência",
                                                 "decisão judicial", "arbitragem", "sentença", "tcu ", "cade")),
    ("Rating rebaixado", "ruim", ("rebaix", "downgrade", "perspectiva negativa")),
    ("Rating elevado", "bom", ("elevação do rating", "upgrade", "perspectiva positiva")),
    ("Rating", "neutro", ("rating",)),
    ("Troca de auditor", "atencao", ("mudança de auditor", "mudança dos auditor", "troca de auditor",
                                     "substituição de auditor", "substituição do auditor", "substituição dos auditor",
                                     "contratação de auditor", "contratação do auditor", "rodízio de auditor")),
    ("Troca na diretoria", "atencao", ("renúncia", "desligamento", "substituição", "novo diretor", "novo presidente",
                                       "eleição de diretor", "eleição de presidente", "ceo", "sucessão",
                                       "mudança na diretoria", "alteração na diretoria", "alterações na diretoria",
                                       "composição do conselho", "composição da diretoria")),
    ("Esclarecimento sobre notícia", "atencao", ("esclarecimento", "ofício", "questionamento", "notícia divulgada",
                                                         "notícia veiculada", "matéria")),
    ("Projeções (guidance)", "atencao", ("projeç", "guidance", "estimativa")),
    ("Dividendos e JCP", "bom", ("dividendo", "juros sobre", "juros sob", "capital próprio", "jcp", "remuneração", "provento",
                                 "payout")),
    ("Recompra de ações", "bom", ("recompra",)),
    ("Resultado do trimestre", "neutro", ("desempenho", "resultado", "release", "demonstrações financeiras",
                                          "informações trimestrais")),
    ("Compra ou venda de ativo", "neutro", ("aquisição", "alienação", "fusão", "incorporação", "venda de",
                                            "desinvestimento", "parceria")),
    ("Dívida e debêntures", "neutro", ("debênture", "notas promissórias", "captação", "bond", "emissão de notas")),
]
COR_TOM = {"ruim": "#c23b3b", "atencao": "#d07a00", "bom": "#1f8a4c", "neutro": "#6b7280"}


_RX_TEMAS = None


def tema(d: dict) -> tuple[str, str]:
    """Assunto pelo título (palavra inteira no início; prefixos como "rebaix" e "projeç" casam o resto)."""
    import re
    global _RX_TEMAS
    if _RX_TEMAS is None:
        _RX_TEMAS = [(n, t, re.compile(r"\b(?:" + "|".join(re.escape(c.strip()) for c in ch) + r")", re.I))
                     for n, t, ch in TEMAS]
    for txt in (d["assunto"], d["tipo"]):          # primeiro o título; se não disser nada, o tipo do documento
        for nome, tom, rx in _RX_TEMAS:
            if txt and rx.search(f" {txt} "):
                if nome.startswith("Oferta") and re.search(r"homologa|bonifica|juros sobre|capitaliza", txt, re.I):
                    return "Aumento de capital (sem nova oferta)", "neutro"
                if tom == "ruim" and re.search(r"favorável|êxito|vitória|encerramento", txt, re.I):
                    return nome, "bom"
                return nome, tom
    if d["categoria"] == "Fato Relevante":
        return "Fato relevante", "atencao"
    return "Outros", "neutro"


def _maiusc(t: str) -> str:
    return t[:1].upper() + t[1:]


def _trim_nome(fim: str) -> str:
    return f"{(int(fim[5:7]) - 1) // 3 + 1}T{fim[2:4]}"


def lucro_recente(fund: dict) -> dict:
    """Lucro do último trimestre (contra o mesmo trimestre do ano anterior) e dos últimos 12 meses, pelos ITR da CVM."""
    tr = fund.get("trimestres") or {}
    if not tr:
        return {}
    anual = dict(zip(fund.get("anos_lucros") or [], fund.get("lucros") or []))

    def ytd(fim):
        x = tr.get(fim) or {}
        return x.get("ytd", x.get("3m") if fim[5:7] == "03" else None)

    fim = max(tr)
    out = {"fim": fim, "nome": _trim_nome(fim)}
    ant = f"{int(fim[:4]) - 1}{fim[4:]}"
    q, q0 = (tr.get(fim) or {}).get("3m"), (tr.get(ant) or {}).get("3m")
    if q is not None:
        out["3m"], out["3m_ant"], out["nome_ant"] = q, q0, _trim_nome(ant)
    y = int(fim[:4])
    a1, a2 = anual.get(y - 1), anual.get(y - 2)
    ant2 = f"{y - 2}{fim[4:]}"
    if ytd(fim) is not None and ytd(ant) is not None and a1 is not None:
        out["ttm"] = ytd(fim) + a1 - ytd(ant)
        if ytd(ant2) is not None and a2 is not None:
            out["ttm_ant"] = ytd(ant) + a2 - ytd(ant2)
    return out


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
    pares_lista = sorted(((t, _ret(s, ini)) for t, s in pares.items()), key=lambda x: (np.isnan(x[1]), x[1]))
    pares_lista = [(t, r) for t, r in pares_lista if pd.notna(r)]
    if tk not in dict(pares_lista) and pd.notna(q_acao):
        pares_lista = sorted(pares_lista + [(tk, q_acao)], key=lambda x: x[1])
    rets_pares = [r for t, r in pares_lista if t != tk]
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
    total = ((float(f.iloc[-1]) + sum(v for _, v in divs)) / p_ini - 1) * 100 if p_ini else np.nan

    # séries do período, base 100, para o gráfico
    fj = f[f.index >= ini]
    serie = pd.DataFrame({tk: fj / fj.iloc[0] * 100})
    if ibov is not None and len(ibov):
        ib_j = ibov.reindex(fj.index, method="ffill")
        if ib_j.notna().sum() > 1:
            serie["Ibovespa"] = ib_j / ib_j.dropna().iloc[0] * 100
    norm = [s_[s_.index >= ini] / s_[s_.index >= ini].iloc[0] * 100 for t, s_ in pares.items()
            if t != tk and len(s_[s_.index >= ini]) > 1]
    if len(norm) >= 2:
        serie["Setor"] = pd.concat(norm, axis=1).reindex(fj.index, method="ffill").median(axis=1)

    # piores pregões da janela e os documentos entregues perto deles
    r = f[f.index >= ini].pct_change().dropna() * 100
    ib_r = ibov.pct_change() * 100 if ibov is not None else None
    piores = []
    docs_ok = []
    for d in docs:
        if not _rotina(d):
            t_, tom_ = tema(d)
            docs_ok.append({**d, "tema": t_, "tom": tom_})
    for dia, v in r.nsmallest(3).items():
        if v > -3:
            continue
        perto = [d for d in docs_ok if dia - pd.Timedelta(days=4) <= pd.Timestamp(d["data"]) <= dia + pd.Timedelta(days=1)]
        ib_dia = float(ib_r.get(dia, np.nan)) if ib_r is not None else np.nan
        ex = [v_ for d_, v_ in divs if abs((d_ - dia).days) <= 1]
        perto.sort(key=lambda d: ({"ruim": 0, "atencao": 1, "bom": 2}.get(d["tom"], 3), RELEVANCIA.get(d["categoria"], 3)))
        piores.append({"dia": dia, "queda": float(v), "ibov": ib_dia, "docs": perto[:3],
                       "suspeito": pd.notna(ib_dia) and abs(ib_dia) >= 8,
                       "dividendo": ex[0] / float(f[f.index < dia].iloc[-1]) * 100 if ex and len(f[f.index < dia]) else None})
    piores.sort(key=lambda x: x["dia"])

    # documentos da janela, os mais importantes primeiro
    todos_jan = sorted((d for d in docs_ok if pd.Timestamp(d["data"]) >= ini), key=lambda d: d["data"], reverse=True)
    prio = {"ruim": 0, "atencao": 1, "bom": 2, "neutro": 3}
    na_jan = sorted(todos_jan, key=lambda d: (prio[d["tom"]], RELEVANCIA.get(d["categoria"], 3)))   # estável
    na_jan = sorted(na_jan[:10], key=lambda d: d["data"], reverse=True)
    fatos = [d for d in todos_jan if RELEVANCIA.get(d["categoria"], 3) == 0]
    negativos = [d for d in todos_jan if d["tom"] == "ruim"]
    temas: dict[str, int] = {}
    for d in todos_jan:
        if d["tema"] != "Outros":
            temas[d["tema"]] = temas.get(d["tema"], 0) + 1

    # os números da empresa mudaram? Primeiro o trimestre mais recente; o balanço anual só na falta dele.
    numeros = []
    lr = lucro_recente(fund)
    if lr.get("3m") is not None:
        q, q0, nm = lr["3m"], lr.get("3m_ant"), lr["nome"]
        if q <= 0:
            numeros.append(("ruim", f"Prejuízo no {nm}" + (f" (no {lr['nome_ant']} houve lucro)" if q0 and q0 > 0 else "")))
        elif q0 and q0 > 0 and q < q0 * 0.8:
            numeros.append(("ruim", f"Lucro do {nm} caiu {(1 - q / q0) * 100:.0f}% contra o {lr['nome_ant']}"))
        elif q0 and q0 > 0 and q > q0 * 1.1:
            numeros.append(("bom", f"Lucro do {nm} cresceu {(q / q0 - 1) * 100:.0f}% contra o {lr['nome_ant']}"))
        elif q0 and q0 > 0:
            numeros.append(("bom", f"Lucro do {nm} estável contra o {lr['nome_ant']}"))
        elif q0 is not None and q0 <= 0 and q > 0:
            numeros.append(("bom", f"Voltou a ter lucro no {nm} (prejuízo no {lr['nome_ant']})"))
    if lr.get("ttm") is not None:
        t, t0 = lr["ttm"], lr.get("ttm_ant")
        if t <= 0:
            numeros.append(("ruim", "Prejuízo nos últimos 12 meses: sem lucro, Graham não vê valor a proteger"))
        elif t0 and t0 > 0 and t < t0 * 0.8:
            numeros.append(("ruim", f"Lucro dos últimos 12 meses caiu {(1 - t / t0) * 100:.0f}%"))
        elif t0 and t0 > 0:
            numeros.append(("bom" if t >= t0 * 0.95 else "neutro",
                            f"Lucro dos últimos 12 meses {'subiu' if t >= t0 else 'caiu'} {abs(t / t0 - 1) * 100:.0f}%"))
    lucros, anos = fund.get("lucros") or [], fund.get("anos_lucros") or []
    if not numeros and len(lucros) >= 2:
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
    lucro_ruim = [t for c, t in numeros if c == "ruim" and ("ucro" in t or "rejuízo" in t)]
    lucro_bom = [t for c, t in numeros if c == "bom" and ("ucro" in t or "lucro" in t)]
    misto = bool(ruins) and not lucro_ruim and bool(lucro_bom)      # o lucro vai bem; só os dividendos caíram
    _low = lambda t: t[:1].lower() + t[1:]

    # veredito: primeiro, quanto da queda é só da empresa; depois, se os números explicam
    propria = partes["Própria empresa"]
    aprovada = aprovada_graham or aprovada_bazin
    origem = "o mercado todo" if partes["Setor"] > -5 else "o setor"
    do_origem = "do mercado todo" if origem == "o mercado todo" else "do setor"
    mais = f"{_br(abs(propria), 0)} pontos a mais que o {'setor' if pd.notna(q_setor) else 'Ibovespa'}"
    if pd.isna(q_acao) or q_acao > -5:
        tom, titulo = "neutro", "A ação não caiu de forma relevante"
        frase = f"Variação de {_br(q_acao)}% {txt_jan}."
        licao = "Sem queda, não há promoção a avaliar: decida pelo preço máximo de compra dos livros."
    elif propria > -8 and not ruins and aprovada:
        tom, titulo = "bom", "Parece o Sr. Mercado deprimido"
        frase = f"A queda veio {do_origem}, não da empresa, que segue aprovada pelos livros."
        licao = "É o tipo de queda que Graham via como oportunidade: o preço caiu, o valor não."
    elif propria > -8 and ruins:
        tom, titulo = "atencao", (f"Caiu junto com {origem}, com sinais mistos nos números" if misto else
                                  f"Caiu junto com {origem}, mas os números pioraram")
        frase = (f"A queda veio {do_origem}. {_maiusc(_low(lucro_bom[0]))}, mas {_low(ruins[0])}." if misto else
                 f"A queda veio {do_origem}, mas {_low(ruins[0])}.")
        licao = "Graham pede para conferir se o preço baixo compensa os resultados menores."
    elif propria > -8:
        tom, titulo = "neutro", "Queda do mercado ou do setor"
        frase = f"A queda veio {do_origem}, mas a ação não passa hoje nos critérios dos livros."
        licao = "Preço menor não basta: sem passar nos critérios, não é promoção."
    elif ruins and misto:
        tom, titulo = "atencao", "Queda própria, com sinais mistos nos números"
        frase = f"A ação caiu {mais}. {_maiusc(_low(lucro_bom[0]))}, mas {_low(ruins[0])}."
        licao = ("Graham olharia o lucro, que segue de pé; Bazin olharia os dividendos, que caíram. Veja se o corte "
                 "dos dividendos é passageiro (investimento, dívida) ou uma nova política da empresa.")
    elif ruins:
        tom, titulo = "ruim", "A queda tem motivo nos números da empresa"
        frase = f"A ação caiu {mais}, e {_low(ruins[0])}."
        licao = ("Para Graham, quando o valor da empresa cai junto com o preço, não há promoção: confira se a margem "
                 "de segurança ainda existe.")
    elif negativos:
        tom, titulo = "ruim", f"Queda própria, com notícia negativa da empresa: {negativos[0]['tema'].lower()}"
        frase = f"A ação caiu {mais}, e a empresa publicou uma notícia negativa na CVM."
        licao = "Leia o documento: Graham pede para entender se o problema é passageiro ou permanente."
    elif fatos or any(p["docs"] for p in piores):
        tom, titulo = "atencao", "Queda própria, com comunicado da empresa"
        frase = f"A ação caiu {mais}, e a empresa publicou documentos na CVM perto das piores quedas."
        licao = "Leia os comunicados antes de comprar: Graham pede para entender se o problema é passageiro ou permanente."
    else:
        tom, titulo = "atencao", "Queda própria, sem comunicado oficial"
        frase = f"A ação caiu {mais}, sem fato relevante no período."
        licao = ("Pode ser notícia na imprensa, expectativa de resultado pior ou só o humor do mercado: confira os "
                 "últimos resultados antes de decidir.")

    # o texto do quadro, em tópicos
    itens: list[tuple[str, str]] = []
    if pd.notna(q_acao):
        comp = [f"Ibovespa {_br(q_ibov, 0)}%" if pd.notna(q_ibov) else "",
                f"setor {_br(q_setor, 0)}%" if pd.notna(q_setor) else ""]
        comp = " e ".join(c for c in comp if c)
        itens.append(("📉 Queda", f"{_br(q_acao, 0)}% {txt_jan}" + (f"; no mesmo período, {comp}" if comp else "") + "."))
    emp = ["passa nos critérios " + ("de Graham e de Bazin" if aprovada_graham and aprovada_bazin else
                                     "de Graham" if aprovada_graham else "de Bazin") if aprovada
           else "não passa hoje nos critérios dos livros"]
    for _, t_ in numeros[:3]:
        emp.append(_low(t_))
    itens.append(("🏢 Empresa", _maiusc("; ".join(emp)) + "."))
    if div_pct >= 1 and pd.notna(total) and pd.notna(q_acao) and q_acao <= -5:
        itens.append(("💵 Dividendos", f"{_br(div_pct)}% do preço foi pago aos acionistas no período. Somando esse "
                                      f"dinheiro, a perda real foi de {_br(abs(min(total, 0)))}%, e não de "
                                      f"{_br(abs(q_acao))}%."))
    if negativos and tom == "ruim" and not ruins:
        d0 = negativos[0]
        tit = d0["assunto"] or d0["tipo"]
        tit = tit if len(tit) <= 90 else tit[:87].rsplit(" ", 1)[0] + "…"
        itens.append(("📑 Na CVM", f"{d0['tema']}: “{tit}” ({d0['data'][8:10]}/{d0['data'][5:7]})."))
    elif temas and tom != "neutro":
        itens.append(("📑 Na CVM", _maiusc(", ".join(k.lower() for k, _ in sorted(temas.items(), key=lambda x: -x[1])[:3]))
                      .replace("jcp", "JCP") + "."))
    itens.append(("📘 Graham", licao))
    resumo = frase + "\n\n" + "\n".join(f"- **{r_}:** {t_}" for r_, t_ in itens)

    # o que conferir antes de decidir
    conferir = []
    for d in (negativos + [d for d in fatos if d not in negativos and d["tom"] != "bom"])[:2]:
        conferir.append(("doc", d))
    if ruins:
        conferir.append(("txt", f"Leia o último resultado{' (' + lr['nome'] + ')' if lr.get('nome') else ''} e veja "
                                "se a queda do lucro é passageira (um evento) ou permanente (o negócio piorou)."))
    if pd.notna(propria) and propria <= -8 and not todos_jan:
        conferir.append(("txt", "Procure notícias da imprensa sobre a empresa nas datas dos piores pregões: a CVM "
                                "não registrou comunicado."))
    if not aprovada:
        conferir.append(("txt", "A ação não passa hoje nos critérios dos livros: preço menor não a transforma em "
                                "promoção."))
    elif tom == "bom":
        conferir.append(("txt", "Se ainda estiver abaixo do preço máximo de compra, os livros veriam a queda como "
                                "oportunidade: compre aos poucos e em cotas iguais."))
    conferir.append(("txt", "Quem já tem a ação: não venda só porque o preço caiu. Graham e Bazin decidem pelo valor "
                            "e pelos dividendos da empresa, não pela cotação."))

    # quando caiu: mês a mês (semana a semana se a janela for curta), ação contra o Ibovespa
    freq = "ME" if len(fj) > 45 else "W-FRI"

    def _periodos(x):
        x = x[x.index >= ini].dropna()
        if len(x) < 2:
            return pd.Series(dtype=float)
        fim = x.resample(freq).last().dropna()
        base = pd.concat([pd.Series([float(x.iloc[0])], index=[x.index[0] - pd.Timedelta(days=1)]), fim])
        return (base.pct_change().dropna() * 100)
    m_acao = _periodos(f)
    m_ibov = _periodos(ibov) if ibov is not None and len(ibov) else pd.Series(dtype=float)
    periodos = [(d, float(v), float(m_ibov.get(d, np.nan))) for d, v in m_acao.items()]

    if tom == "atencao":
        curto = "mercado, mas números piores" if propria > -8 else "queda própria, investigue"
    elif tom == "ruim" and negativos and not ruins:
        curto = "notícia negativa"
    else:
        curto = {"bom": "parece o Sr. Mercado", "ruim": "motivo nos números",
                 "neutro": "queda do mercado" if "mercado" in titulo else "sem queda relevante"}[tom]
    return {"janela": txt_jan, "inicio": ini, "acao": q_acao, "ibov": q_ibov, "setor": q_setor, "setor_nome": setor,
            "n_pares": len(rets_pares), "partes": partes, "div_pct": div_pct, "divs": divs,
            "div_recente": div_recente, "piores": piores, "docs": na_jan, "fatos": fatos, "numeros": numeros,
            "total": total, "serie": serie, "pares_lista": pares_lista, "negativos": negativos, "temas": temas,
            "todos_docs": todos_jan, "conferir": conferir, "lucro": lr,
            "tom": tom, "titulo": titulo, "resumo": resumo, "frase": frase, "itens": itens, "curto": curto,
            "misto": misto, "periodos": periodos, "por_mes": freq == "ME", "p_ini": p_ini,
            "pregoes": len(fj), "desde_max": "máxima" in txt_jan}
