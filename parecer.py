"""Parecer escrito de uma ação, juntando O Investidor Inteligente (Graham) e Faça Fortuna com Ações (Bazin).

Transforma os números e checklists já calculados em graham.py e bazin.py num texto que responde:
o que cada livro diria, qual o veredito, até que preço comprar, pontos fortes e de atenção e quando reavaliar.
"""
from __future__ import annotations

import pandas as pd


def _ok(v) -> bool:
    return v is not None and pd.notna(v)


def _r(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _p(v: float, casas: int = 1, sinal: bool = False) -> str:
    return (f"{v:+.{casas}f}%" if sinal else f"{v:.{casas}f}%").replace(".", ",")


def _lista(nomes: list[str]) -> str:
    nomes = [n for n in nomes if n]
    if len(nomes) <= 1:
        return "".join(nomes)
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _curto(nome: str) -> str:
    """'3. Estabilidade de lucros' -> 'estabilidade de lucros'."""
    n = nome.split(". ", 1)[-1]
    return n if n[:2].isupper() or n[1:2] == "/" else n[0].lower() + n[1:]


def _distancia(preco: float, ref: float) -> str:
    """'42% abaixo' ou '15% acima': quanto o preço está longe da referência."""
    d = (preco / ref - 1) * 100
    return f"{_p(abs(d), 0)} {'abaixo' if d < 0 else 'acima'}"


def parecer(l: pd.Series, av: dict, bv: dict, taxa_rf: float, dy_min: float) -> dict:
    preco = float(l["Preço (R$)"])
    classe_g = l["Classificação de Graham"]
    classe_b = bv["Classificação Bazin"]
    ap_g, ap_b = bool(l["Aprovada Graham"]), bool(l["Bazin aprovada"])
    ng, mg = l["Nº de Graham (R$)"], l["Margem de Graham %"]
    teto, mb = l["Preço teto Bazin (R$)"], l["Margem Bazin %"]
    da_max, pont = l["Da máx. 52s %"], l["Pontuação de queda"]
    caiu = (_ok(da_max) and da_max <= -20) or (_ok(pont) and pont >= 50)

    # ---- Preço máximo de compra (o mesmo critério da aba Ações em promoção) ----
    limites = []
    if ap_g and _ok(ng):
        limites.append(("nº de Graham", float(ng)))
    if ap_b and _ok(teto):
        limites.append(("preço teto de Bazin", float(teto)))
    comprar_ate = min(limites, key=lambda x: x[1]) if limites else None
    dentro = comprar_ate is not None and preco <= comprar_ate[1]

    # ---- Veredito ----
    if classe_g.startswith("Dados"):
        tom, titulo = "neutro", "Dados inconsistentes: não dá para concluir"
        resumo = ("Os números do Yahoo para esta empresa parecem errados (por exemplo, um P/L impossível). "
                  "Graham pediria para conferir o balanço antes de qualquer decisão.")
    elif classe_g.startswith("Especulação"):
        tom, titulo = "ruim", "Evitar: é especulação, não investimento"
        resumo = ("A empresa teve prejuízo recente. Para Graham, sem lucro não há como calcular valor nem "
                  "margem de segurança, por mais que a ação tenha caído. Para Bazin, dividendo sólido só sai de lucro.")
    elif dentro and ap_g and ap_b:
        tom, titulo = "otimo", "Compra pelos dois livros"
        resumo = (f"Passa nos critérios de Graham **e** de Bazin, e o preço ({_r(preco)}) está abaixo do limite "
                  f"de compra ({_r(comprar_ate[1])}, o {comprar_ate[0]}). É o tipo de ação que os dois livros "
                  "procuram: barata em relação aos lucros e ao patrimônio e boa pagadora de dividendos.")
    elif dentro:
        quem = "Graham" if ap_g else "Bazin"
        outro = "Bazin" if ap_g else "Graham"
        tom, titulo = "bom", f"Compra pela ótica de {quem}"
        resumo = (f"Passa nos critérios de {quem} e está abaixo do limite de compra ({_r(comprar_ate[1])}, o "
                  f"{comprar_ate[0]}). Não passa nos de {outro}; veja abaixo o que falta.")
    elif limites:
        alvo = comprar_ate[1]
        tom, titulo = "atencao", "Boa empresa, mas cara agora: aguardar"
        resumo = (f"Passa nos critérios, mas o preço ({_r(preco)}) está acima do limite de compra "
                  f"({_r(alvo)}). Precisaria cair {_p((1 - alvo / preco) * 100, 0)} para voltar a ter margem de "
                  "segurança. Graham: “a margem de segurança sempre depende do preço pago”.")
    elif classe_b.startswith("Abaixo"):
        tom, titulo = "ruim", "Bazin venderia"
        resumo = (f"O dividend yield ficou abaixo de {dy_min:g}% nos dois últimos anos. Para Bazin, é hora de "
                  "trocar por uma ação que pague mais ou pela renda fixa.")
    elif _ok(mg) and mg > 0:
        tom, titulo = "atencao", "Barata, mas reprovada nos critérios: cautela"
        falhas = [_curto(n) for n, v, _ in av["_defensivo"] if v is False]
        resumo = (f"O preço está abaixo do número de Graham ({_r(ng)}), mas a empresa não passa nos critérios"
                  + (f" (falha em {_lista(falhas)})" if falhas else "")
                  + ". Para Graham, preço baixo sem empresa sólida não basta.")
    else:
        tom, titulo = "neutro", "Fora dos critérios dos dois livros"
        resumo = "Nem Graham nem Bazin comprariam a este preço. Pode ser boa empresa, mas não oferece margem de segurança."
    if caiu and tom in ("otimo", "bom"):
        resumo += (f" Além disso, o **Sr. Mercado está deprimido**: a ação está {_p(abs(da_max), 0)} abaixo da máxima de "
                   "52 semanas, o momento que Graham considera favorável para comprar.")
    elif caiu and tom == "atencao" and limites:
        resumo += " A ação já caiu bastante, mas ainda não o suficiente para os critérios."

    # ---- O que Graham diria ----
    defe = av["_defensivo"]
    passou = [n for n, v, _ in defe if v is True]
    falhou = [n for n, v, _ in defe if v is False]
    g = [f"Passa em **{len(passou)} de 7** critérios do investidor defensivo (cap. 14)"
         + (f"; falha em {_lista([_curto(n) for n in falhou])}." if falhou else ".")]
    emp = av["_empreendedor"]
    g.append(f"No perfil empreendedor (cap. 15), passa em **{sum(v is True for _, v, _ in emp)} de {len(emp)}**.")
    if _ok(ng):
        g.append(f"O **número de Graham** é {_r(ng)}: o preço está {_distancia(preco, ng)} desse valor"
                 + (" (há margem de segurança)." if mg > 0 else " (sem margem de segurança)."))
    else:
        g.append("Sem lucro e patrimônio positivos não há número de Graham.")
    ly, premio = l["Rendimento dos lucros %"], l["Prêmio sobre renda fixa %"]
    if _ok(ly):
        g.append(f"Os lucros rendem **{_p(ly)} ao ano** sobre o preço, "
                 + (f"{_p(premio, 1)} acima" if premio >= 0 else f"{_p(-premio, 1)} abaixo")
                 + f" da renda fixa ({_p(taxa_rf)}). Graham queria pelo menos o mesmo que um bom título.")
    g.append(f"**Sr. Mercado:** {l['Sr. Mercado']}.")

    # ---- O que Bazin diria ----
    b = []
    anos, ys = bv["_anos"], bv["_ys"]
    if bv["Dividendo médio 3a (R$)"] and _ok(bv["Dividendo médio 3a (R$)"]) and bv["Dividendo médio 3a (R$)"] > 0:
        hist = ", ".join(f"{a}: {_p(y)}" for a, y in zip(anos, ys) if _ok(y))
        b.append(f"Dividend yield nos últimos anos: {hist} (mínimo de Bazin: {dy_min:g}%).")
        b.append(f"Dividendo médio de {_r(bv['Dividendo médio 3a (R$)'])} por ação, o que dá um **preço teto de "
                 f"{_r(teto)}**: o preço atual está {_distancia(preco, teto)} dele.")
        if _ok(bv["DY 12m %"]):
            b.append(f"Nos últimos 12 meses, rendeu {_p(bv['DY 12m %'])} em dividendos sobre o preço de hoje.")
    else:
        b.append("Não paga dividendos. Para Bazin, ação sem dividendo “é como se não existisse”.")
    falhas_b = [n for n, v, _ in bv["_bazin"] if v is False]
    b.append("Passa em todos os critérios de Bazin." if not falhas_b else
             f"Falha em: {_lista([_curto(n) for n in falhas_b])}.")

    # ---- Pontos fortes e de atenção ----
    fortes, atencao = [], []
    for n, v, t in defe:
        (fortes if v is True else atencao if v is False else []).append(f"{n.split('. ', 1)[-1]}: {t}")
    for n, v, t in bv["_bazin"]:
        if n.startswith(("Dividendos regulares", "Endividamento", "3 últimos")):
            (fortes if v is True else atencao if v is False else []).append(f"{n}: {t}")

    # ---- Quando reavaliar ----
    gatilhos = []
    if comprar_ate:
        gatilhos.append(f"Comprar só até **{_r(comprar_ate[1])}**; acima disso a margem de segurança acaba.")
    if _ok(ng) and mg > 0:
        gatilhos.append(f"Graham: se o preço passar do número de Graham ({_r(ng)}), a ação deixa de ser barata.")
    if _ok(teto) and bv["Dividendo médio 3a (R$)"] and bv["Dividendo médio 3a (R$)"] > 0:
        piso = preco * dy_min / 100
        gatilhos.append(f"Bazin: reavaliar se o dividendo anual cair abaixo de {_r(piso)} por ação "
                        f"({dy_min:g}% do preço de hoje) por dois anos seguidos.")
    gatilhos.append("Os dois: nunca vender só porque o preço caiu, se a empresa continua sólida.")

    # ---- Simulação ----
    sim = None
    div = bv["Dividendo médio 3a (R$)"]
    if preco > 0:
        n_acoes = int(1000 // preco)
        if n_acoes and _ok(div) and div > 0:
            sim = (f"Com **R$ 1.000** hoje: {n_acoes} ações, cerca de **{_r(n_acoes * div)} por ano** em dividendos "
                   "se a média dos últimos 3 anos se repetir.")

    return {"tom": tom, "titulo": titulo, "resumo": resumo, "comprar_ate": comprar_ate, "graham": g, "bazin": b,
            "fortes": fortes[:6], "atencao": atencao[:6], "gatilhos": gatilhos, "simulacao": sim}
