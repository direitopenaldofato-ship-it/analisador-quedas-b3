"""Analisador de Quedas B3 — rode com:  streamlit run app.py"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import importlib

import analise as a
import bazin as bz
import dados_oficiais as do
import graham as g
import graham_detalhe as gd
import bazin_detalhe as bd
import investidor10 as i10
import parecer as pc
import pipeline as pl

# O Streamlit Cloud recarrega o app.py a cada atualização, mas mantém os módulos auxiliares na memória.
# Recarregar aqui garante que uma nova versão publicada use sempre o código novo.
for _m in (do, i10, a, g, gd, bd, bz, pl, pc):
    importlib.reload(_m)
VERSAO_DADOS = 6   # mude ao alterar os dados baixados (preços ou fundamentos), para invalidar o cache

from pathlib import Path

from PIL import Image
import streamlit.components.v1 as components

_ICONE = Path(__file__).parent / "static" / "icone-512.png"
st.set_page_config(page_title="Quedas B3", page_icon=Image.open(_ICONE) if _ICONE.exists() else "📈",
                   layout="wide", initial_sidebar_state="auto")

# Ícone e nome para "Adicionar à Tela de Início" no iPhone. No Streamlit Cloud o app roda dentro de uma
# página externa (mesmo domínio); o Safari lê o apple-touch-icon dessa página, então o inserimos lá.
URL_ICONE = ("https://raw.githubusercontent.com/direitopenaldofato-ship-it/analisador-quedas-b3/main/"
             "static/icone-180.png?v=2")
components.html(f"""<script>
for (const w of [window.parent, window.top]) {{
  try {{
    const d = w.document, h = d.head;
    d.querySelectorAll('link[rel="apple-touch-icon"]').forEach(e => e.remove());
    const l = d.createElement('link'); l.rel = 'apple-touch-icon'; l.href = '{URL_ICONE}'; h.appendChild(l);
    for (const [n, v] of [['apple-mobile-web-app-title', 'Quedas B3'], ['apple-mobile-web-app-capable', 'yes']]) {{
      let m = d.querySelector('meta[name="' + n + '"]');
      if (!m) {{ m = d.createElement('meta'); m.name = n; h.appendChild(m); }}
      m.content = v;
    }}
    d.title = 'Quedas B3';
    d.documentElement.lang = 'pt-BR';   // permite hifenizar o texto justificado
    // Esconde o botão "Manage app" do Streamlit Cloud (só aparece para o dono, na página externa).
    if (!d.getElementById('esconde-manage')) {{
      const st_ = d.createElement('style'); st_.id = 'esconde-manage';
      st_.textContent = '[data-testid="manage-app-button"],[class*="manageApp"]{{display:none!important}}';
      h.appendChild(st_);
      const some = () => d.querySelectorAll('button, a, div[role="button"]').forEach(b => {{
        if ((b.innerText || '').trim() === 'Manage app') {{
          // Sobe no máximo 4 níveis até a caixa fixa do botão, sem nunca pegar um bloco que contenha o app.
          let el = b;
          for (let i = 0; i < 4 && w.getComputedStyle(el).position !== 'fixed'; i++) {{
            const pai = el.parentElement;
            if (!pai || pai === d.body || pai.querySelector('iframe')) break;
            el = pai;
          }}
          el.style.setProperty('display', 'none', 'important');
        }}
      }});
      some();
      new w.MutationObserver(some).observe(d.body, {{childList: true, subtree: true}});
    }}
  }} catch (e) {{}}
}}
</script>""", height=0)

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
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{text-align:justify;
-webkit-hyphens:auto;hyphens:auto}
.cg{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:.4rem 0 1rem}
.cd{border:1px solid rgba(128,128,128,.25);border-radius:10px;padding:10px 12px}
.cr{font-size:.85rem;opacity:.75}.cv{font-size:1.45rem;font-weight:600;line-height:1.25}.cx{font-size:.85rem}
.cdl summary{list-style:none;cursor:pointer}.cdl summary::-webkit-details-marker{display:none}
.cy{font-size:.75rem;color:#d64545;margin-top:4px}.cdl[open] .cy{display:none}
.cdl[open]{grid-column:1/-1}.cl{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.ck{background:rgba(128,128,128,.14);border-radius:6px;padding:4px 10px;font-size:.9rem;font-weight:600;
color:inherit!important;text-decoration:none!important}.ck::after{content:" ›";opacity:.5}
a.tk{text-decoration:none!important}
.gc{border:1px solid rgba(128,128,128,.25);border-left:5px solid #9aa4b2;border-radius:10px;padding:10px 12px;
margin:0 0 10px}.gok{border-left-color:#1f8a4c}.gno{border-left-color:#c23b3b}
.gh{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}.gt{font-weight:600;flex:1 1 auto}
.gb{font-weight:600;font-size:.9rem;background:rgba(128,128,128,.13);border-radius:6px;padding:2px 8px}
.gr{font-size:.8rem;opacity:.7;margin:2px 0 4px}
.gc p.gp{margin:.35rem 0 0;font-size:.93rem;line-height:1.45}
.gm{margin:6px 0 2px}.gmt{position:relative;height:8px;border-radius:4px;background:rgba(128,128,128,.18)}
.gmf{height:8px;border-radius:4px}.gml{position:absolute;top:-4px;width:2px;height:16px;background:currentColor;
opacity:.7}.gms{display:flex;justify-content:space-between;font-size:.78rem;margin-top:3px;opacity:.9}
.gd summary{cursor:pointer;font-size:.88rem;margin-top:6px;opacity:.85}
@media (max-width:640px){.cg{grid-template-columns:1fr 1fr}.cv{font-size:1.25rem}}
</style>""", unsafe_allow_html=True)


def cartoes(itens):
    """Grade de indicadores: 2 por linha no celular, todos numa linha no computador.
    itens = [(rótulo, valor, detalhe, cor_do_detalhe[, ações])]
    Com a lista de ações (5º item), o cartão fica clicável e mostra quais são."""
    from html import escape as e
    cor = {"verde": "#1f8a4c", "vermelho": "#c23b3b", None: "#6b7280"}
    partes = []
    for it in itens:
        r, v, d, c = it[:4]
        corpo = (f'<div class="cr">{e(r)}</div><div class="cv">{e(v)}</div>'
                 + (f'<div class="cx" style="color:{cor[c]}">{e(d)}</div>' if d else ""))
        if len(it) > 4 and it[4] is not None:
            acoes = list(it[4])
            lista = ("".join(f'<a class="ck" href="{link_acao(t)}" target="_self">{e(t)}</a>' for t in acoes) if acoes
                     else '<span class="cr">nenhuma</span>')
            partes.append(f'<details class="cd cdl"><summary>{corpo}<div class="cy">ver ações ▾</div></summary>'
                          f'<div class="cl">{lista}</div></details>')
        else:
            partes.append(f'<div class="cd">{corpo}</div>')
    st.markdown(f'<div class="cg">{"".join(partes)}</div>', unsafe_allow_html=True)


def link_acao(t: str) -> str:
    """Link que recarrega o app abrindo a análise individual da ação (mantém o universo escolhido)."""
    return f"?acao={t}" + ("" if so_besst else "&todos=1")


def acoes_onde(mask):
    """Tickers onde a condição é verdadeira, em ordem alfabética (para os cartões clicáveis)."""
    return sorted(tab.loc[mask, "Ticker"]) if not isinstance(mask, list) else mask


def sinal(x):
    return "verde" if x >= 0 else "vermelho"


def mostrar(fig, altura_pc, altura_cel=None, clique=None):
    """Plota com altura adequada e sem capturar o toque (deixa a página rolar no celular).
    clique = nome: tocar numa barra/ponto abre a análise da ação (o ticker vem do eixo y)."""
    fig.update_layout(height=(altura_cel or altura_pc) if CELULAR else altura_pc)
    if CELULAR:
        tem_eixo = bool(fig.layout.xaxis.title.text)
        fig.update_layout(dragmode=False, legend=dict(orientation="h", y=-0.35 if tem_eixo else -0.12))
    if CELULAR or clique:
        # Eixos travados: arrastar o dedo rola a página em vez de mover o gráfico.
        fig.update_xaxes(fixedrange=True)
        fig.update_yaxes(fixedrange=True)
        fig.update_layout(dragmode=False)
    cfg = {"displayModeBar": not CELULAR, "scrollZoom": False, "displaylogo": False}
    if not clique:
        st.plotly_chart(fig, width="stretch", config=cfg)
        return
    ev = st.plotly_chart(fig, width="stretch", config=cfg, on_select="rerun", selection_mode="points",
                         key=f"graf_{clique}")
    pts = list(getattr(ev.selection, "points", []) or []) if ev else []
    tk = pts[0].get("y") if pts else None
    chave = f"ult_graf_{clique}"
    if tk and tk != st.session_state.get(chave):
        st.session_state[chave] = tk
        abrir_analise(tk)
    elif not tk:
        st.session_state[chave] = None


@st.cache_data(ttl=900, show_spinner="Baixando cotações da B3…")
def carregar(tickers: tuple[str, ...], versao: int = VERSAO_DADOS):
    dados = a.baixar(list(tickers), "5y")
    return dados, a.tabela(dados)


REPO_RAW = "https://raw.githubusercontent.com/direitopenaldofato-ship-it/analisador-quedas-b3/main/"
NTFY_TOPICO = "quedas-b3-fb2ecbbaba94"


@st.cache_data(ttl=600, show_spinner=False)
def carregar_alertas():
    """Lê o estado e o histórico salvos pelo alerta automático (GitHub Actions)."""
    import io
    import json
    import urllib.request
    estado, hist = None, pd.DataFrame()
    try:
        with urllib.request.urlopen(REPO_RAW + "alertas/estado.json", timeout=10) as r:
            estado = json.loads(r.read().decode("utf-8"))
        with urllib.request.urlopen(REPO_RAW + "alertas/historico.csv", timeout=10) as r:
            hist = pd.read_csv(io.BytesIO(r.read()))
        hist["data"] = pd.to_datetime(hist["data"], utc=True).dt.tz_convert("America/Sao_Paulo")
    except Exception:
        pass
    return estado, hist


@st.cache_data(ttl=86400, show_spinner="Lendo balanços e dividendos (uma vez por dia)…")
def fundamentos(tickers: tuple[str, ...], versao: int = VERSAO_DADOS, oficiais: str = ""):
    return g.baixar_fundamentos(list(tickers))


# ---------------- Barra lateral ----------------
st.sidebar.header("Universo de ações")
CELULAR = st.sidebar.toggle("Visão compacta (celular)", value=CELULAR)
st.sidebar.markdown("**Os 5 setores do BESST**\n\n" + "\n".join(
    f"- **{nome}:** {d['desc']}" for nome, d in a.BESST.items()))
so_besst = st.sidebar.toggle("Analisar só os setores do BESST", value="todos" not in st.query_params,
                             help="Bancos, Energia elétrica, Seguros, Saneamento e Telecomunicações, "
                                  "os setores perenes preferidos por quem investe para receber dividendos.")
if so_besst:
    besst_sel = st.sidebar.multiselect("Setores do BESST", list(a.BESST), default=list(a.BESST))
    universo = [t for s in besst_sel for t in a.BESST[s]["tickers"]]
else:
    setores = st.sidebar.multiselect("Setores", list(a.SETORES), default=list(a.SETORES))
    universo = [t for s in setores for t in a.SETORES[s]]
extras = st.sidebar.text_input("Tickers extras (separados por vírgula)", placeholder="ex.: CASH3, LWSA3")
universo += [t.strip().upper() for t in extras.split(",") if t.strip()]
universo = tuple(dict.fromkeys(universo))

st.sidebar.header("Critérios de Graham e Bazin")
taxa_rf = st.sidebar.number_input(
    "Taxa da renda fixa de referência (% a.a.)", 0.0, 30.0, 12.0, 0.25,
    help="Graham compara o rendimento dos lucros (L/P) com os juros de títulos de boa qualidade (cap. 14 e 20). "
         "Use a taxa atual de um título prefixado do Tesouro.")
receita_min = st.sidebar.number_input(
    "Receita mínima para 'tamanho adequado' (R$ bi)", 0.0, 100.0, 4.0, 0.5,
    help="Graham pedia US$ 100 milhões de vendas em 1972, cerca de R$ 4 bilhões hoje.") * 1e9
dy_min = st.sidebar.number_input(
    "Dividend yield mínimo de Bazin (% a.a.)", 1.0, 20.0, 6.0, 0.5,
    help="Bazin: 'qualquer ativo financeiro deve render no mínimo 6% anuais para ser considerado "
         "investimento remunerativo'. O preço teto é o dividendo × 100 ÷ esta taxa (16,67× a 6%).")
so_graham = st.sidebar.checkbox("Só aprovadas por Graham ou Bazin")

st.sidebar.header("Filtros de queda")
horizonte = st.sidebar.selectbox("Ordenar por", ["Pontuação de queda", "Dia %", "5 dias %", "1 mês %",
                                                 "3 meses %", "6 meses %", "12 meses %", "Da máx. 52s %"])
queda_min = st.sidebar.slider("Queda mínima no horizonte escolhido (%)", 0, 60, 0,
                              help="Ignorado quando a ordenação é pela pontuação.")
so_sobrevendidas = st.sidebar.checkbox("Só sobrevendidas (RSI < 30)")
so_abaixo_mm200 = st.sidebar.checkbox("Só abaixo da MM200")
if st.sidebar.button("Atualizar dados agora"):
    st.cache_data.clear()

st.title("📉 Quedas na B3")
st.caption("Compre do Sr. Mercado quando ele está deprimido, mas só com margem de segurança (Graham) e "
           "dividendos de pelo menos 6% (Bazin). Baseado em *O Investidor Inteligente* e *Faça Fortuna com "
           "Ações*.")

if not universo:
    st.info("Escolha ao menos um setor ou digite tickers.")
    st.stop()

dados, tab = carregar(universo)
if tab.empty:
    st.error("Não foi possível baixar dados. Verifique a conexão com a internet.")
    st.stop()

# ---------------- Graham + Bazin ----------------
fund = fundamentos(tuple(sorted(dados)), VERSAO_DADOS, do.versao())   # novos arquivos da CVM/B3 renovam o cache
tab, aval, avb = pl.combinar(tab, dados, fund, taxa_rf, receita_min, dy_min)

# De onde vieram os dados: CVM (balanços), B3 (proventos), Yahoo (cotações, LPA, VPA) e Investidor10 (reserva).
_fp = a.fontes(dados)
_ff: dict[str, int] = {}
for _v in fund.values():
    for _f in _v.get("fontes") or [_v.get("fonte", "Yahoo")]:
        _ff[_f] = _ff.get(_f, 0) + 1
_NOMES = {"lucros": "lucros anuais", "lpa": "LPA", "vpa": "VPA", "receita": "receita", "liquidez_info": "liquidez",
          "ac": "balanço", "pc": "balanço", "dlp": "balanço", "pt": "balanço", "pl": "balanço",
          "div_datas": "dividendos", "div_ano": "dividendos", "anos_div": "dividendos"}
_cont: dict[str, int] = {}
for _v in fund.values():
    for _c in {_NOMES.get(c_, c_) for c_ in _v.get("complementos", [])}:
        _cont[_c] = _cont.get(_c, 0) + 1
_campos = ", ".join(f"{c_} ({n_})" for c_, n_ in sorted(_cont.items(), key=lambda x: -x[1]))
_reserva = _fp.get("Investidor10", 0) + sum(n_ for k_, n_ in _ff.items() if "Investidor10" in k_)
st.sidebar.caption(
    "Fontes · cotações: " + ", ".join(f"{k_} {n_}" for k_, n_ in _fp.items())
    + " · fundamentos: " + ", ".join(f"{k_} {n_}" for k_, n_ in _ff.items()))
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
    ("Em queda hoje", f"{(tab['Dia %'] < 0).sum()} de {len(tab)}", "", None, acoes_onde(tab["Dia %"] < 0)),
    ("Abaixo da MM200", f"{(tab['vs MM200 %'] < 0).sum()}", "", None, acoes_onde(tab["vs MM200 %"] < 0)),
    ("Sobrevendidas (RSI<30)", f"{(tab['RSI 14'] < 30).sum()}", "", None, acoes_onde(tab["RSI 14"] < 30)),
    ("−20% ou mais da máx.", f"{(tab['Da máx. 52s %'] <= -20).sum()}", "52 semanas", None,
     acoes_onde(tab["Da máx. 52s %"] <= -20)),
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

def l_preco(tk: str) -> float:
    return float(tab.set_index("Ticker").loc[tk, "Preço (R$)"])


def nome_empresa(tk: str) -> str:
    return a.NOMES.get(tk) or (fund.get(tk) or {}).get("nome") or ""


def _medidor_html(m, status=None) -> str:
    """Barra com o valor da empresa e um traço no limite de Graham."""
    if not m:
        return ""
    v, lim = max(m["valor"], 0.0), m["limite"]
    escala = lim if m.get("cheio") else max(lim * 2, v * 1.15)
    passa = (v >= lim if m["maior_melhor"] else v <= lim) if status is None or m.get("cor_propria") else status
    cor = "#1f8a4c" if passa else "#c23b3b"
    return (f'<div class="gm"><div class="gmt"><div class="gmf" style="width:{min(v / escala, 1) * 100:.1f}%;'
            f'background:{cor}"></div><div class="gml" style="left:{lim / escala * 100:.1f}%"></div></div>'
            f'<div class="gms"><span style="color:{cor}">{m["txt_valor"]}</span><span>{m["txt_limite"]}</span></div></div>')


def _cartao_criterio(it, numerado=True, livro="📖 O que Graham diz") -> str:
    from html import escape as e
    st_ = it["status"]
    cls = {True: "gok", False: "gno", None: "gna"}[st_]
    ic = {True: "✅", False: "❌", None: "➖"}[st_]
    titulo = (f"{it['n']}. " if numerado else "") + it["titulo"]
    h = (f'<div class="gc {cls}"><div class="gh"><span>{ic}</span><span class="gt">{e(titulo)}</span>'
         f'<span class="gb">{e(str(it["destaque"]))}</span></div>')
    if it.get("regra"):
        h += f'<div class="gr">Regra: {e(it["regra"])}</div>'
    h += _medidor_html(it.get("medidor"), st_)
    h += f'<p class="gp"><b>Nesta empresa:</b> {e(it["leitura"])}</p>'
    if it.get("falta"):
        h += f'<p class="gp"><b>{"🎯 Para passar" if st_ is False else "🎯 Limite"}:</b> {e(it["falta"])}</p>'
    h += f'<details class="gd"><summary>{livro}</summary><p class="gp">{e(it["graham"])}</p></details></div>'
    return h


def _grafico_lucros(gl):
    anos, vals = [str(x) for x in gl["anos"]], [v / 1e9 for v in gl["valores"]]
    fig = go.Figure(go.Bar(x=anos, y=vals, name="Lucro", marker_color=["#1f8a4c" if v > 0 else "#c23b3b" for v in vals],
                           text=[f"{v:.1f}".replace(".", ",") for v in vals], textposition="outside", cliponaxis=False))
    if len(vals) >= 6:
        n_ = len(vals)
        for x0, x1, y_, cor_, rot in ((-0.45, 2.45, sum(vals[:3]) / 3, "#6b7280", "média inicial"),
                                      (n_ - 3.45, n_ - 0.55, sum(vals[-3:]) / 3, "#3b6fd6", "média final")):
            fig.add_shape(type="line", x0=x0, x1=x1, y0=y_, y1=y_, xref="x", yref="y",
                          line=dict(color=cor_, dash="dash", width=2.5))
            fig.add_annotation(x=(x0 + x1) / 2, y=y_, xref="x", yref="y", yshift=10, showarrow=False,
                               text=f"{rot}: {y_:.1f}".replace(".", ","), font=dict(color=cor_, size=11),
                               bgcolor="rgba(255,255,255,.75)")
    fig.update_layout(title="Lucro líquido por ano (R$ bi)" + (" · anos aproximados" if gl["aprox"] else " · CVM"),
                      margin=dict(l=10, r=10, t=40, b=10), xaxis_type="category", showlegend=False)
    mostrar(fig, 300, 280)


def _grafico_dividendos(gdv):
    from datetime import date as _d
    da = gdv["div_ano"]
    if not da:
        return
    hoje = _d.today().year
    anos = list(range(max(min(da), hoje - 24), hoje + 1))
    fim_seq = hoje if hoje in da else hoje - 1
    seq = set(range(fim_seq - gdv["seguidos"] + 1, fim_seq + 1))
    vals = [da.get(x, 0.0) for x in anos]
    cores = ["#c23b3b" if v <= 0 else ("#1f8a4c" if x in seq else "#9aa4b2") for x, v in zip(anos, vals)]
    fig = go.Figure(go.Bar(x=[str(x) + ("*" if x == hoje else "") for x in anos], y=vals, marker_color=cores,
                           marker_opacity=[0.5 if x == hoje else 1 for x in anos],
                           hovertemplate="%{x}: R$ %{y:.2f}<extra></extra>"))
    fig.update_layout(title="Dividendos por ação por ano (R$)",
                      margin=dict(l=10, r=10, t=40, b=10), xaxis_type="category")
    mostrar(fig, 280, 260)
    st.caption(f"Verde: os {gdv['seguidos']} anos seguidos que contam para Graham. {hoje}\\* ainda está em "
               "andamento. Anos sem barra não tiveram dividendos nas fontes.")


def graham_detalhado(tk, av, setor, preco):
    det = gd.detalhar(fund.get(tk, {}), av, preco, setor, taxa_rf, receita_min)
    r = det["resumo"]
    (q, nq), (p_, np_) = r["qualidade"], r["preco"]
    pm = r["preco_max"]
    cartoes([
        ("Qualidade da empresa", f"{q} de {nq}", "critérios 1 a 5", "verde" if q == nq else "vermelho"),
        ("Preço", f"{p_} de {np_}", "critérios 6 e 7", "verde" if p_ == np_ else "vermelho"),
        ("Preço máximo (defensivo)", "—" if pd.isna(pm) else f"R$ {pm:.2f}".replace(".", ","),
         "" if pd.isna(pm) else f"{(pm / preco - 1) * 100:+.0f}% do preço atual", None if pd.isna(pm) else sinal(pm - preco)),
    ])
    {"bom": st.success, "atencao": st.warning, "ruim": st.error}[r["tom"]](r["diagnostico"])
    n_e = sum(1 for x in det["empreendedor"] if x["status"])
    t1, t2, t3 = st.tabs([f"Defensivo · {av['Critérios defensivos']}/7", f"Empreendedor · {n_e}/6", "Quanto vale"])
    with t1:
        st.caption("Capítulo 14: os sete critérios para quem quer segurança sem acompanhar a empresa de perto. "
                   "Os critérios 1 a 5 medem a qualidade da empresa; o 6 e o 7, se o preço é razoável.")
        for it in det["defensivo"]:
            st.markdown(_cartao_criterio(it), unsafe_allow_html=True)
            if it["n"] == 3 and it["grafico"]:
                _grafico_lucros(det["graficos"]["lucros"])
            if it["n"] == 4 and it["grafico"]:
                _grafico_dividendos(det["graficos"]["dividendos"])
    with t2:
        st.caption("Capítulo 15: critérios mais brandos para quem aceita estudar a empresa e buscar barganhas. "
                   "Graham exige que a ação passe em todos, mas tolera um histórico mais curto.")
        for it in det["empreendedor"]:
            st.markdown(_cartao_criterio(it, numerado=False), unsafe_allow_html=True)
    with t3:
        from html import escape as e
        st.caption("Referências de valor do livro. Nenhuma é um preço-alvo: servem para medir a margem de "
                   "segurança, a ideia central do cap. 20.")
        for nome_, val, sub, txt in det["valor"]:
            st.markdown(f'<div class="gc gna"><div class="gh"><span class="gt">{e(nome_)}</span>'
                        f'<span class="gb">{e(val)}</span></div><div class="gr">{e(sub)}</div>'
                        f'<p class="gp">{e(txt)}</p></div>', unsafe_allow_html=True)
    _fv = fund.get(tk, {})
    _anos = _fv.get("anos_lucros") or []
    st.caption("Lucros" + (f" de {_anos[0]} a {_anos[-1]} da CVM" if _anos else "")
               + (f"; balanço de {pd.Timestamp(_fv['balanco_ref']):%d/%m/%Y}" if _fv.get("balanco_ref") else "")
               + f". Fontes desta ação: {_fv.get('fonte', 'Yahoo')}. Dividendos contados desde 2005, quando há histórico.")



def _grafico_yield(gy):
    serie = gy["serie"]
    if not serie:
        return
    dy_ = gy["dy_min"]
    x = [str(a_) + ("*" if a_ == gy["ano_atual"] else "") for a_, *_ in serie]
    ys = [y for *_, y in serie]
    cores = [("#1f8a4c" if y >= dy_ else "#c23b3b") for y in ys]
    fig = go.Figure(go.Bar(
        x=x, y=ys, marker_color=cores,
        marker_opacity=[1 if a_ in gy["anos3"] else 0.45 for a_, *_ in serie],
        text=[f"{y:.1f}%".replace(".", ",") for y in ys], textposition="outside", cliponaxis=False,
        customdata=[[dv, pm] for _, dv, pm, _ in serie],
        hovertemplate="%{x}: %{y:.1f}%<br>dividendo R$ %{customdata[0]:.2f}<br>preço médio R$ %{customdata[1]:.2f}"
                      "<extra></extra>"))
    fig.add_hline(y=dy_, line_dash="dot", line_color="#6b7280",
                  annotation_text=f"mínimo {dy_:g}%", annotation_position="top left")
    fig.update_layout(title="Yield por ano (sobre o preço médio)", margin=dict(l=10, r=10, t=40, b=10),
                      yaxis_ticksuffix="%", xaxis_type="category")
    mostrar(fig, 280, 260)
    st.caption(f"Cores fortes: os 3 anos que contam para Bazin ({gy['anos3'][0]} a {gy['anos3'][-1]}). "
               f"{gy['ano_atual']}\\* ainda está em andamento.")


def bazin_detalhado(tk, bv, setor, preco, precos, lpa):
    det = bd.detalhar(fund.get(tk, {}), bv, preco, precos, setor, dy_min, lpa, do.proventos(tk), tk)
    r = det["resumo"]
    (nd, td), (ns, ts) = r["dividendos"], r["solidez"]
    teto = r["teto"]
    cartoes([
        ("Dividendos", f"{nd} de {td}", "critérios 1 a 3", "verde" if nd == td else "vermelho"),
        ("Solidez", f"{ns} de {ts}" if ts else "—", "dívida e lucro", "verde" if ns == ts else "vermelho"),
        ("Preço teto", "—" if pd.isna(teto) else f"R$ {teto:.2f}".replace(".", ","),
         "" if pd.isna(teto) else f"{(teto / preco - 1) * 100:+.0f}% do preço atual",
         None if pd.isna(teto) else sinal(teto - preco)),
    ])
    {"bom": st.success, "atencao": st.warning, "ruim": st.error}[r["tom"]](r["diagnostico"])
    n_ok = sum(1 for x in det["criterios"] if x["status"])
    n_ap = sum(1 for x in det["criterios"] if x["status"] is not None)
    t1, t2 = st.tabs([f"Critérios · {n_ok}/{n_ap}", "Renda e venda"])
    with t1:
        st.caption("Faça Fortuna com Ações: primeiro a pré-qualificação pelo yield, depois a regularidade dos "
                   "dividendos, o preço teto e a solidez da empresa.")
        for it in det["criterios"]:
            st.markdown(_cartao_criterio(it, livro="📗 O que Bazin diz"), unsafe_allow_html=True)
            if it["n"] == 2:
                _grafico_yield(det["grafico"])
    with t2:
        from html import escape as e
        for nome_, val, sub, txt in det["renda"]:
            st.markdown(f'<div class="gc gna"><div class="gh"><span class="gt">{e(nome_)}</span>'
                        + (f'<span class="gb">{e(val)}</span>' if val else "")
                        + f'</div><div class="gr">{e(sub)}</div><p class="gp">{e(txt)}</p></div>',
                        unsafe_allow_html=True)
        if det["tabela"]:
            st.markdown("**Proventos dos últimos 12 meses (B3)**")
            st.dataframe(pd.DataFrame(det["tabela"]), hide_index=True, width="stretch")
            st.caption("Valores brutos por ação, como a B3 informa. ⏳ = ainda não pago. Quem tem a ação no fim "
                       "da data com recebe o provento, mesmo que venda depois.")
        else:
            st.caption("A B3 não listou proventos desta ação nos últimos 12 meses; os números acima vêm das "
                       "outras fontes.")
    st.caption("Bazin vende quando o yield fica abaixo do mínimo em dois períodos seguidos ou quando notícias "
               "negativas ameaçam o lucro e os dividendos, nunca só porque o preço caiu.")



def analise_individual(tk: str, k: str = ""):
    """Análise completa de uma ação: técnica, Graham, Bazin e gráficos. k diferencia as chaves dos widgets."""
    nome = nome_empresa(tk)
    setor = tab.set_index("Ticker").loc[tk, "Setor"]
    st.markdown(f"### {tk}" + (f" · {nome}" if nome else ""))
    st.caption(setor)

    # ---- Parecer escrito: Graham + Bazin ----
    pr = pc.parecer(tab.set_index("Ticker").loc[tk], aval[tk], avb[tk], taxa_rf, dy_min)
    caixa = {"otimo": st.success, "bom": st.success, "atencao": st.warning, "ruim": st.error, "neutro": st.info}
    icone = {"otimo": "🟢", "bom": "🟢", "atencao": "🟡", "ruim": "🔴", "neutro": "⚪"}
    caixa[pr["tom"]](f"**{icone[pr['tom']]} {pr['titulo']}**\n\n{pr['resumo']}")
    if pr["comprar_ate"]:
        cartoes([("Comprar até", f"R$ {pr['comprar_ate'][1]:.2f}", pr["comprar_ate"][0], None),
                 ("Folga", f"{(pr['comprar_ate'][1] / l_preco(tk) - 1) * 100:+.0f}%", "até o limite de compra",
                  sinal(pr["comprar_ate"][1] - l_preco(tk)))])
    with st.expander("📘 O que Graham diria", expanded=True):
        st.markdown("\n".join(f"- {x}" for x in pr["graham"]))
    with st.expander("📗 O que Bazin diria", expanded=True):
        st.markdown("\n".join(f"- {x}" for x in pr["bazin"]))
    with st.expander("✅ Pontos fortes e ⚠️ pontos de atenção"):
        if pr["fortes"]:
            st.markdown("**Pontos fortes**\n" + "\n".join(f"- ✅ {x}" for x in pr["fortes"]))
        if pr["atencao"]:
            st.markdown("**Pontos de atenção**\n" + "\n".join(f"- ⚠️ {x}" for x in pr["atencao"]))
    with st.expander("🔔 Quando reavaliar"):
        st.markdown("\n".join(f"- {x}" for x in pr["gatilhos"]))
        if pr["simulacao"]:
            st.markdown(pr["simulacao"])
    st.caption("Parecer automático a partir dos critérios dos livros e dos dados da CVM, da B3 e do Yahoo. "
               "Não é recomendação: confira os balanços e as notícias da empresa.")
    st.divider()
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
        st.warning("Sinais técnicos: " + l["Sinais"] + ". (Bazin chama a análise técnica de “tecnomania”: "
                   "use só como contexto, nunca como motivo de compra.)")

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
    graham_detalhado(tk, av, setor, float(l["Preço (R$)"]))

    # ---- Bazin ----
    bv = avb[tk]
    st.subheader(f"Bazin: {bv['Classificação Bazin'].removeprefix('Bazin: ')}")
    bazin_detalhado(tk, bv, setor, float(l["Preço (R$)"]), df["Close"], av.get("LPA (R$)"))

    janela = st.radio("Período do gráfico", ["3M", "6M", "1A", "2A", "5A"], horizontal=True,
                      index=0 if CELULAR else 2, key=f"janela{k}")
    n = {"3M": 63, "6M": 126, "1A": 252, "2A": 504, "5A": 1260}[janela]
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
    pt_ = bv["Preço teto Bazin (R$)"]
    if pd.notna(pt_) and d["Low"].min() * 0.5 < pt_ < d["High"].max() * 1.5:
        fig.add_hline(y=pt_, line_dash="dash", line_color="#d07a00", row=1, col=1,
                      annotation_text=f"Preço teto Bazin R$ {pt_:.2f}", annotation_position="bottom left")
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


@st.dialog("Análise individual", width="large")
def abrir_analise(tk: str):
    analise_individual(tk, "_dlg")


def ao_tocar(ev, df: pd.DataFrame, nome: str):
    """Tabela com seleção de célula: tocar numa ação abre a análise individual.
    Só abre quando a seleção muda, para a janela não reabrir a cada interação."""
    sel = list(getattr(ev.selection, "cells", []) or []) if ev else []
    tk = df.iloc[int(sel[0][0])]["Ticker"] if sel else None
    chave = f"ult_{nome}"
    if tk and tk != st.session_state.get(chave):
        st.session_state[chave] = tk
        abrir_analise(tk)
    elif not tk:
        st.session_state[chave] = None


# Toque num ticker (links ?acao=XXXX3): abre a análise individual por cima da página.
_pedida = st.query_params.get("acao")
if _pedida:
    del st.query_params["acao"]
    if _pedida in dados and _pedida in set(tab["Ticker"]):
        abrir_analise(_pedida)
    else:
        st.toast(f"{_pedida} não está no universo analisado agora.")


aba_comprar, aba_graham, aba_bazin, aba_rank, aba_setor, aba_detalhe, aba_licoes = st.tabs(
    ["Ações em promoção", "Sr. Mercado × valor", "Dividendos (Bazin)", "Ranking de quedas", "Quedas por setor", "Análise individual",
     "Lições"])

CORES = {"Net-net (abaixo do capital de giro)": "#0b7a4b", "Defensivo: aprovada": "#1f8a4c",
         "Empreendedor: aprovada": "#59b36b", "Abaixo do nº de Graham, mas reprovada": "#e0a100",
         "Sem margem de segurança": "#9aa4b2", "Especulação: sem lucro": "#c23b3b",
         "Dados inconsistentes no Yahoo": "#d0d4da"}

with aba_comprar:
    ind = pl.indicadas(tab)
    escopo = "dos 5 setores do BESST" if so_besst else "do universo escolhido no menu"
    st.markdown(
        f"Ações {escopo} que **O Investidor Inteligente** e **Faça Fortuna com Ações** indicam comprar hoje. "
        "Cada uma passa nos critérios de pelo menos um dos livros **e** ainda está abaixo do preço máximo de "
        "compra: o número de Graham, o preço teto de Bazin ou o menor dos dois quando ambos aprovam.")
    if ind.empty:
        st.info("Nenhuma ação passa hoje. Graham e Bazin concordam: quando nada está barato, fique na renda fixa "
                "e espere o Sr. Mercado ficar deprimido.")
    else:
        dois = int((ind["Nível"] == "Os dois livros aprovam").sum())
        cartoes([("Indicadas", f"{len(ind)}", f"de {len(tab)} analisadas", None, list(ind["Ticker"])),
                 ("Os dois livros aprovam", f"{dois}", "Graham + Bazin", "verde" if dois else None,
                  list(ind.loc[ind["Nível"] == "Os dois livros aprovam", "Ticker"])),
                 ("Promoção", f"{int(ind['Em promoção'].sum())}", "Sr. Mercado deprimido", None,
                  list(ind.loc[ind["Em promoção"], "Ticker"])),
                 ("Dividend yield médio", f"{ind['DY médio 3a %'].mean():.1f}%", "média de 3 anos", None)])
        from html import escape as esc
        def nf2(v, fmt_, pre="", suf=""):
            return "—" if pd.isna(v) else f"{pre}{v:{fmt_}}{suf}"
        def card(r):
            nivel = ('<span class="sl">Graham + Bazin</span>' if r["Nível"] == "Os dois livros aprovam"
                     else f'<span class="sl um">{esc(r["Selo"])}</span>')
            promo = '<span class="sl nv">Promoção</span>' if r["Em promoção"] else ""
            dados_ = [("Preço", nf2(r["Preço (R$)"], ".2f", "R$ ")),
                      ("Comprar até", nf2(r["Comprar até (R$)"], ".2f", "R$ ")),
                      ("Folga", nf2(r["Folga %"], "+.0f", suf="%")),
                      ("Dividend yield", nf2(r["DY médio 3a %"], ".1f", suf="%"))]
            cel = "".join(f'<div><span class="cr">{esc(k)}</span><br><b>{esc(v)}</b></div>' for k, v in dados_)
            mot = "".join(f"<li>{esc(x)}</li>" for x in r["Motivos"])
            return (f'<div class="cd dp"><div class="dh"><b>{esc(r["Ticker"])}</b>{nivel}{promo}'
                    f'<span class="cr">{esc(r["Setor"])}</span></div><div class="dg2">{cel}</div>'
                    f'<ul class="mt">{mot}</ul></div>')
        st.markdown('<style>.dp{margin-bottom:10px}.dh{display:flex;flex-wrap:wrap;gap:4px 12px;'
                    'align-items:baseline;margin-bottom:6px}.dh b{font-size:1.25rem;color:#1f8a4c}'
                    '.dg2{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px 10px}'
                    '.sl{background:#1f8a4c;color:#fff;border-radius:999px;padding:1px 10px;font-size:.8rem}'
                    '.um{background:#59b36b}.nv{background:#d07a00}'
                    '.mt{margin:8px 0 0;padding-left:1.1rem;font-size:.85rem;opacity:.85}'
                    '@media(max-width:640px){.dg2{grid-template-columns:1fr 1fr}}'
                    '.dp{margin-bottom:4px}</style>', unsafe_allow_html=True)
        for _, r in ind.iterrows():
            st.markdown(card(r), unsafe_allow_html=True)
            if st.button(f"Abrir análise de {r['Ticker']} ›", key=f"abrir_{r['Ticker']}", width="stretch"):
                abrir_analise(r["Ticker"])
        st.caption("**Comprar até** é o preço máximo que ainda respeita a margem de segurança. **Folga** é quanto "
                   "o preço pode subir até lá. **Promoção** = caiu 20% ou mais desde a máxima, ou tem "
                   "pontuação de queda ≥ 50.")

        st.subheader("Carteira sugerida em cotas iguais")
        st.caption("Graham (cap. 5) pede de 10 a 30 ações; Bazin divide o dinheiro em partes iguais entre as "
                   "aprovadas. A carteira usa as primeiras da lista acima.")
        valor_c = st.number_input("Valor a investir (R$)", 0.0, 1e9, 10000.0, 500.0, key="valor_comprar")
        qtd = st.slider("Quantas ações", 1, len(ind), min(len(ind), 30), key="qtd_comprar") if len(ind) > 1 else 1
        cart_ = ind.head(qtd)
        cota_ = valor_c / len(cart_)
        cc = cart_[["Ticker", "Preço (R$)", "Comprar até (R$)", "Dividendo médio 3a (R$)"]].copy()
        cc["Ações"] = (cota_ // cc["Preço (R$)"]).astype(int)
        cc["Investido (R$)"] = cc["Ações"] * cc["Preço (R$)"]
        cc["Dividendos/ano (R$)"] = cc["Ações"] * cc["Dividendo médio 3a (R$)"].fillna(0)
        ti, td = cc["Investido (R$)"].sum(), cc["Dividendos/ano (R$)"].sum()
        cartoes([("Ações", f"{len(cc)}", f"R$ {cota_:,.0f} em cada".replace(",", "."), None),
                 ("Investido", f"R$ {ti:,.0f}".replace(",", "."), "ações inteiras", None),
                 ("Dividendos esperados/ano", f"R$ {td:,.0f}".replace(",", "."),
                  f"{td / ti * 100:.1f}% ao ano, se a média de 3 anos se repetir" if ti else "", "verde")])
        st.dataframe(cc.drop(columns=["Dividendo médio 3a (R$)"]), hide_index=True, width="stretch",
                     column_config={
                         "Preço (R$)": st.column_config.NumberColumn("Preço", format="R$ %.2f"),
                         "Comprar até (R$)": st.column_config.NumberColumn("Comprar até", format="R$ %.2f"),
                         "Investido (R$)": st.column_config.NumberColumn("Investido", format="R$ %.2f"),
                         "Dividendos/ano (R$)": st.column_config.NumberColumn("Dividendos/ano", format="R$ %.2f")})
        if len(cc) < 10:
            st.warning(f"Só {len(cc)} ações. Os dois livros pedem pelo menos 10 para diluir o risco: complete a "
                       "carteira aos poucos, conforme novas ações entrarem nesta lista, e mantenha o resto na "
                       "renda fixa enquanto isso." + (" Desligar a chave do BESST no menu amplia a busca."
                                                     if so_besst else ""))
        exp_ = ind[["Ticker", "Setor", "Nível", "Selo", "Em promoção", "Preço (R$)", "Comprar até (R$)", "Folga %",
                    "Nº de Graham (R$)", "Margem de Graham %", "Preço teto Bazin (R$)", "Margem Bazin %",
                    "DY médio 3a %", "Da máx. 52s %", "Classificação de Graham", "Classificação Bazin"]]
        st.download_button("Baixar lista (CSV)", exp_.round(2).to_csv(index=False, sep=";", decimal=",")
                           .encode("utf-8-sig"), "acoes_para_comprar.csv", "text/csv")

    with st.expander("Quando vender, segundo os livros"):
        st.markdown(
            "- **Bazin:** venda quando o dividend yield ficar abaixo de 6% por **2 anos seguidos**, quando a "
            "empresa se endividar demais ou quando o preço subir tanto que o rendimento perca o sentido.\n"
            "- **Graham:** a margem de segurança acaba quando o preço passa bem do valor (aqui, do número de "
            "Graham). Ações aprovadas que só ficaram mais caras podem ser mantidas; venda quando houver troca "
            "claramente melhor ou quando a empresa deixar de passar nos critérios.\n"
            "- **Os dois:** nunca venda só porque o preço caiu. Queda com a empresa sã é o Sr. Mercado deprimido, "
            "e é hora de comprar, não de vender.")
    st.caption("Resultado de critérios mecânicos sobre dados da CVM, da B3 e do Yahoo Finance, que podem ter erros. Não é "
               "recomendação de investimento: confira os balanços e os fatos relevantes antes de comprar.")

with aba_graham:
    caiu = (tab["Da máx. 52s %"] <= -20) | (tab["Pontuação de queda"] >= 50)
    aprov = tab[tab["Aprovada"]]
    cartoes([
        ("Aprovadas por Graham", f"{tab['Aprovada Graham'].sum()} de {len(tab)}",
         "defensivo, empreendedor ou net-net", None, acoes_onde(tab["Aprovada Graham"])),
        ("Aprovadas por Bazin", f"{tab['Bazin aprovada'].sum()} de {len(tab)}",
         f"yield ≥ {dy_min:g}% por 3 anos", None, acoes_onde(tab["Bazin aprovada"])),
        ("Graham + Bazin", f"{(tab['Selo'] == 'Graham + Bazin').sum()}", "passam nos dois", "verde",
         acoes_onde(tab["Selo"] == "Graham + Bazin")),
        ("Caíram e têm valor", f"{(caiu & tab['Aprovada']).sum()}", "Sr. Mercado deprimido", "verde",
         acoes_onde(caiu & tab["Aprovada"])),
        ("Caíram sem lucro", f"{(caiu & tab['Classificação de Graham'].str.startswith('Especulação')).sum()}",
         "especulação: evitar", "vermelho", acoes_onde(caiu & tab["Classificação de Graham"].str.startswith("Especulação"))),
    ])
    # ---- Alertas ----
    estado, hist = carregar_alertas()
    novas = set()
    if not hist.empty:
        limite = pd.Timestamp.now(tz="America/Sao_Paulo") - pd.Timedelta(days=7)
        rec = hist[hist["evento"].isin(["entrou", "saiu"]) & (hist["data"] >= limite - pd.Timedelta(days=23))]
        novas = set(hist[(hist["evento"] == "entrou") & (hist["data"] >= limite)]["ticker"])
        if len(rec):
            st.subheader("🔔 Alertas recentes")
            for _, e in rec.sort_values("data", ascending=False).head(12).iterrows():
                quando = e["data"].strftime("%d/%m %H:%M")
                if e["evento"] == "entrou":
                    st.success(f"**{e['ticker']}** entrou na lista ({e['selo']}) em {quando}: R$ {e['preco']:.2f}, "
                               f"{e['da_max_52s']:.0f}% da máxima.")
                else:
                    st.info(f"**{e['ticker']}** saiu da lista em {quando}.")
    with st.expander("🔔 Receber alertas no iPhone"):
        st.markdown(
            "Um robô no GitHub confere a lista **em todo dia útil às 13h17 e às 18h23** (horário de Brasília) e "
            "avisa quando uma ação dos **5 setores do BESST** entra na lista do Sr. Mercado deprimido. Para receber no iPhone:\n"
            "1. Instale o app gratuito **ntfy** na App Store.\n"
            "2. Abra o ntfy, toque em **+**, cole o tópico abaixo e toque em **Subscribe**. Não precisa de conta.\n"
            "3. Permita as notificações quando o iPhone pedir.")
        st.code(NTFY_TOPICO, language=None)
        st.caption("Os alertas usam os critérios padrão (renda fixa 12%, receita mínima R$ 4 bi, dividend yield "
                   "mínimo 6%), não os valores que você mudar no menu lateral.")
        if estado:
            st.caption(f"Última verificação: {pd.Timestamp(estado['atualizado']).strftime('%d/%m/%Y %H:%M')} · "
                       f"{len(estado.get('lista', {}))} ações na lista.")
        else:
            st.caption("A primeira verificação ainda não rodou.")

    # ---- Lista: Sr. Mercado deprimido ----
    dep = pl.deprimidas(tab)
    st.subheader(f"Sr. Mercado deprimido: {len(dep)} ações")
    st.caption("Caíram forte (20% ou mais desde a máxima, ou pontuação de queda ≥ 50) **e** passam nos critérios "
               "de Graham ou de Bazin. As que passam nos dois aparecem primeiro. São candidatas a estudo, "
               "não ordens de compra.")
    if dep.empty:
        st.info("Nenhuma ação atende às duas condições hoje. Para Graham, às vezes o certo é esperar.")
    else:
        from html import escape as esc
        def nf(v, fmt_, pre="", suf=""):
            return "—" if pd.isna(v) else f"{pre}{v:{fmt_}}{suf}"
        def item(r):
            dados_ = [("Preço", nf(r["Preço (R$)"], ".2f", "R$ ")), ("Da máxima", nf(r["Da máx. 52s %"], ".0f", suf="%")),
                      ("Nº de Graham", nf(r["Nº de Graham (R$)"], ".2f", "R$ ")),
                      ("Margem Graham", nf(r["Margem de Graham %"], "+.0f", suf="%")),
                      ("Preço teto Bazin", nf(r["Preço teto Bazin (R$)"], ".2f", "R$ ")),
                      ("Margem Bazin", nf(r["Margem Bazin %"], "+.0f", suf="%")),
                      ("Dividend yield", nf(r["DY médio 3a %"], ".1f", suf="%")), ("P/L", nf(r["P/L"], ".1f"))]
            cel = "".join(f'<div><span class="cr">{esc(k)}</span><br><b>{esc(v)}</b></div>' for k, v in dados_)
            selo = f'<span class="sl">{esc(r["Selo"])}</span>' + (
                '<span class="sl nv">NOVA</span>' if r["Ticker"] in novas else "")
            return (f'<div class="cd dp"><div class="dh"><a class="tk" href="{link_acao(r["Ticker"])}" '
                    f'target="_self"><b>{esc(r["Ticker"])} ›</b></a>{selo}'
                    f'<span class="cr">{esc(r["Setor"])} · Graham: {esc(r["Graham"])} · Bazin: {esc(r["Bazin"])}'
                    f'</span></div><div class="dg">{cel}</div></div>')
        st.markdown('<style>.dp{margin-bottom:10px}.dh{display:flex;flex-wrap:wrap;gap:4px 12px;'
                    'align-items:baseline;margin-bottom:6px}.dh b{font-size:1.25rem;color:#1f8a4c}'
                    '.dg{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:6px 10px}'
                    '.sl{background:#1f8a4c;color:#fff;border-radius:999px;padding:1px 10px;font-size:.8rem}'
                    '.nv{background:#d07a00}'
                    '@media(max-width:640px){.dg{grid-template-columns:repeat(4,minmax(0,1fr))}}</style>'
                    + "".join(item(r) for _, r in dep.iterrows()), unsafe_allow_html=True)
        exp = dep[["Ticker", "Setor", "Selo", "Preço (R$)", "Da máx. 52s %", "Nº de Graham (R$)",
                   "Margem de Graham %", "Preço teto Bazin (R$)", "Margem Bazin %", "DY 12m %", "DY médio 3a %",
                   "P/L", "P/L médio 3a", "P/VPA", "Rendimento dos lucros %", "Anos seguidos de dividendos",
                   "Critérios defensivos", "Classificação de Graham", "Classificação Bazin", "Data"]]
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
                textposition="top center", textfont_size=9, name=classe,
                marker=dict(size=[15 if b_ else 10 for b_ in d["Bazin aprovada"]], color=cor,
                            symbol=["star" if b_ else "circle" for b_ in d["Bazin aprovada"]])))
    fig.add_hline(y=0, line_dash="dot", annotation_text="preço = nº de Graham")
    fig.add_vline(x=-20, line_dash="dot")
    fig.add_annotation(x=m["Da máx. 52s %"].min(), y=290, xanchor="left", showarrow=False,
                       text="Caiu muito e tem margem", font=dict(color="#1f8a4c"))
    fig.update_layout(xaxis_title="Queda desde a máxima de 52 semanas (%)",
                      yaxis_title="Margem de Graham (%, limitada a 300)", margin=dict(l=10, r=10, t=10, b=10),
                      legend=dict(orientation="h", y=-0.2))
    mostrar(fig, 560, 460)
    st.caption("★ = também aprovada por Bazin (dividendos ≥ 6% por 3 anos). Sem lucro positivo não há número "
               "de Graham: essas ações não aparecem no gráfico.")

    st.subheader("Oportunidades, pela ótica de Graham e Bazin")
    n_ap = int(f["Aprovada"].sum())
    ver_todas = st.toggle("Mostrar também as reprovadas", value=False, key="ver_reprovadas",
                          help="Por padrão a lista mostra só as ações aprovadas por Graham, por Bazin ou pelos dois.")
    st.caption(f"{n_ap} aprovadas por Graham ou Bazin" + (", seguidas das reprovadas." if ver_todas else
                                                       ". Ligue a chave acima para ver as demais.")
               + (" Colunas Graham e Bazin: quanto o preço pode subir até o nº de Graham e até o preço teto."
                  if CELULAR else "") + " Toque numa ação da tabela para abrir a análise.")
    ordem = {c: i for i, c in enumerate(CORES)}
    lista = (f if ver_todas else f[f["Aprovada"]]).assign(_o=f["Classificação de Graham"].map(ordem)).sort_values(["_o", "Margem de Graham %"],
                                                                                ascending=[True, False])
    lista = lista.assign(_s=lista["Selo"].map({"Graham + Bazin": 0, "Graham": 1, "Bazin": 1}).fillna(2)
                         ).sort_values(["_s", "_o", "Margem de Graham %"], ascending=[True, True, False])
    lista["Aprovada por"] = lista["Selo"].replace("", "—")
    gc = (["Ticker", "Aprovada por", "Margem de Graham %", "Margem Bazin %"] if CELULAR else
          ["Ticker", "Setor", "Aprovada por", "Preço (R$)", "Da máx. 52s %", "Nº de Graham (R$)", "Margem de Graham %",
           "Preço teto Bazin (R$)", "Margem Bazin %", "DY médio 3a %", "P/L médio 3a", "P/VPA",
           "Rendimento dos lucros %", "Prêmio sobre renda fixa %", "Anos seguidos de dividendos",
           "Critérios defensivos", "Classificação de Graham", "Classificação Bazin", "Sr. Mercado"])
    ev_op = st.dataframe(lista[gc], hide_index=True, on_select="rerun", selection_mode="single-cell", key=f"tab_oport_{ver_todas}",
                         width="stretch", height=min(480, 38 + 35 * max(len(lista), 1)),
                 column_config={
                     "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                     "Nº de Graham (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                     "Da máx. 52s %": st.column_config.NumberColumn("Da máx." if CELULAR else "Da máx. 52s",
                                                                    format="%.0f%%"),
                     "Margem de Graham %": st.column_config.NumberColumn("Graham" if CELULAR else "Margem de Graham",
                                                                         format="%+.0f%%"),
                     "P/L médio 3a": st.column_config.NumberColumn(format="%.1f"),
                     "P/VPA": st.column_config.NumberColumn(format="%.2f"),
                     "Rendimento dos lucros %": st.column_config.NumberColumn("L/P", format="%.1f%%"),
                     "Prêmio sobre renda fixa %": st.column_config.NumberColumn(
                         "L/P − renda fixa", format="%+.1f p.p."),
                     "Anos seguidos de dividendos": st.column_config.NumberColumn("Anos de dividendos"),
                     "Critérios defensivos": st.column_config.NumberColumn("Critérios defensivos",
                                                                         format="%d de 7"),
                     "Preço teto Bazin (R$)": st.column_config.NumberColumn("Preço teto Bazin", format="R$ %.2f"),
                     "Margem Bazin %": st.column_config.NumberColumn("Bazin" if CELULAR else "Margem Bazin",
                                                                     format="%+.0f%%"),
                     "DY médio 3a %": st.column_config.NumberColumn("Dividend yield", format="%.1f%%"),
                 })
    # Toque numa linha: abre a análise individual (só quando a seleção muda, para não reabrir a cada ação).
    ao_tocar(ev_op, lista[gc], "oport")
    n = len(aprov)
    setores_ap = aprov["Setor"].nunique()
    if n < 10:
        st.info(f"**Diversificação:** Graham pede de 10 a 30 ações (cap. 5) e Bazin, dividir o dinheiro em cotas "
                f"iguais entre as aprovadas. Hoje só {n} passam em Graham ou Bazin, de {setores_ap} setores. "
                "A margem de segurança funciona como um seguro: só é confiável numa carteira diversificada.")
    else:
        st.success(f"**Diversificação:** {n} ações aprovadas, de {setores_ap} setores. Graham recomenda "
                   "de 10 a 30 ações (cap. 5).")

with aba_bazin:
    ab = tab[tab["Bazin aprovada"]].sort_values("Margem Bazin %", ascending=False)
    cartoes([
        ("Aprovadas por Bazin", f"{len(ab)} de {len(tab)}", f"yield ≥ {dy_min:g}% nos 3 últimos anos", "verde",
         sorted(ab["Ticker"])),
        ("Faixa aceitável", f"{(tab['Classificação Bazin'] == 'Bazin: faixa aceitável (5–6%)').sum()}",
         "yield entre 5% e 6%", None, acoes_onde(tab["Classificação Bazin"] == "Bazin: faixa aceitável (5–6%)")),
        ("Abaixo do mínimo há 2 anos", f"{tab['Classificação Bazin'].str.startswith('Abaixo').sum()}",
         "Bazin venderia", "vermelho", acoes_onde(tab["Classificação Bazin"].str.startswith("Abaixo"))),
        ("Sem dividendos", f"{(tab['Classificação Bazin'] == 'Sem dividendos: ' + chr(39) + 'não existe' + chr(39)).sum()}",
         "“como se não existisse”", "vermelho",
         acoes_onde(tab["Classificação Bazin"] == "Sem dividendos: " + chr(39) + "não existe" + chr(39))),
    ])
    st.markdown(
        f"Para Bazin, **o dividendo é a única razão para ter ações**. O preço justo é no máximo **{100 / dy_min:.2f} "
        f"vezes o dividendo anual** (yield de {dy_min:g}%). Ele só comprava empresas que pagaram pelo menos isso nos "
        "**três últimos anos**, com regularidade e sem endividamento excessivo, e vendia quando o yield ficava abaixo "
        "do mínimo por dois períodos seguidos.")

    bz_ = tab[tab["Preço teto Bazin (R$)"].notna()].sort_values("Margem Bazin %", ascending=False).head(15)
    fig = go.Figure()
    fig.add_trace(go.Bar(y=bz_["Ticker"], x=bz_["Preço teto Bazin (R$)"] / bz_["Preço (R$)"] * 100, orientation="h",
                         marker_color=["#1f8a4c" if b_ else "#9aa4b2" for b_ in bz_["Bazin aprovada"]],
                         text=[f"{m_:+.0f}%" for m_ in bz_["Margem Bazin %"]], textposition="auto",
                         hovertext=bz_["Classificação Bazin"]))
    fig.add_vline(x=100, line_dash="dot", annotation_text="preço = preço teto")
    fig.update_layout(yaxis_autorange="reversed", margin=dict(l=10, r=10, t=30, b=10),
                      title="Preço teto em % do preço" if CELULAR else
                      "Preço teto de Bazin em % do preço atual (verde = aprovada)", xaxis_ticksuffix="%")
    mostrar(fig, 520, 440)
    st.caption("Margens muito altas costumam vir de um dividendo extraordinário que pode não se repetir. "
               "Bazin pedia regularidade: confira os 3 anos na Análise individual.")

    st.subheader("Tabela de dividendos")
    bc = (["Ticker", "DY médio 3a %", "Margem Bazin %", "Bazin"] if CELULAR else
          ["Ticker", "Setor", "Preço (R$)", "DY 12m %", "DY médio 3a %", "Dividendo médio 3a (R$)",
           "Preço teto Bazin (R$)", "Margem Bazin %", "Classificação Bazin", "Graham", "Da máx. 52s %"])
    st.dataframe(tab.sort_values("Margem Bazin %", ascending=False)[bc], hide_index=True, width="stretch",
                 height=480, column_config={
                     "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                     "DY 12m %": st.column_config.NumberColumn("Yield 12 meses", format="%.1f%%"),
                     "DY médio 3a %": st.column_config.NumberColumn("Yield 3 anos" if not CELULAR else "Yield",
                                                                    format="%.1f%%"),
                     "Dividendo médio 3a (R$)": st.column_config.NumberColumn("Dividendo médio", format="R$ %.2f"),
                     "Preço teto Bazin (R$)": st.column_config.NumberColumn("Preço teto", format="R$ %.2f"),
                     "Margem Bazin %": st.column_config.NumberColumn("Margem", format="%+.0f%%"),
                     "Da máx. 52s %": st.column_config.NumberColumn("Da máx. 52s", format="%.0f%%"),
                 })

    st.subheader("Carteira em cotas iguais")
    st.caption("Bazin: “Se houver dez empresas que lhe deem dividendos satisfatórios, ele aplica um décimo em cada "
               "uma delas. Se uma falir, o Investidor perde 10% do seu capital, jamais 100%.”")
    base = st.radio("Montar com", ["Aprovadas por Bazin", "Aprovadas por Graham ou Bazin"], horizontal=True)
    valor = st.number_input("Valor a investir (R$)", 0.0, 1e9, 10000.0, 500.0, key="valor_cotas")
    cart = ab if base == "Aprovadas por Bazin" else tab[tab["Aprovada"]]
    if cart.empty:
        st.info("Nenhuma ação aprovada hoje. Bazin: se nada paga o mínimo, a renda fixa é a melhor escolha.")
    else:
        cota = valor / len(cart)
        c_ = cart[["Ticker", "Preço (R$)", "DY médio 3a %", "Dividendo médio 3a (R$)"]].copy()
        c_["Cota (R$)"] = cota
        c_["Ações"] = (cota // c_["Preço (R$)"]).astype(int)
        c_["Investido (R$)"] = c_["Ações"] * c_["Preço (R$)"]
        c_["Dividendos/ano (R$)"] = c_["Ações"] * c_["Dividendo médio 3a (R$)"]
        tot_inv, tot_div = c_["Investido (R$)"].sum(), c_["Dividendos/ano (R$)"].sum()
        cartoes([("Empresas", f"{len(c_)}", f"R$ {cota:,.0f} em cada".replace(",", "."), None),
                 ("Investido", f"R$ {tot_inv:,.0f}".replace(",", "."), "ações inteiras", None),
                 ("Dividendos esperados/ano", f"R$ {tot_div:,.0f}".replace(",", "."),
                  f"{tot_div / tot_inv * 100:.1f}% ao ano, se a média de 3 anos se repetir" if tot_inv else "", "verde")])
        st.dataframe(c_.drop(columns=["Cota (R$)"]), hide_index=True, width="stretch", column_config={
            "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
            "DY médio 3a %": st.column_config.NumberColumn("Yield", format="%.1f%%"),
            "Dividendo médio 3a (R$)": st.column_config.NumberColumn("Div./ação", format="R$ %.2f"),
            "Investido (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
            "Dividendos/ano (R$)": st.column_config.NumberColumn(format="R$ %.2f")})
        if len(c_) < 10:
            st.warning(f"Só {len(c_)} empresas: Bazin e Graham falam em pelo menos 10 para diluir o risco.")

with aba_rank:
    st.subheader(f"{len(f)} ações · por {horizonte.lower()}")
    top = f.head(10 if CELULAR else 20)
    dica = [f"<b>{t_}</b><br>Pontuação de queda: {p_:.0f} de 100<br>Hoje: {d_:+.1f}% · 1 mês: {m_:+.1f}%"
            f"<br>Desde a máxima de 52 semanas: {x_:+.1f}%"
            for t_, p_, d_, m_, x_ in zip(top["Ticker"], top["Pontuação de queda"], top["Dia %"], top["1 mês %"],
                                          top["Da máx. 52s %"])]
    if horizonte == "Pontuação de queda":
        # Barra = a própria pontuação (0 a 100), na mesma ordem da lista. Mais escura = queda mais intensa.
        fig = go.Figure(go.Bar(
            x=top["Pontuação de queda"], y=top["Ticker"], orientation="h",
            marker=dict(color=top["Pontuação de queda"], colorscale="Reds", cmin=0, cmax=100),
            text=[f"{v:.0f}" for v in top["Pontuação de queda"]], textposition="outside", cliponaxis=False,
            hovertext=dica, hoverinfo="text"))
        fig.update_layout(title="Quedas mais intensas (pontuação de 0 a 100)",
                          xaxis=dict(range=[0, 105], title="Pontuação de queda"))
        st.caption("A **pontuação de queda** resume, de 0 a 100, o quanto a ação está apanhando: soma a queda do "
                   "dia, da semana e do mês, a distância da máxima de 52 semanas, o RSI e a distância da média de "
                   "200 dias. Quanto **maior** e mais **escura** a barra, mais forte a queda. Toque numa barra para "
                   "abrir a análise da ação.")
    else:
        # Barra = a variação do período escolhido, da maior queda para a menor.
        vals = top[horizonte]
        fig = go.Figure(go.Bar(
            x=vals, y=top["Ticker"], orientation="h",
            marker_color=["#c23b3b" if v < 0 else "#2e9e5b" for v in vals],
            text=[f"{v:+.1f}%" for v in vals], textposition="outside", cliponaxis=False,
            hovertext=dica, hoverinfo="text"))
        fig.add_vline(x=0, line_width=1, line_color="#9aa4b2")
        lim = max(abs(vals.min()), abs(vals.max()), 1) * 1.25
        fig.update_layout(title=f"Maiores quedas · {horizonte.removesuffix(' %').replace('Da máx. 52s', 'desde a máxima de 52 semanas')}",
                          xaxis=dict(range=[min(vals.min() * 1.25, 0), max(vals.max() * 1.25, 0) or lim * 0.1],
                                     ticksuffix="%", title="Variação (%)"))
        st.caption("Barras **vermelhas** = caiu no período; **verdes** = subiu. A maior queda fica no topo. "
                   "Toque numa barra para abrir a análise da ação.")
    fig.update_layout(yaxis_autorange="reversed", margin=dict(l=10, r=30, t=40, b=10), barcornerradius=4,
                      bargap=0.3, plot_bgcolor="rgba(0,0,0,0)",
                      xaxis_gridcolor="rgba(128,128,128,.15)", showlegend=False)
    mostrar(fig, max(300, 28 * len(top)), 420, clique=f"rank_{horizonte}")

    cols = ["Ticker", "Setor", "Preço (R$)", "Dia %", "5 dias %", "1 mês %", "3 meses %", "12 meses %",
            "Da máx. 52s %", "RSI 14", "vs MM200 %", "Volume x média", "Pontuação de queda", "Sinais"]
    if CELULAR:
        cols = ["Ticker", "Dia %", "1 mês %", "Da máx. 52s %", "Pontuação de queda"]
    pct = {k: st.column_config.NumberColumn(format="%.2f%%") for k in cols if k.endswith("%")}
    st.caption("Toque numa ação da tabela para abrir a análise.")
    ev_rk = st.dataframe(
        f[cols], hide_index=True, width="stretch", height=420 if CELULAR else 520,
        on_select="rerun", selection_mode="single-cell", key=f"tab_rank_{horizonte}_{len(f)}",
        column_config={**pct,
                       "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                       "RSI 14": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
                       "Volume x média": st.column_config.NumberColumn(format="%.1fx"),
                       "Pontuação de queda": st.column_config.ProgressColumn(min_value=0, max_value=100,
                                                                             format="%.0f")})
    ao_tocar(ev_rk, f[cols], "rank")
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
    tk = st.selectbox("Ação", opcoes,
                      format_func=lambda t_: f"{t_} · {nome_empresa(t_)}" if nome_empresa(t_) else t_)
    analise_individual(tk)

with aba_licoes:
    st.markdown("""
#### Benjamin Graham, *O Investidor Inteligente*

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

#### Décio Bazin, *Faça Fortuna com Ações, Antes que Seja Tarde*

**Dividendos, a única motivação.** “Para mim, ação sem dividendo é como se não existisse.” O índice central é o
**cash-yield** (dividendo anual ÷ preço). Empresas sem dividendos aparecem aqui como “não existe”.

**A regra dos 6%.** Qualquer aplicação precisa render pelo menos 6% ao ano para ser investimento remunerativo.
Se nenhuma ação paga isso, Bazin manda sair da Bolsa e ficar na renda fixa. A taxa é ajustável na lateral.

**O preço justo (preço teto).** No máximo **16,67 vezes o dividendo anual** (100 ÷ 6). Entre 16,67 e 20 vezes
(yield de 6% a 5%) ainda é aceitável. O app usa o dividendo médio dos 3 últimos anos completos.

**Como ele selecionava:**
1. Pré-qualificação: yield de pelo menos 6%.
2. Qualificação: os **três últimos dividendos** com yield de pelo menos 6%, pagos com regularidade, e sem
   endividamento excessivo ou dados suspeitos.
3. Compra das aprovadas **em cotas iguais de dinheiro**.
4. Acompanhamento: **vender** quando o yield fica abaixo de 6% em dois períodos seguidos, ou diante de notícias
   que ameacem o lucro.

**Crashes necessários.** Para Bazin, os crashes são “salutares”: derrubam as ações até preços remunerativos.
Por isso uma ação que caiu e voltou a pagar 6% ou mais entra na lista do Sr. Mercado deprimido.

**Contra a “tecnomania”.** Bazin critica médias móveis, índice de força relativa e gráficos como base de decisão.
O app mantém esses indicadores só como contexto.

#### Onde Graham e Bazin se encontram
- Os dois separam **investimento de especulação** e desconfiam das modas do mercado.
- Os dois querem **margem**: Graham no preço em relação a lucro e patrimônio; Bazin no preço em relação ao
  dividendo.
- Os dois exigem **histórico**: Graham, 20 anos de dividendos; Bazin, três anos seguidos de bom yield.
- Os dois **diversificam**: 10 a 30 ações para Graham; cotas iguais para Bazin.
- As ações com o selo **Graham + Bazin** passam nos dois testes ao mesmo tempo.

#### Limitações honestas
- Bazin não define “endividamento excessivo” com um número; o app usa dívida de longo prazo maior que o
  patrimônio como alerta. Bancos ficam fora desse teste.
- O yield de cada ano usa o preço médio daquele ano; dividendos extraordinários podem inflar a média.
- Lucros de 10 anos, receita e balanço vêm das demonstrações entregues à **CVM** (DFP e ITR), em reais.
  Os proventos dos últimos meses vêm da **B3**, com a data com e o valor de cada classe de ação; como a B3
  mostra só cerca de um ano, os anos anteriores vêm do Yahoo. LPA, VPA e cotações vêm do Yahoo, e o
  Investidor10 cobre o que faltar.
- O lucro usado é o atribuído aos sócios da controladora; o patrimônio é o consolidado.
- Bancos e seguradoras não têm ativo/passivo circulante; o critério 2 não se aplica a eles.
- Nada aqui substitui ler os relatórios da empresa, como o próprio Graham recomenda.
""")

st.divider()
st.caption("Como ler: **Pontuação de queda** (0–100) combina variação do dia, 5 dias, 1 mês, distância da máxima "
           "de 52 semanas, RSI e distância da MM200. Ação que caiu muito não está necessariamente barata — "
           "verifique fundamentos e notícias antes de qualquer decisão.")
