"""Explicação detalhada dos critérios de Décio Bazin (Faça Fortuna com Ações) para a análise individual.

Mesmo formato de graham_detalhe: para cada critério, o que o livro pede, o número da empresa, um medidor,
a leitura em texto e o que faltaria para passar. Também resume a ação em "dividendos" (critérios 1 a 3),
"preço" (4) e "solidez" (5 e 6), mostra os proventos recentes da B3 (inclusive os ainda não pagos),
simula a renda e diz quando Bazin venderia.

Os estados (passa/não passa) vêm de bazin.avaliar, para nunca divergir da classificação do app.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from graham_detalhe import _bi, _item, _medidor, _min, _n, _ok, _pc, _r


def _data_br(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if iso and len(iso) >= 10 else "—"


def detalhar(f: dict, bv: dict, preco: float, precos: pd.Series, setor: str, dy_min: float,
             lpa: float | None, proventos_b3: dict | None = None, ticker: str = "") -> dict:
    fin = setor == "Bancos e financeiro"
    est = [v for _, v, _ in bv["_bazin"]]
    anos3, ys3, divs3 = list(bv["_anos"]), list(bv["_ys"]), list(bv["_divs"])
    fator = 100 / dy_min
    hoje = date.today()
    corte = (hoje - timedelta(days=365)).isoformat()
    datas = sorted((str(d)[:10], float(v)) for d, v in (f.get("div_datas") or []))
    ult12 = [(d, v) for d, v in datas if corte <= d <= hoje.isoformat()]
    soma12 = sum(v for _, v in ult12)
    dy12 = bv.get("DY 12m %", np.nan)
    div_medio = bv.get("Dividendo médio 3a (R$)", 0.0) or 0.0
    teto = bv.get("Preço teto Bazin (R$)", np.nan)
    teto20 = bv.get("Teto 20x (R$)", np.nan)
    div_ano = {int(k): float(v) for k, v in (f.get("div_ano") or {}).items()}

    # Tipos de provento (B3) nos últimos 12 meses
    itens_b3 = [i for i in (proventos_b3 or {}).get("itens", [])]
    tipos12: dict[str, float] = {}
    for i in itens_b3:
        if corte <= i[0] <= hoje.isoformat():
            tipos12[i[2]] = tipos12.get(i[2], 0.0) + float(i[1])

    d = []

    # 1. Cash-yield de 12 meses
    graham_txt = (f"Para Bazin, o cash-yield (dividendo ÷ preço) é o índice mais importante: qualquer aplicação "
                  f"precisa render pelo menos {_n(dy_min, 0)}% ao ano para ser investimento remunerativo. "
                  "Ação que não paga dividendo, nas palavras dele, é como se não existisse.")
    if ult12:
        leit = (f"Nos últimos 12 meses foram {len(ult12)} pagamentos, somando {_r(soma12)} por ação: "
                f"{_pc(dy12, 1)} sobre o preço de {_r(preco)}.")
        if tipos12:
            partes = [f"{t} {_r(v)}" for t, v in sorted(tipos12.items(), key=lambda x: -x[1])]
            leit += " Pela B3: " + ", ".join(partes) + "."
        falta = (None if est[0] else
                 f"Com o dividendo atual, passaria com o preço em até {_r(soma12 / dy_min * 100)}, "
                 f"{_pc((1 - soma12 / dy_min * 100 / preco) * 100, 0)} abaixo do atual; ou o dividendo de 12 meses "
                 f"teria de subir para {_r(preco * dy_min / 100)}.")
        if est[0]:
            falta = f"O yield fica acima de {_n(dy_min, 0)}% enquanto o preço não passar de {_r(soma12 / dy_min * 100)}."
        med = _medidor(dy12, dy_min, True, _pc(dy12, 1), f"mín. {_n(dy_min, 0)}%")
        dest = _pc(dy12, 1)
    else:
        leit, falta, med, dest = "Nenhum provento nos últimos 12 meses.", None, None, "0%"
    d.append(_item(1, "Cash-yield de 12 meses", est[0], dest, f"yield ≥ {_n(dy_min, 0)}% sobre o preço atual",
                   graham_txt, leit, falta, med))

    # 2. Três anos acima do mínimo
    txt2 = ("A qualificação exige que os três últimos dividendos anuais tenham rendido pelo menos o mínimo. "
            "Um ano bom isolado não basta: Bazin quer ver a renda se repetir.")
    linhas = []
    precos_ano = {}
    for a_ in anos3:
        p = precos[precos.index.year == a_] if precos is not None and len(precos) else pd.Series(dtype=float)
        precos_ano[a_] = float(p.mean()) if len(p) else np.nan
    for a_, y, dv in zip(anos3, ys3, divs3):
        pm = precos_ano.get(a_, np.nan)
        linhas.append(f"{a_}: {_r(dv)} sobre preço médio de {_r(pm)} = {_pc(y, 1)}" if _ok(y) and _ok(pm)
                      else f"{a_}: {_r(dv)} (sem preço do ano)")
    abaixo = [str(a_) for a_, y in zip(anos3, ys3) if not (_ok(y) and y >= dy_min)]
    validos = [y for y in ys3 if _ok(y)]
    leit = "; ".join(linhas) + "."
    falta = None if est[1] else (f"Ficou abaixo de {_n(dy_min, 0)}% em {', '.join(abaixo)}. Só se qualifica depois de "
                                 f"três anos seguidos acima do mínimo.")
    med = _medidor(min(validos), dy_min, True, f"pior ano {_pc(min(validos), 1)}", f"mín. {_n(dy_min, 0)}%") if validos else None
    d.append(_item(2, f"3 últimos anos ≥ {_n(dy_min, 0)}%", est[1],
                   f"{sum(1 for y in ys3 if _ok(y) and y >= dy_min)} de 3 anos", f"{anos3[0]} a {anos3[-1]}, todos ≥ {_n(dy_min, 0)}%",
                   txt2, leit, falta, med, "yield"))

    # 3. Regularidade
    txt3 = ("Dividendos pagos com regularidade, todo ano. Interrupções mostram lucro instável ou uma empresa que "
            "não tem compromisso com o acionista.")
    ult10 = [a_ for a_ in range(hoje.year - 10, hoje.year)]
    pagou10 = [a_ for a_ in ult10 if div_ano.get(a_, 0) > 0]
    freq = {}
    for dd, _ in datas:
        freq[int(dd[:4])] = freq.get(int(dd[:4]), 0) + 1
    f_ult = freq.get(hoje.year - 1, 0)
    leit = (f"Pagou em {sum(1 for x in divs3 if x > 0)} dos 3 últimos anos e em {len(pagou10)} dos últimos 10 "
            f"({ult10[0]} a {ult10[-1]}). Em {hoje.year - 1} foram {f_ult} pagamento{'s' if f_ult != 1 else ''}.")
    if len(divs3) == 3 and all(x > 0 for x in divs3):
        var = (divs3[-1] / divs3[0] - 1) * 100 if divs3[0] > 0 else np.nan
        if _ok(var):
            leit += f" O dividendo anual foi de {_r(divs3[0])} em {anos3[0]} para {_r(divs3[-1])} em {anos3[-1]} ({_pc(var, 0, True)})."
    sem = [str(a_) for a_, x in zip(anos3, divs3) if x <= 0]
    falta = None if est[2] else f"Não pagou em {', '.join(sem)}."
    d.append(_item(3, "Dividendos regulares", est[2], f"{len(pagou10)} de 10 anos", "dividendo em cada um dos 3 últimos anos",
                   txt3, leit, falta, _medidor(sum(1 for x in divs3 if x > 0), 3, True,
                                               f"{sum(1 for x in divs3 if x > 0)} anos", "meta 3", cheio=True),
                   "dividendos"))

    # 4. Preço teto
    txt4 = (f"O preço justo é de no máximo {_n(fator, 2)} vezes o dividendo anual (o que dá {_n(dy_min, 0)}% de "
            "yield). Entre esse teto e 20 vezes o dividendo (yield de 5%) ainda é aceitável; acima disso, caro. "
            "Bazin lembra que os crashes são salutares: derrubam as ações até preços remunerativos.")
    if _ok(teto):
        leit = (f"Dividendo médio de {_r(div_medio)} por ação em {anos3[0]}–{anos3[-1]} × {_n(fator, 2)} = teto de "
                f"{_r(teto)}. O preço de {_r(preco)} está {_pc(abs(preco / teto - 1) * 100, 0)} "
                f"{'abaixo' if preco <= teto else 'acima'} dele. Faixa aceitável até {_r(teto20)} (yield de 5%).")
        falta = (f"Margem de {_pc((teto / preco - 1) * 100, 0, True)} até o teto." if est[3] else
                 f"Precisaria cair {_pc((1 - teto / preco) * 100, 0)}, até {_r(teto)}"
                 + (" (já está na faixa aceitável de 5% a 6%)." if _ok(teto20) and preco <= teto20 else "."))
        med = _medidor(preco, teto, False, _r(preco), f"teto {_r(teto)}")
        dest = f"teto {_r(teto)}"
    else:
        leit, falta, med, dest = "Sem dividendos nos últimos 3 anos: não há preço teto.", None, None, "sem teto"
    d.append(_item(4, "Preço abaixo do teto", est[3], dest, f"preço ≤ {_n(fator, 2)} × dividendo médio de 3 anos",
                   txt4, leit, falta, med))

    # 5. Endividamento
    txt5 = ("Bazin manda eliminar as empresas com endividamento excessivo: em crise, os juros comem o lucro e o "
            "dividendo é o primeiro a ser cortado. O livro não dá um número; o app usa dívida de longo prazo "
            "maior que o patrimônio como alerta.")
    dlp, pl = f.get("dlp", np.nan), f.get("pl", np.nan)
    dlp = float(dlp) if _ok(dlp) else np.nan
    pl = float(pl) if _ok(pl) else np.nan
    if fin:
        pt = f.get("pt", np.nan)
        leit = ("Não se aplica a bancos: dívida é a matéria-prima do negócio."
                + (f" Para referência, o patrimônio é {_pc(pl / (pt + pl) * 100, 1)} do ativo total."
                   if _ok(pt) and _ok(pl) and pl > 0 else ""))
        d.append(_item(5, "Endividamento não excessivo", None, "não se aplica", "não se aplica a bancos", txt5, leit))
    elif _ok(dlp) and _ok(pl) and pl > 0:
        r = dlp / pl
        leit = f"Dívida de longo prazo de {_bi(dlp)} contra patrimônio de {_bi(pl)}: {_n(r, 2)} vez o patrimônio."
        falta = None if est[4] else f"Precisaria reduzir a dívida de longo prazo em {_bi(dlp - pl)}."
        d.append(_item(5, "Endividamento não excessivo", est[4], f"dívida/PL {_n(r, 2)}", "dívida LP ≤ patrimônio",
                       txt5, leit, falta, _medidor(r, 1, False, f"{_n(r, 2)}×", "máx. 1×")))
    else:
        leit = ("Patrimônio negativo: as dívidas superam tudo o que a empresa tem." if _ok(pl) and pl <= 0
                else "Sem dados de dívida ou patrimônio.")
        d.append(_item(5, "Endividamento não excessivo", est[4], "sem dados" if not _ok(pl) else "PL negativo",
                       "dívida LP ≤ patrimônio", txt5, leit))

    # 6. Lucro (e payout)
    txt6 = ("Dividendo sólido só sai de lucro. Se a empresa paga mais do que lucra, está tirando do caixa ou se "
            "endividando, e o dividendo não se sustenta. Bazin também manda vender quando notícias negativas "
            "ameaçam o lucro.")
    lucros = list(f.get("lucros") or [])
    anos_l = list(f.get("anos_lucros") or [])
    partes = []
    if lucros and len(anos_l) == len(lucros):
        partes.append("Lucro líquido: " + ", ".join(f"{a_}: {_bi(v)}" for a_, v in list(zip(anos_l, lucros))[-3:]) + ".")
    unit = ticker.endswith("11")
    payout = soma12 / lpa * 100 if lpa and lpa > 0 and soma12 > 0 and not unit else np.nan
    if unit and soma12 > 0:
        partes.append("O payout não é calculado para units: o lucro por ação das fontes não corresponde à unit "
                      "(que reúne várias ações).")
    if _ok(payout):
        partes.append(f"Os proventos de 12 meses equivalem a {_pc(payout, 0)} do lucro por ação (payout)"
                      + (": paga mais do que lucra, o que não se sustenta." if payout > 100 else
                         ": sobra pouco para reinvestir." if payout > 80 else "."))
    elif lpa is not None and lpa <= 0:
        partes.append("Prejuízo nos últimos 12 meses.")
    leit = " ".join(partes) or "Sem dados de lucro."
    falta = None if est[5] is not False else "Precisaria voltar a dar lucro para o dividendo ser confiável."
    med = _medidor(payout, 100, False, f"payout {_pc(payout, 0)}", "máx. 100%") if _ok(payout) else None
    if med:
        med["cor_propria"] = True          # o payout tem cor própria, independente do critério de lucro
    d.append(_item(6, "Empresa com lucro", est[5], f"payout {_pc(payout, 0)}" if _ok(payout) else
                   ("com lucro" if est[5] else "sem lucro"), "lucro positivo; dividendo menor que o lucro",
                   txt6, leit, falta, med))

    # ================= Resumo =================
    div_ok = [x["status"] for x in d[:3] if x["status"] is not None]
    sol = [x["status"] for x in d[4:] if x["status"] is not None]
    classe = bv["Classificação Bazin"]
    falhas = [_min(x["titulo"]) for x in d if x["status"] is False]

    def lista(xs):
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " e " + xs[-1]

    if classe.startswith("Sem dividendos"):
        diag, tom = ("Não paga dividendos. Para Bazin, ação sem dividendo é como se não existisse: fica fora "
                     "do sistema, por mais barata que pareça."), "ruim"
    elif bv.get("Bazin aprovada"):
        diag, tom = (f"Passa em todos os critérios: Bazin compraria, em cota igual às demais ações da carteira. "
                     f"Margem de {_pc((teto / preco - 1) * 100, 0, True)} até o preço teto de {_r(teto)}."), "bom"
    elif classe.startswith("Abaixo de"):
        diag, tom = (f"O yield ficou abaixo de {_n(dy_min, 0)}% nos dois últimos anos: é o sinal de venda do livro. "
                     "Quem tem a ação deveria trocá-la por outra que pague mais; quem não tem, não compra."), "ruim"
    elif all(div_ok) and not est[3] and all(x is not False for x in sol):
        diag, tom = (f"Boa pagadora de dividendos, mas cara: compraria até {_r(teto)}, "
                     f"{_pc((1 - teto / preco) * 100, 0)} abaixo do preço atual. Vale acompanhar."), "atencao"
    elif "faixa aceitável" in classe:
        diag, tom = (f"Está na faixa aceitável (yield médio entre 5% e {_n(dy_min, 0)}%): não é uma pechincha para Bazin, "
                     f"mas também não é motivo de venda. Falha em {lista(falhas)}."), "atencao"
    elif all(div_ok) and div_ok:
        diag, tom = (f"Paga bem e com regularidade, mas Bazin a elimina por {lista(falhas)}: dividendo alto "
                     "em empresa frágil pode ser cortado na primeira crise."), "ruim"
    else:
        diag, tom = f"Reprovada por Bazin: falha em {lista(falhas)}.", "ruim"

    n_div, n_sol = sum(1 for x in div_ok if x), sum(1 for x in sol if x)
    resumo = {"dividendos": (n_div, len(div_ok)), "solidez": (n_sol, len(sol)), "teto": teto,
              "diagnostico": diag, "tom": tom}

    # ================= Renda: proventos da B3, simulação e venda =================
    hoje_iso = hoje.isoformat()
    a_receber = [i for i in itens_b3 if len(i) > 3 and i[3] and i[3] > hoje_iso and i[0] <= hoje_iso]
    data_com_futura = [i for i in itens_b3 if i[0] > hoje_iso]
    tabela = [{"Data com": _data_br(i[0]), "Tipo": i[2], "Valor": "R$ " + _n(float(i[1]), 4),
               "Pagamento": ((("⏳ " if i[3] > hoje_iso else "") + _data_br(i[3])) if len(i) > 3 and i[3] else "—")}
              for i in sorted(itens_b3, key=lambda x: x[0], reverse=True) if i[0] >= corte]
    renda = []
    if data_com_futura:
        prox = min(data_com_futura, key=lambda x: x[0])
        renda.append(("Ainda dá tempo", _r(sum(float(i[1]) for i in data_com_futura)),
                      f"data com em {_data_br(prox[0])}",
                      f"Provento já anunciado com data com em {_data_br(prox[0])}: quem tiver a ação no fim desse dia "
                      f"recebe {_r(float(prox[1]))} por ação ({prox[2]}), pagos em "
                      f"{_data_br(prox[3]) if len(prox) > 3 and prox[3] else 'data a definir'}."))
    if a_receber:
        renda.append(("A receber", _r(sum(float(i[1]) for i in a_receber)),
                      f"{len(a_receber)} pagamento{'s' if len(a_receber) > 1 else ''} já garantido{'s' if len(a_receber) > 1 else ''}",
                      "Proventos com data com já passada e pagamento futuro: ficam com quem tinha a ação na data com, "
                      "não com quem comprar agora. Próximo pagamento em "
                      + _data_br(min(i[3] for i in a_receber)) + "."))
    if soma12 > 0:
        n_acoes = int(10_000 // preco) if preco > 0 else 0
        renda.append(("R$ 10 mil hoje rendem", _r(n_acoes * soma12) + "/ano",
                      f"{n_acoes} ações · {_r(n_acoes * soma12 / 12)}/mês",
                      f"Se os próximos 12 meses repetirem os últimos ({_r(soma12)} por ação). Pela média de "
                      f"{anos3[0]}–{anos3[-1]} seriam {_r(n_acoes * div_medio)} por ano. Valores brutos, antes de impostos; "
                      "dividendo passado não garante dividendo futuro."))
    if soma12 > 0:
        venda = soma12 / dy_min * 100
        if venda >= preco:
            renda.append(("Bazin começaria a vender acima de", _r(venda),
                          f"{_pc((venda / preco - 1) * 100, 0, True)} do preço atual",
                          f"Acima desse preço, o yield dos últimos 12 meses fica abaixo de {_n(dy_min, 0)}%. Bazin vende "
                          "quando isso se repete em dois períodos seguidos, e não por causa de uma queda de preço."))
        else:
            renda.append(("Yield de 12 meses já abaixo do mínimo", _r(venda), "preço em que voltaria a 6%".replace("6", _n(dy_min, 0)),
                          f"Com os proventos dos últimos 12 meses ({_r(soma12)}), o yield só volta a {_n(dy_min, 0)}% com o "
                          f"preço em {_r(venda)}, {_pc((1 - venda / preco) * 100, 0)} abaixo do atual. Se o próximo período "
                          "também ficar abaixo do mínimo, é o sinal de venda do livro."))
    if div_medio > 0:
        renda.append(("Preço para cada yield", "", "pelo dividendo médio de 3 anos",
                      " · ".join(f"{y}%: {_r(div_medio / y * 100)}" for y in (5, 6, 7, 8, 10))))

    # Série do gráfico: yield por ano com o preço médio de cada ano
    serie = []
    if precos is not None and len(precos):
        for a_ in sorted(set(precos.index.year)):
            p = precos[precos.index.year == a_]
            dv = div_ano.get(int(a_), 0.0)
            if len(p) and p.mean() > 0:
                serie.append((int(a_), dv, float(p.mean()), dv / float(p.mean()) * 100))
    return {"resumo": resumo, "criterios": d, "renda": renda, "tabela": tabela,
            "grafico": {"serie": serie, "anos3": anos3, "dy_min": dy_min, "ano_atual": hoje.year}}
