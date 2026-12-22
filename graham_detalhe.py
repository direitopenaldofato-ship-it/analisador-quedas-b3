"""Explicação detalhada dos critérios de Graham para a análise individual.

Para cada critério de O Investidor Inteligente (cap. 14, investidor defensivo; cap. 15, empreendedor)
monta: o que o livro pede, o número da empresa, um medidor, a leitura em texto e o que faltaria para passar.
Também resume a empresa em "qualidade" (critérios 1 a 5) e "preço" (6 e 7) e calcula valores de
referência: nº de Graham, fórmula de crescimento do cap. 11 e capital de giro líquido (net-net).

Os estados (passa/não passa) vêm de graham.avaliar, para nunca divergir da classificação do app.
"""
from __future__ import annotations

import math
import re
from datetime import date

import numpy as np
import pandas as pd

import graham as g


# ---------------- formatação em português ----------------
def _n(v: float, d: int = 1) -> str:
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _r(v: float) -> str:
    return "R$ " + _n(v, 2)


def _bi(v: float) -> str:
    a, sinal = abs(v), "-" if v < 0 else ""
    if a >= 1e9:
        return f"{sinal}R$ {_n(a / 1e9, 1)} bi"
    if a >= 1e6:
        return f"{sinal}R$ {_n(a / 1e6, 0)} mi"
    return f"{sinal}R$ " + _n(a, 0)


def _pc(v: float, d: int = 0, sinal: bool = False) -> str:
    return (("+" if sinal and v > 0 else "") + _n(v, d) + "%").replace("+-", "-")


def _ok(v) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def _medidor(valor, limite, maior_melhor: bool, txt_valor: str, txt_limite: str, cheio: bool = False) -> dict | None:
    """cheio=True: contagem (anos) em que a barra cheia é a meta."""
    if not _ok(valor) or not _ok(limite) or limite <= 0:
        return None
    return {"valor": float(valor), "limite": float(limite), "maior_melhor": maior_melhor,
            "txt_valor": txt_valor, "txt_limite": txt_limite, "cheio": cheio}


def _item(n, titulo, status, destaque, regra, graham, leitura, falta=None, medidor=None, grafico=None):
    return {"n": n, "titulo": titulo, "status": status, "destaque": destaque, "regra": regra,
            "graham": graham, "leitura": leitura, "falta": falta, "medidor": medidor, "grafico": grafico}


def detalhar(f: dict, av: dict, preco: float, setor: str, taxa_rf: float, receita_min: float) -> dict:
    fin = setor in g.FINANCEIRAS
    conc = setor in g.CONCESSIONARIAS
    est_d = [v for _, v, _ in av["_defensivo"]]
    est_e = [v for _, v, _ in av["_empreendedor"]]

    lucros = [float(x) for x in (f.get("lucros") or [])]
    anos_l = list(f.get("anos_lucros") or [])
    if len(anos_l) != len(lucros):
        ult = date.today().year - 1
        anos_l = list(range(ult - len(lucros) + 1, ult + 1))
        anos_aprox = True
    else:
        anos_aprox = False
    lpa, vpa = av.get("LPA (R$)"), av.get("VPA (R$)")
    lpa = lpa if _ok(lpa) else None
    vpa = vpa if _ok(vpa) else None
    pl3 = av.get("P/L médio 3a", np.nan)
    lpa3 = preco / pl3 if _ok(pl3) and pl3 > 0 else np.nan
    pvpa = av.get("P/VPA", np.nan)
    ac, pc, dlp, pt, pl = (f.get(k, np.nan) for k in ("ac", "pc", "dlp", "pt", "pl"))
    ac, pc, dlp, pt, pl = (float(x) if _ok(x) else np.nan for x in (ac, pc, dlp, pt, pl))
    receita = f.get("receita")
    receita = float(receita) if _ok(receita) and receita else np.nan

    # ================= Investidor defensivo (cap. 14) =================
    d = []

    # 1. Tamanho
    graham1 = ("Graham afasta o defensivo das empresas pequenas, mais sujeitas a sustos e a anos ruins. "
               "No livro o corte era de US$ 100 milhões de vendas anuais para indústrias (em dólares de 1971); "
               "aqui o mínimo é a receita anual que você escolhe no menu lateral.")
    if _ok(receita):
        vezes = receita / receita_min
        leit = f"Receita anual de {_bi(receita)}, {_n(vezes, 1)} vezes o mínimo."
        if fin:
            leit += " Em bancos e seguradoras, a receita é a da intermediação financeira ou dos prêmios."
        falta = None if est_d[0] else f"Precisaria faturar mais {_bi(receita_min - receita)} por ano."
        med = _medidor(receita / 1e9, receita_min / 1e9, True, f"{_n(receita / 1e9, 1)} bi", f"mín. {_n(receita_min / 1e9, 0)} bi")
        dest = _bi(receita)
    else:
        leit, falta, med, dest = "Sem dado de receita nas fontes.", None, None, "sem dados"
    d.append(_item(1, "Tamanho adequado", est_d[0], dest, f"receita ≥ {_bi(receita_min)} por ano",
                   graham1, leit, falta, med))

    # 2. Condição financeira
    if fin:
        graham2 = ("Graham deixa bancos e seguradoras fora deste teste: o balanço deles não separa ativo e passivo "
                   "circulante, e a dívida é a própria matéria-prima do negócio. Para eles, o que pesa é o lucro "
                   "estável e o preço baixo em relação ao patrimônio (critérios 3, 6 e 7).")
        if _ok(pt) and _ok(pl) and pl > 0:
            ativo = pt + pl
            leit = (f"Só para referência: ativo total de {_bi(ativo)} e patrimônio de {_bi(pl)}, ou seja, "
                    f"o patrimônio é {_pc(pl / ativo * 100, 1)} do ativo (alavancagem de {_n(ativo / pl, 1)} vezes). "
                    "Quanto maior essa fatia, mais colchão contra perdas.")
        else:
            leit = "Não se aplica a bancos e seguradoras."
        d.append(_item(2, "Condição financeira forte", None, "não se aplica", "não se aplica a financeiras",
                       graham2, leit))
    elif conc:
        graham2 = ("Para concessionárias de energia e saneamento, que têm receita regulada e previsível, Graham aceita "
                   "mais dívida: a dívida não deve passar de duas vezes o patrimônio líquido.")
        if _ok(dlp) and _ok(pl) and pl > 0:
            r = dlp / pl
            leit = f"Dívida de longo prazo de {_bi(dlp)} contra patrimônio de {_bi(pl)}: {_n(r, 2)} vez o patrimônio."
            falta = None if est_d[1] else f"Precisaria reduzir a dívida de longo prazo em {_bi(dlp - 2 * pl)}."
            med = _medidor(r, 2, False, f"{_n(r, 2)}×", "máx. 2×")
            dest = f"dívida/PL {_n(r, 2)}"
        else:
            leit, falta, med, dest = "Sem dados de dívida ou patrimônio.", None, None, "sem dados"
        d.append(_item(2, "Condição financeira forte", est_d[1], dest, "dívida LP ≤ 2× patrimônio",
                       graham2, leit, falta, med))
    else:
        graham2 = ("Para indústrias e comércio, o ativo circulante deve ser pelo menos o dobro do passivo circulante "
                   "(liquidez corrente ≥ 2) e a dívida de longo prazo não pode passar do capital de giro líquido "
                   "(ativo circulante menos passivo circulante). É o teste de que a empresa atravessa um ano ruim "
                   "sem depender de banco.")
        if _ok(ac) and _ok(pc) and pc > 0:
            liq = ac / pc
            cg = ac - pc
            partes = [f"Ativo circulante de {_bi(ac)} contra passivo circulante de {_bi(pc)}: liquidez {_n(liq, 2)}."]
            if _ok(dlp):
                partes.append(f"Capital de giro líquido de {_bi(cg)} e dívida de longo prazo de {_bi(dlp)}"
                              + (f" ({_n(dlp / cg, 2)} vez o capital de giro)." if cg > 0 else
                                 ", sem capital de giro positivo para cobri-la."))
            leit = " ".join(partes)
            faltas = []
            if liq < 2:
                faltas.append(f"aumentar o ativo circulante em {_bi(2 * pc - ac)} (ou cortar o passivo circulante "
                              f"em {_bi(pc - ac / 2)}) para chegar à liquidez 2")
            if _ok(dlp) and dlp > max(cg, 0):
                faltas.append(f"reduzir a dívida de longo prazo em {_bi(dlp - max(cg, 0))}")
            falta = None if est_d[1] else ("Precisaria " + " e ".join(faltas) + ".") if faltas else None
            med = _medidor(liq, 2, True, f"liquidez {_n(liq, 2)}", "mín. 2")
            dest = f"liquidez {_n(liq, 2)}"
        else:
            leit, falta, med, dest = "Sem dados de ativo e passivo circulante.", None, None, "sem dados"
        d.append(_item(2, "Condição financeira forte", est_d[1], dest,
                       "liquidez ≥ 2 e dívida LP ≤ capital de giro", graham2, leit, falta, med))

    # 3. Estabilidade
    graham3 = ("Algum lucro em cada um dos últimos 10 anos. Um único prejuízo mostra que a empresa pode quebrar "
               "o ritmo justamente quando o investidor mais precisa de tranquilidade.")
    if lucros:
        prej = [a for a, v in zip(anos_l, lucros) if v <= 0]
        i_min = int(np.argmin(lucros))
        leit = (f"{len(lucros)} anos analisados ({anos_l[0]} a {anos_l[-1]}). "
                + (f"Prejuízo em {', '.join(map(str, prej))}. " if prej else "Lucro em todos eles. ")
                + f"Pior ano: {anos_l[i_min]}, com {_bi(lucros[i_min])}; melhor: "
                f"{anos_l[int(np.argmax(lucros))]}, com {_bi(max(lucros))}.")
        if len(lucros) < 10:
            leit += f" Só há {len(lucros)} anos nas fontes; Graham pedia 10."
        if anos_aprox:
            leit += " (Anos aproximados: estes lucros não vieram da CVM.)"
        falta = None if est_d[2] or not prej else (
            f"Graham só aceitaria depois de 10 anos seguidos de lucro, ou seja, a partir de {max(prej) + 11} "
            f"se não houver novo prejuízo.")
        dest = f"{len(lucros) - len(prej)} de {len(lucros)} anos com lucro"
        med = _medidor(len(lucros) - len(prej), 10, True, f"{len(lucros) - len(prej)} anos", "meta 10", cheio=True)
    else:
        leit, falta, dest, med = "Sem histórico de lucros nas fontes.", None, "sem dados", None
    d.append(_item(3, "Estabilidade de lucros", est_d[2], dest, "lucro em todos os últimos 10 anos",
                   graham3, leit, falta, med, "lucros" if lucros else None))

    # 4. Dividendos
    graham4 = ("Pagamento ininterrupto de dividendos por pelo menos 20 anos. Uma tradição longa de dividendos "
               "mostra lucros reais (em dinheiro) e uma administração que respeita o acionista.")
    anos_div = sorted(set(f.get("anos_div") or []))
    seguidos = g.anos_seguidos_dividendos(anos_div)
    div_ano = f.get("div_ano") or {}
    faixa = None
    if anos_div:
        ano_fim = date.today().year if date.today().year in anos_div else date.today().year - 1
        inicio = ano_fim - seguidos + 1 if seguidos else None
        truncado = g.historico_truncado(anos_div, seguidos)
        sem = [a for a in range(anos_div[0], ano_fim + 1) if a not in anos_div]
        if not seguidos:
            leit = "Não pagou dividendos no último ano completo: a sequência está zerada."
        elif truncado:
            leit = (f"Pagou dividendos em todos os {seguidos} anos que as fontes guardam ({inicio} a {ano_fim}), sem "
                    f"nenhuma interrupção. As fontes (Yahoo e B3) só têm o histórico desde {anos_div[0]}: por isso não "
                    "dá para confirmar os 20 anos, e o critério fica neutro em vez de reprovar a empresa por falta "
                    "de dados.")
        else:
            leit = f"{seguidos} anos seguidos com dividendos, de {inicio} a {ano_fim}."
            if sem:
                leit += (f" A sequência foi interrompida em {sem[-1]}"
                         + (f" (outros anos sem pagamento: {', '.join(map(str, sem[-4:-1]))})" if len(sem) > 1 else "")
                         + ": Graham quer pagamentos sem interrupção.")
        # quanto pagou: tendência dos últimos anos
        vals = [(a, div_ano.get(a, 0.0)) for a in range(max(anos_div[0], ano_fim - 9), ano_fim + 1)]
        if len(vals) >= 6 and all(v > 0 for _, v in vals[:3]) and all(v > 0 for _, v in vals[-3:]):
            m0, m1 = sum(v for _, v in vals[:3]) / 3, sum(v for _, v in vals[-3:]) / 3
            leit += (f" Nos últimos {len(vals)} anos, o dividendo por ação "
                     + (f"cresceu {_pc((m1 / m0 - 1) * 100)}" if m1 >= m0 else f"caiu {_pc((1 - m1 / m0) * 100)}")
                     + " (média dos 3 primeiros contra a dos 3 últimos).")
        faixa = {"anos": list(range(min(anos_div[0], ano_fim - 19), ano_fim + 1)), "pagos": set(anos_div),
                 "primeiro": anos_div[0], "inicio_seq": inicio}
        if est_d[3]:
            falta = None
        elif truncado:
            falta = (f"Confirme no site de relações com investidores se a empresa pagou dividendos "
                     + (f"de {inicio - (20 - seguidos)} a {inicio - 1}" if 20 - seguidos > 1 else f"em {inicio - 1}")
                     + f". Se pagou, passa no critério; se não, chegaria a 20 anos em {ano_fim + 20 - seguidos}.")
        else:
            n_ = 20 - seguidos
            falta = (f"{'Falta' if n_ == 1 else 'Faltam'} {n_} {'ano' if n_ == 1 else 'anos'} de pagamentos seguidos: "
                     f"chegaria a 20 em {ano_fim + n_}, se pagar todos os anos até lá.")
        dest = (f"{seguidos} anos (desde {anos_div[0]})" if truncado else f"{seguidos} anos seguidos")
    else:
        leit, falta, dest, truncado = "Sem histórico de dividendos nas fontes.", None, "sem dados", False
    it4 = _item(4, "Histórico de dividendos", est_d[3], dest, "20 anos seguidos, sem interrupção",
                graham4, leit, falta, _medidor(seguidos, 20, True, f"{seguidos} anos", "mín. 20", cheio=True),
                "dividendos" if anos_div else None)
    it4["faixa"] = faixa
    d.append(it4)

    # 5. Crescimento
    graham5 = ("Aumento de pelo menos um terço no lucro por ação em 10 anos, comparando a média dos 3 primeiros "
               "com a dos 3 últimos anos (médias evitam que um ano excepcional distorça a conta). É pouco, cerca "
               "de 3% ao ano: Graham só quer ver que a empresa não está encolhendo.")
    cresc = None
    if len(lucros) >= 6:
        ini, fim = float(np.mean(lucros[:3])), float(np.mean(lucros[-3:]))
        per = f"{anos_l[0]}–{anos_l[2]}", f"{anos_l[-3]}–{anos_l[-1]}"
        n_anos = len(lucros) - 3
    elif len(lucros) >= 2:
        ini, fim = lucros[0], lucros[-1]
        per = str(anos_l[0]), str(anos_l[-1])
        n_anos = len(lucros) - 1
    else:
        ini = fim = None
    if ini is not None and ini > 0:
        cresc = (fim / ini - 1) * 100
        anual = ((fim / ini) ** (1 / n_anos) - 1) * 100 if fim > 0 else None
        leit = (f"Lucro médio de {_bi(ini)} em {per[0]} e de {_bi(fim)} em {per[1]}: {_pc(cresc, 0, True)}"
                + (f", o equivalente a {_pc(anual, 1, True)} ao ano." if anual is not None else ".")
                + " A conta usa o lucro total; recompras ou emissões de ações mudam um pouco o resultado por ação.")
        falta = None if est_d[4] else (
            f"A média dos últimos 3 anos precisaria ser {_bi(ini * 4 / 3)}, {_pc((ini * 4 / 3 / fim - 1) * 100, 0)} "
            f"acima da atual." if fim > 0 else "Precisaria voltar a dar lucro e superar em 1/3 a média inicial.")
        med = _medidor(max(cresc, 0), 100 / 3, True, _pc(cresc, 0, True), "mín. +33%")
        dest = _pc(cresc, 0, True)
    else:
        leit = ("Não dá para medir: a média inicial de lucros foi negativa ou não há anos suficientes."
                if lucros else "Sem histórico de lucros nas fontes.")
        falta, med, dest = None, None, "sem dados"
    d.append(_item(5, "Crescimento dos lucros", est_d[4], dest, "+33% em 10 anos (médias de 3 anos)",
                   graham5, leit, falta, med, "lucros" if lucros else None))

    # 6. P/L
    graham6 = ("Preço de no máximo 15 vezes o lucro médio dos últimos 3 anos. O lucro médio suaviza anos muito "
               "bons ou muito ruins; 15 vezes equivale a um rendimento dos lucros de cerca de 6,7% ao ano.")
    teto6 = 15 * lpa3 if _ok(lpa3) and lpa3 > 0 else np.nan
    if _ok(pl3):
        leit = (f"Lucro médio por ação de {_r(lpa3)} nos últimos 3 anos: o preço de {_r(preco)} equivale a "
                f"{_n(pl3, 1)} vezes esse lucro (rendimento dos lucros de {_pc(100 / pl3, 1)}, contra "
                f"{_pc(taxa_rf, 1)} da renda fixa).")
        falta = (f"Passa até {_r(teto6)} ({_pc((teto6 / preco - 1) * 100, 0, True)} do preço atual)."
                 if est_d[5] else f"Passaria com o preço em até {_r(teto6)}, "
                                  f"{_pc((1 - teto6 / preco) * 100, 0)} abaixo do atual.")
        med = _medidor(pl3, 15, False, f"P/L {_n(pl3, 1)}", "máx. 15")
        dest = f"P/L 3a {_n(pl3, 1)}"
    elif not lpa:
        leit = "O lucro por ação (LPA) não veio das fontes agora, então o P/L não pôde ser calculado."
        falta, med, dest = None, None, "sem LPA"
    else:
        leit = "Sem lucro médio positivo nos últimos 3 anos: não há P/L a calcular."
        falta, med, dest = None, None, "sem lucro"
    d.append(_item(6, "P/L moderado", est_d[5], dest, "preço ≤ 15× lucro médio de 3 anos",
                   graham6, leit, falta, med))

    # 7. P/VPA
    graham7 = ("Preço de no máximo 1,5 vez o patrimônio por ação. Graham aceita um P/VPA maior se o P/L for "
               "baixo: o produto P/L × P/VPA não deve passar de 22,5 (15 × 1,5). É daí que sai o nº de Graham.")
    teto7 = np.nan
    if vpa and vpa > 0:
        teto7 = max(1.5 * vpa, math.sqrt(22.5 * lpa3 * vpa) if _ok(lpa3) and lpa3 > 0 else 0)
        leit = (f"Patrimônio de {_r(vpa)} por ação: o preço equivale a {_n(pvpa, 2)} vez o patrimônio"
                + (f", e P/L × P/VPA = {_n(pl3 * pvpa, 1)}." if _ok(pl3) else "."))
        falta = (f"Passa até {_r(teto7)} ({_pc((teto7 / preco - 1) * 100, 0, True)} do preço atual)."
                 if est_d[6] else f"Passaria com o preço em até {_r(teto7)}, {_pc((1 - teto7 / preco) * 100, 0)} abaixo do atual.")
        med = _medidor(pvpa, 1.5, False, f"P/VPA {_n(pvpa, 2)}", "máx. 1,5")
        dest = f"P/VPA {_n(pvpa, 2)}"
    else:
        leit, falta, med, dest = "Patrimônio negativo ou sem dados.", None, None, "sem dados"
    d.append(_item(7, "Preço/patrimônio moderado", est_d[6], dest, "P/VPA ≤ 1,5 ou P/L × P/VPA ≤ 22,5",
                   graham7, leit, falta, med))

    # ================= Resumo =================
    qual = [x["status"] for x in d[:5] if x["status"] is not None]
    prec = [x["status"] for x in d[5:] if x["status"] is not None]
    q_ok, p_ok = sum(qual), sum(prec)
    falhas_q = [_min(x["titulo"]) for x in d[:5] if x["status"] is False]
    falhas_p = [_min(x["titulo"]) for x in d[5:] if x["status"] is False]
    tetos = [t for t in (teto6, teto7) if _ok(t)]
    preco_max = min(tetos) if len(tetos) == 2 else np.nan

    def lista(xs):
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " e " + xs[-1]

    if not falhas_q and not falhas_p:
        diag = ("Passa em todos os critérios aplicáveis: é o tipo de ação que Graham indicaria ao investidor "
                "defensivo, desde que dentro de uma carteira diversificada (10 a 30 empresas).")
        tom = "bom"
    elif falhas_q and not falhas_p:
        diag = (f"O preço está dentro dos limites de Graham, mas a empresa falha em {lista(falhas_q)}. Para o "
                "defensivo, Graham não compensaria qualidade com preço: o histórico vem primeiro. O investidor "
                "empreendedor, mais flexível, pode olhar os critérios do cap. 15.")
        tom = "atencao"
    elif not falhas_q and falhas_p:
        diag = (f"A empresa tem o histórico que Graham exige, mas está cara pelo critério de {lista(falhas_p)}."
                + (f" Passaria em tudo com o preço em até {_r(preco_max)}." if _ok(preco_max) else "")
                + " Graham mandaria esperar o Sr. Mercado oferecer esse preço.")
        tom = "atencao"
    else:
        diag = (f"Falha em qualidade ({lista(falhas_q)}) e em preço ({lista(falhas_p)}). Não é ação para o "
                "investidor defensivo agora.")
        tom = "ruim"
    quase = [_min(x["titulo"]) for x in d if x["status"] is False and x["medidor"] and _perto(x["medidor"])]
    if quase and set(quase) == set(falhas_q + falhas_p):
        diag = (f"Fica a um passo da aprovação: só falha, e por pouco, em {lista(quase)}. "
                + ("Veja abaixo o que falta. " if falhas_q else "")
                + (f"Com o preço em até {_r(preco_max)}, passaria em tudo." if falhas_p and not falhas_q
                   and _ok(preco_max) else ""))
        tom = "atencao"
    elif quase:
        diag += f" Fica perto de passar em {lista(quase)}."

    resumo = {"qualidade": (q_ok, len(qual)), "preco": (p_ok, len(prec)), "preco_max": preco_max,
              "diagnostico": diag, "tom": tom}

    # ================= Investidor empreendedor (cap. 15) =================
    e = []
    nomes_e = [n for n, _, _ in av["_empreendedor"]]
    txt_e = [t for _, _, t in av["_empreendedor"]]
    pl_at = av.get("P/L", np.nan)
    graham_e = [
        ("O empreendedor procura ações esquecidas, negociadas a poucas vezes o lucro. Graham sugere um P/L "
         "atual baixo, na casa de 9 ou menos.",
         (f"P/L de {_n(pl_at, 1)} sobre o lucro dos últimos 12 meses (LPA {_r(lpa)})." if _ok(pl_at) and lpa
          else "O lucro por ação (LPA) não veio das fontes agora." if not lpa
          else "Prejuízo nos últimos 12 meses."),
         None if est_e[0] or not (lpa and lpa > 0) else f"Passaria com o preço em até {_r(9 * lpa)}."),
        ("Ativo circulante de pelo menos 1,5 vez o passivo circulante e dívida de no máximo 110% do capital "
         "de giro líquido. Concessionárias: dívida até 2 vezes o patrimônio. Não se aplica a financeiras.",
         d[1]["leitura"], None),
        ("Nenhum prejuízo nos últimos 5 anos: menos rigoroso que os 10 anos do defensivo.",
         (f"Lucros de {anos_l[-min(5, len(lucros))]} a {anos_l[-1]}: "
          + ", ".join(f"{a}: {_bi(v)}" for a, v in list(zip(anos_l, lucros))[-5:]) + ".") if lucros else "Sem dados.",
         None),
        ("Algum dividendo corrente: a empresa precisa estar distribuindo lucro hoje.",
         d[3]["leitura"].split(". O histórico")[0] + ("." if not d[3]["leitura"].endswith(".") else ""), None),
        ("Lucro do último ano maior que o do início do período analisado: a empresa precisa ter crescido.",
         (f"Lucro de {_bi(lucros[-1])} em {anos_l[-1]} contra {_bi(lucros[0])} em {anos_l[0]}." if len(lucros) >= 2
          else "Sem dados."), None),
        ("Preço de no máximo 120% do patrimônio (Graham falava em patrimônio tangível; aqui é o patrimônio "
         "contábil total, então empresas com muito intangível parecem mais baratas do que são).",
         (f"P/VPA de {_n(pvpa, 2)}." if _ok(pvpa) else "Sem dados."),
         None if est_e[5] or not (vpa and vpa > 0) else f"Passaria com o preço em até {_r(1.2 * vpa)}."),
    ]
    meds_e = [_medidor(pl_at, 9, False, f"P/L {_n(pl_at, 1)}", "máx. 9") if _ok(pl_at) else None,
              None, None, None, None,
              _medidor(pvpa, 1.2, False, f"P/VPA {_n(pvpa, 2)}", "máx. 1,2") if _ok(pvpa) else None]
    for i, (nm, st_, tx) in enumerate(zip(nomes_e, est_e, txt_e)):
        gr, lt, fl = graham_e[i]
        tx = re.sub(r"(\d)\.(\d)", r"\1,\2", tx)
        e.append(_item(i + 1, nm, st_, tx, "", gr, lt, fl, meds_e[i]))

    # ================= Quanto vale pela régua de Graham =================
    v = []
    ng = av.get("Nº de Graham (R$)", np.nan)
    if _ok(ng):
        v.append(("Nº de Graham", _r(ng), f"{_pc((ng / preco - 1) * 100, 0, True)} sobre o preço",
                  "Raiz de 22,5 × LPA × VPA: o preço máximo em que P/L ≤ 15 e P/VPA ≤ 1,5 valem ao mesmo tempo "
                  "(com o lucro dos últimos 12 meses). Acima dele, Graham diria que você paga pelo otimismo."))
    if lpa and lpa > 0 and len(lucros) >= 6 and np.mean(lucros[:3]) > 0 and np.mean(lucros[-3:]) > 0:
        n_anos = len(lucros) - 3
        gr = ((np.mean(lucros[-3:]) / np.mean(lucros[:3])) ** (1 / n_anos) - 1) * 100
        gr_u = float(min(max(gr, 0), 10))
        vc = lpa * (8.5 + 2 * gr_u)
        v.append(("Fórmula de crescimento (cap. 11)", _r(vc), f"{_pc((vc / preco - 1) * 100, 0, True)} sobre o preço",
                  f"Valor = LPA × (8,5 + 2 × crescimento anual). Usa o crescimento histórico do lucro, "
                  f"{_pc(gr, 1)} ao ano" + (f" (limitado a {_pc(gr_u, 0)})" if gr_u != gr else "")
                  + ". Graham apresenta a fórmula como ilustração e avisa que ela exagera o valor de empresas de "
                    "crescimento rápido; aqui serve só como segunda opinião."))
    ncav = av.get("Capital de giro líq./ação (R$)", np.nan)
    if _ok(ncav) and not fin:
        v.append(("Capital de giro líquido por ação", _r(ncav),
                  "net-net!" if ncav > 0 and preco <= ncav else
                  (f"preço {_n(preco / ncav, 1)}× esse valor" if ncav > 0 else "negativo"),
                  "Ativo circulante menos todas as dívidas (circulantes e de longo prazo), por ação. Comprar abaixo "
                  "disso é levar as fábricas de graça: as famosas net-nets do cap. 15. Graham preferia pagar no "
                  f"máximo dois terços desse valor ({_r(ncav * 2 / 3) if ncav > 0 else '—'})."))
    ry = av.get("Rendimento dos lucros %", np.nan)
    if _ok(ry):
        v.append(("Rendimento dos lucros", _pc(ry, 1), f"renda fixa {_pc(taxa_rf, 1)}",
                  "O inverso do P/L: quanto a empresa lucra por ano para cada R$ 100 do preço. Graham queria que ele "
                  "superasse com folga o juro dos títulos de alta qualidade; se não supera, a renda fixa rende mais "
                  "com menos risco."))

    graficos = {
        "lucros": {"anos": anos_l, "valores": lucros, "aprox": anos_aprox},
        "dividendos": {"div_ano": {int(k): float(x) for k, x in (f.get("div_ano") or {}).items()},
                       "seguidos": seguidos},
    }
    return {"resumo": resumo, "defensivo": d, "empreendedor": e, "valor": v, "graficos": graficos}


def _min(t: str) -> str:
    """Primeira letra minúscula, preservando siglas como P/L."""
    return t if t[1:2] == "/" else t[0].lower() + t[1:]


def _perto(m: dict) -> bool:
    """Falhou por pouco (até 15% do limite)."""
    if m["maior_melhor"]:
        return m["valor"] >= 0.85 * m["limite"]
    return m["valor"] <= 1.15 * m["limite"]
