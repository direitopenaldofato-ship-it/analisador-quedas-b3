"""Lições de Graham (O Investidor Inteligente) e Bazin (Faça Fortuna com Ações), cada uma ligada ao que o app
mostra hoje: quais ações ilustram a lição no momento. Também o checklist dos dois livros para uma ação, as
calculadoras e o teste de fixação."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd


def _br(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _lista(t: pd.DataFrame, col: str | None = None, asc: bool = True, n: int = 6) -> list[str]:
    if col:
        t = t.sort_values(col, ascending=asc)
    return list(t["Ticker"].head(n))


# ------------------------------------------------------------------ "hoje no app" de cada lição
def _sr_mercado(tab, taxa_rf, dy_min):
    dep = tab[tab["Sr. Mercado"].str.startswith("Sr. Mercado deprimido")]
    med = tab["Da máx. 52s %"].median()
    txt = f"As ações analisadas estão, em mediana, {abs(med):.0f}% abaixo da máxima de 52 semanas. "
    if len(dep):
        txt += f"{len(dep)} caíram e têm valor por trás segundo os livros: é o Sr. Mercado oferecendo desconto."
    else:
        txt += "Nenhuma combina queda forte com valor neste momento: o Sr. Mercado não está oferecendo pechinchas."
    return txt, _lista(dep, "Da máx. 52s %")


def _especulacao(tab, taxa_rf, dy_min):
    esp = tab[tab["Classificação de Graham"].str.startswith("Especulação")]
    if not len(esp):
        return "Nenhuma ação analisada está com prejuízo recente: todas passam no primeiro filtro de Graham.", []
    um = len(esp) == 1
    return (f"{len(esp)} {'ação está' if um else 'ações estão'} com prejuízo recente. Para Graham, "
            f"{'comprá-la' if um else 'comprá-las'} é especulação, por mais que "
            f"{'tenha caído' if um else 'tenham caído'}.", _lista(esp, "Da máx. 52s %"))


def _defensivo(tab, taxa_rf, dy_min):
    ap = tab[tab["Classificação de Graham"] == "Defensivo: aprovada"]
    quase = tab[(tab["Critérios defensivos"] >= 5) & (tab["Classificação de Graham"] != "Defensivo: aprovada")]
    txt = f"{len(ap)} passam nos 7 critérios hoje."
    if len(quase):
        txt += f" Outras {len(quase)} cumprem 5 ou 6 e ficam perto."
    return txt, _lista(ap if len(ap) else quase, "Critérios defensivos", False)


def _empreendedor(tab, taxa_rf, dy_min):
    ap = tab[tab["Classificação de Graham"] == "Empreendedor: aprovada"]
    return (f"{len(ap)} aprovada{'s' if len(ap) != 1 else ''} pelos critérios do investidor empreendedor."
            if len(ap) else "Nenhuma passa hoje nos critérios do empreendedor."), _lista(ap, "P/L")


def _netnet(tab, taxa_rf, dy_min):
    nn = tab[tab["Classificação de Graham"].str.startswith("Net-net")]
    return ((f"{len(nn)} net-net encontrada{'s' if len(nn) != 1 else ''}: preço abaixo do capital de giro líquido."
             if len(nn) else "Nenhuma net-net hoje. Elas são raras em mercados que não estão em pânico, e bancos, "
             "seguradoras e concessionárias quase nunca se encaixam."), _lista(nn))


def _margem(tab, taxa_rf, dy_min):
    m = tab[tab["Margem de Graham %"] > 0]
    txt = f"{len(m)} de {len(tab)} estão abaixo do número de Graham."
    if len(m):
        r = m.sort_values("Margem de Graham %", ascending=False).iloc[0]
        txt += (f" A maior margem é de {r['Ticker']}: preço R$ {_br(r['Preço (R$)'], 2)} contra nº de Graham "
                f"R$ {_br(r['Nº de Graham (R$)'], 2)} ({r['Margem de Graham %']:.0f}% de folga).")
    return txt, _lista(m, "Margem de Graham %", False)


def _rend_lucros(tab, taxa_rf, dy_min):
    t = tab[tab["P/L"] > 0].assign(_r=lambda d: 100 / d["P/L"])
    ok = t[t["_r"] >= taxa_rf]
    med = t["_r"].median() if len(t) else np.nan
    if pd.isna(med):
        return "Sem dados de P/L.", []
    txt = (f"Com a renda fixa a {_br(taxa_rf)}%, {len(ok)} ações rendem em lucro pelo menos isso "
           f"(L/P ≥ {_br(taxa_rf)}%). O rendimento mediano dos lucros é {_br(med)}%.")
    return txt, _lista(ok.assign(_o=-ok["_r"]), "_o")


def _diversificacao(tab, taxa_rf, dy_min):
    ap = tab[tab["Aprovada"]]
    setores = ap["Setor"].nunique() if len(ap) else 0
    if len(ap) >= 10:
        txt = f"{len(ap)} ações aprovadas em {setores} setores: dá para montar uma carteira diversificada como Graham pedia."
    elif len(ap):
        txt = (f"Só {len(ap)} aprovada{'s' if len(ap) > 1 else ''} hoje, em {setores} setor{'es' if setores > 1 else ''}: "
               "menos que as 10 de Graham. Compre aos poucos e espere mais oportunidades, em vez de concentrar.")
    else:
        txt = "Nenhuma aprovada hoje: Graham diria para manter a parte defensiva em renda fixa e esperar."
    return txt, _lista(ap)


def _sem_div(tab, taxa_rf, dy_min):
    nd = tab[tab["Classificação Bazin"].str.startswith("Sem dividendos")]
    return ((f"{len(nd)} {'ação não pagou' if len(nd) == 1 else 'ações não pagaram'} dividendos: para Bazin, "
             "“não existem”.") if len(nd) else "Todas as ações analisadas pagam dividendos."), _lista(nd)


def _regra6(tab, taxa_rf, dy_min):
    ok = tab[tab["DY médio 3a %"] >= dy_min]
    med = tab["DY médio 3a %"].median()
    txt = f"{len(ok)} pagaram em média {_br(dy_min, 0)}% ou mais nos últimos 3 anos. Yield mediano: {_br(med)}%."
    if not len(ok):
        txt += " Nenhuma atinge a régua: Bazin mandaria ficar na renda fixa."
    return txt, _lista(ok, "DY médio 3a %", False)


def _teto(tab, taxa_rf, dy_min):
    ok = tab[tab["Margem Bazin %"] > 0]
    txt = f"{len(ok)} estão abaixo do preço teto."
    if len(ok):
        r = ok.sort_values("Margem Bazin %", ascending=False).iloc[0]
        txt += (f" Exemplo: {r['Ticker']} paga R$ {_br(r['Dividendo médio 3a (R$)'], 2)} por ano em média; teto = "
                f"R$ {_br(r['Dividendo médio 3a (R$)'], 2)} ÷ {_br(dy_min, 0)}% = "
                f"R$ {_br(r['Preço teto Bazin (R$)'], 2)}, contra preço de R$ {_br(r['Preço (R$)'], 2)}.")
    return txt, _lista(ok, "Margem Bazin %", False)


def _selecao(tab, taxa_rf, dy_min):
    ap = tab[tab["Bazin aprovada"]]
    return (f"{len(ap)} passa{'m' if len(ap) != 1 else ''} hoje por toda a seleção de Bazin."
            if len(ap) else "Nenhuma passa hoje por toda a seleção de Bazin."), _lista(ap, "Margem Bazin %", False)


def _venda(tab, taxa_rf, dy_min):
    v = tab[tab["Classificação Bazin"].str.startswith("Abaixo")]
    return ((f"{len(v)} {'ação está' if len(v) == 1 else 'ações estão'} com yield abaixo de {dy_min:g}% há dois anos: "
             "Bazin venderia.") if len(v) else f"Nenhuma está abaixo de {dy_min:g}% há dois anos."), _lista(v, "DY 12m %")


def _crash(tab, taxa_rf, dy_min):
    c = tab[(tab["Da máx. 52s %"] <= -20) & (tab["DY 12m %"] >= dy_min)]
    return ((f"{len(c)} caíram 20% ou mais e, com a queda, passaram a pagar {dy_min:g}% ou mais: o crash fez o "
             "trabalho de Bazin.") if len(c) else
            "Nenhuma caiu 20% ou mais a ponto de passar a pagar o yield mínimo."), _lista(c, "Da máx. 52s %")


def _tecno(tab, taxa_rf, dy_min):
    s = tab[tab["RSI 14"] < 30]
    sem_valor = s[~s["Aprovada"]]
    if not len(s):
        return "Nenhuma está “sobrevendida” pelo RSI hoje. Para Bazin, tanto faz: o que decide é o yield.", []
    txt = f"{len(s)} {'está “sobrevendida”' if len(s) == 1 else 'estão “sobrevendidas”'} pelo RSI."
    if True:
        txt += (f" Dessas, {len(sem_valor)} não passam em nenhum dos livros: o gráfico sugere compra, os "
                "fundamentos não.")
    return txt, _lista(s, "RSI 14")


def _juntos(tab, taxa_rf, dy_min):
    gb = tab[tab["Selo"] == "Graham + Bazin"]
    return ((f"{len(gb)} passa{'m' if len(gb) != 1 else ''} nos dois livros ao mesmo tempo (selo Graham + Bazin).")
            if len(gb) else "Nenhuma passa nos dois livros ao mesmo tempo hoje."), _lista(gb, "Margem de Graham %", False)


# ------------------------------------------------------------------ as lições
# livro, emoji, título, capítulo, ideia (curta), explicação, como o app usa, função "hoje"
LICOES = [
    ("Graham", "🎭", "O Sr. Mercado", "cap. 8",
     "O mercado é um sócio de humor instável que todo dia oferece um preço pela sua parte. Você não é obrigado a aceitar.",
     "Quando ele está eufórico, pede caro; quando está deprimido, vende barato. O investidor usa o humor dele a seu "
     "favor: compra nos momentos de pessimismo, vende nos de euforia e, no resto do tempo, ignora as cotações. O "
     "erro é deixar que o preço do dia mude a opinião sobre o valor da empresa.",
     "Termômetro do humor, lista do Sr. Mercado deprimido e o selo de queda com valor por trás.", _sr_mercado),
    ("Graham", "⚖️", "Investimento × especulação", "cap. 1",
     "Investir é o que, após análise cuidadosa, promete segurança do capital e retorno adequado. O resto é especulação.",
     "Graham não condena a especulação, mas pede que ela seja consciente, limitada e separada do dinheiro que se "
     "investe. Comprar só porque caiu, sem olhar lucros e balanço, é especulação, mesmo que dê certo.",
     "Empresas com prejuízo recente são marcadas como “Especulação” e nunca aparecem como promoção.", _especulacao),
    ("Graham", "🛡️", "Os 7 critérios do investidor defensivo", "cap. 14",
     "Quem não quer dedicar tempo à análise deve comprar só empresas grandes, sólidas, lucrativas e a preço razoável.",
     "1) Tamanho adequado. 2) Situação financeira forte (liquidez corrente ≥ 2 e dívida de longo prazo ≤ capital de "
     "giro; concessionárias: dívida ≤ 2× patrimônio; bancos: não se aplica). 3) Lucro em todos os anos. 4) Dividendos "
     "ininterruptos. 5) Lucro crescendo pelo menos 1/3. 6) P/L ≤ 15 sobre o lucro médio de 3 anos. 7) P/VPA ≤ 1,5, ou "
     "P/L × P/VPA ≤ 22,5.",
     "Cada critério aparece com ✓ ou ✗ na análise da ação. Lucros de até 10 anos vêm da CVM.", _defensivo),
    ("Graham", "🧭", "O investidor empreendedor", "cap. 15",
     "Quem estuda mais pode aceitar empresas menores, desde que o preço seja bem baixo.",
     "Critérios mais flexíveis: P/L ≤ 9, liquidez ≥ 1,5, dívida ≤ 110% do capital de giro, nenhum prejuízo recente, "
     "algum dividendo, lucro maior que no início do período e preço até 120% do patrimônio.",
     "Testado junto com o defensivo; a ação aprovada recebe o selo Graham.", _empreendedor),
    ("Graham", "💎", "Net-nets", "cap. 15",
     "Comprar uma empresa por menos que o capital de giro líquido é ganhar o resto do negócio de graça.",
     "Capital de giro líquido = ativo circulante menos todo o passivo. Graham diz que, numa carteira diversificada, "
     "esse foi um dos métodos que deram resultado consistente por décadas.",
     "Calculado com o balanço da CVM; a classificação “Net-net” vem antes de todas as outras.", _netnet),
    ("Graham", "🧱", "Margem de segurança", "cap. 20",
     "A margem de segurança é o conceito central do investimento. Ela sempre depende do preço pago.",
     "Pagar bem abaixo do valor protege contra erros de análise e azar. O número de Graham, √(22,5 × LPA × VPA), é o "
     "preço máximo que os critérios 6 e 7 juntos admitem: abaixo dele há margem.",
     "Nº de Graham e margem em todas as ações; o “Comprar até” do parecer exige uma folga sobre ele.", _margem),
    ("Graham", "📈", "Rendimento dos lucros × renda fixa", "cap. 20",
     "Uma ação só oferece margem se o lucro que ela gera, em relação ao preço, for bem maior que os juros dos títulos.",
     "O rendimento dos lucros é o P/L ao contrário (L/P). Com P/L 8, a empresa lucra 12,5% do preço por ano. Se a renda "
     "fixa paga mais que isso, a ação precisa de um bom motivo para valer a pena.",
     "Comparado com a taxa da renda fixa ajustável no menu lateral.", _rend_lucros),
    ("Graham", "🧺", "Diversificação", "cap. 5 e 20",
     "Entre 10 e 30 ações. A margem dá vantagem em cada compra; a diversificação transforma a vantagem em resultado.",
     "Como numa seguradora: cada apólice pode dar prejuízo, mas a soma de muitas dá lucro. Uma única ação barata "
     "pode quebrar; dez boas compras com margem tendem a compensar as que derem errado.",
     "A carteira sugerida divide o dinheiro entre as aprovadas, por setor.", _diversificacao),
    ("Bazin", "💰", "Dividendos, a única motivação", "Bazin",
     "Para Bazin, ação sem dividendo é como se não existisse.",
     "O que importa é o dinheiro que a empresa entrega ao sócio. O índice central é o cash-yield: dividendo anual "
     "dividido pelo preço. Lucro que não vira dividendo não conta.",
     "Empresas sem dividendos aparecem como “não existe” na classificação de Bazin.", _sem_div),
    ("Bazin", "6️⃣", "A regra dos 6%", "Bazin",
     "Qualquer aplicação precisa render pelo menos 6% ao ano para ser remunerativa.",
     "Se nenhuma ação paga isso, Bazin manda sair da Bolsa e ficar na renda fixa até o mercado oferecer preços "
     "melhores. A régua não depende do humor do mercado.",
     "O yield mínimo é ajustável no menu lateral (padrão 6%).", _regra6),
    ("Bazin", "🎯", "O preço teto", "Bazin",
     "Preço justo é, no máximo, 16,67 vezes o dividendo anual (100 ÷ 6).",
     "Preço teto = dividendo médio ÷ 6%. Pagar mais que isso faz o yield cair abaixo da régua. Entre 16,67 e 20 vezes "
     "o dividendo (yield de 6% a 5%) ainda é aceitável.",
     "Usa o dividendo médio dos 3 últimos anos completos, com proventos da B3.", _teto),
    ("Bazin", "✅", "Como ele selecionava", "Bazin",
     "Pré-qualificação pelo yield, qualificação pela regularidade, compra em cotas iguais.",
     "1) Yield de pelo menos 6%. 2) Os três últimos dividendos com yield de 6% ou mais, pagos com regularidade, sem "
     "dívida excessiva nem dados suspeitos. 3) Compra das aprovadas em cotas iguais de dinheiro.",
     "Cada etapa aparece com ✓ ou ✗ na análise da ação e na aba Dividendos (Bazin).", _selecao),
    ("Bazin", "🚪", "Quando vender", "Bazin",
     "Vender quando o yield fica abaixo de 6% em dois períodos seguidos.",
     "A venda não depende do preço ter subido muito, e sim de a ação ter deixado de remunerar. Também vale vender "
     "diante de notícias que ameacem o lucro.",
     "A lista “Bazin venderia” da aba de dividendos aplica essa regra.", _venda),
    ("Bazin", "🌊", "Crashes necessários", "Bazin",
     "Os crashes são salutares: derrubam as ações até preços remunerativos.",
     "Para quem tem caixa, a queda é a chance de comprar bons pagadores com yield alto. O perigo é ter tudo comprado "
     "e precisar vender no fundo.",
     "Ação que caiu e voltou a pagar 6% ou mais entra na lista do Sr. Mercado deprimido.", _crash),
    ("Bazin", "📉", "Contra a “tecnomania”", "Bazin",
     "Médias móveis, força relativa e gráficos não são base para decisão.",
     "Bazin critica quem decide olhando desenhos de preço em vez da empresa. O preço conta só na hora de calcular o "
     "yield.",
     "RSI e médias móveis aparecem só como contexto; nenhum deles aprova ou reprova ação.", _tecno),
    ("Juntos", "🤝", "Onde os dois se encontram", "Graham + Bazin",
     "Os dois separam investimento de especulação, querem margem, exigem histórico e diversificam.",
     "Graham busca margem no preço em relação a lucro e patrimônio; Bazin, no preço em relação ao dividendo. Graham "
     "pede 20 anos de dividendos; Bazin, três anos seguidos de bom yield. Graham quer 10 a 30 ações; Bazin, cotas "
     "iguais. Uma ação que passa nos dois testes tem dupla proteção.",
     "O selo “Graham + Bazin” marca quem passa nos dois ao mesmo tempo.", _juntos),
]


def hoje(licao, tab, taxa_rf, dy_min):
    try:
        return licao[7](tab, taxa_rf, dy_min)
    except Exception:
        return "", []


# ------------------------------------------------------------------ checklist dos dois livros
def checklist(r: pd.Series, f: dict, taxa_rf: float, dy_min: float) -> list[tuple[str, str, bool | None, str]]:
    """(livro, item, ok, detalhe) para uma linha da tabela e os fundamentos da ação."""
    def br(v, d=2):
        return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    itens = []
    lucros = [x for x in (f.get("lucros") or []) if x is not None and not (isinstance(x, float) and math.isnan(x))]
    itens.append(("Graham", "Lucro em todos os anos", all(x > 0 for x in lucros) if lucros else None,
                  f"{sum(x > 0 for x in lucros)} de {len(lucros)} anos com lucro" if lucros else "sem histórico"))
    pl_, pv = r.get("P/L"), r.get("P/VPA")
    itens.append(("Graham", "P/L até 15", bool(pl_ > 0 and pl_ <= 15) if pd.notna(pl_) else None,
                  f"P/L {br(pl_, 1)}" if pd.notna(pl_) else "sem dado"))
    if pd.notna(pl_) and pd.notna(pv):
        itens.append(("Graham", "P/VPA até 1,5 ou P/L × P/VPA até 22,5",
                      bool(pl_ > 0 and (pv <= 1.5 or pl_ * pv <= 22.5)),
                      f"P/VPA {br(pv)} · produto {br(pl_ * pv, 1)}"))
    mg = r.get("Margem de Graham %")
    itens.append(("Graham", "Preço abaixo do nº de Graham", bool(mg > 0) if pd.notna(mg) else None,
                  f"nº R$ {br(r['Nº de Graham (R$)'])} · margem {br(mg, 0)}%" if pd.notna(mg) else "sem LPA/VPA positivo"))
    if pd.notna(pl_) and pl_ > 0:
        rl = 100 / pl_
        itens.append(("Graham", f"Rendimento dos lucros ≥ renda fixa ({br(taxa_rf, 1)}%)", rl >= taxa_rf,
                      f"L/P {br(rl, 1)}%"))
    anos = f.get("anos_div") or []
    seg = 0
    if anos:
        a_ = sorted(set(int(x) for x in anos))
        seg = 1
        for i in range(len(a_) - 1, 0, -1):
            if a_[i] - a_[i - 1] == 1:
                seg += 1
            else:
                break
    itens.append(("Bazin", "Paga dividendos com regularidade", seg >= 3 if anos else False,
                  f"{seg} anos seguidos" if anos else "sem dividendos"))
    dy3 = r.get("DY médio 3a %")
    itens.append(("Bazin", f"Yield médio de 3 anos ≥ {br(dy_min, 0)}%", bool(dy3 >= dy_min) if pd.notna(dy3) else False,
                  f"{br(dy3, 1)}%" if pd.notna(dy3) else "sem dividendos"))
    mb = r.get("Margem Bazin %")
    itens.append(("Bazin", "Preço abaixo do preço teto", bool(mb > 0) if pd.notna(mb) else False,
                  f"teto R$ {br(r['Preço teto Bazin (R$)'])}" if pd.notna(r.get("Preço teto Bazin (R$)")) else "sem teto"))
    return itens


# ------------------------------------------------------------------ calculadoras
def numero_graham(lpa: float, vpa: float) -> float:
    return math.sqrt(22.5 * lpa * vpa) if lpa > 0 and vpa > 0 else float("nan")


def preco_teto(dividendo: float, yield_min: float) -> float:
    return dividendo / (yield_min / 100) if dividendo > 0 and yield_min > 0 else float("nan")


# ------------------------------------------------------------------ teste
QUIZ = [
    ("O Sr. Mercado oferece um preço 30% abaixo do que a empresa vale. O que Graham faria?",
     ["Venderia, porque o mercado sabe mais", "Compraria, aproveitando o pessimismo", "Esperaria o preço voltar a subir"],
     1, "Para Graham o preço do dia é uma oferta, não uma verdade. Quando está bem abaixo do valor, é oportunidade."),
    ("Uma ação caiu 60%, mas a empresa teve prejuízo nos dois últimos anos. Pelos livros, comprá-la é…",
     ["Investimento, porque está barata", "Especulação", "Investimento, se o RSI estiver abaixo de 30"],
     1, "Sem lucro não há segurança do capital. A queda sozinha não transforma especulação em investimento."),
    ("Qual é o número de Graham de uma ação com LPA de R$ 2 e VPA de R$ 10?",
     ["R$ 21,21", "R$ 30,00", "R$ 45,00"],
     0, "√(22,5 × 2 × 10) = √450 ≈ 21,21. Acima disso, P/L × P/VPA passa de 22,5."),
    ("Uma empresa paga R$ 1,20 de dividendo por ano. Qual é o preço teto de Bazin (yield de 6%)?",
     ["R$ 12,00", "R$ 20,00", "R$ 7,20"],
     1, "1,20 ÷ 0,06 = 20. Pagando até R$ 20, o yield fica em 6% ou mais."),
    ("Quando Bazin vendia uma ação?",
     ["Quando subia 50%", "Quando o yield ficava abaixo de 6% em dois períodos seguidos",
      "Quando cruzava a média móvel de 200 dias"],
     1, "A venda depende de a ação deixar de remunerar, não do quanto subiu nem de sinais gráficos."),
    ("Quantas ações Graham recomenda ter na carteira?",
     ["Uma ou duas, as melhores", "Entre 10 e 30", "Mais de 100"],
     1, "A margem de segurança dá vantagem em cada compra; a diversificação garante que a vantagem apareça no total."),
    ("A renda fixa paga 14%. Uma ação tem P/L 10. O rendimento dos lucros dela é…",
     ["10%, menor que a renda fixa", "14%, igual à renda fixa", "1,4%"],
     0, "L/P = 1 ÷ 10 = 10%. Graham queria L/P pelo menos igual aos juros de bons títulos."),
    ("O que Bazin pensava dos crashes?",
     ["Que eram o fim da Bolsa", "Que eram salutares, porque levam as ações a preços remunerativos",
      "Que deviam ser evitados com stop loss"],
     1, "Para quem tem caixa, o crash é quando os bons pagadores passam a render 6% ou mais."),
    ("O que é um net-net, para Graham?",
     ["Ação que vale menos que o capital de giro líquido (ativo circulante menos todo o passivo)",
      "Ação que paga mais de 10% de dividendos", "Ação que caiu 50% em um ano"],
     0, "Comprar abaixo do capital de giro líquido é levar o resto da empresa (fábricas, marcas) de graça."),
    ("Uma ação tem P/L 12 e P/VPA 2. Ela passa no critério 7 do investidor defensivo?",
     ["Sim, porque P/L × P/VPA = 24", "Não, porque P/L × P/VPA = 24, acima de 22,5", "Sim, porque o P/L está abaixo de 15"],
     1, "O critério aceita P/VPA acima de 1,5 só se o produto P/L × P/VPA ficar em até 22,5. 12 × 2 = 24."),
    ("Bazin tem 10 empresas aprovadas e R$ 50 mil. Como ele dividiria o dinheiro?",
     ["Tudo na de maior yield", "R$ 5 mil em cada, em cotas iguais", "Mais dinheiro nas que caíram mais"],
     1, "Cotas iguais: se uma falir, a perda é de 10% do capital, nunca de 100%."),
    ("Para Graham, a margem de segurança depende principalmente…",
     ["Do preço pago", "Do tamanho da empresa", "Do gráfico das últimas semanas"],
     0, "A mesma empresa pode ser ótimo investimento a um preço e péssimo a outro. A margem nasce do preço."),
    ("O yield de uma ação caiu para 4% porque o preço subiu muito, mas a empresa vai bem. Pela regra de Bazin…",
     ["Ele mantém para sempre", "Se o yield ficar abaixo de 6% por dois períodos seguidos, ele vende",
      "Ele compra mais, porque subiu"],
     1, "Mesmo uma boa empresa deixa de remunerar quando fica cara. O dinheiro rende mais em outra pagadora."),
    ("Graham diz que o investidor defensivo deve exigir lucro em quantos anos seguidos?",
     ["Nos últimos 2 anos", "Em todos os últimos 10 anos", "Só no último trimestre"],
     1, "Lucro em todos os anos de um período longo mostra que a empresa aguenta crises."),
    ("Uma ação pagou dividendo bem alto num único ano por uma venda de ativo. Bazin a aprovaria só por isso?",
     ["Sim, o yield do ano passou de 6%", "Não: ele pede três anos seguidos de bom yield, com regularidade",
      "Sim, se o preço estiver subindo"],
     1, "Um dividendo extraordinário não se repete. Bazin olha a regularidade dos três últimos anos."),
    ("O que Graham pensa sobre olhar a cotação todo dia?",
     ["É essencial para decidir", "O investidor pode ignorar o preço do dia, salvo quando ele oferece uma pechincha",
      "Deve vender sempre que cair 10%"],
     1, "O preço do dia é a oferta do Sr. Mercado. Só interessa quando é muito vantajosa para você."),
]

GLOSSARIO = {
    "LPA": "Lucro por ação: lucro do ano dividido pelo número de ações.",
    "VPA": "Valor patrimonial por ação: patrimônio líquido dividido pelo número de ações.",
    "P/L": "Preço ÷ LPA. Quantos anos de lucro atual o preço representa.",
    "P/VPA": "Preço ÷ VPA. Acima de 1, paga-se mais que o patrimônio contábil.",
    "L/P (rendimento dos lucros)": "O P/L ao contrário, em %. Comparável com os juros da renda fixa.",
    "Número de Graham": "√(22,5 × LPA × VPA). Preço máximo que os critérios 6 e 7 de Graham admitem juntos.",
    "Margem de segurança": "Distância entre o valor estimado e o preço pago. Quanto maior, mais proteção contra erros.",
    "Capital de giro líquido": "Ativo circulante menos todo o passivo. Base das net-nets.",
    "Liquidez corrente": "Ativo circulante ÷ passivo circulante. Graham queria pelo menos 2.",
    "DY (dividend yield)": "Dividendos dos últimos 12 meses ÷ preço. O cash-yield de Bazin.",
    "Preço teto": "Dividendo médio ÷ yield mínimo (6%). O máximo que Bazin pagaria.",
    "Payout": "Parcela do lucro distribuída como dividendo.",
    "Data com": "Último dia para comprar a ação e ter direito ao provento anunciado.",
    "JCP": "Juros sobre capital próprio: provento parecido com o dividendo, com imposto retido na fonte.",
    "RSI": "Índice de força relativa (0 a 100). Abaixo de 30 indica queda forte recente. Só contexto.",
    "MM200": "Média do preço dos últimos 200 pregões. Abaixo dela, a tendência de longo prazo é de queda.",
    "Net-net": "Ação negociada abaixo do capital de giro líquido por ação.",
}
