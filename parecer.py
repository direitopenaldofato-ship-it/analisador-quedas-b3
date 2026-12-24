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
    base, extra = resumo, None          # extra: o Sr. Mercado, mostrado à parte no quadro do parecer
    if caiu and tom in ("otimo", "bom"):
        extra = ("bom", "Sr. Mercado deprimido", f"a ação está {_p(abs(da_max), 0)} abaixo da máxima de 52 semanas, "
                 "o momento que Graham considera favorável para comprar.")
        resumo += (f" Além disso, o **Sr. Mercado está deprimido**: a ação está {_p(abs(da_max), 0)} abaixo da máxima de "
                   "52 semanas, o momento que Graham considera favorável para comprar.")
    elif caiu and tom == "atencao" and limites:
        extra = ("atencao", "Já caiu bastante", "mas ainda não o suficiente para os critérios dos livros.")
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

    return {"tom": tom, "titulo": titulo, "resumo": resumo, "base": base, "extra": extra, "ap_g": ap_g, "ap_b": ap_b,
            "comprar_ate": comprar_ate, "graham": g, "bazin": b,
            "fortes": fortes[:6], "atencao": atencao[:6], "gatilhos": gatilhos, "simulacao": sim}


def livros(l: pd.Series, av: dict, bv: dict, taxa_rf: float, dy_min: float) -> dict:
    """O que cada livro diria, organizado em blocos: veredito do livro, perguntas que o livro faz, números e lição."""
    preco = float(l["Preço (R$)"])
    classe = str(l["Classificação de Graham"])
    ng, mg = l["Nº de Graham (R$)"], l["Margem de Graham %"]
    lpa, vpa = av.get("LPA (R$)"), av.get("VPA (R$)")
    pl_at, pl3, pvpa = av.get("P/L"), av.get("P/L médio 3a"), av.get("P/VPA")
    ly, premio = l["Rendimento dos lucros %"], l["Prêmio sobre renda fixa %"]
    da_max = l["Da máx. 52s %"]
    defe, emp = av["_defensivo"], av["_empreendedor"]
    tem_margem = _ok(mg) and mg > 0

    # ---------------- Graham ----------------
    if classe.startswith("Dados"):
        gv = ("neutro", "Dados inconsistentes", "os números do Yahoo para esta empresa parecem errados; confira o balanço.")
    elif classe.startswith("Especula"):
        gv = ("ruim", "Graham não compraria: é especulação",
              "sem lucro não há valor a calcular nem margem de segurança.")
    elif classe.startswith("Net-net"):
        gv = ("bom", "Graham compraria: net-net",
              "o preço está abaixo do capital de giro líquido, a pechincha mais pura do livro.")
    elif classe.startswith(("Defensivo", "Empreendedor")) and tem_margem:
        perfil = "defensivo" if classe.startswith("Defensivo") else "empreendedor"
        gv = ("bom", f"Graham compraria (investidor {perfil})",
              f"empresa sólida e preço {_distancia(preco, ng)} do número de Graham, o valor que ele calcularia.")
    elif classe.startswith(("Defensivo", "Empreendedor")):
        gv = ("atencao", "Graham esperaria um preço menor",
              "a empresa passa nos critérios, mas o preço já não deixa margem de segurança.")
    elif classe.startswith("Abaixo"):
        gv = ("atencao", "Barata, mas Graham não confiaria na empresa",
              "o preço está abaixo do número de Graham, mas a empresa falha em critérios de solidez.")
    else:
        gv = ("ruim", "Graham não compraria", "a empresa não passa nos critérios e o preço não tem desconto.")

    solidez = [(n.split(". ", 1)[-1], v, t) for n, v, t in defe]
    n_def = sum(v is True for _, v, _ in defe)
    n_emp = sum(v is True for _, v, _ in emp)
    falha_emp = [n for n, v, _ in emp if v is False]

    preco_g = []
    if _ok(ng) and _ok(lpa) and _ok(vpa):
        preco_g.append(("conta", f"Nº de Graham = √(22,5 × lucro por ação × patrimônio por ação) = "
                                 f"√(22,5 × {_r(lpa)} × {_r(vpa)}) = <b>{_r(ng)}</b>"))
        preco_g.append(("bom" if tem_margem else "ruim",
                        f"Preço de hoje {_r(preco)}: {_distancia(preco, ng)} do número de Graham"
                        + (" (há margem de segurança)." if tem_margem else " (sem margem de segurança).")))
    else:
        preco_g.append(("ruim", "Sem lucro e patrimônio positivos, não há número de Graham."))
    if _ok(pl3):
        preco_g.append(("bom" if pl3 <= 15 else "ruim",
                        f"P/L sobre o lucro médio de 3 anos: {pl3:.1f} (Graham aceita até 15)".replace(".", ",", 1)))
    if _ok(pvpa):
        prod = pl3 * pvpa if _ok(pl3) else None
        preco_g.append(("bom" if pvpa <= 1.5 or (prod is not None and prod <= 22.5) else "ruim",
                        f"Preço / patrimônio: {pvpa:.2f} (Graham aceita até 1,5)".replace(".", ",", 1)
                        + (f"; P/L × P/VPA = {prod:.1f} (máx. 22,5)".replace(".", ",", 1) if prod is not None else "")))
    if _ok(ly) and _ok(premio):
        preco_g.append(("bom" if premio >= 0 else "ruim",
                        f"Os lucros rendem {_p(ly)} ao ano sobre o preço, contra {_p(taxa_rf)} da renda fixa: "
                        + ("compensa o risco de ter ações." if premio >= 0 else
                           "a renda fixa paga mais, e Graham pediria pelo menos o mesmo que um bom título.")))

    if _ok(da_max) and da_max <= -20:
        sm = ("bom", f"Está {_p(abs(da_max), 0)} abaixo da máxima de 52 semanas: o Sr. Mercado está deprimido e "
                     "oferecendo a ação mais barata. Graham aproveitaria se o valor continua lá.")
    elif _ok(da_max) and da_max <= -10:
        sm = ("neutro", f"Está {_p(abs(da_max), 0)} abaixo da máxima de 52 semanas: o Sr. Mercado está desanimado, "
                        "mas ainda não em pânico.")
    else:
        sm = ("neutro", "Perto da máxima de 52 semanas: o Sr. Mercado está de bom humor. Graham não pagaria mais "
                        "só porque os outros estão otimistas.")

    if gv[0] == "bom":
        lic_g = ("Comprar com margem de segurança é pagar bem menos do que a empresa vale: a diferença protege contra "
                 "erros de cálculo e contra o azar. Divida a compra em partes e mantenha de 10 a 30 empresas.")
    elif gv[0] == "atencao" and tem_margem:
        lic_g = ("Preço baixo não basta: Graham separa a pechincha da armadilha olhando a solidez. Uma empresa fraca "
                 "barata pode ficar mais barata.")
    elif gv[0] == "atencao":
        lic_g = ("A margem de segurança sempre depende do preço pago. Boa empresa comprada caro vira mau "
                 "investimento: espere o Sr. Mercado oferecer um preço melhor.")
    else:
        lic_g = ("Investir é proteger o capital e buscar um retorno adequado; o resto é especulação. Sem lucro "
                 "estável e sem desconto, Graham ficaria de fora.")

    # ---------------- Bazin ----------------
    cb = str(bv["Classificação Bazin"])
    teto, div_m = bv["Preço teto Bazin (R$)"], bv["Dividendo médio 3a (R$)"]
    teto20 = bv.get("Teto 20x (R$)")
    falhas_b = [n for n, v, _ in bv["_bazin"] if v is False]
    if cb.startswith("Sem dividendos"):
        bvd = ("ruim", "Bazin ignoraria: não paga dividendos", "para ele, ação sem dividendo é como se não existisse.")
    elif bv["Bazin aprovada"]:
        bvd = ("bom", "Bazin compraria", f"paga mais de {dy_min:g}% ao ano com regularidade e está abaixo do preço teto.")
    elif cb.startswith("Abaixo"):
        bvd = ("ruim", "Bazin venderia", f"o dividend yield ficou abaixo de {dy_min:g}% nos dois últimos anos.")
    elif cb.startswith("Bazin: faixa"):
        bvd = ("atencao", "Bazin aceitaria, sem entusiasmo", f"o yield médio está entre {dy_min * 5 / 6:g}% e {dy_min:g}%.")
    elif falhas_b == ["Preço abaixo do preço teto"] or (falhas_b and all(f.startswith(("Preço", "Cash")) for f in falhas_b)):
        bvd = ("atencao", "Bazin esperaria o preço cair até o teto", "a empresa paga bem, mas o preço de hoje está alto.")
    else:
        dy12 = bv["DY 12m %"]
        frase = {"Cash": f"pagou só {_p(dy12)} nos últimos 12 meses" if _ok(dy12) else "não pagou dividendo recente",
                 "3 úl": f"não rendeu {dy_min:g}% em todos os 3 últimos anos",
                 "Divi": "deixou de pagar dividendos em algum ano",
                 "Preç": "está acima do preço teto",
                 "Endi": "tem dívida alta para o patrimônio",
                 "Empr": "teve prejuízo"}
        bvd = ("ruim", "Bazin não compraria",
               "a empresa " + _lista([frase.get(n[:4], _curto(n)) for n in falhas_b]) + ".")

    anos, ys, divs = bv["_anos"], bv["_ys"], bv["_divs"]
    rend = [(a, y, d) for a, y, d in zip(anos, ys, divs)]
    teto_b = []
    if _ok(teto) and _ok(div_m) and div_m > 0:
        fat = f"{100 / dy_min:.2f}".replace(".", ",")
        teto_b.append(("conta", f"Preço teto = dividendo médio de 3 anos × {fat} (para render {dy_min:g}%) = "
                                f"{_r(div_m)} × {fat} = <b>{_r(teto)}</b>"))
        if preco <= teto:
            teto_b.append(("bom", f"Preço de hoje {_r(preco)}: {_distancia(preco, teto)} do teto. Comprando agora, "
                                  f"o dividendo médio rende {_p(div_m / preco * 100)} ao ano."))
        else:
            teto_b.append(("ruim", f"Preço de hoje {_r(preco)}: {_distancia(preco, teto)} do teto. Precisaria cair "
                                   f"{_p((1 - teto / preco) * 100, 0)} para render {dy_min:g}%."))
            if _ok(teto20) and preco <= teto20:
                teto_b.append(("neutro", f"Até {_r(teto20)} (20 vezes o dividendo, yield de 5%) o livro ainda tolera."))
    criterios_b = [(n, v, t) for n, v, t in bv["_bazin"]]

    venda = []
    if _ok(div_m) and div_m > 0:
        piso = preco * dy_min / 100
        venda.append(f"Se o dividendo anual cair abaixo de {_r(piso)} por ação ({dy_min:g}% do preço de hoje) "
                     "por dois anos seguidos.")
    venda.append("Se surgirem notícias que ameacem o lucro e, com ele, os dividendos futuros.")
    venda.append("Não por causa de queda no preço: Bazin via os crashes como salutares, porque devolvem as ações a "
                 "preços que pagam bons dividendos.")

    renda = None
    if _ok(div_m) and div_m > 0 and preco > 0:
        n_ac = int(10000 // preco)
        if n_ac:
            renda = (f"Com <b>R$ 10.000</b> hoje: {n_ac} ações, cerca de <b>{_r(n_ac * div_m)} por ano</b> "
                     f"({_r(n_ac * div_m / 12)} por mês) se a média dos últimos 3 anos se repetir.")

    if bvd[0] == "bom":
        lic_b = ("Bazin compra renda: o que importa é quanto a empresa devolve em dinheiro ao acionista. Divida o "
                 "valor em cotas iguais entre as aprovadas e reinvista os dividendos.")
    elif bvd[1].startswith("Bazin esperaria"):
        lic_b = ("Pagar acima do teto reduz a renda de todos os anos seguintes. Bazin esperava com paciência: "
                 "quedas do mercado trazem o preço de volta.")
    else:
        lic_b = ("Bazin não perdia tempo com gráficos (a tecnomania) nem com promessas de crescimento: sem "
                 f"dividendo de pelo menos {dy_min:g}% e regular, a ação fica de fora.")

    return {"graham": {"veredito": gv, "solidez": solidez, "n_def": n_def, "n_emp": n_emp, "tot_emp": len(emp),
                       "falha_emp": falha_emp, "preco": preco_g, "sr": sm, "licao": lic_g},
            "bazin": {"veredito": bvd, "rend": rend, "dy12": bv["DY 12m %"], "dy_min": dy_min, "teto": teto_b,
                      "criterios": criterios_b, "venda": venda, "renda": renda, "licao": lic_b}}


FONTE_TEMA = {"Lucro": "CVM", "Solidez": "CVM", "Dividendos": "B3 e CVM", "Preço": "cotação e CVM",
              "Mercado": "cotação", "Notícias": "CVM"}
ORDEM_TEMAS = ["Lucro", "Solidez", "Dividendos", "Preço", "Mercado", "Notícias"]


def pontos(l: pd.Series, av: dict, bv: dict, fund: dict, lr: dict, setor: dict, negativos: list,
           propria: float, taxa_rf: float, dy_min: float, extra: dict | None = None) -> dict:
    """Pontos fortes e de atenção por tema, com o porquê de cada um, um peso (3 = o que mais pesa para os livros),
    a fonte do dado e, nos pontos de atenção, o que acompanhar para o ponto sair da lista."""
    preco = float(l["Preço (R$)"])
    extra = extra or {}
    P = []                                  # (forte?, tema, título, porquê, peso)

    def add(forte, tema, tit, porque, peso, acomp=None, fonte=None):
        P.append({"forte": forte, "tema": tema, "titulo": tit, "porque": porque, "peso": peso,
                  "acomp": acomp, "fonte": fonte or FONTE_TEMA.get(tema, "")})

    d = {n.split(". ", 1)[-1]: (v, t) for n, v, t in av["_defensivo"]}
    b = {n[:4]: (v, t) for n, v, t in bv["_bazin"]}

    # ---- Lucro ----
    v, t = d.get("Estabilidade de lucros", (None, ""))
    n_l = len(fund.get("lucros") or [])
    if v is True:
        add(True, "Lucro", f"Lucro em todos os {n_l} anos do balanço",
            "Graham: lucro constante é o primeiro sinal de uma empresa que atravessa crises.", 2)
    elif v is False:
        add(False, "Lucro", "Teve prejuízo em algum dos últimos anos",
            "Graham exige 10 anos sem prejuízo do investidor defensivo: lucro instável torna o valor incerto.", 3)
    if lr.get("3m") is not None and lr.get("3m_ant"):
        q, q0 = lr["3m"], lr["3m_ant"]
        if q <= 0:
            add(False, "Lucro", f"Prejuízo no {lr['nome']}",
                "Sem lucro, o número de Graham e os dividendos futuros ficam em risco.", 3,
                "o próximo balanço: se voltar o lucro, este ponto sai da lista.")
        elif q0 > 0 and q < q0 * 0.8:
            add(False, "Lucro", f"Lucro do {lr['nome']} caiu {_p((1 - q / q0) * 100, 0)} contra o {lr['nome_ant']}",
                "Se a queda continuar, o valor calculado pelos livros e os dividendos cairão junto com o preço.", 3,
                "o próximo balanço: veja se a queda foi um trimestre ruim ou o começo de uma tendência.")
        elif q0 > 0 and q > q0 * 1.1:
            add(True, "Lucro", f"Lucro do {lr['nome']} cresceu {_p((q / q0 - 1) * 100, 0)} contra o {lr['nome_ant']}",
                "O balanço mais recente reforça o valor da empresa: a base dos dividendos está crescendo.", 2)
    if lr.get("ttm") is not None and lr.get("ttm_ant") and lr["ttm_ant"] > 0 and lr["ttm"] > 0:
        vt = (lr["ttm"] / lr["ttm_ant"] - 1) * 100
        if vt >= 10:
            add(True, "Lucro", f"Lucro dos últimos 12 meses subiu {_p(vt, 0)}",
                "Somando os 4 últimos trimestres, a empresa ganha mais que um ano antes: o valor acompanha.", 2)
        elif vt <= -20:
            add(False, "Lucro", f"Lucro dos últimos 12 meses caiu {_p(abs(vt), 0)}",
                "Não é só um trimestre: o ano inteiro foi pior, e o número de Graham cai junto.", 2,
                "os próximos 2 balanços: Graham quer ver o lucro se estabilizar antes de confiar no valor.")
    v, t = d.get("Crescimento dos lucros", (None, ""))
    pct_c = t.split()[0] if t and t[0] in "+-" else ""
    if v is True:
        add(True, "Lucro", f"Lucro cresceu {pct_c} em {n_l} anos" if pct_c else "Lucro cresceu ao longo dos anos",
            "Comparando a média dos 3 primeiros anos com a dos 3 últimos. Graham pede pelo menos +33% em 10 anos.", 1)
    elif v is False:
        add(False, "Lucro", f"Lucro variou só {pct_c} em {n_l} anos" if pct_c else "Lucro cresceu pouco ou caiu",
            "Comparando a média dos 3 primeiros anos com a dos 3 últimos. Graham pede pelo menos +33% em 10 anos.", 1)
    lucros, pl = fund.get("lucros") or [], fund.get("pl")
    if lucros and _ok(pl) and pl > 0:
        roe = lucros[-1] / pl * 100
        if 0 < roe < 80:
            if roe >= 15:
                add(True, "Lucro", f"Rentabilidade alta: lucra {_p(roe, 0)} do patrimônio por ano",
                    "Cada real dos acionistas gera bastante lucro, o que sustenta dividendos e crescimento.", 1)
            elif roe < 8:
                add(False, "Lucro", f"Rentabilidade baixa: lucra só {_p(roe, 0)} do patrimônio por ano",
                    f"Menos do que a renda fixa ({_p(taxa_rf, 0)}): o patrimônio rende pouco nas mãos da empresa.", 1,
                    "o ROE nos próximos balanços: melhora quando o lucro cresce mais que o patrimônio.")

    # ---- Solidez ----
    v, t = d.get("Tamanho adequado", (None, ""))
    if v is True:
        add(True, "Solidez", "Empresa grande", f"{_maiusc(t)}. Graham prefere empresas grandes, que resistem melhor.", 1)
    elif v is False:
        add(False, "Solidez", "Empresa pequena para os critérios de Graham", f"{_maiusc(t)}.", 1)
    v, t = d.get("Condição financeira forte", (None, ""))
    ve, te = b.get("Endi", (None, ""))
    if v is False or ve is False:
        add(False, "Solidez", "Dívida alta para o patrimônio" if ve is False else "Folga financeira apertada",
            f"{_maiusc(te if ve is False else t)}. Graham e Bazin evitam empresas endividadas: em crise, a dívida "
            "vem antes do dividendo.", 2, "a dívida nos próximos balanços da CVM: precisa cair ou o lucro crescer.")
    elif v is True:
        add(True, "Solidez", "Finanças sólidas", f"{_maiusc(t)}.", 2)

    # ---- Dividendos ----
    v, t = d.get("Histórico de dividendos", (None, ""))
    if v is True:
        add(True, "Dividendos", "Paga dividendos há mais de 20 anos seguidos",
            "Graham pede 20 anos sem interrupção: é a prova de que a empresa divide o lucro em qualquer cenário.", 2)
    elif v is None and "histórico das fontes" in t:
        add(True, "Dividendos", f"Pagou dividendos em todos os anos do histórico ({t.split(' anos')[0]} anos)",
            "As fontes só guardam dados desde cerca de 2008; não dá para confirmar os 20 anos de Graham, mas não "
            "há nenhuma interrupção.", 1)
    elif v is False and t:
        add(False, "Dividendos", f"Histórico de dividendos curto: {t.split(' (')[0]}",
            "Graham pede 20 anos seguidos de dividendos para o investidor defensivo.", 1)
    v3, t3 = b.get("3 úl", (None, ""))
    if v3 is True:
        add(True, "Dividendos", f"Rendeu mais de {dy_min:g}% em dividendos nos 3 últimos anos",
            f"É o coração do método de Bazin: {t3.replace('.', ',')}.", 3)
    elif v3 is False:
        add(False, "Dividendos", f"Não rendeu {dy_min:g}% em todos os 3 últimos anos",
            f"Bazin exige os três: {t3.replace('.', ',')}.", 2,
            f"os proventos do ano: ao preço de hoje, {dy_min:g}% são {_r(preco * dy_min / 100)} por ação no ano.")
    divs = bv.get("_divs") or []
    anos_d = bv.get("_anos") or []
    if len(divs) >= 2 and divs[-2] > 0 and divs[-1] < divs[-2] * 0.8:
        add(False, "Dividendos", f"Dividendo por ação caiu {_p((1 - divs[-1] / divs[-2]) * 100, 0)} em {anos_d[-1]}",
            "Se a queda se repetir no próximo ano, Bazin venderia.", 2,
            "os anúncios de proventos na B3: dois anos seguidos de queda é o sinal de venda de Bazin.")
    if len(divs) >= 5 and divs[-5] > 0 and divs[-1] > 0:
        gd = (divs[-1] / divs[-5] - 1) * 100
        if gd >= 30:
            add(True, "Dividendos", f"Dividendo por ação cresceu {_p(gd, 0)} em 4 anos ({anos_d[-5]} a {anos_d[-1]})",
                "Bazin gosta de empresas cujo dividendo cresce: a renda de quem tem a ação sobe sem novo aporte.", 1)
        elif gd <= -30 and not (divs[-2] > 0 and divs[-1] < divs[-2] * 0.8):
            add(False, "Dividendos", f"Dividendo por ação caiu {_p(abs(gd), 0)} em 4 anos ({anos_d[-5]} a {anos_d[-1]})",
                "A renda vem encolhendo ano a ano: olhe se o lucro acompanha ou se a empresa mudou a política.", 1)
    lpa = l.get("LPA (R$)")
    dy12_ = bv.get("DY 12m %")
    if _ok(lpa) and lpa > 0 and _ok(dy12_) and dy12_ > 0:
        payout = dy12_ / 100 * preco / lpa * 100
        if payout > 100:
            add(False, "Dividendos", f"Pagou mais do que lucrou nos últimos 12 meses (payout de {_p(payout, 0)})",
                "Dividendo acima do lucro sai do caixa ou de dívida e não se sustenta por muito tempo.", 2,
                "o próximo anúncio de proventos: o mais provável é o dividendo voltar para perto do lucro.")
        elif 25 <= payout <= 90:
            add(True, "Dividendos", f"O dividendo cabe no lucro (payout de {_p(payout, 0)})",
                "A empresa paga uma parte do que ganha e guarda o resto: o dividendo tem base para continuar.", 1)
    prox = extra.get("prox")
    if prox and prox.get("valor"):
        add(True, "Dividendos", f"Provento anunciado: data com em {prox['data_com'][8:10]}/{prox['data_com'][5:7]}",
            f"{prox.get('tipo', 'Provento')} de {_r(prox['valor'])} por ação"
            + (f" ({_p(prox['yield'], 2)} do preço)" if _ok(prox.get("yield")) else "")
            + ". Quem tiver a ação até essa data recebe.", 1, fonte="B3")
    dy12 = bv.get("DY 12m %")
    if _ok(dy12) and dy12 < dy_min and v3 is not False:
        add(False, "Dividendos", f"Rendeu só {_p(dy12)} nos últimos 12 meses",
            f"Abaixo dos {dy_min:g}% de Bazin: observe se é um ano fraco ou uma tendência.", 1)

    # ---- Preço ----
    ng, mg = l["Nº de Graham (R$)"], l["Margem de Graham %"]
    if _ok(mg) and mg > 0:
        add(True, "Preço", f"Preço {_distancia(preco, ng)} do número de Graham ({_r(ng)})",
            "Há margem de segurança: o desconto protege contra erros de cálculo e contra o azar.", 3)
    elif _ok(ng):
        add(False, "Preço", f"Preço {_distancia(preco, ng)} do número de Graham ({_r(ng)})",
            "Sem margem de segurança: mesmo uma boa empresa pode ser um mau investimento a este preço.", 2,
            f"o preço: a margem de segurança de Graham aparece abaixo de {_r(ng)}.")
    teto = bv.get("Preço teto Bazin (R$)")
    if _ok(teto) and preco > teto:
        add(False, "Preço", f"Acima do preço teto de Bazin ({_r(teto)})",
            f"Comprando hoje, o dividendo médio renderia menos de {dy_min:g}% ao ano.", 1,
            f"o preço: abaixo de {_r(teto)} o dividendo médio volta a render {dy_min:g}%.")
    elif _ok(teto) and bv.get("Bazin aprovada"):
        add(True, "Preço", f"Abaixo do preço teto de Bazin ({_r(teto)})",
            f"Comprando hoje, o dividendo médio rende mais de {dy_min:g}% ao ano.", 2)
    pl_ = l.get("P/L")
    if _ok(pl_) and pl_ > 0 and _ok(setor.get("P/L")) and setor.get("n", 0) >= 3:
        m = setor["P/L"]
        if pl_ <= m * 0.8:
            add(True, "Preço", f"P/L de {_p(pl_, 1)[:-1]}, mais barato que o setor ({_p(m, 1)[:-1]})",
                "Pelo lucro, a ação custa menos que as concorrentes.", 1)
        elif pl_ >= m * 1.25:
            add(False, "Preço", f"P/L de {_p(pl_, 1)[:-1]}, mais caro que o setor ({_p(m, 1)[:-1]})",
                "Pelo lucro, a ação custa mais que as concorrentes: o mercado já espera muito dela.", 1,
                f"o preço: fica em linha com o setor perto de {_r(preco * m / pl_)}.")
    pvp = l.get("P/VPA")
    if _ok(pvp) and pvp > 0:
        if pvp < 1:
            add(True, "Preço", f"Custa menos que o patrimônio (P/VPA de {_p(pvp, 2)[:-1]})",
                "Cada R$ 1 de patrimônio da empresa sai por menos de R$ 1 na bolsa. Graham aceita até 1,5.", 1)
        elif pvp > 3:
            add(False, "Preço", f"Custa {_p(pvp, 1)[:-1]} vezes o patrimônio (P/VPA)",
                "Graham pede P/VPA até 1,5 (ou P/L × P/VPA até 22,5): o preço depende de lucros futuros altos.", 1)
    v6, t6 = d.get("P/L moderado", (None, ""))
    if v6 is False and t6:
        add(False, "Preço", "P/L médio de 3 anos acima de 15",
            f"{_maiusc(t6)}. Graham não paga mais de 15 vezes o lucro médio dos últimos anos.", 1)
    premio, ly = l["Prêmio sobre renda fixa %"], l["Rendimento dos lucros %"]
    if _ok(premio) and premio < 0:
        add(False, "Preço", f"Os lucros rendem {_p(ly)}, menos que a renda fixa ({_p(taxa_rf)})",
            "Graham: se um bom título paga mais, a ação precisa de um motivo forte para valer o risco.", 2,
            (f"o preço: os lucros passam a render mais que a renda fixa abaixo de {_r(lpa / (taxa_rf / 100))}."
             if _ok(lpa) and lpa > 0 else None))

    # ---- Mercado e notícias ----
    da_max = l["Da máx. 52s %"]
    aprov = bool(l["Aprovada Graham"]) or bool(l["Bazin aprovada"])
    if _ok(da_max) and da_max <= -20 and aprov:
        add(True, "Mercado", f"{_p(abs(da_max), 0)} abaixo da máxima de 52 semanas",
            "O Sr. Mercado está deprimido com uma empresa que passa nos livros: é a chance que Graham descreve.", 1)
    for doc in negativos[:1]:
        add(False, "Notícias", f"{doc['tema']} ({doc['data'][8:10]}/{doc['data'][5:7]})",
            f"“{(doc['assunto'] or doc['tipo'])[:90]}”. Leia o documento antes de decidir.", 3,
            "o documento na CVM (link no “Por que caiu?”) e os comunicados seguintes da empresa.")
    for doc in (extra.get("bons") or [])[:1]:
        nm_ = doc["tema"] if doc["tema"] in ("Rating elevado", "Recompra de ações") else f"{doc['tema']}: desfecho favorável"
        add(True, "Notícias", f"{nm_} ({doc['data'][8:10]}/{doc['data'][5:7]})",
            f"“{(doc['assunto'] or doc['tipo'])[:90]}”.", 1)
    if _ok(propria) and propria <= -8:
        add(False, "Mercado", f"Caiu {abs(propria):.0f} pontos a mais que o setor",
            "A queda é da própria empresa, não do mercado: descubra o motivo antes de ver promoção.", 2,
            "o “Por que caiu?” acima: ele separa o que é do mercado, do setor e da empresa.")

    fortes = sorted([p for p in P if p["forte"]], key=lambda p: -p["peso"])
    aten = sorted([p for p in P if not p["forte"]], key=lambda p: -p["peso"])
    sf, sa = sum(p["peso"] for p in fortes), sum(p["peso"] for p in aten)
    if sf >= 2 * sa:
        saldo = ("bom", "Os pontos fortes pesam bem mais")
    elif sf > sa:
        saldo = ("atencao", "Mais forças que riscos, mas confira os pontos de atenção")
    elif sa >= 2 * sf:
        saldo = ("ruim", "Os pontos de atenção pesam bem mais")
    else:
        saldo = ("atencao", "Forças e riscos equilibrados")
    temas = []
    for tm in ORDEM_TEMAS:
        f_ = [p for p in fortes if p["tema"] == tm]
        a_ = [p for p in aten if p["tema"] == tm]
        if not f_ and not a_:
            continue
        pf_, pa_ = sum(p["peso"] for p in f_), sum(p["peso"] for p in a_)
        tom = "bom" if pf_ > pa_ * 1.5 else "ruim" if pa_ > pf_ * 1.5 else "atencao"
        temas.append({"tema": tm, "fortes": len(f_), "atencao": len(a_), "tom": tom,
                      "resumo": (f_[0] if tom == "bom" or not a_ else a_[0])["titulo"]})
    return {"fortes": fortes, "atencao": aten, "peso_f": sf, "peso_a": sa, "saldo": saldo, "temas": temas}


def _maiusc(t: str) -> str:
    return t[:1].upper() + t[1:] if t else t


_PRAZO = {"03": ("2T", "08-14", 0), "06": ("3T", "11-14", 0), "09": ("4T", "03-31", 1),
          "12": ("1T", "05-15", 1)}


def reavaliar(l: pd.Series, av: dict, bv: dict, lr: dict, negativos: list, dy_min: float, hoje=None,
              extra: dict | None = None) -> dict:
    """O que acompanhar: preços que mudam a decisão, dividendo mínimo, próximos balanços, sinais de alerta,
    simulação de quedas maiores, o lucro que sustenta o preço e, para quem tem a ação, o seu plano.
    `extra`: pm e qtd (carteira do usuário) e prox (próximo provento anunciado na B3)."""
    extra = extra or {}
    preco = float(l["Preço (R$)"])
    hoje = pd.Timestamp(hoje or pd.Timestamp.today()).normalize()
    ap_g, ap_b = bool(l["Aprovada Graham"]), bool(l["Bazin aprovada"])
    ng, teto = l["Nº de Graham (R$)"], bv.get("Preço teto Bazin (R$)")
    teto20, div_m = bv.get("Teto 20x (R$)"), bv.get("Dividendo médio 3a (R$)")
    mx, mn = l.get("Máx. 52s (R$)"), l.get("Mín. 52s (R$)")

    # ---- Escada de preços ----
    lim = [v for ok_, v in ((ap_g, ng), (ap_b, teto)) if ok_ and _ok(v)]
    niveis = []
    if lim:
        niveis.append((min(lim), "Comprar até", "bom", "abaixo daqui, os livros que aprovam a empresa veem promoção"))
    if _ok(ng) and ng > 0:
        niveis.append((float(ng), "Nº de Graham", "atencao", "acima, Graham não vê mais margem de segurança"))
    if _ok(teto) and teto > 0:
        niveis.append((float(teto), "Preço teto de Bazin", "atencao", f"acima, o dividendo médio rende menos de {dy_min:g}%"))
    if _ok(teto20) and teto20 > 0:
        niveis.append((float(teto20), "Limite tolerado por Bazin", "ruim", "acima, o yield fica abaixo de 5%: caro demais"))
    if _ok(mx):
        niveis.append((float(mx), "Máxima de 52 semanas", "neutro", "onde o Sr. Mercado estava eufórico"))
    if _ok(mn):
        niveis.append((float(mn), "Mínima de 52 semanas", "neutro", "onde o Sr. Mercado estava mais deprimido"))
    pm = extra.get("pm")
    if _ok(pm) and pm > 0:
        niveis.append((float(pm), "Você pagou", "voce", "seu preço médio: acima dele você está no lucro"))
    vistos, esc = set(), []
    for v, n, t, s in sorted(niveis, key=lambda x: -x[0]):
        k = round(v, 2)
        if k in vistos:                    # mesmo preço: junta os nomes
            esc[-1] = (esc[-1][0], esc[-1][1] + " = " + n, esc[-1][2], esc[-1][3])
            continue
        vistos.add(k)
        esc.append((v, n, t, s))
    escada = [{"preco": v, "nome": n, "tom": t, "sentido": s, "dist": (v / preco - 1) * 100} for v, n, t, s in esc]

    # ---- Dividendo mínimo (regra de venda de Bazin) ----
    div = None
    if _ok(div_m) and div_m > 0:
        piso = preco * dy_min / 100
        ys, anos = bv.get("_ys") or [], bv.get("_anos") or []
        abaixo = 0
        for y in reversed(ys):
            if _ok(y) and y < dy_min:
                abaixo += 1
            else:
                break
        div = {"piso": piso, "medio": div_m, "folga": (div_m / piso - 1) * 100, "abaixo": abaixo,
               "dy12": bv.get("DY 12m %"), "ult_ano": anos[-1] if anos else None}

    # ---- Próximos balanços (prazos da CVM: ITR em 45 dias, anual em 3 meses) ----
    datas = []
    if lr.get("fim"):
        fim = lr["fim"]
        nome, md, soma = _PRAZO.get(fim[5:7], ("próximo trimestre", None, 0))
        if md:
            ano = int(fim[:4]) + soma
            prazo = pd.Timestamp(f"{ano}-{md}")
            o_que = (f"Resultado do 4T{fim[2:4]} e balanço anual de {fim[:4]}" if nome == "4T"
                     else f"Resultado do {nome}{str(ano)[2:]}")
            datas.append({"o_que": o_que, "prazo": prazo,
                          "txt": ("até " + prazo.strftime("%d/%m/%Y")) if prazo >= hoje else "deve sair a qualquer momento",
                          "por_que": "confira se o lucro confirma ou desmente o último trimestre"})
    prox = extra.get("prox")
    if prox and prox.get("data_com"):
        dc = pd.Timestamp(prox["data_com"])
        if dc >= hoje:
            datas.append({"o_que": f"Data com: {prox.get('tipo') or 'provento'} de {_r(prox['valor'])} por ação",
                          "prazo": dc, "txt": "até " + dc.strftime("%d/%m/%Y"),
                          "por_que": "quem tiver a ação no fim desse dia recebe; no dia seguinte o preço costuma cair "
                                     "o valor do provento"})
        pg = prox.get("pagamento")
        if pg:
            try:
                pgt = pd.Timestamp(pg)
                if pgt >= hoje:
                    datas.append({"o_que": "Pagamento do provento anunciado", "prazo": pgt,
                                  "txt": pgt.strftime("%d/%m/%Y"),
                                  "por_que": "confira se o valor caiu na conta da corretora"})
            except Exception:
                pass
    datas.sort(key=lambda d: d["prazo"] if d["prazo"] is not None else pd.Timestamp.max)
    for d in datas:
        d["dias"] = (d["prazo"] - hoje).days if d["prazo"] is not None else None
    datas.append({"o_que": "Revisão da carteira", "prazo": None, "dias": None, "txt": "uma vez por ano",
                  "por_que": "Graham pedia revisões periódicas, sem mexer a cada oscilação de preço"})

    # ---- Sinais de alerta: como estão hoje ----
    sinais = []
    if lr.get("3m") is not None and lr.get("3m_ant"):
        q, q0 = lr["3m"], lr["3m_ant"]
        ruim = q <= 0 or (q0 > 0 and q < q0 * 0.8)
        sinais.append(("Lucro do trimestre cair mais de 20% ou virar prejuízo", ruim,
                       f"{lr['nome']}: " + ("prejuízo" if q <= 0 else
                                            f"{'+' if q >= q0 else '−'}{abs(q / q0 - 1) * 100:.0f}% contra o {lr['nome_ant']}")))
    if div:
        sinais.append((f"Dividend yield abaixo de {dy_min:g}% por 2 anos seguidos", div["abaixo"] >= 2,
                       "acontecendo: Bazin venderia" if div["abaixo"] >= 2 else
                       (f"1 ano abaixo ({div['ult_ano']}), e os últimos 12 meses renderam só "
                        f"{_p(div['dy12'])}: o próximo ano deve decidir" if _ok(div["dy12"]) and div["dy12"] < dy_min
                        else "1 ano abaixo: o próximo decide") if div["abaixo"] == 1 else "nenhum ano recente abaixo"))
    divs = bv.get("_divs") or []
    if len(divs) >= 2 and divs[-2] > 0:
        var = (divs[-1] / divs[-2] - 1) * 100
        sinais.append(("Dividendo por ação cair mais de 20% no ano", var <= -20,
                       f"{bv['_anos'][-1]}: {'+' if var >= 0 else '−'}{abs(var):.0f}% contra o ano anterior"))
    for n, v, t in bv.get("_bazin") or []:
        if n.startswith("Endiv") and v is not None:
            sinais.append(("Dívida passar do patrimônio", v is False, t.replace(".", ",")))
    sinais.append(("Notícia negativa oficial (fato relevante, processo, oferta de ações)", bool(negativos),
                   (f"{negativos[0]['tema']} em {negativos[0]['data'][8:10]}/{negativos[0]['data'][5:7]}"
                    if negativos else "nada no período recente")))
    v_ = [v for n, v, t in av["_defensivo"] if n.startswith("3.")]
    if v_ and v_[0] is not None:
        sinais.append(("Prejuízo em algum ano", v_[0] is False, "houve prejuízo" if v_[0] is False else "nenhum ano com prejuízo"))

    # ---- E se cair mais? ----
    sim = []
    for q in (0, -10, -20, -30):
        p = preco * (1 + q / 100)
        sim.append({"queda": q, "preco": p,
                    "yield": div_m / p * 100 if _ok(div_m) and div_m > 0 else None,
                    "desconto": (1 - p / ng) * 100 if _ok(ng) and ng > 0 else None,
                    "compra": bool(lim) and p <= min(lim)})
    # ---- O lucro que sustenta o preço (nº de Graham = raiz de 22,5 × LPA × VPA) ----
    lucro_nec = None
    lpa, vpa = av.get("LPA (R$)", l.get("LPA (R$)")), av.get("VPA (R$)")
    if _ok(lpa) and _ok(vpa) and vpa > 0:
        nec = preco ** 2 / (22.5 * vpa)
        lucro_nec = {"lpa": float(lpa), "nec": nec, "folga": (1 - nec / lpa) * 100 if lpa > 0 else None,
                     "cabe": lpa > 0 and lpa >= nec}

    # ---- Situação agora ----
    ate = min(lim) if lim else None
    n_al = sum(1 for _, v, _ in sinais if v)
    if ate and preco <= ate:
        zona = ("bom", "Em promoção", f"{_p((1 - preco / ate) * 100, 0)} abaixo do preço de compra")
    elif ate:
        zona = ("atencao", "Acima do preço de compra", f"precisa cair {_p((1 - ate / preco) * 100, 0)} até {_r(ate)}")
    else:
        zona = ("neutro", "Sem preço dos livros", "a empresa não passa em Graham nem em Bazin")
    prox_ev = next((d for d in datas if d.get("dias") is not None), None)
    if n_al >= 2 or (div and div["abaixo"] >= 2):
        resumo = ("ruim", "Reavalie agora: há sinais de alerta acontecendo. Releia os pontos de atenção antes de comprar "
                          "mais.")
    elif ate and preco <= ate and n_al == 0:
        resumo = ("bom", "Nada a fazer além de acompanhar: está em promoção e nenhum sinal de alerta está aceso. "
                         "Reavalie no próximo balanço.")
    elif ate and preco <= ate:
        resumo = ("atencao", "Está em promoção, mas há um sinal de alerta aceso: confirme no próximo balanço se é "
                             "passageiro.")
    elif ate:
        resumo = ("atencao", f"Espere: só volta a ser compra abaixo de {_r(ate)}. Até lá, acompanhe os balanços.")
    else:
        resumo = ("neutro", "Os livros não dão preço de compra: reavalie quando um novo balanço mudar os números.")

    # ---- Seu plano (quem já tem a ação) ----
    plano = None
    qtd = extra.get("qtd")
    if _ok(pm) and pm > 0 and qtd:
        res = (preco / pm - 1) * 100
        plano = {"pm": pm, "qtd": qtd, "res": res, "itens": []}
        if ate and preco <= ate and preco < pm:
            novo = (pm * qtd + preco * qtd) / (2 * qtd)
            plano["itens"].append(("bom", f"Comprando mais {qtd:g} ações hoje, seu preço médio cairia de {_r(pm)} para "
                                          f"{_r(novo)}, e o preço continua dentro do limite dos livros."))
        elif ate and preco > ate:
            plano["itens"].append(("neutro", f"Não aumente a posição acima de {_r(ate)}: os livros não pagam mais que "
                                             "isso."))
        if div:
            if div["abaixo"] >= 2:
                plano["itens"].append(("ruim", f"Regra de venda de Bazin acionada: dois anos seguidos rendendo menos de "
                                               f"{dy_min:g}%."))
            else:
                plano["itens"].append(("neutro", f"Bazin só venderia se o dividendo ficar abaixo de "
                                                 f"{_r(div['piso'])} por ação por dois anos seguidos "
                                                 f"(hoje a média é {_r(div['medio'])})."))
        if _ok(ng) and ng > 0 and preco > ng * 1.5:
            plano["itens"].append(("atencao", f"O preço está {_p((preco / ng - 1) * 100, 0)} acima do nº de Graham: "
                                              "para Graham, quando o preço passa muito do valor, vender e realizar "
                                              "o ganho é razoável."))
        if res <= -20:
            plano["itens"].append(("neutro", "A ação está bem abaixo do que você pagou: para os livros, o preço pago não "
                                             "decide a venda; decidem o lucro e os dividendos da empresa."))
    return {"escada": escada, "preco": preco, "div": div, "datas": datas, "sinais": sinais, "sim": sim,
            "dy_min": dy_min, "lucro_nec": lucro_nec, "zona": zona, "n_alertas": n_al, "prox_ev": prox_ev,
            "resumo": resumo, "plano": plano, "ate": ate}


def simular_compra(valor: float, l: pd.Series, bv: dict, modo: str = "hoje", cart: list | None = None,
                   precos: dict | None = None, dy_min: float = 6.0, taxa_rf: float | None = None,
                   close: pd.Series | None = None) -> dict:
    """Simula a compra de `valor` reais da ação: quantas ações, renda, desconto pelos livros, cenários em 1 ano,
    compra em 3 partes (Graham) e o efeito na carteira do usuário."""
    preco = float(l["Preço (R$)"])
    tk = l.name if isinstance(l.name, str) else ""
    ng, teto = l["Nº de Graham (R$)"], bv.get("Preço teto Bazin (R$)")
    div_m, dy12 = bv.get("Dividendo médio 3a (R$)"), bv.get("DY 12m %")
    ap = [v for ok_, v in ((bool(l["Aprovada Graham"]), ng), (bool(l["Bazin aprovada"]), teto)) if ok_ and _ok(v)]
    ate = min(ap) if ap else None
    out = {"preco": preco, "valor": valor, "ate": ate}

    # ---- a compra ----
    if modo == "partes":
        # Graham: comprar aos poucos. 1/3 hoje e 1/3 se cair 10% e 20% (se não cair, compra ao preço de hoje).
        terco = valor / 3
        partes = []
        for q, nome in ((0, "Hoje"), (-10, "Se cair 10%"), (-20, "Se cair 20%")):
            p = preco * (1 + q / 100)
            n = int(terco // p)
            partes.append({"quando": nome, "preco": p, "acoes": n, "custo": n * p})
        n_tot = sum(p_["acoes"] for p_ in partes)
        custo = sum(p_["custo"] for p_ in partes)
        out["partes"] = partes
        out["pm_partes"] = custo / n_tot if n_tot else None
        n_hoje = int(valor // preco)                     # para os números abaixo, a compra completa hoje
    else:
        n_hoje = int(valor // preco)
    n = n_hoje
    custo = n * preco
    out.update(acoes=n, custo=custo, sobra=valor - custo)
    if n == 0:
        return out

    # ---- renda ----
    if _ok(div_m) and div_m > 0:
        out["renda_ano"] = n * div_m
        out["renda_mes"] = n * div_m / 12
        out["yield"] = div_m / preco * 100
        out["anos_volta"] = custo / (n * div_m)          # anos de dividendos para devolver o valor investido
    if _ok(dy12) and dy12 > 0:
        out["renda_12m"] = custo * dy12 / 100

    # ---- quanto vale pelos livros ----
    if _ok(ng) and ng > 0:
        out["valor_graham"] = n * ng
        out["desc_graham"] = (1 - preco / ng) * 100
    if _ok(teto) and teto > 0:
        out["desc_teto"] = (1 - preco / teto) * 100
    if ate:
        out["dentro"] = preco <= ate

    # ---- cenários em 1 ano (preço + dividendos de 1 ano) ----
    cen = []
    alvos = []
    if _ok(l.get("Máx. 52s (R$)")):
        alvos.append(("Volta à máxima de 52 semanas", float(l["Máx. 52s (R$)"])))
    if _ok(ng) and ng > preco:
        alvos.append(("Chega ao nº de Graham", float(ng)))
    alvos.append(("Fica no mesmo preço", preco))
    alvos.append(("Cai mais 20%", preco * 0.8))
    if _ok(l.get("Mín. 52s (R$)")) and l["Mín. 52s (R$)"] < preco * 0.8:
        alvos.append(("Volta à mínima de 52 semanas", float(l["Mín. 52s (R$)"])))
    div_ano = n * div_m if _ok(div_m) and div_m > 0 else 0.0
    for nome, p in sorted(alvos, key=lambda x: -x[1]):
        fim = n * p + div_ano
        cen.append({"cenario": nome, "preco": p, "final": fim, "ganho": fim - custo, "pct": (fim / custo - 1) * 100})
    out["cenarios"] = cen
    out["div_ano"] = div_ano

    # ---- lote padrão (100 ações) e fracionário ----
    out["lotes"], out["frac"] = divmod(n, 100)

    # ---- contra a renda fixa ----
    if _ok(taxa_rf) and taxa_rf > 0:
        y = div_ano / custo * 100 if custo else 0.0
        out["rf"] = {"taxa": taxa_rf, "rf_ano": custo * taxa_rf / 100, "div_ano": div_ano, "y": y,
                     "alta_nec": max(taxa_rf - y, 0.0)}
        # 5 anos: dividendos reinvestidos com o preço parado contra a renda fixa (sem impostos)
        out["proj"] = [{"ano": a, "acao": custo * (1 + y / 100) ** a, "rf": custo * (1 + taxa_rf / 100) ** a}
                       for a in range(1, 6)]

    # ---- metas de renda mensal ----
    if _ok(div_m) and div_m > 0:
        metas = []
        for m in (100, 500, 1000, 3000):
            q = -int(-(m * 12) // div_m)
            metas.append({"mes": m, "acoes": q, "custo": q * preco})
        out["metas"] = metas

    # ---- comprando no preço dos livros ----
    if ate and preco > ate:
        n_ate = int(valor // ate)
        out["no_limite"] = {"preco": ate, "acoes": n_ate, "a_mais": n_ate - n,
                            "yield": div_m / ate * 100 if _ok(div_m) and div_m > 0 else None}

    # ---- o maior tombo dos últimos 5 anos ----
    if close is not None and len(close) > 60:
        c = close[close.index >= close.index[-1] - pd.Timedelta(days=5 * 365)].dropna()
        if len(c) > 60:
            dd = c / c.cummax() - 1
            fim_ = dd.idxmin()
            ini_ = c[:fim_].idxmax()
            depois = c[fim_:]
            volta = depois[depois >= c[ini_]]
            out["tombo"] = {"pct": float(dd.min() * 100), "de": ini_, "ate": fim_, "perda": float(custo * dd.min()),
                            "anos": (c.index[-1] - c.index[0]).days / 365,
                            "voltou": volta.index[0] if len(volta) else None}

    # ---- na sua carteira ----
    if cart:
        precos = precos or {}
        tot = sum(c["q"] * precos.get(c["t"], c["pm"]) for c in cart)
        atual = next((c for c in cart if c["t"] == tk), None)
        pos = (atual["q"] * preco if atual else 0) + custo
        cart_out = {"total_antes": tot, "peso": pos / (tot + custo) * 100, "n_acoes": len(cart) + (0 if atual else 1)}
        if atual:
            q2 = atual["q"] + n
            cart_out.update(tem=atual["q"], pm_antes=atual["pm"], pm_depois=(atual["q"] * atual["pm"] + custo) / q2)
        cart_out["igual"] = 100 / cart_out["n_acoes"]
        out["carteira"] = cart_out
    return out
