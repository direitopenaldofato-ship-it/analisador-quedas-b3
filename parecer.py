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
