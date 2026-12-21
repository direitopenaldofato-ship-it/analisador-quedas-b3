"""Analisador de Quedas B3 — rode com:  streamlit run app.py"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import analise as a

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
        fig.update_layout(dragmode=False, legend=dict(orientation="h", y=-0.12))
    st.plotly_chart(fig, width="stretch",
                    config={"displayModeBar": not CELULAR, "scrollZoom": False, "displaylogo": False})


@st.cache_data(ttl=900, show_spinner="Baixando cotações da B3…")
def carregar(tickers: tuple[str, ...]):
    dados = a.baixar(list(tickers), "2y")
    return dados, a.tabela(dados)


# ---------------- Barra lateral ----------------
st.sidebar.header("Universo de ações")
CELULAR = st.sidebar.toggle("Visão compacta (celular)", value=CELULAR)
setores = st.sidebar.multiselect("Setores", list(a.SETORES), default=list(a.SETORES))
extras = st.sidebar.text_input("Tickers extras (separados por vírgula)", placeholder="ex.: CASH3, LWSA3")
universo = [t for s in setores for t in a.SETORES[s]]
universo += [t.strip().upper() for t in extras.split(",") if t.strip()]
universo = tuple(dict.fromkeys(universo))

st.sidebar.header("Filtros de queda")
horizonte = st.sidebar.selectbox("Ordenar por", ["Pontuação de queda", "Dia %", "5 dias %", "1 mês %",
                                                 "3 meses %", "6 meses %", "12 meses %", "Da máx. 52s %"])
queda_min = st.sidebar.slider("Queda mínima no horizonte escolhido (%)", 0, 60, 0,
                              help="Ignorado quando a ordenação é pela pontuação.")
so_sobrevendidas = st.sidebar.checkbox("Só sobrevendidas (RSI < 30)")
so_abaixo_mm200 = st.sidebar.checkbox("Só abaixo da MM200")
if st.sidebar.button("Atualizar dados agora"):
    st.cache_data.clear()

st.title("📉 Quedas na B3" if CELULAR else "📉 Analisador de Quedas — B3")
st.caption("Yahoo Finance · ~15 min de atraso · não é recomendação." if CELULAR else
           "Cotações diárias do Yahoo Finance (atraso de ~15 min no pregão), preços ajustados por proventos. "
           "Ferramenta de estudo, não é recomendação de investimento.")

if not universo:
    st.info("Escolha ao menos um setor ou digite tickers.")
    st.stop()

dados, tab = carregar(universo)
if tab.empty:
    st.error("Não foi possível baixar dados. Verifique a conexão com a internet.")
    st.stop()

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

aba_rank, aba_setor, aba_detalhe = st.tabs(["Ranking de quedas", "Quedas por setor", "Análise individual"])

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
        st.warning("Sinais: " + l["Sinais"])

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

st.divider()
st.caption("Como ler: **Pontuação de queda** (0–100) combina variação do dia, 5 dias, 1 mês, distância da máxima "
           "de 52 semanas, RSI e distância da MM200. Ação que caiu muito não está necessariamente barata — "
           "verifique fundamentos e notícias antes de qualquer decisão.")
