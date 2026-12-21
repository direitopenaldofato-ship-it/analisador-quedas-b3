"""Analisador de Quedas B3 — rode com:  streamlit run app.py"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import analise as a
import graham as g

st.set_page_config(page_title="Quedas B3", page_icon="📉", layout="wide",
                   initial_sidebar_state="auto")

# Detecta celular pelo navegador (iPhone, Android) para simplificar o layout.
try:
    _ua = st.context.headers.get("User-Agent", "")
except Exception:
    _ua = ""
CELULAR = any(k in _ua for k in ("iPhone", "iPad", "Android", "Mobile"))

st.markdown("""<style>
@media (max-width: 640px){
  .block-container{padding:1rem .6rem 3rem}
  h1{font-size:1.6rem!important}
}
.cg{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:.4rem 0 1rem}
.cd{border:1px solid rgba(128,128,128,.25);border-radius:10px;padding:10px 12px}
.cr{font-size:.85rem;opacity:.75}.cv{font-size:1.45rem;font-weight:600;line-height:1.25}.cx{font-size:.85rem}
@media (max-width:640px){.cg{grid-template-columns:1fr 1fr}.cv{font-size:1.25rem}}
</style>""", unsafe_allow_html=True)


def cartoes(itens):
    """Grade de indicadores: 2 por linha no celular, todos numa linha no computador.
    itens = [(rótulo, valor, detalhe, cor_do_detalhe)]"""
    from html import escape as e
    cor = {"verde": "#1f8a4c", "vermelho": "#c23b3b", None: "#6b7280"}
    html = "".join(
        f'<div class="cd"><div class="cr">{e(r)}</div><div class="cv">{e(v)}</div>'
        + (f'<div class="cx" style="color:{cor[c]}">{e(d)}</div>' if d else "") + "</div>"
        for r, v, d, c in itens)
    st.markdown(f'<div class="cg">{html}</div>', unsafe_allow_html=True)


def sinal(x):
    return "verde" if x >= 0 else "vermelho"


def mostrar(fig, altura_pc, altura_cel=None):
    """Plota com altura adequada e sem capturar o toque (deixa a página rolar no celular)."""
    fig.update_layout(height=(altura_cel or altura_pc) if CELULAR else altura_pc)
    if CELULAR:
        tem_eixo = bool(fig.layout.xaxis.title.text)
        fig.update_layout(dragmode=False, legend=dict(orientation="h", y=-0.35 if tem_eixo else -0.12))
    st.plotly_chart(fig, width="stretch",
                    config={"displayModeBar": not CELULAR, "scrollZoom": False, "displaylogo": False})


@st.cache_data(ttl=900, show_spinner="Baixando cotações da B3…")
def carregar(tickers: tuple[str, ...]):
    dados = a.baixar(list(tickers), "2y")
    return dados, a.tabela(dados)


@st.cache_data(ttl=86400, show_spinner="Lendo balanços e dividendos (uma vez por dia)…")
def fundamentos(tickers: tuple[str, ...]):
    return g.baixar_fundamentos(list(tickers))


# ---------------- Barra lateral ----------------
st.sidebar.header("Universo de ações")
CELULAR = st.sidebar.toggle("Visão compacta (celular)", value=CELULAR)
setores = st.sidebar.multiselect("Setores", list(a.SETORES), default=list(a.SETORES))
extras = st.sidebar.text_input("Tickers extras (separados por vírgula)", placeholder="ex.: CASH3, LWSA3")
universo = [t for s in setores for t in a.SETORES[s]]
universo += [t.strip().upper() for t in extras.split(",") if t.strip()]
universo = tuple(dict.fromkeys(universo))

st.sidebar.header("Critérios de Graham")
taxa_rf = st.sidebar.number_input(
    "Taxa da renda fixa de referência (% a.a.)", 0.0, 30.0, 12.0, 0.25,
    help="Graham compara o rendimento dos lucros (L/P) com os juros de títulos de boa qualidade (cap. 14 e 20). "
         "Use a taxa atual de um título prefixado do Tesouro.")
receita_min = st.sidebar.number_input(
    "Receita mínima para 'tamanho adequado' (R$ bi)", 0.0, 100.0, 4.0, 0.5,
    help="Graham pedia US$ 100 milhões de vendas em 1972, cerca de R$ 4 bilhões hoje.") * 1e9
so_graham = st.sidebar.checkbox("Só aprovadas por Graham")

st.sidebar.header("Filtros de queda")
horizonte = st.sidebar.selectbox("Ordenar por", ["Pontuação de queda", "Dia %", "5 dias %", "1 mês %",
                                                 "3 meses %", "6 meses %", "12 meses %", "Da máx. 52s %"])
queda_min = st.sidebar.slider("Queda mínima no horizonte escolhido (%)", 0, 60, 0,
                              help="Ignorado quando a ordenação é pela pontuação.")
so_sobrevendidas = st.sidebar.checkbox("Só sobrevendidas (RSI < 30)")
so_abaixo_mm200 = st.sidebar.checkbox("Só abaixo da MM200")
if st.sidebar.button("Atualizar dados agora"):
    st.cache_data.clear()

st.title("📉 Quedas na B3 · Graham" if CELULAR else "📉 Quedas na B3 à luz de Benjamin Graham")
st.caption("“Compre do Sr. Mercado quando ele está deprimido, mas só com margem de segurança.” "
           "Baseado em *O Investidor Inteligente*. Yahoo Finance, ~15 min de atraso. Não é recomendação.")

if not universo:
    st.info("Escolha ao menos um setor ou digite tickers.")
    st.stop()

dados, tab = carregar(universo)
if tab.empty:
    st.error("Não foi possível baixar dados. Verifique a conexão com a internet.")
    st.stop()

# ---------------- Graham ----------------
fund = fundamentos(tuple(sorted(dados)))
aval = {}
for _, r in tab.iterrows():
    aval[r["Ticker"]] = g.avaliar(fund.get(r["Ticker"], {}), r["Preço (R$)"], r["Setor"], taxa_rf, receita_min)
gcols = ["Nº de Graham (R$)", "Margem de Graham %", "P/L", "P/L médio 3a", "P/VPA", "Rendimento dos lucros %",
         "Prêmio sobre renda fixa %", "Liquidez corrente", "Capital de giro líq./ação (R$)",
         "Anos seguidos de dividendos", "Critérios defensivos", "Classificação de Graham"]
for c in gcols:
    tab[c] = tab["Ticker"].map(lambda t: aval[t][c])
tab["Sr. Mercado"] = [g.leitura_sr_mercado(r["Da máx. 52s %"], r["Pontuação de queda"],
                                           r["Classificação de Graham"], r["Margem de Graham %"])
                      for _, r in tab.iterrows()]
tab["Aprovada"] = tab["Classificação de Graham"].isin(g.APROVADAS)
tab["Graham"] = tab["Classificação de Graham"].map(g.CURTO)

faltando = sorted(set(universo) - set(dados))
if faltando:
    st.sidebar.caption("Sem dados para: " + ", ".join(faltando))

# ---------------- Panorama ----------------
try:
    import yfinance as yf
    ib = yf.Ticker("^BVSP").history(period="1y")["Close"]
    ib_dia = (ib.iloc[-1] / ib.iloc[-2] - 1) * 100
    ib_mes = (ib.iloc[-1] / ib.iloc[-22] - 1) * 100
except Exception:
    ib = None

ok_ib = ib is not None and len(ib) > 22
cartoes([
    ("Ibovespa", f"{ib.iloc[-1]:,.0f}".replace(",", ".") if ok_ib else "—",
     f"{ib_dia:+.2f}% no dia · {ib_mes:+.1f}% no mês" if ok_ib else "", sinal(ib_dia) if ok_ib else None),
    ("Em queda hoje", f"{(tab['Dia %'] < 0).sum()} de {len(tab)}", "", None),
    ("Abaixo da MM200", f"{(tab['vs MM200 %'] < 0).sum()}", "", None),
    ("Sobrevendidas (RSI<30)", f"{(tab['RSI 14'] < 30).sum()}", "", None),
    ("−20% ou mais da máx.", f"{(tab['Da máx. 52s %'] <= -20).sum()}", "52 semanas", None),
])

# ---------------- Filtragem ----------------
f = tab.copy()
if horizonte != "Pontuação de queda":
    f = f[f[horizonte] <= -queda_min].sort_values(horizonte)
if so_sobrevendidas:
    f = f[f["RSI 14"] < 30]
if so_abaixo_mm200:
    f = f[f["vs MM200 %"] < 0]
if so_graham:
    f = f[f["Aprovada"]]

aba_graham, aba_rank, aba_setor, aba_detalhe, aba_licoes = st.tabs(
    ["Sr. Mercado × valor", "Ranking de quedas", "Quedas por setor", "Análise individual", "Lições de Graham"])

CORES = {"Net-net (abaixo do capital de giro)": "#0b7a4b", "Defensivo: aprovada": "#1f8a4c",
         "Empreendedor: aprovada": "#59b36b", "Abaixo do nº de Graham, mas reprovada": "#e0a100",
         "Sem margem de segurança": "#9aa4b2", "Especulação: sem lucro": "#c23b3b",
         "Dados inconsistentes no Yahoo": "#d0d4da"}

with aba_graham:
    caiu = (tab["Da máx. 52s %"] <= -20) | (tab["Pontuação de queda"] >= 50)
    aprov = tab[tab["Aprovada"]]
    cartoes([
        ("Aprovadas por Graham", f"{len(aprov)} de {len(tab)}", "defensivo, empreendedor ou net-net", None),
        ("Caíram e têm valor", f"{(caiu & tab['Aprovada']).sum()}", "Sr. Mercado deprimido", "verde"),
        ("Caíram sem lucro", f"{(caiu & tab['Classificação de Graham'].str.startswith('Especulação')).sum()}",
         "especulação: evitar", "vermelho"),
        ("Aprovadas no critério defensivo", f"{(tab['Classificação de Graham'] == 'Defensivo: aprovada').sum()}",
         "os 7 critérios do cap. 14", None),
    ])
    # ---- Lista: Sr. Mercado deprimido ----
    dep = tab[tab["Sr. Mercado"].str.startswith("Sr. Mercado deprimido")].sort_values(
        "Margem de Graham %", ascending=False)
    st.subheader(f"Sr. Mercado deprimido: {len(dep)} ações")
    st.caption("Caíram forte (20% ou mais desde a máxima, ou pontuação de queda ≥ 50) **e** passam nos critérios "
               "de Graham. São candidatas a estudo, não ordens de compra.")
    if dep.empty:
        st.info("Nenhuma ação atende às duas condições hoje. Para Graham, às vezes o certo é esperar.")
    else:
        from html import escape as esc
        def item(r):
            dados_ = [("Preço", f"R$ {r['Preço (R$)']:.2f}"), ("Da máxima", f"{r['Da máx. 52s %']:.0f}%"),
                      ("Nº de Graham", f"R$ {r['Nº de Graham (R$)']:.2f}"),
                      ("Margem", f"{r['Margem de Graham %']:+.0f}%"), ("P/L", f"{r['P/L']:.1f}"),
                      ("P/VPA", f"{r['P/VPA']:.2f}"), ("L/P", f"{r['Rendimento dos lucros %']:.1f}%"),
                      ("Dividendos", f"{r['Anos seguidos de dividendos']} anos")]
            cel = "".join(f'<div><span class="cr">{esc(k)}</span><br><b>{esc(v)}</b></div>' for k, v in dados_)
            return (f'<div class="cd dp"><div class="dh"><b>{esc(r["Ticker"])}</b>'
                    f'<span class="cr">{esc(r["Setor"])} · {esc(r["Graham"])} · '
                    f'{int(r["Critérios defensivos"])} de 7 critérios defensivos</span></div>'
                    f'<div class="dg">{cel}</div></div>')
        st.markdown('<style>.dp{margin-bottom:10px}.dh{display:flex;flex-wrap:wrap;gap:4px 12px;'
                    'align-items:baseline;margin-bottom:6px}.dh b{font-size:1.25rem;color:#1f8a4c}'
                    '.dg{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:6px 10px}'
                    '@media(max-width:640px){.dg{grid-template-columns:repeat(4,minmax(0,1fr))}}</style>'
                    + "".join(item(r) for _, r in dep.iterrows()), unsafe_allow_html=True)
        exp = dep[["Ticker", "Setor", "Preço (R$)", "Da máx. 52s %", "Nº de Graham (R$)", "Margem de Graham %",
                   "P/L", "P/L médio 3a", "P/VPA", "Rendimento dos lucros %", "Anos seguidos de dividendos",
                   "Critérios defensivos", "Classificação de Graham", "Data"]]
        st.download_button("Baixar lista (CSV)", exp.round(2).to_csv(index=False, sep=";", decimal=",")
                           .encode("utf-8-sig"), "sr_mercado_deprimido.csv", "text/csv")
    st.divider()

    st.markdown(
        "Para Graham, a queda de uma ação **não é sinal de venda nem de compra**. Ela só importa quando abre uma "
        "**margem de segurança**: preço bem abaixo do valor que os lucros e o patrimônio da empresa sustentam. "
        "Ações que caíram muito e ainda passam nos critérios ficam no canto superior esquerdo do gráfico.")

    m = tab.dropna(subset=["Margem de Graham %"]).copy()
    m["y"] = m["Margem de Graham %"].clip(-100, 300)
    fig = go.Figure()
    for classe, cor in CORES.items():
        d = m[m["Classificação de Graham"] == classe]
        if len(d):
            fig.add_trace(go.Scatter(
                x=d["Da máx. 52s %"], y=d["y"], mode="markers" if CELULAR else "markers+text",
                text=d["Ticker"], hovertext=d["Ticker"] + " · " + d["Sr. Mercado"], hoverinfo="text+x+y",
                textposition="top center", textfont_size=9, name=classe, marker=dict(size=10, color=cor)))
    fig.add_hline(y=0, line_dash="dot", annotation_text="preço = nº de Graham")
    fig.add_vline(x=-20, line_dash="dot")
    fig.add_annotation(x=m["Da máx. 52s %"].min(), y=290, xanchor="left", showarrow=False,
                       text="Caiu muito e tem margem", font=dict(color="#1f8a4c"))
    fig.update_layout(xaxis_title="Queda desde a máxima de 52 semanas (%)",
                      yaxis_title="Margem de Graham (%, limitada a 300)", margin=dict(l=10, r=10, t=10, b=10),
                      legend=dict(orientation="h", y=-0.2))
    mostrar(fig, 560, 460)
    st.caption("Sem lucro positivo não há número de Graham: essas ações não aparecem no gráfico.")

    st.subheader("Oportunidades, pela ótica de Graham")
    ordem = {c: i for i, c in enumerate(CORES)}
    lista = f.assign(_o=f["Classificação de Graham"].map(ordem)).sort_values(["_o", "Margem de Graham %"],
                                                                                ascending=[True, False])
    gc = (["Ticker", "Da máx. 52s %", "Margem de Graham %", "Graham"] if CELULAR else
          ["Ticker", "Setor", "Preço (R$)", "Da máx. 52s %", "Nº de Graham (R$)", "Margem de Graham %",
           "P/L médio 3a", "P/VPA", "Rendimento dos lucros %", "Prêmio sobre renda fixa %",
           "Anos seguidos de dividendos", "Critérios defensivos", "Classificação de Graham", "Sr. Mercado"])
    st.dataframe(lista[gc], hide_index=True, width="stretch", height=480,
                 column_config={
                     "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                     "Nº de Graham (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                     "Da máx. 52s %": st.column_config.NumberColumn("Da máx." if CELULAR else "Da máx. 52s",
                                                                    format="%.0f%%"),
                     "Margem de Graham %": st.column_config.NumberColumn("Margem" if CELULAR else "Margem de Graham",
                                                                         format="%+.0f%%"),
                     "P/L médio 3a": st.column_config.NumberColumn(format="%.1f"),
                     "P/VPA": st.column_config.NumberColumn(format="%.2f"),
                     "Rendimento dos lucros %": st.column_config.NumberColumn("L/P", format="%.1f%%"),
                     "Prêmio sobre renda fixa %": st.column_config.NumberColumn(
                         "L/P − renda fixa", format="%+.1f p.p."),
                     "Anos seguidos de dividendos": st.column_config.NumberColumn("Anos de dividendos"),
                     "Critérios defensivos": st.column_config.NumberColumn("Critérios defensivos",
                                                                         format="%d de 7"),
                 })
    n = len(aprov)
    setores_ap = aprov["Setor"].nunique()
    if n < 10:
        st.info(f"**Diversificação (cap. 5 e 20):** Graham pede de 10 a 30 ações. Hoje só {n} passam nos "
                f"critérios, de {setores_ap} setores. A margem de segurança funciona como um seguro: só é "
                "confiável numa carteira diversificada.")
    else:
        st.success(f"**Diversificação:** {n} ações aprovadas, de {setores_ap} setores. Graham recomenda "
                   "de 10 a 30 ações (cap. 5).")

with aba_rank:
    st.subheader(f"{len(f)} ações · por {horizonte.lower()}")
    top = f.head(10 if CELULAR else 20)
    col_barra = horizonte if horizonte != "Pontuação de queda" else "1 mês %"
    fig = go.Figure(go.Bar(x=top[col_barra], y=top["Ticker"], orientation="h",
                           marker_color=["#d64545" if x < 0 else "#2e9e5b" for x in top[col_barra]],
                           text=[f"{x:+.1f}%" for x in top[col_barra]], textposition="auto"))
    fig.update_layout(yaxis_autorange="reversed", margin=dict(l=10, r=10, t=30, b=10),
                      title=f"Top {len(top)} — variação {col_barra}")
    mostrar(fig, max(300, 26 * len(top)), 380)

    cols = ["Ticker", "Setor", "Preço (R$)", "Dia %", "5 dias %", "1 mês %", "3 meses %", "12 meses %",
            "Da máx. 52s %", "RSI 14", "vs MM200 %", "Volume x média", "Pontuação de queda", "Sinais"]
    if CELULAR:
        cols = ["Ticker", "Dia %", "1 mês %", "Da máx. 52s %", "Pontuação de queda"]
    pct = {k: st.column_config.NumberColumn(format="%.2f%%") for k in cols if k.endswith("%")}
    st.dataframe(
        f[cols], hide_index=True, width="stretch", height=420 if CELULAR else 520,
        column_config={**pct,
                       "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                       "RSI 14": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
                       "Volume x média": st.column_config.NumberColumn(format="%.1fx"),
                       "Pontuação de queda": st.column_config.ProgressColumn(min_value=0, max_value=100,
                                                                             format="%.0f")})
    st.download_button("Baixar tabela (CSV)", f.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       "quedas_b3.csv", "text/csv")

with aba_setor:
    st.subheader("Variação média por setor")
    hz = st.radio("Horizonte", ["Dia %", "5 dias %", "1 mês %", "3 meses %", "12 meses %", "Da máx. 52s %"],
                  horizontal=True, index=2)
    g = tab.groupby("Setor")[hz].mean().sort_values()
    fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h",
                           marker_color=["#d64545" if x < 0 else "#2e9e5b" for x in g.values],
                           text=[f"{x:+.1f}%" for x in g.values], textposition="auto"))
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10))
    mostrar(fig, 40 * len(g) + 80, 32 * len(g) + 60)

    st.subheader("Mapa: queda desde a máxima × momento (RSI)")
    fig = go.Figure(go.Scatter(x=tab["Da máx. 52s %"], y=tab["RSI 14"], mode="markers+text",
                               text=None if CELULAR else tab["Ticker"], hovertext=tab["Ticker"],
                               textposition="top center", textfont_size=9,
                               marker=dict(size=9, color=tab["1 mês %"], colorscale="RdYlGn", cmid=0,
                                           showscale=not CELULAR, colorbar_title="1 mês %")))
    fig.add_hline(y=30, line_dash="dot", annotation_text="RSI 30 (sobrevenda)")
    fig.add_vline(x=-20, line_dash="dot", annotation_text="−20% da máx.")
    fig.update_layout(xaxis_title="Distância da máx. 52s (%)", yaxis_title="RSI 14",
                      margin=dict(l=10, r=10, t=10, b=10))
    mostrar(fig, 560, 420)

with aba_detalhe:
    opcoes = list(f["Ticker"]) or list(tab["Ticker"])
    tk = st.selectbox("Ação", opcoes)
    df = dados[tk]
    l = tab.set_index("Ticker").loc[tk]

    cartoes([
        ("Preço", f"R$ {l['Preço (R$)']:.2f}", f"{l['Dia %']:+.2f}% no dia", sinal(l["Dia %"])),
        ("1 mês", f"{l['1 mês %']:+.1f}%", f"12 meses {l['12 meses %']:+.1f}%", None),
        ("Da máxima 52s", f"{l['Da máx. 52s %']:+.1f}%", f"máx. R$ {l['Máx. 52s (R$)']:.2f}", None),
        ("RSI 14", f"{l['RSI 14']:.0f}", "sobrevendida" if l["RSI 14"] < 30 else "", "vermelho"),
        ("Alta p/ voltar à máx.", f"+{a.recuperacao_necessaria(l['Da máx. 52s %']):.1f}%", "", None),
    ])

    if l["Sinais"]:
        st.warning("Sinais técnicos: " + l["Sinais"])

    # ---- Graham ----
    av = aval[tk]
    st.subheader(f"Graham: {l['Classificação de Graham']}")
    st.markdown(f"**Leitura do Sr. Mercado:** {l['Sr. Mercado']}")
    fmt = lambda v, p="R$ ", d=2: "—" if pd.isna(v) else f"{p}{v:.{d}f}"
    cartoes([
        ("Nº de Graham", fmt(av["Nº de Graham (R$)"]), "√(22,5 × LPA × VPA)", None),
        ("Margem de Graham", "—" if pd.isna(av["Margem de Graham %"]) else f"{av['Margem de Graham %']:+.0f}%",
         "acima de 0: preço abaixo do valor", sinal(av["Margem de Graham %"]) if pd.notna(av["Margem de Graham %"]) else None),
        ("Rendimento dos lucros", "—" if pd.isna(av["Rendimento dos lucros %"]) else f"{av['Rendimento dos lucros %']:.1f}%",
         f"renda fixa {taxa_rf:.1f}%", sinal(av["Prêmio sobre renda fixa %"]) if pd.notna(av["Prêmio sobre renda fixa %"]) else None),
        ("Capital de giro líq./ação", fmt(av["Capital de giro líq./ação (R$)"]),
         "net-net se o preço estiver abaixo", None),
    ])
    marca = {True: "✅", False: "❌", None: "➖"}
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**Investidor defensivo (cap. 14): {av['Critérios defensivos']} de 7**")
        st.markdown("\n".join(f"- {marca[v]} **{n}**: {t}" for n, v, t in av["_defensivo"]))
    with c2:
        st.markdown("**Investidor empreendedor (cap. 15)**")
        st.markdown("\n".join(f"- {marca[v]} **{n}**: {t}" for n, v, t in av["_empreendedor"]))
    st.caption("➖ = sem dados ou não se aplica. O Yahoo fornece só ~4 anos de balanços; Graham pedia 10 anos "
               "de lucros e 20 de dividendos (contados aqui desde 2005, quando há histórico).")

    janela = st.radio("Período do gráfico", ["3M", "6M", "1A", "2A"], horizontal=True, index=0 if CELULAR else 2)
    n = {"3M": 63, "6M": 126, "1A": 252, "2A": 504}[janela]
    full = df.copy()
    full["MM50"] = full["Close"].rolling(50).mean()
    full["MM200"] = full["Close"].rolling(200).mean()
    full["RSI"] = a.rsi(full["Close"])
    full["Topo"] = full["Close"].cummax()
    full["Drawdown"] = (full["Close"] / full["Topo"] - 1) * 100
    d = full.iloc[-n:]

    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.6, 0.2, 0.2], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"],
                                 name=tk, increasing_line_color="#2e9e5b", decreasing_line_color="#d64545"),
                  1, 1)
    fig.add_trace(go.Scatter(x=d.index, y=d["MM50"], name="MM50", line=dict(width=1.3, color="#e0a100")), 1, 1)
    fig.add_trace(go.Scatter(x=d.index, y=d["MM200"], name="MM200", line=dict(width=1.3, color="#3b6fd6")), 1, 1)
    fig.add_trace(go.Bar(x=d.index, y=d["Volume"], name="Volume", marker_color="#9aa4b2"), 2, 1)
    fig.add_trace(go.Scatter(x=d.index, y=d["RSI"], name="RSI", line=dict(color="#7d4cc2")), 3, 1)
    ng = av["Nº de Graham (R$)"]
    if pd.notna(ng) and d["Low"].min() * 0.5 < ng < d["High"].max() * 1.5:
        fig.add_hline(y=ng, line_dash="dash", line_color="#1f8a4c", row=1, col=1,
                      annotation_text=f"Nº de Graham R$ {ng:.2f}", annotation_position="top left")
    fig.add_hrect(y0=0, y1=30, fillcolor="#d64545", opacity=0.08, line_width=0, row=3, col=1)
    fig.add_hrect(y0=70, y1=100, fillcolor="#2e9e5b", opacity=0.08, line_width=0, row=3, col=1)
    fig.update_layout(xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=10, b=10),
                      legend=dict(orientation="h", y=1.02))
    fig.update_yaxes(range=[0, 100], row=3, col=1)
    mostrar(fig, 720, 560)

    st.subheader("Drawdown (queda a partir do topo anterior)")
    fig = go.Figure(go.Scatter(x=d.index, y=d["Drawdown"], fill="tozeroy", line_color="#d64545"))
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), yaxis_ticksuffix="%")
    mostrar(fig, 260, 220)

    st.subheader("Maiores quedas diárias no período")
    ret = (d["Close"].pct_change() * 100).dropna().nsmallest(10)
    st.dataframe(pd.DataFrame({"Data": ret.index.date, "Variação %": ret.round(2).values,
                               "Volume x média 20d": (d["Volume"] / d["Volume"].rolling(20).mean())
                               .reindex(ret.index).round(1).values}),
                 hide_index=True, width="stretch")

with aba_licoes:
    st.markdown("""
#### O que o app faz com as ideias do livro

**O Sr. Mercado (cap. 8).** Todo dia um sócio maníaco-depressivo oferece um preço pela sua parte no negócio.
Você não é obrigado a aceitar: pode comprar dele quando o preço é ridiculamente baixo, vender quando é alto
e, no resto do tempo, ignorá-lo. A aba *Sr. Mercado × valor* mostra justamente isso: a queda só vira
oportunidade quando há valor por trás.

**Investimento × especulação (cap. 1).** Investir é o que, após análise, promete segurança do principal e
retorno adequado. Ação de empresa com prejuízo recente é tratada aqui como especulação, por mais que tenha caído.

**Os 7 critérios do investidor defensivo (cap. 14):**
1. Tamanho adequado (receita mínima ajustável na lateral).
2. Condição financeira forte: liquidez corrente ≥ 2 e dívida de longo prazo ≤ capital de giro.
   Concessionárias (energia, saneamento): dívida ≤ 2× patrimônio. Bancos: não se aplica.
3. Lucro em todos os anos (Graham: 10 anos; aqui, os ~4 disponíveis).
4. Dividendos ininterruptos por 20 anos.
5. Crescimento de pelo menos 1/3 no lucro.
6. P/L ≤ 15 sobre o lucro médio de 3 anos.
7. P/VPA ≤ 1,5, ou P/L × P/VPA ≤ 22,5.

**Investidor empreendedor (cap. 15):** P/L ≤ 9, liquidez ≥ 1,5, dívida ≤ 110% do capital de giro,
nenhum prejuízo recente, algum dividendo, lucro maior que no início do período e preço ≤ 120% do patrimônio.

**Net-nets (cap. 15):** ações negociadas abaixo do capital de giro líquido (ativo circulante menos *todo*
o passivo). Segundo Graham, um dos dois métodos que deram bons resultados consistentes por décadas.

**Margem de segurança (cap. 20).** “A margem de segurança sempre depende do preço pago.” O app usa o
**número de Graham**, √(22,5 × LPA × VPA), o preço máximo que os critérios 6 e 7 juntos admitem, e o
**rendimento dos lucros** (L/P) comparado com a renda fixa: Graham queria L/P pelo menos igual aos juros
de títulos de boa qualidade.

**Diversificação (cap. 5 e 20).** De 10 a 30 ações. A margem só garante mais chance de lucro do que de perda
em cada papel; é a diversificação que transforma essa vantagem em resultado, como num seguro.

#### Limitações honestas
- O Yahoo Finance traz só ~4 anos de demonstrações; os critérios 3 e 5 usam esse período.
- Algumas empresas publicam balanços em dólar no Yahoo; por isso o app usa apenas razões dos balanços e
  tira LPA e VPA em reais da cotação.
- Bancos e seguradoras não têm ativo/passivo circulante; o critério 2 não se aplica a eles.
- Nada aqui substitui ler os relatórios da empresa, como o próprio Graham recomenda.
""")

st.divider()
st.caption("Como ler: **Pontuação de queda** (0–100) combina variação do dia, 5 dias, 1 mês, distância da máxima "
           "de 52 semanas, RSI e distância da MM200. Ação que caiu muito não está necessariamente barata — "
           "verifique fundamentos e notícias antes de qualquer decisão.")
