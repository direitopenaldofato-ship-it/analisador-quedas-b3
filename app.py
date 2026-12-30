"""Analisador de Quedas B3 — rode com:  streamlit run app.py"""
import numpy as np
import pandas as pd
import recomendacao as rc
import sr_mercado as sm
import dividendos as dv
import ranking as rk
import robos as rbs
import hoje as hj
import oficiais as of
import openfinance as ofn
import rentabilidade as rb
import setores as se
import licoes as lv
import ficha as fi
import promocao as pm
import painel as ptl
import feriados as fer
import carteira as ct
import queda as qd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import contextlib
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
for _m in (fer, do, i10, a, g, gd, bd, bz, pl, pc, rc, sm, dv, rk, se, lv, fi, pm, ptl, ct, qd, of, rb, hj, ofn, rbs):
    importlib.reload(_m)
VERSAO_DADOS = 6   # mude ao alterar os dados baixados (preços ou fundamentos), para invalidar o cache

from pathlib import Path

from PIL import Image

_ICONE = Path(__file__).parent / "static" / "icone-512.png"
st.set_page_config(page_title="Quedas B3", page_icon=Image.open(_ICONE) if _ICONE.exists() else "📈",
                   layout="wide", initial_sidebar_state="auto")

def _script(html: str) -> None:
    """Executa um <script> na página (sem nada visível). st.iframe substitui components.html, que o Streamlit vai
    remover; nas versões antigas, sem st.iframe, usa o recurso anterior."""
    if hasattr(st, "iframe"):
        st.iframe(html, height=1)
    else:
        import streamlit.components.v1 as components
        components.html(html, height=0)


# Ícone e nome para "Adicionar à Tela de Início" no iPhone. No Streamlit Cloud o app roda dentro de uma
# página externa (mesmo domínio); o Safari lê o apple-touch-icon dessa página, então o inserimos lá.
URL_ICONE = ("https://raw.githubusercontent.com/direitopenaldofato-ship-it/analisador-quedas-b3/main/"
             "static/icone-180.png?v=3")
_script(f"""<script>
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
</script>""")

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
/* abas principais: grade de 3 colunas, ícone em cima do nome, a aberta em destaque */
[role="tablist"]{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px!important;
padding:6px 0 12px!important;overflow:visible!important;width:100%}
@media (min-width:900px){[role="tablist"]{grid-template-columns:repeat(9,minmax(0,1fr))}}
[role="tablist"]::-webkit-scrollbar{display:none}
[role="tablist"]::after,[role="tablist"]::before,[data-testid="stTab"]::after,[data-testid="stTab"]::before{display:none!important}
[data-testid="stTabs"] .react-aria-SelectionIndicator{display:none!important}
[data-testid="stTab"]{display:flex!important;align-items:center;justify-content:center;min-width:0;min-height:66px;
height:auto!important;padding:8px 4px!important;margin:0!important;background:rgba(128,128,128,.07);
border:1px solid rgba(128,128,128,.20);border-radius:15px;white-space:normal;transition:background .15s,box-shadow .15s}
[data-testid="stTab"] [data-testid="stMarkdownContainer"]{width:100%}
[data-testid="stTab"] p{font-size:.72rem!important;font-weight:700;margin:0!important;line-height:1.15;
text-align:center!important;-webkit-hyphens:none!important;hyphens:none!important;overflow-wrap:normal}
[data-testid="stTab"] p::before{display:block;font-size:1.35rem;line-height:1;margin:0 0 5px}
[data-testid="stTab"][aria-selected="true"]{background:linear-gradient(135deg,#d64545 0%,#a8326e 100%);
border-color:transparent;box-shadow:0 4px 12px rgba(214,69,69,.32)}
[data-testid="stTab"][aria-selected="true"] p{color:#fff!important}
[data-testid="stTab"][data-key="0"] p::before{content:"🗓️"}[data-testid="stTab"][data-key="1"] p::before{content:"🏷️"}[data-testid="stTab"][data-key="2"] p::before{content:"💼"}[data-testid="stTab"][data-key="3"] p::before{content:"🎭"}[data-testid="stTab"][data-key="4"] p::before{content:"💰"}[data-testid="stTab"][data-key="5"] p::before{content:"📉"}[data-testid="stTab"][data-key="6"] p::before{content:"🏭"}[data-testid="stTab"][data-key="7"] p::before{content:"🔎"}[data-testid="stTab"][data-key="8"] p::before{content:"📚"}
/* seletores de seção: trilho cinza com a opção escolhida em destaque, no estilo do iPhone */
[role="radiogroup"]:has(> button[data-variant="segmented_control"]){background:rgba(128,128,128,.12);border-radius:13px;
padding:3px;gap:3px!important}
button[data-variant="segmented_control"]{border:none!important;border-radius:10px!important;background:transparent!important;
box-shadow:none!important;min-height:34px}
button[data-variant="segmented_control"] p{font-weight:600}
button[data-variant="segmented_control"][aria-checked="true"]{background:#fff!important;color:#d64545!important;
box-shadow:0 1px 5px rgba(0,0,0,.16)!important}
button[data-variant="segmented_control"][aria-checked="true"] p{color:#d64545!important;font-weight:750}
/* pílulas de filtro: cinza claro e a escolhida preenchida */
button[data-variant="pills"]{border-radius:999px!important;border:1px solid rgba(128,128,128,.22)!important;
background:rgba(128,128,128,.06)!important}
button[data-variant="pills"][data-selected="true"],button[data-variant="pills"][aria-pressed="true"]{background:linear-gradient(135deg,#d64545 0%,#a8326e 100%)!important;
border-color:transparent!important;box-shadow:0 2px 8px rgba(214,69,69,.28)!important}
button[data-variant="pills"][data-selected="true"] p,button[data-variant="pills"][aria-pressed="true"] p{color:#fff!important}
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
.gna.gdu{border-left-color:#d07a00}
.gmb{display:flex;align-items:flex-end;gap:3px;height:42px;margin:8px 0 2px;border-bottom:1px solid rgba(128,128,128,.3)}
.gmb div{flex:1;height:100%;display:flex;align-items:flex-end}.gmb i{display:block;width:100%;border-radius:3px 3px 0 0}
.gtb{width:100%;border-collapse:collapse;font-size:.84rem;margin:8px 0 2px}
.gtb td,.gtb th{border:none;border-bottom:1px solid rgba(128,128,128,.15);padding:4px 3px;text-align:right;white-space:nowrap}
.gtb td:first-child,.gtb th:first-child{text-align:left;white-space:normal}.gtb th{font-size:.7rem;opacity:.7;font-weight:600}
.gtb tr.gpa td{opacity:.75;font-style:italic}
.gfx{display:flex;gap:2px;margin:8px 0 2px}.gfx i{flex:1;height:16px;border-radius:3px}
.gfl{display:flex;justify-content:space-between;font-size:.72rem;opacity:.75}
.gfk{display:flex;flex-wrap:wrap;gap:2px 10px;font-size:.72rem;opacity:.8;margin-top:3px}
.gfk i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:3px;vertical-align:middle}
.rc{background:rgba(128,128,128,.09);border-radius:14px;padding:14px 16px;margin:0 0 12px}
.rc h4{margin:0 0 2px!important;padding:0!important;font-size:1.08rem!important}
.rc .rs{font-size:.82rem;opacity:.75;margin-bottom:6px}
.rr{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:9px 0;
border-bottom:1px solid rgba(128,128,128,.25)}.rr:last-of-type{border-bottom:none}
.rl{font-weight:600}.rv{text-align:right;font-weight:600}.rv small{display:block;font-weight:400;opacity:.75}
.rc details{font-size:.82rem;opacity:.85;margin-top:2px}.rc details summary{cursor:pointer}
.rbar{position:relative;height:8px;border-radius:4px;background:rgba(128,128,128,.2);margin:18px 30px 44px}
.rbar .rf{position:absolute;top:0;height:8px;border-radius:4px;background:#3b6fd6;opacity:.35}
.rbar .rp{position:absolute;top:-7px;width:3px;height:22px;border-radius:2px}
.rbar .rt{position:absolute;font-size:.72rem;white-space:nowrap;transform:translateX(-50%);text-align:center;line-height:1.2;opacity:.8}
.rleg{display:flex;align-items:center;gap:8px;margin:4px 0;font-size:.92rem}.rleg span:nth-child(2){flex:1}.rsq{width:4px;height:16px;border-radius:2px;flex:none}
.rdist{display:flex;align-items:center;gap:8px;margin:5px 0}.rdist .rn{width:72px;font-weight:600}
.rdist .rb{flex:1;height:10px;border-radius:5px;background:rgba(128,128,128,.18);overflow:hidden}
.rdist .rb div{height:10px}.rdist .rq{width:56px;text-align:right;font-size:.9rem}
.rfo{font-size:.78rem;opacity:.7;margin-top:8px}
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


ABAS = ["Hoje", "Ações em promoção", "Minha carteira", "Sr. Mercado × valor", "Dividendos (Bazin)", "Ranking de quedas",
        "Quedas por setor", "Análise individual", "Lições"]


def link_acao(t: str) -> str:
    """Link que recarrega o app abrindo a análise individual da ação (mantém o universo e a aba abertos)."""
    from urllib.parse import quote
    aba_ = st.query_params.get("aba")
    return (f"?acao={t}" + ("" if so_besst else "&todos=1")
            + (f"&aba={quote(aba_)}" if aba_ and aba_ in ABAS else ""))


def acoes_onde(mask):
    """Tickers onde a condição é verdadeira, em ordem alfabética (para os cartões clicáveis)."""
    return sorted(tab.loc[mask, "Ticker"]) if not isinstance(mask, list) else mask


def sinal(x):
    return "verde" if x >= 0 else "vermelho"


def mostrar(fig, altura_pc, altura_cel=None, clique=None, tk_de="y", leg_y=None):
    """Plota com altura adequada e sem capturar o toque (deixa a página rolar no celular).
    clique = nome: tocar numa barra/ponto abre a análise da ação (o ticker vem do eixo y)."""
    fig.update_layout(height=(altura_cel or altura_pc) if CELULAR else altura_pc, separators=",.")
    if CELULAR:
        tem_eixo = bool(fig.layout.xaxis.title.text)
        fig.update_layout(dragmode=False, legend=dict(orientation="h", y=leg_y if leg_y is not None else
                                                      (-0.35 if tem_eixo else -0.12)))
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
    if pts and tk_de == "customdata":
        cd_ = pts[0].get("customdata")
        tk = cd_[0] if isinstance(cd_, (list, tuple)) and cd_ else cd_
    else:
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


@st.cache_data(ttl=900, show_spinner=False)
def hora_carga(tickers: tuple[str, ...], versao: int = VERSAO_DADOS):
    """Hora em que as cotações guardadas foram baixadas (mesmo prazo do cache de carregar)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("America/Sao_Paulo"))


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


# ---------------- Minha carteira (guardada no navegador) ----------------
# A carteira fica no localStorage do aparelho (com cópia num cookie). Ao abrir o app, um script lê o que está
# guardado e o entrega ao Python por um campo escondido ("ct_sync"). Enquanto o Python não recebeu a carteira
# guardada ("cart_auth" falso), o script nunca a substitui: junta as compras novas da sessão ao que já estava lá.
if "cart" not in st.session_state:
    st.session_state["cart"], st.session_state["cart_auth"] = [], False
_ct_in = st.session_state.get("ct_sync") or ""
if _ct_in and _ct_in != st.session_state.get("ct_sync_ok"):
    st.session_state["ct_sync_ok"] = _ct_in
    if _ct_in.startswith("!"):
        st.session_state["ct_erro"] = _ct_in[1:]
    else:                                            # "~": o aparelho não tinha carteira guardada
        st.session_state["cart"] = ct.ler(_ct_in) if _ct_in != "~" else st.session_state.get("cart", [])
        st.session_state["cart_auth"] = True
        st.session_state.pop("ct_erro", None)

# ---------------- Barra lateral ----------------
HORIZONTES = ["Pontuação de queda", "Dia %", "5 dias %", "1 mês %", "3 meses %", "6 meses %", "12 meses %",
              "Da máx. 52s %"]
SB_PADRAO = {"sb_cel": CELULAR, "sb_besst": "todos" not in st.query_params, "sb_besst_sel": list(a.BESST),
             "sb_setores": list(a.SETORES), "sb_extras": "", "sb_rf": 12.0, "sb_rec": 4.0, "sb_dy": 6.0,
             "sb_aprov": False, "sb_hor": "Pontuação de queda", "sb_qmin": 0, "sb_rsi": False, "sb_mm": False}
for _k, _v in SB_PADRAO.items():
    st.session_state.setdefault(_k, _v)


def _sb_restaurar():
    for k_, v_ in SB_PADRAO.items():
        st.session_state[k_] = list(v_) if isinstance(v_, list) else v_


def _sb_limpar_filtros():
    for k_ in ("sb_aprov", "sb_hor", "sb_qmin", "sb_rsi", "sb_mm"):
        st.session_state[k_] = SB_PADRAO[k_]


SB_CSS = """<style>
.sbs{border:1px solid rgba(128,128,128,.25);border-radius:12px;padding:9px 11px;margin:6px 0 8px;font-size:.8rem}
.sbs .ln{display:flex;justify-content:space-between;gap:6px;margin:2px 0}
.sbs .ok{color:#1f8a4c;font-weight:700}.sbs .av{color:#c23b3b;font-weight:700}
.sbc{display:flex;flex-wrap:wrap;gap:4px;margin:4px 0 2px}
.sbc span{border-radius:10px;padding:1px 8px;font-size:.72rem;background:rgba(59,111,214,.12);color:#3b6fd6}
.sbc span.n{background:rgba(128,128,128,.14);color:inherit;opacity:.8}
.sbt{font-size:.78rem;line-height:1.35;margin:2px 0 6px}.sbt div{margin:3px 0}
/* lateral: fundo, seções em cartões */
[data-testid="stSidebar"]{background-image:linear-gradient(180deg,rgba(124,58,237,.07) 0%,rgba(214,69,69,.035) 55%,
rgba(128,128,128,0) 100%)}
[data-testid="stSidebar"] [data-testid="stExpander"] details{border-radius:15px;border:1px solid rgba(128,128,128,.16);
background:rgba(255,255,255,.72);box-shadow:0 1px 8px rgba(40,20,80,.05)}
[data-testid="stSidebar"] [data-testid="stExpander"] summary{padding-top:.7rem;padding-bottom:.7rem}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p{font-weight:700;font-size:.92rem}
.lat-hd{display:flex;align-items:center;gap:11px;margin:-10px 0 2px}
.lat-hd .lg{width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;
font-size:1.65rem;background:linear-gradient(145deg,rgba(124,58,237,.2) 0%,rgba(214,69,69,.15) 100%);
box-shadow:0 2px 10px rgba(124,58,237,.16)}
.lat-hd b{display:block;font-size:1.1rem;line-height:1.1;letter-spacing:-.01em}
.lat-hd .t2{display:inline-block;font-size:.64rem;font-weight:800;letter-spacing:.09em;text-transform:uppercase;
margin-top:3px;background:linear-gradient(90deg,#7c3aed 0%,#d64545 100%);-webkit-background-clip:text;
background-clip:text;color:transparent;-webkit-text-fill-color:transparent}
.lat-hd small{display:block;font-size:.7rem;opacity:.62;line-height:1.3;margin-top:2px}
.lat-cd{border-radius:15px;border:1px solid rgba(128,128,128,.16);background:rgba(255,255,255,.72);
box-shadow:0 1px 8px rgba(40,20,80,.05);padding:11px 12px;margin:2px 0;font-size:.8rem;text-align:left}
.lat-cd .hd{display:flex;align-items:center;gap:7px;margin-bottom:9px}
.lat-cd .hd b{font-size:.86rem}.lat-cd .hd small{margin-left:auto;font-size:.7rem;opacity:.6;white-space:nowrap}
.lat-cd .dot{width:9px;height:9px;border-radius:50%;flex:none}
.lat-cd .k2{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.lat-cd .k2>div{border-radius:11px;padding:7px 9px;background:rgba(128,128,128,.07);min-width:0}
.lat-cd .k2 small{display:block;font-size:.64rem;opacity:.65;font-weight:700;letter-spacing:.02em}
.lat-cd .k2 b{display:block;font-size:1.02rem;line-height:1.25;margin-top:1px}
.lat-cd .br{height:6px;border-radius:99px;background:rgba(128,128,128,.14);overflow:hidden;margin:9px 0 2px}
.lat-cd .br i{display:block;height:100%;border-radius:99px}
.lat-cd .fx{display:flex;flex-wrap:wrap;gap:4px;align-items:center;margin-top:7px;font-size:.7rem}
.lat-cd .fx em{font-style:normal;opacity:.6;margin-right:2px}
.lat-cd .fx span{border-radius:99px;padding:1px 8px;background:rgba(128,128,128,.1);font-weight:700}
.lat-cd .fx span.on{background:rgba(59,111,214,.12);color:#3b6fd6}
.lat-cd .fx span.av{background:rgba(194,59,59,.1);color:#c23b3b}
.lat-cd .rw{display:grid;grid-template-columns:1.5rem minmax(0,1fr);gap:2px 6px;align-items:start;padding:6px 0;
border-bottom:1px solid rgba(128,128,128,.1)}
.lat-cd .rw:last-of-type{border-bottom:none}
.lat-cd .rw .i{font-size:.95rem;line-height:1.2}
.lat-cd .rw small{display:block;font-size:.64rem;opacity:.6;font-weight:700;letter-spacing:.03em;text-transform:uppercase}
.lat-cd .rw b{font-size:.8rem;font-weight:700}
.lat-cd .rw .fx{margin-top:3px}
.lat-cd .ps{display:flex;justify-content:space-between;align-items:baseline;margin-top:8px;font-size:.74rem}
.lat-cd .ps b{font-size:.95rem}
.lat-sec{font-size:.66rem;font-weight:800;letter-spacing:.09em;text-transform:uppercase;opacity:.55;margin:8px 0 -6px 2px}
.lat-lv{display:grid;gap:6px;margin:4px 0 2px}
.lat-lv div{border-radius:11px;padding:8px 10px;font-size:.76rem;line-height:1.4;border-left:3px solid}
.lat-uso{counter-reset:p;margin:2px 0}
.lat-uso div{display:grid;grid-template-columns:1.45rem minmax(0,1fr);gap:8px;align-items:start;font-size:.78rem;
line-height:1.4;margin:0 0 8px}
.lat-uso div::before{counter-increment:p;content:counter(p);width:1.45rem;height:1.45rem;border-radius:50%;
display:flex;align-items:center;justify-content:center;font-size:.7rem;font-weight:800;color:#fff;
background:linear-gradient(135deg,#7c3aed 0%,#d64545 100%)}
.lat-ft{font-size:.68rem;opacity:.55;text-align:center;line-height:1.5;margin:6px 4px 0}
</style>"""

def _sbn(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


sb = st.sidebar
sb.markdown(SB_CSS + '<div class="lat-hd sbb"><div class="lg">🎭</div><div><b>Senhor Mercado</b>'
            '<span class="t2">Maníaco depressivo</span><small>Graham + Bazin: ações que caíram e valem a pena</small>'
            '</div></div>', unsafe_allow_html=True)
_sb_status = sb.container()          # preenchido depois que os dados chegam
_sb_resumo = sb.container()          # filtros ativos e quantas ações passam
sb.markdown('<div class="lat-sec">⚙️ Ajustes</div>', unsafe_allow_html=True)

with sb.expander("🧭 Universo de ações"):
    so_besst = st.toggle("Analisar só os setores do BESST", key="sb_besst",
                         help="Bancos, Energia elétrica, Seguros, Saneamento e Telecomunicações, "
                              "os setores perenes preferidos por quem investe para receber dividendos.")
    if so_besst:
        besst_sel = st.multiselect("Setores do BESST", list(a.BESST), key="sb_besst_sel",
                                   help="\n\n".join(f"**{n_}:** {d_['desc']}" for n_, d_ in a.BESST.items()))
        universo = [t for s in besst_sel for t in a.BESST[s]["tickers"]]
        st.markdown('<div class="sbc">' + "".join(
            f'<span class="n">{nome} · {len(d["tickers"])}</span>' for nome, d in a.BESST.items()
            if nome in besst_sel) + '</div>', unsafe_allow_html=True)
    else:
        setores = st.multiselect("Setores", list(a.SETORES), key="sb_setores")
        universo = [t for s in setores for t in a.SETORES[s]]
    extras = st.text_input("Tickers extras (separados por vírgula)", placeholder="ex.: CASH3, LWSA3",
                           key="sb_extras")
    _extras = [t.strip().upper().replace(".SA", "") for t in extras.replace(";", ",").split(",") if t.strip()]
    universo += _extras
    universo = tuple(dict.fromkeys(universo))
    st.caption(f"**{len(universo)}** {'ação' if len(universo) == 1 else 'ações'} no universo"
               + (f", com {len(_extras)} extra{'s' if len(_extras) != 1 else ''}" if _extras else "")+ ".")

with sb.expander("📚 Critérios dos livros"):
    taxa_rf = st.number_input(
        "Taxa da renda fixa de referência (% a.a.)", 0.0, 30.0, step=0.25, key="sb_rf",
        help="Graham compara o rendimento dos lucros (L/P) com os juros de títulos de boa qualidade (cap. 14 e 20). "
             "Use a taxa atual de um título prefixado do Tesouro.")
    dy_min = st.number_input(
        "Dividend yield mínimo de Bazin (% a.a.)", 1.0, 20.0, step=0.5, key="sb_dy",
        help="Bazin: 'qualquer ativo financeiro deve render no mínimo 6% anuais para ser considerado "
             "investimento remunerativo'. O preço teto é o dividendo × 100 ÷ esta taxa (16,67× a 6%).")
    receita_min = st.number_input(
        "Receita mínima para 'tamanho adequado' (R$ bi)", 0.0, 100.0, step=0.5, key="sb_rec",
        help="Graham pedia US$ 100 milhões de vendas em 1972, cerca de R$ 4 bilhões hoje.") * 1e9
    st.markdown(
        '<div class="lat-lv">'
        f'<div style="border-color:#3b6fd6;background:rgba(59,111,214,.07)">📘 <b>Graham:</b> o rendimento dos lucros '
        f'(L/P) é comparado com {_sbn(taxa_rf, 2)}% da renda fixa; empresa de bom tamanho fatura ao menos '
        f'R$ {_sbn(receita_min / 1e9, 1)} bi.</div>'
        f'<div style="border-color:#1f8a4c;background:rgba(31,138,76,.07)">📗 <b>Bazin:</b> preço teto = dividendo anual × '
        f'{_sbn(100 / dy_min, 2)} (para render {_sbn(dy_min, 1)}% ao ano).</div></div>', unsafe_allow_html=True)

with sb.expander("📉 Filtros de queda"):
    st.caption("Valem para o Ranking de quedas, as Oportunidades (Sr. Mercado × valor) e, se você ligar, "
               "a Análise individual.")
    so_graham = st.checkbox("Só aprovadas por Graham ou Bazin", key="sb_aprov")
    horizonte = st.selectbox("Ordenar por", HORIZONTES, key="sb_hor")
    queda_min = st.slider("Queda mínima no horizonte escolhido (%)", 0, 60, key="sb_qmin",
                          disabled=horizonte == "Pontuação de queda",
                          help="Escolha um horizonte acima (Dia %, 1 mês %…) para usar a queda mínima.")
    if horizonte == "Pontuação de queda":
        queda_min = 0
    so_sobrevendidas = st.checkbox("Só sobrevendidas (RSI < 30)", key="sb_rsi")
    so_abaixo_mm200 = st.checkbox("Só abaixo da MM200", key="sb_mm")
    st.button("Limpar filtros", on_click=_sb_limpar_filtros, width="stretch")

with sb.expander("⚙️ Exibição e dados"):
    CELULAR = st.toggle("Visão compacta (celular)", key="sb_cel",
                        help="Ligada automaticamente no iPhone: tabelas e gráficos mais enxutos.")
    if st.button("🔄 Atualizar dados agora", width="stretch",
                 help="Cotações ficam guardadas por 15 minutos e balanços por um dia. Este botão busca tudo de novo."):
        st.cache_data.clear()
        st.toast("Buscando dados novos…")
    st.button("↩️ Restaurar padrões", on_click=_sb_restaurar, width="stretch",
              help="Volta ao BESST, renda fixa de 12%, yield mínimo de 6% e sem filtros.")



@st.cache_data(ttl=900, show_spinner=False)
def _robos_execucoes():
    return rbs.execucoes()


def _quadro_robos():
    """Última execução de cada robô do GitHub (regras em robos.py, as mesmas do vigia que avisa no iPhone)."""
    from datetime import datetime
    from html import escape
    estado, _ = carregar_alertas()
    sit = rbs.situacao(datetime.now(rbs.BRT), (estado or {}).get("atualizado"), do.atualizado("b3"),
                       _robos_execucoes())
    ruins = sum(s["estado"] in ("atrasado", "falhou") for s in sit)
    with sb.expander("🤖 Robôs" + (f" · 🔴 {ruins} com problema" if ruins else "")):
        icone = {"ok": "🟢", "atrasado": "🔴", "falhou": "🔴", "sem": "⚪"}
        st.markdown('<div class="sbs">' + "".join(
            f'<div class="ln"><span>{icone[s["estado"]]} {escape(s["nome"])}</span></div>'
            f'<div class="ln" style="margin-bottom:7px"><span style="opacity:.7">{escape(s["ultima"])}</span>'
            f'<span class="{"av" if s["estado"] in ("atrasado", "falhou") else "ok" if s["estado"] == "ok" else ""}">'
            f'{s["texto"]}</span></div>' for s in sit) + '</div>', unsafe_allow_html=True)
        st.caption("Última execução, no horário de Brasília. Se um robô parar ou falhar, você recebe um aviso no "
                   "iPhone pelo mesmo tópico do ntfy dos alertas.")


try:
    _quadro_robos()
except Exception:                    # o quadro é só informativo: nunca derruba o app
    pass

with sb.expander("❓ Como usar"):
    st.markdown(
        '<div class="lat-uso">'
        '<div><span>Comece em <b>Ações em promoção</b>: são as que os dois livros comprariam hoje.</span></div>'
        '<div><span>Toque num ticker para abrir a <b>análise completa</b>, com nota, Graham, Bazin e gráfico.</span></div>'
        '<div><span>Em <b>Sr. Mercado × valor</b> veja quem caiu muito e ainda tem margem de segurança.</span></div>'
        '<div><span><b>Dividendos (Bazin)</b> mostra o preço teto e a renda; <b>Lições</b> explica os conceitos.</span></div>'
        '<div><span>Ajuste a taxa da renda fixa quando os juros mudarem: ela muda as contas dos dois livros.</span></div>'
        '</div>', unsafe_allow_html=True)
sb.markdown('<div class="lat-ft">📘 O Investidor Inteligente · 📗 Faça Fortuna com Ações<br>Dados públicos de Yahoo, '
            'CVM e B3. Não é recomendação de investimento.</div>', unsafe_allow_html=True)

st.markdown("""<style>
.apph{display:flex;align-items:center;gap:14px;margin:22px 0 10px}
.apph .ic{width:64px;height:64px;flex:none;border-radius:19px;display:flex;align-items:center;justify-content:center;
font-size:2.3rem;background:linear-gradient(145deg,rgba(124,58,237,.18) 0%,rgba(214,69,69,.14) 100%);
box-shadow:0 3px 12px rgba(124,58,237,.16)}
.apph .t1{font-size:2rem;font-weight:800;line-height:1.05;letter-spacing:-.02em}
.apph .t2{font-size:1.02rem;font-weight:800;line-height:1.25;letter-spacing:.06em;text-transform:uppercase;margin-top:3px;
background:linear-gradient(90deg,#7c3aed 0%,#d64545 100%);-webkit-background-clip:text;background-clip:text;
color:transparent;-webkit-text-fill-color:transparent;display:inline-block}
.aps{font-size:.86rem;opacity:.68;line-height:1.5;margin:0 0 14px;text-align:left}
.aps .lv{display:flex;flex-wrap:wrap;gap:5px;margin-top:7px}
.aps .lv span{border-radius:999px;padding:2px 9px;font-size:.74rem;font-weight:700;background:rgba(128,128,128,.11)}
</style><div class="apph"><div class="ic">🎭</div><div><div class="t1">Senhor Mercado</div>
<div class="t2">Maníaco depressivo</div></div></div>
<div class="aps">Compre do Sr. Mercado quando ele está deprimido, mas só com margem de segurança (Graham) e
dividendos de pelo menos 6% (Bazin).<div class="lv"><span>📘 O Investidor Inteligente</span>
<span>📗 Faça Fortuna com Ações</span></div></div>""", unsafe_allow_html=True)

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
NOTAS = fi.tabela_notas(tab, taxa_rf, dy_min)                      # raio-X de cada ação (0 a 100)
GRUPO = se.grupos(tab, a.BESST if so_besst else None)              # setor usado nas comparações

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
faltando = sorted(set(universo) - set(dados))
_ult = pd.to_datetime(tab["Data"]).max() if "Data" in tab else None
_n_ok = len(dados)
# "hoje" só quando a última cotação é de hoje; em feriado, fim de semana ou antes da abertura, a data do pregão
_hoje_sp = pd.Timestamp.now(tz="America/Sao_Paulo").date()
ROT_DIA = ("hoje" if _ult is None or pd.isna(_ult) or pd.Timestamp(_ult).date() >= _hoje_sp
           else f"em {pd.Timestamp(_ult):%d/%m}")
def _sb_cartao_dados():
    """Cartão da lateral: se os dados estão em dia, quantas ações têm dados e de onde vieram."""
    from html import escape as esc
    hoje_ = pd.Timestamp.now(tz="America/Sao_Paulo").tz_localize(None).normalize()
    tem_ult = _ult is not None and pd.notna(_ult)
    atraso = tem_ult and fer.pregoes_entre(pd.Timestamp(_ult).date(), hoje_.date()) > 2
    cor, txt = (("#c23b3b", "Faltam dados") if faltando else ("#b7791f", "Cotações atrasadas") if atraso
                else ("#1f8a4c", "Dados em dia"))
    pct_ = _n_ok / len(universo) * 100 if universo else 0
    chips = lambda d_: "".join(f'<span>{esc(str(k_))} {n_}</span>' for k_, n_ in d_.items())
    return ('<div class="lat-cd">'
            f'<div class="hd"><span class="dot" style="background:{cor};box-shadow:0 0 0 3px {cor}2e"></span>'
            f'<b style="color:{cor}">{txt}</b><small>baixados às {hora_carga(universo):%H:%M}</small></div>'
            '<div class="k2">'
            f'<div><small>Ações com dados</small><b style="color:{"#c23b3b" if faltando else "#1f8a4c"}">{_n_ok} '
            f'<span style="font-size:.74rem;opacity:.6;color:initial">de {len(universo)}</span></b></div>'
            f'<div><small>Última cotação</small><b>{f"{_ult:%d/%m/%Y}" if tem_ult else "—"}</b></div></div>'
            f'<div class="br"><i style="width:{pct_:.0f}%;background:{cor}"></i></div>'
            + (f'<div class="fx"><em>Sem dados:</em>' + "".join(f'<span class="av">{esc(t)}</span>' for t in faltando[:8])
               + '</div>' if faltando else "")
            + f'<div class="fx"><em>Cotações</em>{chips(_fp)}</div>'
            f'<div class="fx"><em>Fundamentos</em>{chips(_ff)}</div></div>')


_sb_status.markdown(_sb_cartao_dados(), unsafe_allow_html=True)

def _status_dados():
    """Uma linha no topo: dados em dia (verde) ou o que está atrasado ou faltando, e o que isso afeta."""
    from html import escape as esc
    hoje_ = pd.Timestamp.now(tz="America/Sao_Paulo").tz_localize(None).normalize()
    uteis = lambda d: fer.pregoes_entre(pd.Timestamp(d).date(), hoje_.date())   # pregões desde d (sem feriados)
    prob, ok = [], []
    if _ult is not None and pd.notna(_ult):
        if uteis(pd.Timestamp(_ult).normalize()) > 2:
            prob.append(("Cotações", f"última de {_ult:%d/%m}", "preços, quedas e margens podem estar desatualizados"))
        else:
            ok.append(f"cotações de {_ult:%d/%m} ({hora_carga(universo):%H:%M})")
    if faltando:
        prob.append(("Sem cotação", ", ".join(faltando[:6]) + ("…" if len(faltando) > 6 else ""),
                     "essas ações ficam fora de todas as listas"))
    for qual, nome, efeito in (("b3", "Proventos da B3", "a agenda e as datas com podem não ter os anúncios mais recentes"),
                               ("cvm", "Balanços da CVM", "lucros e dívidas podem não ter o último trimestre")):
        at_ = do.atualizado(qual)
        if not at_:
            prob.append((nome, "não carregaram", efeito))
        elif uteis(pd.Timestamp(at_[:10])) > 3:
            prob.append((nome, f"de {pd.Timestamp(at_[:10]):%d/%m}", efeito))
        else:
            ok.append(f"{nome.split(' da ')[0].lower()} da {nome.split(' da ')[1]} de {pd.Timestamp(at_[:10]):%d/%m}")
    if not prob:
        st.markdown(f'<div class="dst ok">🟢 Dados em dia: {esc(" · ".join(ok))}</div>' + DST_CSS,
                    unsafe_allow_html=True)
        return
    st.markdown(DST_CSS + '<details class="dst av"><summary>🟡 Alguns dados estão atrasados: '
                + esc(", ".join(n[0].lower() + n[1:] for n, _, _ in prob)) + ' (toque para ver)</summary><ul>'
                + "".join(f"<li><b>{esc(n)}:</b> {esc(v)}. {esc(e[0].upper() + e[1:])}.</li>" for n, v, e in prob)
                + '</ul><div>O app usa os últimos dados que conseguiu. Costuma se resolver sozinho: as cotações são '
                'baixadas de novo a cada 15 minutos e os dados da B3 e da CVM, todo dia de manhã.</div></details>', unsafe_allow_html=True)


DST_CSS = """<style>
.dst{font-size:.78rem;margin:-4px 0 8px;opacity:.85;text-align:left}
.dst.ok{opacity:.6}
.dst.av{border:1px solid rgba(208,122,0,.4);background:rgba(208,122,0,.07);border-radius:10px;padding:6px 10px;opacity:1}
.dst.av summary{cursor:pointer;font-weight:600}.dst ul{margin:6px 0 4px;padding-left:1.1rem}.dst li{margin:3px 0}
</style>"""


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

_ativos = [r_ for r_, on_ in [("Graham ou Bazin", so_graham), ("RSI < 30", so_sobrevendidas),
                                ("Abaixo da MM200", so_abaixo_mm200),
                                (f"{horizonte.replace(' %', '')} ≤ −{queda_min}%", bool(queda_min))] if on_]
if horizonte != "Pontuação de queda":
    _ativos.insert(0, f"Ordem: {horizonte.replace(' %', '')}")
def _sb_cartao_ajustes():
    """Cartão da lateral com o que está valendo: universo, contas dos livros, filtros e quantas ações passam."""
    from html import escape as esc
    if so_besst:
        n_s = len(st.session_state.get("sb_besst_sel") or [])
        uni_ = "Setores do BESST" + ("" if n_s == len(a.BESST) else f" ({n_s} de {len(a.BESST)})")
    else:
        n_s = len(st.session_state.get("sb_setores") or [])
        uni_ = "Todos os setores" if n_s == len(a.SETORES) else f"{n_s} {'setor' if n_s == 1 else 'setores'}"
    pct_ = len(f) / len(tab) * 100 if len(tab) else 0
    return ('<div class="lat-cd"><div class="hd"><b>🎛️ O que está valendo</b></div>'
            f'<div class="rw"><span class="i">🧭</span><div><small>Universo</small><b>{esc(uni_)} · {len(universo)} '
            f'{"ação" if len(universo) == 1 else "ações"}</b></div></div>'
            f'<div class="rw"><span class="i">📚</span><div><small>Contas dos livros</small><b>renda fixa {f"{taxa_rf:g}".replace(".", ",")}% · '
            f'Bazin {f"{dy_min:g}".replace(".", ",")}%</b></div></div>'
            '<div class="rw"><span class="i">📉</span><div><small>Filtros de queda</small>'
            + ('<div class="fx">' + "".join(f'<span class="on">{esc(r_)}</span>' for r_ in _ativos) + '</div>'
               if _ativos else '<b style="opacity:.7">nenhum</b>') + '</div></div>'
            f'<div class="ps"><span>Ações que passam</span><b>{len(f)} <span style="font-size:.72rem;opacity:.6">de '
            f'{len(tab)}</span></b></div><div class="br"><i style="width:{pct_:.0f}%;'
            'background:linear-gradient(90deg,#7c3aed 0%,#d64545 100%)"></i></div></div>')


_sb_resumo.markdown(_sb_cartao_ajustes(), unsafe_allow_html=True)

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
    cor = "#d07a00" if m.get("duvida") else "#1f8a4c" if passa else "#c23b3b"
    return (f'<div class="gm"><div class="gmt"><div class="gmf" style="width:{min(v / escala, 1) * 100:.1f}%;'
            f'background:{cor}"></div><div class="gml" style="left:{lim / escala * 100:.1f}%"></div></div>'
            f'<div class="gms"><span style="color:{cor}">{m["txt_valor"]}</span><span>{m["txt_limite"]}</span></div></div>')


def _cartao_criterio(it, numerado=True, livro="📖 O que Graham diz") -> str:
    from html import escape as e
    st_ = it["status"]
    fx = it.get("faixa")
    duvida = st_ is None and bool(fx) and bool(it.get("falta"))
    cls = {True: "gok", False: "gno", None: "gna"}[st_] + (" gdu" if duvida else "")
    ic = "❔" if duvida else {True: "✅", False: "❌", None: "➖"}[st_]
    titulo = (f"{it['n']}. " if numerado else "") + it["titulo"]
    h = (f'<div class="gc {cls}"><div class="gh"><span>{ic}</span><span class="gt">{e(titulo)}</span>'
         f'<span class="gb">{e(str(it["destaque"]))}</span></div>')
    if it.get("regra"):
        h += f'<div class="gr">Regra: {e(it["regra"])}</div>'
    med_ = dict(it["medidor"], duvida=True) if duvida and it.get("medidor") else it.get("medidor")
    h += _medidor_html(med_, st_)
    if fx:
        # uma casa por ano nos últimos 20: verde pagou, vermelho não pagou, cinza antes do histórico das fontes
        casas = ""
        for a_ in fx["anos"]:
            if a_ < fx["primeiro"]:
                c_, t_ = "rgba(128,128,128,.22)", "sem dados"
            elif a_ in fx["pagos"]:
                c_, t_ = "#1f8a4c", "pagou"
            else:
                c_, t_ = "#c23b3b", "não pagou"
            casas += f'<i title="{a_}: {t_}" style="background:{c_}"></i>'
        h += (f'<div class="gfx">{casas}</div><div class="gfl"><span>{fx["anos"][0]}</span>'
              f'<span>{e(fx.get("rotulo", "os 20 anos que Graham pede"))}</span><span>{fx["anos"][-1]}</span></div>'
              '<div class="gfk"><span><i style="background:#1f8a4c"></i>pagou</span>'
              '<span><i style="background:#c23b3b"></i>não pagou</span>'
              + ('<span><i style="background:rgba(128,128,128,.3)"></i>antes do histórico das fontes</span>'
                 if fx["anos"][0] < fx["primeiro"] else "") + '</div>')
    ms = it.get("meses")
    if ms:
        mx_ = max(m_["valor"] for m_ in ms) or 1
        h += '<div class="gmb">' + "".join(
            f'<div title="{m_["mes"]}: R$ {_br(m_["valor"])}"><i style="height:{max(m_["valor"] / mx_ * 100, 3 if m_["valor"] else 0):.0f}%;'
            f'background:{"#1f8a4c" if m_["valor"] else "transparent"}"></i></div>' for m_ in ms) + '</div>'
        h += (f'<div class="gfl"><span>{ms[0]["mes"]}</span><span>proventos por mês, últimos 12 meses</span>'
              f'<span>{ms[-1]["mes"]}</span></div>')
    tb = it.get("tabela")
    if tb:
        h += '<table class="gtb"><tr>' + "".join(f"<th>{e(c_)}</th>" for c_ in tb["cab"]) + "</tr>"
        for ln in tb["linhas"]:
            ok_ = ln[4]
            cor_ = "#1f8a4c" if ok_ else "#c23b3b" if ok_ is False else "inherit"
            cls_ = ' class="gpa"' if ok_ is None else ""
            h += (f'<tr{cls_}><td>{e(ln[0])}</td><td>{e(ln[1])}</td>'
                  f'<td>{e(ln[2])}</td><td style="color:{cor_};font-weight:700">{e(ln[3])}'
                  f'{" ✅" if ok_ else " ❌" if ok_ is False else ""}</td></tr>')
        h += '</table>'
    h += f'<p class="gp"><b>Nesta empresa:</b> {e(it["leitura"]).replace("R$ ", "R$&nbsp;")}</p>'
    if it.get("falta"):
        rot_ = "🔎 Para confirmar" if duvida else "🎯 Para passar" if st_ is False else "🎯 Limite"
        h += f'<p class="gp"><b>{rot_}:</b> {e(it["falta"]).replace("R$ ", "R$&nbsp;")}</p>'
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


BZR_CSS = """<style>
.bzr{border:1px solid rgba(128,128,128,.25);border-radius:12px;padding:12px 14px;margin:0 0 12px}
.bzr-h{font-weight:700;font-size:1.02rem;margin:0 0 2px}.bzr-s{font-size:.8rem;opacity:.72;margin-bottom:8px}
.bzr-v{border-left:6px solid #1f8a4c}.bzr-atencao{border-left-color:#d07a00}.bzr-vender{border-left-color:#c23b3b}
.bzr-vt{font-weight:800;font-size:1.12rem}.bzr-vs{font-size:.9rem;margin:2px 0 8px}
.bzr-li{display:flex;gap:9px;padding:7px 0;border-top:1px solid rgba(128,128,128,.16);align-items:flex-start}
.bzr-li .bzr-ic{flex:0 0 auto;font-size:1rem;line-height:1.3}.bzr-li b{display:block;font-size:.92rem}
.bzr-li small{display:block;font-size:.82rem;opacity:.8;line-height:1.38}
.bzr-pv{margin-top:8px;font-size:.86rem;background:rgba(128,128,128,.1);border-radius:8px;padding:7px 9px}
.bzr-ev{display:flex;gap:10px;padding:8px 0;border-top:1px solid rgba(128,128,128,.16)}
.bzr-dt{flex:0 0 54px;text-align:center;border-radius:8px;padding:4px 0;font-weight:700;font-size:.95rem;line-height:1.1}
.bzr-dt small{display:block;font-size:.66rem;font-weight:600;opacity:.8}
.bzr-g{background:rgba(31,138,76,.14);color:#1f8a4c}.bzr-r{background:rgba(128,128,128,.14)}
.bzr-et{font-size:.86rem;line-height:1.4}.bzr-et b{font-size:.92rem}
.bzr-ms{display:flex;gap:3px;margin-top:6px}.bzr-ms span{flex:1;text-align:center;font-size:.68rem;border-radius:4px;
padding:3px 0;background:rgba(128,128,128,.1);opacity:.6}.bzr-ms span.on{background:rgba(31,138,76,.2);opacity:1;font-weight:700}
.bzr-t{width:100%;border-collapse:collapse;font-size:.88rem}
.bzr-t td{border:none;border-bottom:1px solid rgba(128,128,128,.15);padding:6px 2px;white-space:nowrap;text-align:right}
.bzr-t td:first-child{text-align:left;white-space:normal}.bzr-t tr:last-child td{border-bottom:none}
.bzr-t small{display:block;font-size:.72rem;opacity:.7;font-weight:400}
.bzr-t tr.bzr-hj td{background:rgba(59,110,201,.12);font-weight:700}.bzr-t tr.bzr-mn td{font-weight:700}
.bzr-big{font-size:1.5rem;font-weight:800;line-height:1.1}.bzr-big small{font-size:.8rem;font-weight:500;opacity:.75}
</style>"""


def _bz_renda(tk, det, preco):
    """Aba Renda e venda da análise de Bazin: regra de venda, agenda, simulador e preço por yield."""
    from html import escape as e
    import math
    st.markdown(BZR_CSS, unsafe_allow_html=True)
    R = lambda v: "R$&nbsp;" + _br(v)
    dt = lambda iso: f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if iso else "a definir"

    # 1. Regra de venda
    vd = det["venda"]
    cls, tit, txt = vd["veredito"]
    ic = {"ok": "✅", "alerta": "⚠️", "venda": "⛔", "info": "ℹ️"}
    h = (f'<div class="bzr bzr-v bzr-{cls}"><div class="bzr-vt">🚦 {e(tit)}</div><div class="bzr-vs">{e(txt)}</div>'
         + "".join(f'<div class="bzr-li"><span class="bzr-ic">{ic[k_]}</span><div><b>{e(t_)}</b><small>{e(x_)}</small>'
                   f'</div></div>' for k_, t_, x_ in vd["sinais"]))
    pv = vd["preco_venda"]
    if pd.notna(pv):
        h += (f'<div class="bzr-pv">📍 Com os proventos dos últimos 12 meses, o yield fica abaixo de {dy_min:g}% '
              + (f'se o preço passar de <b>{R(pv)}</b> ({(pv / preco - 1) * 100:+.0f}% do preço atual).' if pv >= preco
                 else f'em qualquer preço acima de <b>{R(pv)}</b>; hoje está {(preco / pv - 1) * 100:.0f}% acima.')
              + '</div>')
    st.markdown(h + "</div>", unsafe_allow_html=True)

    # 2. Agenda de proventos
    ag = det["agenda"]
    h = '<div class="bzr"><div class="bzr-h">📅 Agenda de proventos</div><div class="bzr-s">Anúncios da B3. Recebe ' \
        'quem tiver a ação no fim do pregão da data com, mesmo que venda no dia seguinte.</div>'
    if not ag:
        h += '<div class="bzr-et">Nenhum provento anunciado e ainda não pago no momento.</div>'
    for ev in ag[:5]:
        if ev["estado"] == "garantir":
            d_ = ev["data_com"]
            h += (f'<div class="bzr-ev"><div class="bzr-dt bzr-g">{d_[8:10]}/{d_[5:7]}<small>data com</small></div>'
                  f'<div class="bzr-et"><b>🟢 Ainda dá tempo: compre até {dt(d_)}</b>'
                  f'{e(ev["tipo"])} de {R(ev["valor"])} por ação, pago em {dt(ev["pagamento"])}. '
                  f'Faltam {ev["dias"]} dia{"s" if ev["dias"] != 1 else ""}.</div></div>')
        else:
            d_ = ev["pagamento"]
            h += (f'<div class="bzr-ev"><div class="bzr-dt bzr-r">{d_[8:10]}/{d_[5:7]}<small>pagamento</small></div>'
                  f'<div class="bzr-et"><b>⏳ Já garantido para quem tinha em {" e ".join(dt(x) for x in ev["datas_com"])}</b>'
                  f'{e(ev["tipo"])} de {R(ev["valor"])} por ação, pago em {ev["dias"]} dia{"s" if ev["dias"] != 1 else ""}. '
                  'Quem comprar agora não recebe este.</div></div>')
    if len(ag) > 5:
        resto = ag[5:]
        h += (f'<div class="bzr-et" style="margin-top:6px;opacity:.8">E mais {len(resto)} pagamento{"s" if len(resto) > 1 else ""} '
              f'já garantido{"s" if len(resto) > 1 else ""}, somando {R(sum(x["valor"] for x in resto))} por ação, até '
              f'{dt(max(x["pagamento"] for x in resto))}.</div>')
    mh = det["meses_hab"]
    if mh:
        nomes_m = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
        h += ('<div class="bzr-et" style="margin-top:8px"><b>Meses em que costuma pagar</b> (pagou em pelo menos 2 dos '
              '3 últimos anos)</div><div class="bzr-ms">'
              + "".join(f'<span class="{"on" if m_ + 1 in mh else ""}">{n_}</span>' for m_, n_ in enumerate(nomes_m))
              + '</div>')
    st.markdown(h + "</div>", unsafe_allow_html=True)

    # 3. Simulador de renda
    sm = det["sim"]
    st.markdown('<div class="bzr-h">💰 Simulador de renda</div>', unsafe_allow_html=True)
    if sm["soma12"] <= 0:
        st.caption("Sem proventos nos últimos 12 meses: não há renda para simular.")
    else:
        c1, c2 = st.columns(2)
        val = c1.number_input("Quanto investir (R$)", 0.0, 1e8, 10_000.0, 1_000.0, key=f"bzr_v_{tk}", format="%.0f")
        meta = c2.number_input("Renda desejada por mês (R$)", 0.0, 1e7, 1_000.0, 100.0, key=f"bzr_m_{tk}", format="%.0f")
        liq_f = 1 - 0.15 * sm["frac_jcp"]
        n = int(val // preco) if preco > 0 else 0
        b12, med = n * sm["soma12"], n * sm["div_medio"]
        liq = b12 * liq_f
        yoc = sm["soma12"] / preco * 100
        cresc = (1 + yoc / 100) ** 10
        a3 = sm["anos3"]
        lin = [
            ("Ações compradas", f"{n:,}".replace(",", "."), f"{R(n * preco)} · sobra {R(val - n * preco)}"),
            ("Renda bruta por ano", R(b12), "se os próximos 12 meses repetirem os últimos"),
            ("Renda líquida por ano", R(liq), f"descontados 15% de IR dos JCP ({sm['frac_jcp'] * 100:.0f}% dos proventos)"
             if sm["frac_jcp"] > 0 else "dividendos isentos de IR"),
            ("Por mês, em média", R(liq / 12), f"~{sm['pagamentos_ano']} pagamentos por ano" if sm["pagamentos_ano"] else ""),
        ]
        if sm["div_medio"] > 0 and a3:
            lin.append((f"Pela média de {a3[0]}–{a3[-1]}", R(med * liq_f) + "/ano", "mais estável que só os últimos 12 meses"))
        lin.append(("Em 10 anos, reinvestindo", R(liq * cresc) + "/ano",
                    "com o mesmo preço e dividendo, as ações viram " + f"{int(n * cresc):,}".replace(",", ".")))
        h = '<div class="bzr"><table class="bzr-t">' + "".join(
            f'<tr><td>{a_}<small>{b_}</small></td><td>{v_}</td></tr>' for a_, v_, b_ in lin) + '</table>'
        if meta > 0:
            por_acao = sm["soma12"] * liq_f
            n_m = math.ceil(meta * 12 / por_acao)
            h += (f'<div class="bzr-pv">🎯 Para receber <b>{R(meta)} por mês</b> (líquido) seriam '
                  f'<b>{n_m:,} ações</b>, cerca de <b>{R(n_m * preco)}</b> ao preço de hoje.'.replace(f"{n_m:,}", f"{n_m:,}".replace(",", "."))
                  + (f' Pela média de 3 anos: {R(math.ceil(meta * 12 / (sm["div_medio"] * liq_f)) * preco)}.'
                     if sm["div_medio"] > 0 else "")
                  + f' Bazin recomenda dividir em cotas iguais entre várias ações, e não concentrar numa só.</div>')
        st.markdown(h + "</div>", unsafe_allow_html=True)
        st.caption("Valores estimados com proventos passados, que não garantem os futuros. Dividendos de uma mesma "
                   "empresa até R$ 50 mil por mês são isentos de IR; JCP têm 15% retidos na fonte.")

    # 4. Preço para cada yield
    esc = det["escada"]
    if esc:
        base = sm["div_medio"] if sm["div_medio"] > 0 else sm["soma12"]
        linhas, pos = [], False
        for x in esc:
            if not pos and preco > x["preco"]:
                linhas.append(("hj", f'📍 Hoje<small>yield de {vd["y_atual_med"]:.1f}% pela média</small>'.replace(".", ","), R(preco), ""))
                pos = True
            rot = f'{x["yield"]:g}%' + (" · teto de Bazin" if x["minimo"] else " · faixa aceitável" if x["yield"] == 5
                                        else " · caro" if x["yield"] < 5 else " · pechincha" if x["yield"] >= 10 else "")
            linhas.append(("mn" if x["minimo"] else "", rot, R(x["preco"]), f'{(x["preco"] / preco - 1) * 100:+.0f}%'))
        if not pos:
            linhas.append(("hj", f'📍 Hoje<small>yield de {vd["y_atual_med"]:.1f}% pela média</small>'.replace(".", ","), R(preco), ""))
        h = (f'<div class="bzr"><div class="bzr-h">📏 Preço para cada yield</div><div class="bzr-s">Pelo dividendo médio '
             f'de 3 anos ({R(base)} por ação). Quanto mais baixo o preço, maior o yield.'
             + (f' Pelos proventos dos últimos 12 meses ({R(sm["soma12"])}), o yield de hoje é '
                f'{_br(sm["soma12"] / preco * 100, 1)}%.'
                if sm["soma12"] > 0 and sm["div_medio"] > 0 and abs(sm["soma12"] / sm["div_medio"] - 1) > .15 else "")
             + '</div><table class="bzr-t">'
             + "".join(f'<tr class="{"bzr-" + c_ if c_ else ""}"><td>{a_}</td><td>{b_}</td><td>{d_}</td></tr>'
                       for c_, a_, b_, d_ in linhas) + '</table></div>')
        st.markdown(h, unsafe_allow_html=True)

    # 5. Proventos dos últimos 12 meses
    if det["tabela"]:
        h = ('<div class="bzr"><div class="bzr-h">🧾 Proventos dos últimos 12 meses (B3)</div><div class="bzr-s">Valores '
             'brutos por ação. ⏳ = ainda não pago.</div><table class="bzr-t">'
             '<tr><td><small>Data com · tipo</small></td><td><small>Valor</small></td><td><small>Pagamento</small></td></tr>'
             + "".join(f'<tr><td>{e(r_["Data com"])}<small>{e(r_["Tipo"])}</small></td><td>{e(r_["Valor"]).replace("R$ ", "R$&nbsp;")}</td>'
                       f'<td>{e(r_["Pagamento"])}</td></tr>' for r_ in det["tabela"]) + '</table></div>')
        st.markdown(h, unsafe_allow_html=True)
    else:
        st.caption("A B3 não listou proventos desta ação nos últimos 12 meses.")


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
        _bz_renda(tk, det, preco)
    st.caption("Bazin vende quando o yield fica abaixo do mínimo em dois períodos seguidos ou quando notícias "
               "negativas ameaçam o lucro e os dividendos, nunca só porque o preço caiu.")



@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cdi_diario(inicio_iso: str):
    """Taxa diária do CDI: Banco Central; se não responder, a cópia diária do repositório. (série, fonte)"""
    from datetime import date
    ini = date.fromisoformat(inicio_iso)
    try:
        s_ = rb.cdi_bcb(ini, date.today())
        if s_ is not None and len(s_) > 5:
            return s_, "CDI do Banco Central"
    except Exception:
        pass
    try:
        import json
        import urllib.request
        loc = Path(__file__).parent / "data" / "cdi.json"
        if loc.exists():
            js = json.loads(loc.read_text(encoding="utf-8"))
        else:
            with urllib.request.urlopen(REPO_RAW + "data/cdi.json", timeout=10) as r:
                js = json.loads(r.read().decode("utf-8"))
        s_ = rb.serie_de_lista(js.get("serie") or [])
        if s_ is not None and s_.index[0] <= pd.Timestamp(ini):
            return s_[s_.index >= pd.Timestamp(ini) - pd.Timedelta(days=10)], "CDI do Banco Central (cópia diária)"
    except Exception:
        pass
    return None, ""


@st.cache_data(ttl=3600, show_spinner=False)
def ibov_longo():
    """Ibovespa de 10 anos (ou o de 5, se o longo falhar), para comparar com a carteira."""
    try:
        import yfinance as yf
        s = yf.Ticker("^BVSP").history(period="10y")["Close"].dropna()
        if getattr(s.index, "tz", None) is not None:
            s.index = s.index.tz_localize(None)
        s.index = s.index.normalize()
        if len(s) > 20:
            return s
    except Exception:
        pass
    return ibov_hist()


@st.cache_data(ttl=3600, show_spinner=False)
def ibov_hist():
    """Ibovespa de 5 anos, para comparar o desempenho da ação com o mercado."""
    try:
        import yfinance as yf
        s = yf.Ticker("^BVSP").history(period="5y")["Close"].dropna()
        if getattr(s.index, "tz", None) is not None:
            s.index = s.index.tz_localize(None)
        s.index = s.index.normalize()
        return s if len(s) > 20 else None
    except Exception:
        return None


def _br(v, d=2):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(v, d=1, s=True):
    """Percentual em português: +3,2% (sem "-0%" quando o valor arredonda para zero)."""
    if v is not None and pd.notna(v) and round(v, d) == 0:
        return f"{0:.{d}f}".replace(".", ",") + "%"
    return (f"{v:+.{d}f}" if s else f"{v:.{d}f}").replace(".", ",") + "%"


def grafico_precos(tk, df, av, bv, pr, k=""):
    """Gráfico de preços com período, camadas, zona de compra, proventos e comparação com o Ibovespa."""
    st.subheader("Preço")
    PER = {"1M": 21, "3M": 63, "6M": 126, "1A": 252, "2A": 504, "5A": 1260}
    janela = st.segmented_control("Período", list(PER), default="6M" if CELULAR else "1A",
                                  key=f"janela{k}", label_visibility="collapsed") or ("6M" if CELULAR else "1A")
    camadas_opc = ["Zona de compra", "Médias", "Proventos", "Volume", "RSI"]
    camadas = st.pills("Mostrar", camadas_opc, selection_mode="multi", key=f"camadas{k}",
                       default=["Zona de compra", "Médias", "Proventos"] + ([] if CELULAR else ["Volume", "RSI"]),
                       label_visibility="collapsed") or []
    tipo = st.segmented_control("Tipo", ["Linha", "Candles"], default="Linha" if CELULAR else "Candles",
                                key=f"tipo{k}", label_visibility="collapsed") or "Linha"

    full = df.copy()
    if getattr(full.index, "tz", None) is not None:
        full.index = full.index.tz_localize(None)
    full["MM50"] = full["Close"].rolling(50).mean()
    full["MM200"] = full["Close"].rolling(200).mean()
    full["RSI"] = a.rsi(full["Close"])
    d = full.iloc[-PER[janela]:]
    if len(d) < 2:
        st.info("Poucos dados de preço para este período.")
        return
    fech = d["Close"]
    ini, ult = float(fech.iloc[0]), float(fech.iloc[-1])
    var = (ult / ini - 1) * 100
    i_max, i_min = fech.idxmax(), fech.idxmin()
    topo = fech.cummax()
    dd = (fech / topo - 1) * 100
    ret = fech.pct_change().dropna()
    vol = float(ret.std() * np.sqrt(252) * 100) if len(ret) > 5 else np.nan

    # Ibovespa no mesmo período
    ib5 = ibov_hist()
    rel = None
    if ib5 is not None:
        idx = pd.DatetimeIndex(d.index).normalize()
        ibp = ib5.reindex(idx, method="ffill").dropna()
        if len(ibp) > 2:
            ib_var = (float(ibp.iloc[-1]) / float(ibp.iloc[0]) - 1) * 100
            rel = (ibp, ib_var)

    cartoes([
        (f"Variação em {janela}", _pct(var), f"de R$ {_br(ini)} para R$ {_br(ult)}", sinal(var)),
        ("Ibovespa no período", "—" if rel is None else _pct(rel[1]),
         "" if rel is None else f"ação {_pct(var - rel[1])[:-1]} p.p. vs índice",
         None if rel is None else sinal(var - rel[1])),
        ("Faixa do período", f"R$ {_br(float(fech.min()))} a {_br(float(fech.max()))}",
         f"hoje {_pct(dd.iloc[-1])} do topo", sinal(dd.iloc[-1]) if dd.iloc[-1] < -0.5 else None),
        ("Volatilidade", "—" if pd.isna(vol) else f"{vol:.0f}% a.a.", "oscilação típica anualizada", None),
    ])

    # ---- Gráfico principal ----
    linhas_sub = [x for x in ("Volume", "RSI") if x in camadas]
    n_rows = 1 + len(linhas_sub)
    alturas = [0.62] + [0.38 / len(linhas_sub)] * len(linhas_sub) if linhas_sub else [1.0]
    fig = make_subplots(rows=n_rows, cols=1, shared_xaxes=True, row_heights=alturas, vertical_spacing=0.04)
    cor = "#1f8a4c" if var >= 0 else "#c23b3b"
    if tipo == "Candles":
        fig.add_trace(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"],
                                     name=tk, showlegend=False, increasing_line_color="#2e9e5b",
                                     decreasing_line_color="#d64545"), 1, 1)
        y_lo, y_hi = float(d["Low"].min()), float(d["High"].max())
    else:
        fig.add_trace(go.Scatter(x=d.index, y=fech, name=tk, showlegend=False, line=dict(color=cor, width=2),
                                 hovertemplate="%{x|%d/%m/%Y}: R$ %{y:.2f}<extra></extra>"), 1, 1)
        y_lo, y_hi = float(fech.min()), float(fech.max())
    if "Médias" in camadas:
        fig.add_trace(go.Scatter(x=d.index, y=d["MM50"], name="MM50", line=dict(width=1.3, color="#e0a100"),
                                 hovertemplate="MM50: R$ %{y:.2f}<extra></extra>"), 1, 1)
        fig.add_trace(go.Scatter(x=d.index, y=d["MM200"], name="MM200", line=dict(width=1.3, color="#3b6fd6"),
                                 hovertemplate="MM200: R$ %{y:.2f}<extra></extra>"), 1, 1)

    # Máxima, mínima e último preço do período
    fig.add_trace(go.Scatter(x=[i_max, i_min], y=[fech.max(), fech.min()], mode="markers+text", showlegend=False,
                             marker=dict(size=7, color=["#1f8a4c", "#c23b3b"]),
                             text=[f"máx. {_br(float(fech.max()))}", f"mín. {_br(float(fech.min()))}"],
                             textposition=[("top left" if fech.index.get_loc(i_max) > len(fech) * 0.85 else
                                            "top right" if fech.index.get_loc(i_max) < len(fech) * 0.15 else "top center"),
                                           ("bottom left" if fech.index.get_loc(i_min) > len(fech) * 0.85 else
                                            "bottom right" if fech.index.get_loc(i_min) < len(fech) * 0.15 else
                                            "bottom center")], textfont=dict(size=11),
                             hoverinfo="skip"), 1, 1)

    # Proventos (data com) como marcadores sobre o preço
    if "Proventos" in camadas:
        divs = [(pd.Timestamp(x), float(v)) for x, v in (fund.get(tk, {}).get("div_datas") or [])]
        divs = [(x, v) for x, v in divs if d.index[0] <= x <= d.index[-1]]
        if divs:
            pos = [fech.index[min(fech.index.searchsorted(x), len(fech) - 1)] for x, _ in divs]
            fig.add_trace(go.Scatter(
                x=pos, y=[float(fech.loc[p]) for p in pos], mode="markers", name="Proventos",
                marker=dict(symbol="diamond", size=9, color="#d07a00", line=dict(color="white", width=1)),
                customdata=[[x.strftime("%d/%m/%Y"), v, v / float(fech.loc[p]) * 100] for (x, v), p in zip(divs, pos)],
                hovertemplate="Provento: R$ %{customdata[1]:.4f}<br>data com %{customdata[0]}"
                              "<br>%{customdata[2]:.2f}% do preço<extra></extra>"), 1, 1)

    # Zona de compra e linhas de valor (Graham e Bazin)
    fora = []
    if "Zona de compra" in camadas:
        ref = [("Nº de Graham", av.get("Nº de Graham (R$)"), "#1f8a4c"),
               ("Teto Bazin", bv.get("Preço teto Bazin (R$)"), "#d07a00")]
        faixa = (y_lo * 0.6, y_hi * 1.6)
        for nome_, v, c in ref:
            if v is None or pd.isna(v):
                continue
            if faixa[0] <= v <= faixa[1]:
                fig.add_hline(y=v, line_dash="dash", line_color=c, row=1, col=1,
                              annotation_text=f"{nome_} R$ {_br(v)}", annotation_position="top left",
                              annotation_font=dict(size=11, color=c))
                y_lo, y_hi = min(y_lo, v), max(y_hi, v)
            else:
                fora.append(f"{nome_} R$ {_br(v)} ({'acima' if v > y_hi else 'abaixo'} da escala)")
        if pr.get("comprar_ate"):
            lim = float(pr["comprar_ate"][1])
            if lim >= faixa[0]:
                topo_zona = min(lim, y_hi * 1.6)
                fig.add_hrect(y0=min(y_lo, lim) * 0.97, y1=topo_zona, fillcolor="#1f8a4c", opacity=0.08,
                              line_width=0, row=1, col=1)
                if lim <= faixa[1]:
                    fig.add_annotation(x=d.index[len(d) // 2], y=topo_zona, yshift=-12, showarrow=False, row=1, col=1,
                                       text=f"zona de compra (até R$ {_br(lim)})",
                                       font=dict(size=11, color="#1f8a4c"))
                    y_lo, y_hi = min(y_lo, lim), max(y_hi, lim)
            else:
                fora.append(f"comprar até R$ {_br(lim)} (abaixo da escala)")
    pad = (y_hi - y_lo) * 0.12 or y_hi * 0.05
    fig.update_yaxes(range=[y_lo - pad, y_hi + pad], tickprefix="R$ ", row=1, col=1)

    r_ = 2
    if "Volume" in camadas:
        sobe = d["Close"].diff().fillna(0) >= 0
        fig.add_trace(go.Bar(x=d.index, y=d["Volume"], name="Volume", showlegend=False,
                             marker_color=np.where(sobe, "#8cc9a5", "#e7a1a1"),
                             hovertemplate="Volume: %{y:,.0f}<extra></extra>"), r_, 1)
        fig.add_trace(go.Scatter(x=d.index, y=d["Volume"].rolling(20).mean(), name="Volume médio 20d",
                                 showlegend=False, line=dict(color="#6b7280", width=1)), r_, 1)
        fig.update_yaxes(title_text="Vol.", row=r_, col=1, title_font=dict(size=10))
        r_ += 1
    if "RSI" in camadas:
        fig.add_trace(go.Scatter(x=d.index, y=d["RSI"], name="RSI", showlegend=False, line=dict(color="#7d4cc2"),
                                 hovertemplate="RSI: %{y:.0f}<extra></extra>"), r_, 1)
        fig.add_hrect(y0=0, y1=30, fillcolor="#d64545", opacity=0.08, line_width=0, row=r_, col=1)
        fig.add_hrect(y0=70, y1=100, fillcolor="#2e9e5b", opacity=0.08, line_width=0, row=r_, col=1)
        fig.update_yaxes(range=[0, 100], title_text="RSI", row=r_, col=1, title_font=dict(size=10))
    fig.update_layout(xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=10, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=1.04, x=0, font=dict(size=11)))
    altura_pc = 420 + 130 * len(linhas_sub)
    mostrar(fig, altura_pc, 330 + 100 * len(linhas_sub))

    notas = []
    if "Zona de compra" in camadas and pr.get("comprar_ate"):
        lim = float(pr["comprar_ate"][1])
        notas.append(f"Faixa verde: preços até R$ {_br(lim)}, o limite de compra pelo parecer "
                     f"({pr['comprar_ate'][0]}); hoje o preço está {'dentro' if ult <= lim else 'fora'} dela.")
    if fora:
        notas.append("Fora da escala: " + "; ".join(fora) + ".")
    if "Proventos" in camadas:
        notas.append("Losangos laranja: proventos na data com (toque para ver o valor).")
    if "Médias" in camadas and pd.notna(d["MM200"].iloc[-1]):
        notas.append(f"Preço {'acima' if ult >= d['MM200'].iloc[-1] else 'abaixo'} da média de 200 dias "
                     f"(R$ {_br(float(d['MM200'].iloc[-1]))}).")
    if notas:
        st.caption(" ".join(notas))

    # ---- Contra o Ibovespa ----
    if rel is not None:
        ibp, ib_var = rel
        acao_n = fech / ini * 100
        ib_n = ibp / float(ibp.iloc[0]) * 100
        f2 = go.Figure()
        f2.add_trace(go.Scatter(x=acao_n.index, y=acao_n, name=tk, line=dict(color=cor, width=2),
                                hovertemplate=tk + ": %{y:.0f}<extra></extra>"))
        f2.add_trace(go.Scatter(x=ib_n.index, y=ib_n, name="Ibovespa", line=dict(color="#6b7280", width=1.6, dash="dot"),
                                hovertemplate="Ibovespa: %{y:.0f}<extra></extra>"))
        f2.add_hline(y=100, line_color="rgba(128,128,128,.4)", line_width=1)
        for serie_, nome_, c_ in ((acao_n, tk, cor), (ib_n, "Ibov", "#6b7280")):
            f2.add_annotation(x=serie_.index[-1], y=float(serie_.iloc[-1]), text=f"{nome_} {float(serie_.iloc[-1]):.0f}",
                              showarrow=False, xanchor="right", yshift=10, font=dict(size=11, color=c_),
                              bgcolor="rgba(255,255,255,.7)")
        f2.update_layout(title=f"{tk} (linha cheia) × Ibovespa (pontilhado), base 100" if not CELULAR
                         else f"{tk} × Ibovespa (base 100)", margin=dict(l=10, r=10, t=40, b=10),
                         hovermode="x unified", showlegend=False)
        mostrar(f2, 280, 250)
        dif = var - ib_var
        if abs(dif) < 3:
            leitura = ("A ação acompanhou o mercado: o que se vê é o humor geral do Sr. Mercado, não um problema "
                       "específico da empresa.")
        elif dif < 0 and ib_var < 0:
            leitura = ("A ação caiu mais que o mercado, que também caiu: parte é o Sr. Mercado deprimido, parte é "
                       "algo da empresa. Vale checar os fatos relevantes antes de comprar.")
        elif dif < 0:
            leitura = ("O mercado subiu e a ação ficou para trás: a queda é da empresa, não do mercado. Confira se os "
                       "lucros e os dividendos continuam de pé (Graham e Bazin) antes de ver isso como oportunidade.")
        else:
            leitura = "A ação foi melhor que o mercado no período."
        st.caption(f"Em {janela}: {tk} {_pct(var)} e Ibovespa {_pct(ib_var)} ({_pct(dif)[:-1]} p.p.). " + leitura)

    # ---- Quedas a partir do topo ----
    st.markdown("**Queda a partir do topo**")
    f3 = go.Figure(go.Scatter(x=dd.index, y=dd, fill="tozeroy", line_color="#d64545",
                              hovertemplate="%{x|%d/%m/%Y}: %{y:.1f}%<extra></extra>"))
    i_pior = dd.idxmin()
    f3.add_trace(go.Scatter(x=[i_pior], y=[dd.min()], mode="markers+text", showlegend=False,
                            marker=dict(color="#c23b3b", size=7), text=[_pct(dd.min(), s=False)],
                            textposition="bottom center", hoverinfo="skip"))
    f3.update_layout(margin=dict(l=10, r=10, t=10, b=10), yaxis_ticksuffix="%", showlegend=False,
                     yaxis_range=[min(float(dd.min()) * 1.2, -1), 1])
    mostrar(f3, 220, 200)
    rec = a.recuperacao_necessaria(float(dd.iloc[-1])) if dd.iloc[-1] < 0 else 0
    st.caption(f"Maior queda do período: {_pct(dd.min(), s=False)} em {i_pior:%d/%m/%Y}. "
               + (f"Hoje está {_pct(abs(dd.iloc[-1]), s=False)} abaixo do topo do período e precisaria subir "
                  f"{_pct(rec, s=False)} para voltar a ele. " if dd.iloc[-1] < -0.5 else "Hoje está no topo do período. ")
               + "Graham: queda de preço não é perda se a empresa continua sã; é a hora em que o Sr. Mercado vende barato.")

    # ---- Maiores quedas diárias ----
    st.markdown("**Maiores quedas diárias no período**")
    piores = ret.nsmallest(8)
    vm = (d["Volume"] / d["Volume"].rolling(20).mean()).reindex(piores.index)
    st.dataframe(pd.DataFrame({
        "Data": [x.strftime("%d/%m/%Y") for x in piores.index],
        "Queda": [_pct(v * 100, 2, s=False) for v in piores.values],
        "Vol./média": ["—" if pd.isna(v) else _br(v, 1) + "×" for v in vm.values],
        "Depois": [_pct((ult / float(fech.loc[x]) - 1) * 100) for x in piores.index],
    }), hide_index=True, width="stretch")
    st.caption("Vol./média acima de 2× costuma indicar notícia: vale procurar o fato relevante do dia. "
               "“Depois” mostra quanto o preço andou desde o fechamento daquele dia até hoje.")


def _brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct2(v):
    return f"{v:.2f}%".replace(".", ",")


def _seta(p):
    if p is None:
        return ""
    cor_ = "#1f8a4c" if p >= 0 else "#c23b3b"
    return f'<span style="color:{cor_}">{"↑" if p >= 0 else "↓"} {_pct2(abs(p))}</span>'


def quadro_recomendacao(tk, pr, av, bv):
    """Recomendação do app e consenso dos analistas, no formato dos apps de corretora."""
    from html import escape as e
    preco = l_preco(tk)
    n = rc.nossa(pr, av, bv, preco)
    m = rc.mercado(do.consenso(tk), preco)
    cores = {"verde": "#1f8a4c", "amarelo": "#b7791f", "vermelho": "#c23b3b", "cinza": "#6b7280"}

    # ---- Nossa recomendação ----
    h = ('<div class="rc"><h4>Nossa recomendação</h4><div class="rs">Elaborada pelo app com os critérios de '
         '<i>O Investidor Inteligente</i> (Graham) e <i>Faça Fortuna com Ações</i> (Bazin).</div>')
    h += (f'<div class="rr"><span class="rl">Potencial de valorização</span><span class="rv">'
          f'{_seta(n["potencial"]) if n["potencial"] is not None else "—"}</span></div>')
    h += (f'<div class="rr"><span class="rl">Recomendação</span><span class="rv" style="color:{cores[n["cor"]]}">'
          f'{e(n["recomendacao"])}' + (f'<small>{e(n["complemento"])}</small>' if n["complemento"] else "")
          + '</span></div>')
    h += (f'<div class="rr"><span class="rl">Preço-alvo</span><span class="rv">'
          f'{_brl(n["alvo"]) if n["alvo"] else "—"}'
          + (f'<small>{e(n["origem"])}</small>' if n["origem"] else "") + '</span></div>')
    valores = ", ".join(f"{nome_} {_brl(v)}" for nome_, v in n["valores"]) or "nenhum (sem lucro nem dividendo)"
    if n["aprovada"]:
        expl = (f"O preço-alvo é o limite de compra com margem de segurança: o menor valor justo entre os livros "
                f"que aprovam a ação. Valores justos calculados: {valores}. Abaixo dele, compra; acima, espera.")
    else:
        expl = (f"Nenhum dos livros aprova a ação, então o preço-alvo é só uma referência: a média dos valores "
                f"justos calculados ({valores}). Não é sinal de compra.")
    h += f'<details><summary>ⓘ Como é calculado</summary>{e(expl)}</details>'
    h += f'<div class="rfo">Fonte: Senhor Mercado - Maníaco depressivo · preço atual {_brl(preco)}</div></div>'

    # ---- Estimativa de mercado ----
    if m:
        al, po = m["alvos"], m["potenciais"]
        h += ('<div class="rc"><h4>Estimativa de mercado</h4><div class="rs">Consenso dos '
              f'{m["n"]} analistas que cobrem a ação, compilado pelo Yahoo Finance.</div>')
        h += (f'<div class="rr"><span class="rl">Recomendação média</span><span class="rv" '
              f'style="color:{cores[m["cor"]]}">{e(m["recomendacao"])}</span></div>')
        h += '<div class="rr" style="display:block"><span class="rl">Preço-alvo</span>'
        for rot, k in (("Maior", "maior"), ("Médio", "medio"), ("Menor", "menor")):
            if al.get(k):
                h += (f'<div style="display:flex;justify-content:space-between;margin-top:6px"><span>{rot}</span>'
                      f'<span><b>{_brl(al[k])}</b> &nbsp;{_seta(po[k])}</span></div>')
        h += '</div>'
        # régua: faixa do menor ao maior alvo dos analistas, com o preço de hoje e os dois alvos médios
        if al.get("menor") and al.get("maior"):
            pts = [x for x in (al["menor"], al["maior"], preco, n["alvo"]) if x]
            lo, hi = min(pts) * 0.95, max(pts) * 1.05
            pos = lambda v: (v - lo) / (hi - lo) * 100
            marcas = [("Preço de hoje", preco, "#111", None),
                      ("Média dos analistas", al["medio"], "#3b6fd6", po["medio"])]
            if n["alvo"]:
                marcas.append(("Alvo dos livros", n["alvo"], "#1f8a4c", n["potencial"]))
            h += ('<div class="rr" style="display:block"><span class="rl">Onde está o preço hoje</span>'
                  f'<div class="rs" style="margin-top:4px">A faixa azul vai do menor ao maior preço-alvo dos '
                  f'analistas. Cada traço é um valor da legenda abaixo.</div>'
                  f'<div class="rbar"><div class="rf" style="left:{pos(al["menor"]):.1f}%;'
                  f'width:{pos(al["maior"]) - pos(al["menor"]):.1f}%"></div>')
            for _, v, c_, _p in marcas:
                h += f'<div class="rp" style="left:{pos(v):.1f}%;background:{c_}"></div>'
            h += (f'<div class="rt" style="left:{pos(al["menor"]):.1f}%;top:16px">menor<br>{_brl(al["menor"])}</div>'
                  f'<div class="rt" style="left:{pos(al["maior"]):.1f}%;top:16px">maior<br>{_brl(al["maior"])}</div>'
                  '</div>')
            for rot, v, c_, p_ in marcas:
                h += (f'<div class="rleg"><span class="rsq" style="background:{c_}"></span><span>{rot}</span>'
                      f'<span style="white-space:nowrap"><b>{_brl(v)}</b>' + (f'&nbsp;{_seta(p_)}' if p_ is not None else "")
                      + '</span></div>')
            if preco < al["menor"]:
                lei = "O preço de hoje está abaixo até do alvo mais pessimista: todos os analistas veem espaço para subir."
            elif preco > al["maior"]:
                lei = "O preço de hoje está acima até do alvo mais otimista: nenhum analista vê espaço para subir."
            else:
                fr = (preco - al["menor"]) / (al["maior"] - al["menor"])
                lei = ("O preço de hoje está na parte de baixo da faixa: a maioria dos analistas vê espaço para subir."
                       if fr < 1 / 3 else
                       "O preço de hoje está no meio da faixa: os analistas se dividem entre alta e queda."
                       if fr < 2 / 3 else
                       "O preço de hoje está na parte de cima da faixa: pouca alta prevista, e alguns já veem queda.")
            if n["alvo"]:
                lei += (" O traço verde mostra que, pelos livros, a ação vale "
                        + ("mais" if n["alvo"] > preco else "menos") + " do que o preço de hoje.")
            h += f'<div class="rfo" style="margin-top:6px">{lei}</div>'
            h += '</div>'
        if m["dist"]:
            d_ = m["dist"]
            h += '<div class="rr" style="display:block"><span class="rl">Indicação</span>'
            for rot, c_ in (("Comprar", "#1f8a4c"), ("Manter", "#b7791f"), ("Vender", "#c23b3b")):
                h += (f'<div class="rdist"><span class="rn">{rot}</span><span class="rb"><div style="width:'
                      f'{d_[rot]:.1f}%;background:{c_}"></div></span><span class="rq">'
                      f'{_pct2(d_[rot])}</span></div>')
            if m["comprar_3m"] is not None:
                dif = d_["Comprar"] - m["comprar_3m"]
                h += (f'<div class="rfo">Há 3 meses, {m["comprar_3m"]:.0f}% indicavam compra '
                      f'({"+" if dif >= 0 else ""}{dif:.0f} p.p. desde então).</div>')
            h += '</div>'
        if m.get("atualizado"):
            h += f'<div class="rfo">Fonte: Yahoo Finance · atualizado em {pd.Timestamp(m["atualizado"]):%d/%m/%Y}</div>'
        h += '</div>'
    st.markdown(h, unsafe_allow_html=True)
    if m:
        st.caption(rc.comparacao(n, m, preco))
    else:
        st.caption("Sem consenso de analistas para esta ação nas fontes.")



# ---------------- Sr. Mercado (cap. 8) ----------------
SM_CSS = """<style>
.smg{position:relative;height:14px;border-radius:7px;margin:30px 4px 8px;
background:linear-gradient(90deg,#c23b3b 0%,#d07a00 25%,#8a8f98 50%,#3b6fd6 75%,#1f8a4c 100%)}
.smg .smpt{box-sizing:border-box;padding:0;position:absolute;top:-9px;width:4px;height:32px;border-radius:2px;background:#111;transform:translateX(-50%);
box-shadow:0 0 0 2px #fff}
.smg .pv{position:absolute;top:-30px;transform:translateX(-50%);font-weight:700;font-size:.95rem;white-space:nowrap}
.smgl{display:flex;justify-content:space-between;font-size:.72rem;opacity:.75;margin:0 0 6px}
.smk{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin:10px 0}
.smk>div{background:rgba(128,128,128,.09);border-radius:10px;padding:8px 10px}
.smk b{font-size:1.15rem;display:block}.smk span{display:block;line-height:1.3}
.smr{display:flex;align-items:center;gap:8px;margin:5px 0;font-size:.9rem}
.smr .n{width:42%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.smr .b{flex:1;height:10px;border-radius:5px;background:rgba(128,128,128,.15);overflow:hidden}
.smr .b div{height:10px;background:#3b6fd6}.smr .q{width:52px;text-align:right}
.sm{border:1px solid rgba(128,128,128,.25);border-radius:12px;padding:10px 12px;margin-bottom:12px}
.smh{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center}
.smh b{font-size:1.25rem;color:#1f8a4c}
.smn{margin-left:auto;border-radius:10px;color:#fff;padding:2px 10px;font-weight:700;font-size:.95rem}
.sl{background:#1f8a4c;color:#fff;border-radius:999px;padding:1px 10px;font-size:.8rem}.nv{background:#d07a00}
.smd{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px 10px;margin:6px 0}
.smb{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
.rkm{display:flex;gap:2px;justify-content:flex-end;margin:3px 0 1px}.rkm i{width:9px;height:5px;border-radius:2px;
background:rgba(128,128,128,.22)}
.rkq{margin:6px 0 2px;font-size:.86rem;line-height:1.4;text-align:left}
.rkv{border-radius:12px;padding:10px 13px;margin:4px 0 10px;font-size:.9rem;line-height:1.5;text-align:left}
.rkv ul{margin:4px 0 0;padding-left:1.1rem}.rkv li{margin:2px 0}
.smb span{border-radius:999px;padding:1px 9px;font-size:.78rem;border:1px solid currentColor}
.sm details{margin-top:4px;font-size:.9rem}.sm summary{cursor:pointer;font-weight:600;font-size:.88rem}
.smst{display:flex;height:12px;border-radius:6px;overflow:hidden;margin:6px 0 4px;background:rgba(128,128,128,.15)}
.smlg{font-size:.78rem;opacity:.85}.smlg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin:0 3px 0 8px}
.smf{display:flex;justify-content:space-between;gap:8px;align-items:center;padding:8px 0;
border-bottom:1px solid rgba(128,128,128,.2)}
.smf .bar{height:6px;border-radius:3px;background:rgba(128,128,128,.18);margin-top:4px;overflow:hidden}
.smf .bar div{height:6px}
.smsub{font-size:.8rem;opacity:.75}
.smhd{display:flex;align-items:center;gap:12px;margin:2px 0 0}
.smhd .fc{font-size:2.6rem;line-height:1}.smhd .fx{font-size:1.6rem;font-weight:800;line-height:1.1}
.smhd .sb{font-size:.8rem;opacity:.7}
</style>"""

_ORIG_COR = {"mercado": "#8a8f98", "do_setor": "#3b6fd6", "empresa": "#c23b3b"}
_VAL_COR = {"Valor intacto": "#1f8a4c", "Valor caiu um pouco": "#b7791f", "Valor em queda": "#c23b3b",
            "Sem dados": "#8a8f98"}


def _nota_cor(n):
    return "#1f8a4c" if n >= 65 else "#b7791f" if n >= 45 else "#8a8f98"


SMX_CSS = """<style>
.smx{border-radius:14px;padding:12px 14px;margin:8px 0 12px;border:1px solid rgba(128,128,128,.25);text-align:left}
.smx .t{font-weight:800;font-size:1.02rem;margin-bottom:6px}
.smx .a{display:grid;grid-template-columns:30px 1fr;gap:2px 8px;padding:8px 0;border-top:1px solid rgba(128,128,128,.15)}
.smx .a:first-of-type{border-top:none}
.smx .a .e{font-size:1.25rem;line-height:1.3;text-align:center}
.smx .a b{font-size:.9rem}.smx .a .d{font-size:.84rem;line-height:1.45;opacity:.9}
.smx .ch{display:flex;flex-wrap:wrap;gap:5px;margin-top:4px}
.smx .ch a{display:inline-block;border:1px solid rgba(128,128,128,.4);border-radius:11px;padding:1px 9px;font-size:.8rem;
font-weight:700;text-decoration:none!important}
.smx .ch a small{font-weight:500;opacity:.7;margin-left:3px}
.smdp{width:100%;border-collapse:collapse;font-size:.84rem;margin:4px 0}
.smdp td,.smdp th{padding:7px 4px;border:none;border-bottom:1px solid rgba(128,128,128,.14);text-align:right}
.smdp td:first-child,.smdp th:first-child{text-align:left}.smdp th{font-size:.68rem;opacity:.65;font-weight:600}
.smdp tr.on td{background:rgba(59,111,214,.09);font-weight:700}
.smdp i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
.smal{display:flex;gap:10px;padding:7px 0;border-bottom:1px solid rgba(128,128,128,.14);font-size:.86rem;text-align:left}
.smal .w{flex:none;width:68px;font-size:.74rem;opacity:.65;padding-top:2px}
.smal .ev{font-weight:800}
</style>"""
_ROSTO = {"Eufórico": "🤩", "Otimista": "🙂", "Indeciso": "😐", "Pessimista": "😟", "Deprimido": "😭"}


def _sm_graham_hoje(tab, hm):
    """O que Graham faria hoje: comprar, esperar, evitar e o que fazer com a sua carteira."""
    from html import escape as esc
    dep = pl.deprimidas(tab)
    fila = sm.na_fila(tab)
    arm = sm.armadilhas(tab)
    lk = lambda tks, sub=None: '<div class="ch">' + "".join(
        f'<a class="tk" href="{link_acao(t)}" target="_self">{esc(t)}'
        + (f'<small>{esc(sub(t))}</small>' if sub else "") + '</a>' for t in tks) + '</div>' if len(tks) else ""
    t_ = tab.set_index("Ticker")
    da = lambda t: _pct(t_.loc[t, "Da máx. 52s %"], 0)
    fx = hm.get("faixa", "")
    intro = {"Eufórico": "Com euforia, Graham é vendedor, não comprador: o preço está acima do valor na maior parte do mercado.",
             "Otimista": "Com otimismo, as promoções são poucas. Compre só o que tiver margem e guarde caixa.",
             "Indeciso": "Sem um humor claro, olhe ação por ação: a margem de cada preço é que decide.",
             "Pessimista": "Com pessimismo, aparecem boas empresas a preço baixo. É hora de estudar e comprar com margem.",
             "Deprimido": "Com o mercado deprimido, é o melhor momento para quem tem caixa e sabe o que compra."}.get(fx, "")
    h = SMX_CSS + f'<div class="smx"><div class="t">🧭 O que Graham faria hoje</div><div style="font-size:.86rem;margin-bottom:4px">{esc(intro)}</div>'
    top = dep.head(5)["Ticker"].tolist()
    h += (f'<div class="a"><span class="e">🛒</span><div><b>Estudar para comprar: {len(dep)} '
          f'{"ação" if len(dep) == 1 else "ações"}</b><div class="d">Caíram forte e ainda passam em Graham ou Bazin. '
          'Comece pelas de cima.</div>' + lk(top, da) + '</div></div>')
    if len(fila):
        perto = fila.sort_values("Falta cair %", ascending=False, na_position="last").head(5)["Ticker"].tolist()
        h += (f'<div class="a"><span class="e">⏳</span><div><b>Esperar o preço: {len(fila)}</b><div class="d">Boas empresas '
              'que ainda não entraram em promoção. Mais perto do preço de compra:</div>' + lk(perto) + '</div></div>')
    if len(arm):
        h += (f'<div class="a"><span class="e">🚫</span><div><b>Evitar: {len(arm)}</b><div class="d">Caíram, mas sem lucro '
              'ou sem margem. Preço baixo não é sinônimo de barato.</div>' + lk(arm.head(5)["Ticker"].tolist(), da)
              + '</div></div>')
    cart = st.session_state.get("cart", [])
    if cart:
        tem = [c["t"] for c in cart if c["t"] in t_.index]
        dep_s = set(dep["Ticker"])
        baratas = [t for t in tem if t in dep_s]
        caras = []
        for t in tem:
            r = t_.loc[t]
            lim = sm.limite_compra(r)
            if t in dep_s:
                continue
            if (pd.notna(r["Da máx. 52s %"]) and r["Da máx. 52s %"] >= -5) and (pd.isna(lim) or r["Preço (R$)"] > lim):
                caras.append(t)
        txt = []
        if baratas:
            txt.append(f'O Sr. Mercado oferece barato <b>{len(baratas)}</b> das suas: bom lugar para um aporte, se a '
                       'empresa continua boa.')
        if caras:
            txt.append(f'<b>{len(caras)}</b> estão perto da máxima de 52 semanas e acima do preço de compra: Graham '
                       'não compraria mais delas agora.')
        if not txt:
            txt.append('Nenhuma das suas ações está em promoção nem perto da máxima: nada pede pressa.')
        h += ('<div class="a"><span class="e">💼</span><div><b>Sua carteira</b><div class="d">' + " ".join(txt)
              + '</div>' + lk(baratas, lambda t: "barata") + lk(caras, lambda t: "perto da máxima") + '</div></div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)


def _sm_depois(hist, hm):
    """Tabela: o que o Ibovespa fez depois de cada humor, no histórico disponível."""
    dp = sm.depois(hist)
    if dp.empty or dp["n12"].sum() < 50:
        return
    st.markdown("##### 📊 O que aconteceu depois de cada humor")
    fx = hm.get("faixa")
    linhas = ""
    for _, r in dp.iterrows():
        if r["dias"] == 0:
            continue
        f6 = _pct(r["med6"], 0) if pd.notna(r["med6"]) else "—"
        f12 = _pct(r["med12"], 0) if pd.notna(r["med12"]) else "—"
        al = f'{r["alta12"]:.0f}%' if pd.notna(r["alta12"]) else "—"
        linhas += (f'<tr class="{"on" if r["faixa"] == fx else ""}"><td><i style="background:{r["cor"]}"></i>{r["faixa"]}'
                   f'</td><td>{r["dias"]}</td><td>{f6}</td><td>{f12}</td><td>{al}</td></tr>')
    st.markdown(SMX_CSS + '<table class="smdp"><tr><th>Humor</th><th>Dias</th><th>Ibov. 6 meses depois</th>'
                '<th>12 meses depois</th><th>Subiu em 12m</th></tr>' + linhas + '</table>', unsafe_allow_html=True)
    atual = dp[dp["faixa"] == fx]
    frase = ""
    if len(atual) and pd.notna(atual["med12"].iloc[0]):
        a_ = atual.iloc[0]
        frase = (f"Nos dias em que o Sr. Mercado estava {fx.lower()}, o Ibovespa andou {_pct(a_['med12'], 0)} nos 12 meses "
                 f"seguintes (mediana) e subiu em {a_['alta12']:.0f}% das vezes. ")
    st.caption(frase + f"Histórico desde {hist.index[0]:%m/%Y}: poucos anos e dias seguidos parecidos, então é uma "
               "pista, não uma previsão. Graham: ninguém sabe o humor de amanhã; o que se controla é o preço que se paga.")


DSP_CSS = """<style>
.dsp{border:1px solid rgba(128,128,128,.22);border-radius:18px;padding:14px 14px 12px;margin:8px 0 14px;text-align:left;
box-shadow:0 2px 10px rgba(0,0,0,.04)}
.dsp .hd{font-weight:800;font-size:1.06rem;line-height:1.25}
.dsp .sb{font-size:.8rem;opacity:.7;line-height:1.45;margin:3px 0 10px}
.dsp .lgd{display:flex;flex-wrap:wrap;gap:5px 12px;font-size:.73rem;margin-bottom:12px}
.dsp .lgd span{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.dsp .lgd i{display:inline-block;width:10px;height:10px;border-radius:50%;box-shadow:0 0 0 1.5px #fff,0 1px 2px rgba(0,0,0,.25)}
.dsp .lgd i.rg{width:11px;height:11px;background:none;box-shadow:none;border:2px solid currentColor}
.dsp .lgd b{font-size:.9rem;color:#8a8f98;line-height:1}
.dsp .yt{font-size:.68rem;opacity:.6;margin:0 0 6px}
.dsp .pl{position:relative;margin:0 4px 30px 34px}
.dsp .zn{position:absolute;left:0;top:0;border-radius:12px 0 0 0;
background:linear-gradient(150deg,rgba(37,125,224,.20) 0%,rgba(37,125,224,.05) 100%)}
.dsp .qz{position:absolute;left:7px;top:7px;font-size:.68rem;font-weight:800;color:#fff;background:#257de0;
border-radius:10px;padding:2px 9px;z-index:1;white-space:nowrap}
.dsp .ql{position:absolute;font-size:.64rem;opacity:.55;white-space:nowrap}
.dsp .gy{position:absolute;left:0;right:0;height:0;border-top:1px dashed rgba(128,128,128,.22)}
.dsp .gy.z{border-top:1.5px solid rgba(128,128,128,.55)}
.dsp .gy span{position:absolute;left:-36px;top:-7px;width:31px;text-align:right;font-size:.64rem;opacity:.6}
.dsp .gx{position:absolute;top:0;bottom:0;width:0;border-left:1px dashed rgba(128,128,128,.14)}
.dsp .gx.v{border-left:1.5px dashed rgba(128,128,128,.5)}
.dsp .gx span{position:absolute;bottom:-19px;left:0;transform:translateX(-50%);font-size:.64rem;opacity:.6;white-space:nowrap}
.dsp .gx.v span{font-weight:800;opacity:.8}
.dsp .xt{text-align:center;font-size:.68rem;opacity:.6;margin-top:-6px}
.dsp a.pt{position:absolute;width:30px;height:30px;margin:-15px 0 0 -15px;display:flex;align-items:center;
justify-content:center;text-decoration:none!important;color:inherit;z-index:2}
.dsp a.pt i{display:block;width:13px;height:13px;border-radius:50%;box-shadow:0 0 0 2px #fff,0 1px 4px rgba(0,0,0,.28)}
.dsp a.pt.s{filter:drop-shadow(0 0 1.2px #fff) drop-shadow(0 0 1px #fff) drop-shadow(0 1px 2px rgba(0,0,0,.3))}
.dsp a.pt.s i{width:19px;height:19px;border-radius:0;box-shadow:none;
clip-path:polygon(50% 0%,61% 35%,98% 35%,68% 57%,79% 91%,50% 70%,21% 91%,32% 57%,2% 35%,39% 35%)}
.dsp a.pt.c:after{content:"";position:absolute;width:24px;height:24px;border-radius:50%;border:2px solid currentColor;
opacity:.85}
.dsp a.lb{position:absolute;font-size:.69rem;font-weight:700;line-height:1;color:inherit;text-decoration:none!important;
white-space:nowrap;z-index:3;letter-spacing:.01em}
.dsp a.lb.g{opacity:.55;font-weight:600}
.dsp .pz{border-top:1px solid rgba(128,128,128,.16);margin-top:4px;padding-top:9px;font-size:.82rem}
.dsp .pz .ch{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
.dsp .pz .ch a{display:inline-block;border:1px solid rgba(37,125,224,.4);background:rgba(37,125,224,.06);border-radius:11px;
padding:2px 9px;font-size:.78rem;font-weight:700;text-decoration:none!important}
.dsp .pz .ch a small{font-weight:600;opacity:.7;margin-left:3px}
</style>"""


def _sm_dispersao(tab):
    """Gráfico queda × margem de Graham desenhado em HTML: cada ponto é um link para a análise da ação."""
    from html import escape as esc
    m = tab.dropna(subset=["Margem de Graham %", "Da máx. 52s %"]).copy()
    if m.empty:
        return
    m["y"] = m["Margem de Graham %"].clip(-100, 300)
    tem_c = {c["t"] for c in st.session_state.get("cart", [])}
    x0_ = float(min(m["Da máx. 52s %"].min(), -25)) - 4
    x1_ = float(max(m["Da máx. 52s %"].max(), -5)) + 3
    y0_ = float(min(m["y"].min(), -20)) - 18
    y1_ = float(max(m["y"].max(), 50)) * 1.08 + 22
    W, H = (300, 330) if CELULAR else (720, 430)
    X = lambda v: (v - x0_) / (x1_ - x0_) * 100
    Y = lambda v: (y1_ - v) / (y1_ - y0_) * 100
    m["_g"] = np.where(m["Aprovada Graham"], 0, np.where(m["Margem de Graham %"] > 0, 1, 2))
    COR = ["#257de0", "#f47230", "#b4bcc8"]
    quad = (m["Da máx. 52s %"] <= -20) & (m["Margem de Graham %"] > 0)
    rot = quad | m["Bazin aprovada"] | m["Ticker"].isin(tem_c) | (m["_g"] < 2)

    # nomes: a posição que não cobre outro ponto, outro nome nem a etiqueta da área
    pts = [(X(a_) * W / 100, Y(b_) * H / 100, 14 if t_ in tem_c else 9)
           for a_, b_, t_ in zip(m["Da máx. 52s %"], m["y"], m["Ticker"])]
    caixas, pos = [(0, 175, 0, 26)], {}

    def custo(b):
        a0, a1, b0, b1 = b
        c = sum(1 for px_, py_, r_ in pts if a0 - r_ < px_ < a1 + r_ and b0 - r_ < py_ < b1 + r_)
        c += sum(3 for c0, c1, d0, d1 in caixas if a0 < c1 and c0 < a1 and b0 < d1 and d0 < b1)
        c += 5 * (a0 < -30 or a1 > W + 2 or b0 < 0 or b1 > H)
        return c
    for _, r in m[rot].sort_values("y", ascending=False).iterrows():
        px_, py_ = X(r["Da máx. 52s %"]) * W / 100, Y(r["y"]) * H / 100
        w_, h_ = len(r["Ticker"]) * 6.6 + 2, 12
        o = 16 if r["Ticker"] in tem_c else 11
        cand = [("t", (px_ - w_ / 2, px_ + w_ / 2, py_ - o - h_, py_ - o)),
                ("r", (px_ + o, px_ + o + w_, py_ - h_ / 2, py_ + h_ / 2)),
                ("l", (px_ - o - w_, px_ - o, py_ - h_ / 2, py_ + h_ / 2)),
                ("b", (px_ - w_ / 2, px_ + w_ / 2, py_ + o, py_ + o + h_))]
        k_, bx = min(cand, key=lambda c_: custo(c_[1]))
        pos[r["Ticker"]] = (k_, o)
        caixas.append(bx)

    # eixos
    passo_y = 50 if (y1_ - y0_) <= 450 else 100
    ty = [v for v in range(int(np.ceil(y0_ / passo_y)) * passo_y, int(y1_) + 1, passo_y) if y0_ + 8 < v < y1_ - 8]
    tx = [v for v in range(int(np.ceil(x0_ / 10)) * 10, int(x1_) + 1, 10) if x0_ + 1 < v < x1_ - 1]
    h = (DSP_CSS + '<div class="dsp"><div class="hd">🎯 Onde estão as pechinchas</div>'
         '<div class="sb">Cada ponto é uma ação. Quanto mais à <b>esquerda</b>, mais ela caiu; quanto mais <b>alto</b>, '
         'mais barata está em relação ao número de Graham. Toque num ponto para abrir a análise.</div>'
         '<div class="lgd">'
         f'<span><i style="background:{COR[0]}"></i>Aprovada por Graham</span>'
         f'<span><i style="background:{COR[1]}"></i>Abaixo do nº, reprovada</span>'
         f'<span><i style="background:{COR[2]}"></i>Sem margem</span>'
         '<span><b>★</b>também Bazin</span>'
         + ('<span><i class="rg"></i>sua carteira</span>' if tem_c & set(m["Ticker"]) else "")
         + '</div><div class="yt">↑ margem de Graham</div>'
         f'<div class="pl" style="height:{H}px">'
         f'<div class="zn" style="width:{X(-20):.2f}%;height:{Y(0):.2f}%"></div>'
         '<div class="qz">✦ Caiu e tem margem</div>'
         f'<div class="ql" style="right:6px;top:7px">tem margem, caiu pouco</div>'
         f'<div class="ql" style="left:6px;bottom:6px">caiu sem margem</div>'
         f'<div class="ql" style="right:6px;bottom:6px">caro, perto da máxima</div>')
    for v in ty:
        h += (f'<div class="gy{" z" if v == 0 else ""}" style="top:{Y(v):.2f}%"><span>'
              f'{"+" if v > 0 else "−" if v < 0 else ""}{abs(v)}%</span></div>')
    if not any(v == 0 for v in ty):
        h += f'<div class="gy z" style="top:{Y(0):.2f}%"><span>0%</span></div>'
    for v in tx:
        h += (f'<div class="gx{" v" if v == -20 else ""}" style="left:{X(v):.2f}%"><span>'
              f'{"−" if v < 0 else ""}{abs(v)}%</span></div>')
    # pontos (cinzas por baixo)
    for _, r in m.sort_values("_g", ascending=False).iterrows():
        tk, g_ = r["Ticker"], int(r["_g"])
        cls = "pt" + (" s" if r["Bazin aprovada"] else "") + (" c" if tk in tem_c else "")
        tit = (f'{tk} · queda {_br(r["Da máx. 52s %"], 0)}% · margem {_pct(r["Margem de Graham %"], 0)} · '
               f'{r["Classificação de Graham"]}')
        h += (f'<a class="{cls}" href="{link_acao(tk)}" target="_self" title="{esc(tit)}" '
              f'style="left:{X(r["Da máx. 52s %"]):.2f}%;top:{Y(r["y"]):.2f}%"><i style="background:{COR[g_]}"></i></a>')
        if tk in pos:
            k_, o = pos[tk]
            tr = {"t": f"translate(-50%,calc(-100% - {o}px))", "r": f"translate({o}px,-50%)",
                  "l": f"translate(calc(-100% - {o}px),-50%)", "b": f"translate(-50%,{o}px)"}[k_]
            h += (f'<a class="lb{" g" if g_ == 2 else ""}" href="{link_acao(tk)}" target="_self" '
                  f'style="left:{X(r["Da máx. 52s %"]):.2f}%;top:{Y(r["y"]):.2f}%;transform:{tr}">{esc(tk)}</a>')
    h += '</div><div class="xt">← caiu mais · queda desde a máxima de 52 semanas</div>'
    if quad.any():
        n_q = int(quad.sum())
        h += (f'<div class="pz"><b>{n_q} {"pechincha" if n_q == 1 else "pechinchas"}</b> pelo gráfico: caíram 20% ou '
              'mais e estão abaixo do nº de Graham.<div class="ch">' + "".join(
                  f'<a class="tk" href="{link_acao(r_["Ticker"])}" target="_self">{esc(r_["Ticker"])}'
                  f'<small>{_pct(r_["Margem de Graham %"], 0)}</small></a>'
                  for _, r_ in m[quad].sort_values("Margem de Graham %", ascending=False).iterrows()) + '</div></div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)
    st.caption("Margem acima de 300% aparece no limite de cima. Sem lucro positivo não há número de Graham: essas ações "
               "não aparecem no gráfico. Pechincha aqui é candidata a estudo, não ordem de compra.")


def termometro_sr_mercado(dados, tab):
    """Humor do mercado hoje, por setor e ao longo do tempo."""
    from html import escape as esc
    ib, hist, hm = _humor_dados()
    st.subheader("🌡️ Humor do Sr. Mercado")
    if not hm:
        st.info("Sem histórico de preços suficiente para medir o humor do mercado.")
        return hist, ib
    v = hm["valor"]
    var = v - hm["um_mes"] if pd.notna(hm["um_mes"]) else np.nan
    h = SM_CSS + (f'<div class="smhd"><span class="fc">{_ROSTO.get(hm["faixa"], "")}</span><div>'
                            f'<div class="fx" style="color:{hm["cor"]}">{esc(hm["faixa"])}</div>'
                            f'<div class="sb">índice {v:.0f} de 100 · '
                            + ("estável em um mês" if pd.isna(var) or abs(var) < 1 else
                               f'{"mais deprimido" if var > 0 else "mais animado"} que há um mês ({var:+.0f})')
                            + '</div></div></div>'
                  f'<div class="smg"><div class="smpt" style="left:{v:.1f}%"></div>'
                  f'<div class="pv" style="left:{min(max(v, 6), 94):.1f}%">{v:.0f}</div></div>'
                  '<div class="smgl"><span>Eufórico</span><span>Otimista</span><span>Indeciso</span>'
                  '<span>Pessimista</span><span>Deprimido</span></div>')
    h += f'<div style="text-align:justify">{esc(hm["leitura"])}</div>'
    st.markdown(h, unsafe_allow_html=True)
    abaixo = tab.dropna(subset=["vs MM200 %"]).query("`vs MM200 %` < 0").sort_values("vs MM200 %")
    quedas_ = tab.dropna(subset=["Da máx. 52s %"]).sort_values("Da máx. 52s %")
    pl_ = tab[tab["P/L"] > 0].assign(EY=lambda d: 100 / d["P/L"]).sort_values("EY", ascending=False)
    k = [("〰️", "Abaixo da MM200", f'{hm["abaixo_mm200"]:.0f}%', "das ações, na média de 200 dias", "#b7791f",
          list(abaixo["Ticker"]),
          {"vals": {r["Ticker"]: f'{_pct(r["vs MM200 %"], 0)} da média' for _, r in abaixo.iterrows()},
           "vazio": "nenhuma abaixo da média"}),
         ("📉", "Queda mediana", _pct(hm["queda_mediana"], 0), "desde a máxima de 52 semanas", "#c23b3b",
          list(quedas_["Ticker"]))]
    if pd.notna(hm["ibov_da_max"]):
        nota_ib = ""
        if ib is not None and len(ib.dropna()):
            ano_ = ib.dropna().iloc[-252:]
            nota_ib = f"máxima de {_br(ano_.max(), 0)} em {ano_.idxmax():%d/%m/%y}"
        k.append(("📊", "Ibovespa", _pct(hm["ibov_da_max"], 0), "desde a máxima de 52 semanas", "#3b6fd6", [],
                  {"vazio": nota_ib}))
    if pd.notna(hm["rend_lucros"]):
        k.append(("💵", "Rendimento dos lucros", f'{_br(hm["rend_lucros"], 1)}%',
                  f'{_br(abs(hm["premio_rf"]), 1)} p.p. {"acima" if hm["premio_rf"] >= 0 else "abaixo"} da renda fixa '
                  f'({_br(taxa_rf, 1)}%)', "#1f8a4c" if hm["premio_rf"] >= 0 else "#b7791f", list(pl_["Ticker"]),
                  {"vals": {r["Ticker"]: f'rende {_br(r["EY"], 1)}%' for _, r in pl_.iterrows()}}))
    # perto da mínima de 52 semanas: o pessimismo no auge costuma deixar muitas ações no fundo do ano
    mn_ = tab.dropna(subset=["Mín. 52s (R$)", "Preço (R$)"])
    mn_ = mn_[mn_["Mín. 52s (R$)"] > 0].assign(DM=lambda d: (d["Preço (R$)"] / d["Mín. 52s (R$)"] - 1) * 100)
    if len(mn_):
        perto_ = mn_[mn_["DM"] <= 5].sort_values("DM")
        k.append(("🧊", "Perto da mínima", f"{len(perto_)} de {len(mn_)}", "a até 5% da mínima do ano", "#0e7c86",
                  list(perto_["Ticker"]),
                  {"vals": {r["Ticker"]: ("na mínima" if r["DM"] < 0.5 else f'+{_br(r["DM"], 1)}% da mínima')
                            for _, r in perto_.iterrows()},
                   "vazio": "nenhuma no fundo do ano: o pessimismo ainda não virou pânico"}))
    dmx, vmx = hm["maximo"]
    k.append(("🎭", "Mais deprimido que", f'{hm["percentil"]:.0f}%', f'dos dias desde {hm["desde"]:%m/%Y}', "#7c3aed", [],
              {"vazio": f"recorde: {vmx:.0f} de 100 em {dmx:%m/%Y}"}))
    atalhos(k)
    _sm_graham_hoje(tab, hm)
    _sm_depois(hist, hm)

    with st.expander("Como o humor é medido e onde ele está mais deprimido"):
        st.markdown(
            "O índice vai de **0 (eufórico) a 100 (deprimido)** e junta três medidas das ações analisadas: "
            "**40%** a fatia abaixo da média de 200 dias, **35%** a queda mediana desde a máxima de 52 semanas "
            "(−40% ou pior conta o máximo) e **25%** a queda do Ibovespa desde a máxima (−30% ou pior conta o "
            "máximo). O rendimento dos lucros (inverso do P/L mediano) é a comparação que Graham faz no cap. 3: "
            "ações só compensam o risco quando rendem mais que a renda fixa.")
        se_tab = sm.setores(tab)
        if len(se_tab):
            mx = max(float(-se_tab["queda"].min()), 1)
            st.markdown("**Queda mediana por setor** (desde a máxima de 52 semanas)")
            st.markdown("".join(
                f'<div class="smr"><span class="n">{esc(s_)}</span><span class="b"><div style="width:'
                f'{max(-r_["queda"], 0) / mx * 100:.0f}%"></div></span><span class="q">{_pct(r_["queda"], 0)}</span></div>'
                for s_, r_ in se_tab.iterrows()), unsafe_allow_html=True)
            st.caption("Quando o setor inteiro cai, o motivo costuma ser o ciclo ou o humor; quando só uma empresa "
                       "cai, o motivo costuma ser dela.")
    with st.expander("📈 Histórico do humor"):
        h2 = hist.iloc[-756:]
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        for (lo_, (lim, nome_, cor_)) in zip([0, 20, 40, 60, 80], sm.FAIXAS):
            fig.add_hrect(y0=lo_, y1=min(lim, 100), fillcolor=cor_, opacity=0.08, line_width=0)
        fig.add_trace(go.Scatter(x=h2.index, y=h2["Humor"], name="Humor (0–100)", line=dict(color="#111", width=2),
                                 hovertemplate="%{x|%d/%m/%Y}: %{y:.0f}<extra></extra>"), secondary_y=False)
        if h2["Ibovespa"].notna().any():
            fig.add_trace(go.Scatter(x=h2.index, y=h2["Ibovespa"], name="Ibovespa", line=dict(color="#3b6fd6",
                                     width=1.3), opacity=0.6, hovertemplate="%{x|%d/%m/%Y}: %{y:,.0f}<extra></extra>"),
                          secondary_y=True)
        fig.update_yaxes(range=[0, 100], title_text="Humor", secondary_y=False)
        fig.update_yaxes(title_text="Ibovespa" if not CELULAR else None, showgrid=False, secondary_y=True)
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.15),
                          hovermode="x unified")
        mostrar(fig, 380, 320)
        (dmx, vmx), (dmn, vmn) = hm["maximo"], hm["minimo"]
        st.caption(f"Faixas: vermelho eufórico, cinza indeciso, verde deprimido. Pico de depressão no período: "
                   f"{vmx:.0f} em {dmx:%d/%m/%Y}; maior euforia: {vmn:.0f} em {dmn:%d/%m/%Y}. Graham: compre quando "
                   "a linha está no verde e as empresas continuam boas; desconfie quando está no vermelho.")
    return hist, ib


def _cartao_sr(r, dg, spark, hist_l, novas):
    from html import escape as esc
    tk = r["Ticker"]
    o, vl = dg["origem"], dg["valor"]
    nome_ = nome_empresa(tk)
    sel = f'<span class="sl">{esc(r["Selo"])}</span>' if r.get("Selo") else ""
    sel += '<span class="sl nv">NOVA</span>' if tk in novas else ""
    h = (f'<div class="sm"><div class="smh"><a class="tk" href="{link_acao(tk)}" target="_self"><b>{esc(tk)} ›</b>'
         f'</a>{sel}<span class="smn" style="background:{_nota_cor(dg["nota"])}" title="Nota de oportunidade">'
         f'{dg["nota"]}</span></div><div class="cr">{esc(nome_ + " · " if nome_ else "")}{esc(r["Setor"])}</div>')
    if spark[0]:
        svg, fora = spark
        lg = ""
        if pd.notna(dg["limite"]):
            lg = {"acima": " · comprar até fica acima do gráfico", "abaixo": " · comprar até fica abaixo do gráfico"
                  }.get(fora, " · tracejado = comprar até")
        h += svg + f'<div class="smlg">1 ano · ponto cinza = máxima{lg}</div>'
    cel = [("Preço", f'R$ {_br(r["Preço (R$)"])}'), ("Da máxima", _pct(r["Da máx. 52s %"], 0)),
           ("Comprar até", f'R$ {_br(dg["limite"])}' if pd.notna(dg["limite"]) else "—"),
           ("Folga", _pct(dg["folga"], 0) if pd.notna(dg["folga"]) else "—"),
           ("Margem", _pct(dg["margem"], 0) if pd.notna(dg["margem"]) else "—"),
           ("Dividendos", f'{_br(r["DY médio 3a %"], 1)}%' if pd.notna(r["DY médio 3a %"]) else "—"),
           ("Faixa 5 anos", f'{dg["pos5"]:.0f}%' if pd.notna(dg["pos5"]) else "—"),
           ("Critérios", f'{int(r["Critérios defensivos"])}/7' if pd.notna(r["Critérios defensivos"]) else "—")]
    h += '<div class="smd">' + "".join(f'<div><span class="cr">{esc(a_)}</span><br><b>{esc(b_)}</b></div>'
                                      for a_, b_ in cel) + '</div>'
    bad = []
    if o:
        cor_o = {"Queda do mercado": "#6b7280", "Queda do setor": "#3b6fd6"}.get(o["tipo"], "#c23b3b")
        bad.append((o["tipo"], cor_o))
    bad.append((vl["estado"], _VAL_COR[vl["estado"]]))
    if tk in hist_l:
        dias = (pd.Timestamp.now(tz="America/Sao_Paulo") - hist_l[tk]["data"]).days
        bad.append(("Entrou hoje na lista" if dias < 1 else f"Na lista há {dias} dia{'s' if dias != 1 else ''}",
                    "#6b7280"))
    h += '<div class="smb">' + "".join(f'<span style="color:{c_}">{esc(t_)}</span>' for t_, c_ in bad) + '</div>'

    # detalhes
    d = '<details><summary>Por que caiu, o que sobrou de valor e a nota</summary>'
    if o and o["tipo"] != "Sem queda":
        q = -o["queda"]
        d += ('<div style="margin-top:6px"><b>De onde veio a queda</b></div><div class="smst">'
              + "".join(f'<div style="width:{o[k_] / q * 100:.1f}%;background:{_ORIG_COR[k_]}"></div>'
                        for k_ in ("mercado", "do_setor", "empresa") if o[k_] > 0)
              + '</div><div class="smlg">'
              + f'<i style="background:{_ORIG_COR["mercado"]}"></i>mercado {_br(o["mercado"], 0)} p.p.'
              + f'<i style="background:{_ORIG_COR["do_setor"]}"></i>setor {_br(o["do_setor"], 0)} p.p.'
              + f'<i style="background:{_ORIG_COR["empresa"]}"></i>empresa {_br(o["empresa"], 0)} p.p.</div>')
        txt = (f'Desde a máxima de {o["data_max"]:%d/%m/%Y}, a ação caiu {_br(q, 0)}%')
        if pd.notna(o["ibov"]):
            txt += f'; o Ibovespa {"caiu" if o["ibov"] < 0 else "subiu"} {_br(abs(o["ibov"]), 0)}%'
        if pd.notna(o["setor"]):
            txt += (f' e o setor {"caiu" if o["setor"] < 0 else "subiu"} {_br(abs(o["setor"]), 0)}% '
                    f'(mediana de {o["n_pares"]} ações)')
        d += f'<div class="smsub" style="margin-top:4px">{esc(txt)}.</div>'
    d += (f'<div style="margin-top:8px"><b>O preço caiu; e o valor?</b></div>'
          + (f'<div>{esc(vl["texto"][0].upper() + vl["texto"][1:])}.</div>' if vl["texto"] else "")
          + f'<div class="smsub">{esc(vl["leitura"])}</div>')
    d += '<div style="margin-top:8px"><b>Nota de oportunidade: ' + f'{dg["nota"]}/100</b></div>'
    pesos = {"Margem de segurança": 35, "Qualidade": 25, "Intensidade da queda": 20, "Valor intacto": 20}
    for nm, val in dg["componentes"].items():
        d += (f'<div class="smr"><span class="n">{esc(nm)}</span><span class="b"><div style="width:'
              f'{val * 100 / pesos[nm] * 100:.0f}%;background:#1f8a4c"></div></span>'
              f'<span class="q">{val * 100:.0f}/{pesos[nm]}</span></div>')
    if tk in hist_l and pd.notna(hist_l[tk]["preco"]) and hist_l[tk]["preco"] > 0:
        e_ = hist_l[tk]
        d += (f'<div class="smsub" style="margin-top:6px">Entrou na lista em {e_["data"]:%d/%m/%Y} a '
              f'R$ {_br(e_["preco"])}; desde então {_pct((r["Preço (R$)"] / e_["preco"] - 1) * 100, 1)}.</div>')
    d += '</details>'
    return h + d + '</div>'


def lista_sr_mercado(tab, dados, ib, hist_alertas, novas):
    from html import escape as esc
    dep = pl.deprimidas(tab)
    fila = sm.na_fila(tab)
    arm = sm.armadilhas(tab)
    st.subheader(f"Sr. Mercado deprimido: {len(dep)} ações")
    st.caption("Caíram forte (20% ou mais desde a máxima, ou pontuação de queda ≥ 50) **e** passam nos critérios "
               "de Graham ou de Bazin. Cada cartão diz de onde veio a queda, se o valor da empresa caiu junto e "
               "dá uma nota de oportunidade. São candidatas a estudo, não ordens de compra.")
    opcoes = {f"Deprimidas · {len(dep)}": "dep", f"Na fila · {len(fila)}": "fila",
              f"Armadilhas · {len(arm)}": "arm"}
    esc_l = st.segmented_control("Lista", list(opcoes), default=list(opcoes)[0], key="sm_lista",
                                 label_visibility="collapsed") or list(opcoes)[0]
    qual = opcoes[esc_l]
    px = sm._precos(dados)

    if qual == "dep":
        if dep.empty:
            st.info("Nenhuma ação atende às duas condições hoje. Para Graham, às vezes o certo é esperar: "
                    "veja a lista **Na fila**.")
            return
        diag = {r["Ticker"]: sm.diagnostico(r, fund.get(r["Ticker"], {}), px, a.SETOR_DE, ib)
                for _, r in dep.iterrows()}
        ordem = st.selectbox("Ordenar por", ["Nota de oportunidade", "Maior queda", "Maior margem de segurança",
                                             "Maior dividend yield", "Os dois livros primeiro"], key="sm_ordem")
        dep = dep.assign(_nota=dep["Ticker"].map(lambda t: diag[t]["nota"]),
                         _marg=dep["Ticker"].map(lambda t: diag[t]["margem"]))
        chave = {"Nota de oportunidade": ("_nota", False), "Maior queda": ("Da máx. 52s %", True),
                 "Maior margem de segurança": ("_marg", False), "Maior dividend yield": ("DY médio 3a %", False)}
        if ordem in chave:
            dep = dep.sort_values(chave[ordem][0], ascending=chave[ordem][1], na_position="last")
        n_int = sum(diag[t]["valor"]["estado"] == "Valor intacto" for t in dep["Ticker"])
        n_emp = sum(diag[t]["origem"].get("tipo") == "Queda da própria empresa" for t in dep["Ticker"])
        cartoes([("Nota média", f'{np.mean([d["nota"] for d in diag.values()]):.0f}', "de 0 a 100", None),
                 ("Valor intacto", f"{n_int} de {len(dep)}", "lucro não caiu junto", "verde" if n_int else None,
                  [t for t in dep["Ticker"] if diag[t]["valor"]["estado"] == "Valor intacto"]),
                 ("Queda da empresa", f"{n_emp} de {len(dep)}", "investigar o motivo", None,
                  [t for t in dep["Ticker"] if diag[t]["origem"].get("tipo") == "Queda da própria empresa"])])
        hist_l = sm.historico_lista(hist_alertas, dep["Ticker"])
        st.markdown(SM_CSS + "".join(
            _cartao_sr(r, diag[r["Ticker"]], sm.sparkline(px[r["Ticker"]], diag[r["Ticker"]]["limite"])
                       if r["Ticker"] in px else ("", None), hist_l, novas)
            for _, r in dep.iterrows()), unsafe_allow_html=True)
        with st.expander("Como ler a nota de oportunidade"):
            st.markdown(
                "- **Margem de segurança (35 pontos):** quanto o preço está abaixo do nº de Graham ou do preço teto "
                "de Bazin, o que for maior (100% de margem = nota cheia).\n"
                "- **Qualidade (25):** critérios defensivos de Graham atendidos (de 7) e aprovação de Bazin.\n"
                "- **Intensidade da queda (20):** queda desde a máxima e pontuação de queda. Quanto mais deprimido "
                "o Sr. Mercado está com a ação, maior a nota.\n"
                "- **Valor intacto (20):** o lucro do último ano contra a média dos 3 anteriores. Preço que cai "
                "com o lucro de pé é o caso clássico de Graham; preço que cai com o lucro despencando pode ter motivo.\n\n"
                "**De onde veio a queda** separa o quanto se explica pelo Ibovespa, o quanto pelo setor (mediana das "
                "outras ações do setor) e o resto, que é da própria empresa.")
        exp = dep[["Ticker", "Setor", "Selo", "Preço (R$)", "Da máx. 52s %", "Nº de Graham (R$)",
                   "Margem de Graham %", "Preço teto Bazin (R$)", "Margem Bazin %", "DY 12m %", "DY médio 3a %",
                   "P/L", "P/VPA", "Critérios defensivos", "Classificação de Graham", "Classificação Bazin"]].copy()
        exp["Nota de oportunidade"] = dep["_nota"].values
        exp["Origem da queda"] = [diag[t]["origem"].get("tipo", "") for t in dep["Ticker"]]
        exp["Valor"] = [diag[t]["valor"]["estado"] for t in dep["Ticker"]]
        exp["Comprar até (R$)"] = [diag[t]["limite"] for t in dep["Ticker"]]
        st.download_button("Baixar lista (CSV)", exp.round(2).to_csv(index=False, sep=";", decimal=",")
                           .encode("utf-8-sig"), "sr_mercado_deprimido.csv", "text/csv")

    elif qual == "fila":
        st.markdown("Boas empresas, aprovadas por Graham ou Bazin, que o Sr. Mercado **ainda não pôs em promoção**. "
                    "Graham sugere fazer a lição de casa antes e esperar o preço vir até você.")
        if fila.empty:
            st.info("Nenhuma aprovada fora da lista de deprimidas.")
            return
        h = SM_CSS
        for _, r in fila.iterrows():
            fz = r["Falta cair %"]
            if pd.isna(fz):
                txt, larg, cor_ = "sem preço de compra calculado", 0, "#8a8f98"
            elif fz >= 0:
                txt, larg, cor_ = f"já abaixo do limite ({_pct(fz, 0)} de folga)", 100, "#1f8a4c"
            else:
                cair = (1 - r["Limite"] / r["Preço (R$)"]) * 100
                txt, larg, cor_ = f"precisa cair {_br(cair, 0)}% até R$ {_br(r['Limite'])}", max(0, 100 - cair * 2), "#b7791f"
            h += (f'<div class="smf"><div style="flex:1"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self">'
                  f'<b>{esc(r["Ticker"])} ›</b></a> <span class="smsub">{esc(r["Selo"])} · '
                  f'{_pct(r["Da máx. 52s %"], 0)} da máxima</span><div class="smsub">{esc(txt)}</div>'
                  f'<div class="bar"><div style="width:{larg:.0f}%;background:{cor_}"></div></div></div>'
                  f'<div style="text-align:right;white-space:nowrap"><b>R$ {_br(r["Preço (R$)"])}</b></div></div>')
        st.markdown(h, unsafe_allow_html=True)
        st.caption("A barra mostra quão perto o preço está do limite de compra (cheia = já dá para comprar com "
                   "margem de segurança). Quando uma delas cair 20% desde a máxima, ela entra na lista de deprimidas.")

    else:
        st.markdown("Caíram forte, mas **sem valor por trás**. Graham avisa: preço baixo não é sinônimo de barato; "
                    "sem lucro consistente ou sem margem de segurança, a queda pode continuar.")
        if arm.empty:
            st.success("Nenhuma ação caiu forte sem passar nos critérios.")
            return
        h = SM_CSS
        for _, r in arm.iterrows():
            h += (f'<div class="smf"><div style="flex:1"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self">'
                  f'<b style="color:#c23b3b">{esc(r["Ticker"])} ›</b></a> <span class="smsub">{esc(r["Setor"])}</span>'
                  f'<div class="smsub">{esc(sm.motivo_armadilha(r))}</div></div>'
                  f'<div style="text-align:right;white-space:nowrap"><b>{_pct(r["Da máx. 52s %"], 0)}</b>'
                  f'<div class="smsub">da máxima</div></div></div>')
        st.markdown(h, unsafe_allow_html=True)


# ---------------- Dividendos (Bazin) ----------------
_TEND_COR = {"Dividendos crescendo": "#1f8a4c", "Dividendos estáveis": "#3b6fd6", "Dividendos caindo": "#c23b3b",
             "Sem comparação": "#8a8f98"}


def _dados_bazin(tab):
    """Consistência, payout e nota de cada ação, uma vez por execução."""
    out = {}
    for _, r in tab.iterrows():
        tk = r["Ticker"]
        f_ = fund.get(tk, {})
        c_ = dv.consistencia(f_)
        pay = dv.payout(f_, c_["d12"], tk)
        n_, comp = dv.nota(r, avb[tk], c_, pay, dy_min)
        out[tk] = {"c": c_, "payout": pay, "nota": n_, "comp": comp}
    return out


def _cartao_bazin(r, info, ag):
    from html import escape as esc
    tk, c_ = r["Ticker"], info["c"]
    nome_ = nome_empresa(tk)
    h = (f'<div class="sm"><div class="smh"><a class="tk" href="{link_acao(tk)}" target="_self"><b>{esc(tk)} ›</b>'
         f'</a>' + (f'<span class="sl">{esc(r["Selo"])}</span>' if r.get("Selo") else "")
         + f'<span class="smn" style="background:{_nota_cor(info["nota"])}" title="Nota Bazin">{info["nota"]}</span>'
         f'</div><div class="cr">{esc(nome_ + " · " if nome_ else "")}{esc(r["Setor"])}</div>')
    h += dv.barras_svg(c_["serie"], c_["ano_atual"])
    h += (f'<div class="smlg">Dividendos por ação a cada ano · {c_["ano_atual"]} ainda em curso '
          f'(barra clara)</div>')
    cel = [("Yield 12m", f'{_br(r["DY 12m %"], 1)}%' if pd.notna(r["DY 12m %"]) else "—"),
           ("Yield 3 anos", f'{_br(r["DY médio 3a %"], 1)}%' if pd.notna(r["DY médio 3a %"]) else "—"),
           ("Preço teto", f'R$ {_br(r["Preço teto Bazin (R$)"])}' if pd.notna(r["Preço teto Bazin (R$)"]) else "—"),
           ("Margem", _pct(r["Margem Bazin %"], 0) if pd.notna(r["Margem Bazin %"]) else "—"),
           ("Preço", f'R$ {_br(r["Preço (R$)"])}'),
           ("Pagando há", f'{c_["seguidos"]} anos' if c_["seguidos"] != 1 else "1 ano"),
           ("Cresc./ano", _pct(c_["cagr5"], 0) if pd.notna(c_["cagr5"]) else "—"),
           ("Payout", f'{info["payout"]:.0f}%' if pd.notna(info["payout"]) else "—")]
    h += '<div class="smd">' + "".join(f'<div><span class="cr">{esc(a_)}</span><br><b>{esc(b_)}</b></div>'
                                      for a_, b_ in cel) + '</div>'
    bad = [(c_["tendencia"], _TEND_COR[c_["tendencia"]])]
    prox = ag[ag["Ticker"] == tk]
    if len(prox):
        dt = prox[prox["Ainda dá tempo"]]
        if len(dt):
            u = dt.iloc[0]
            bad.append((f'Data com {u["Data com"]:%d/%m}: ainda dá tempo', "#1f8a4c"))
        pg = prox[prox["Pagamento"].notna()]
        if len(pg):
            u = pg.iloc[0]
            bad.append((f'Paga R$ {_br(pg[pg["Pagamento"] == u["Pagamento"]]["Valor (R$)"].sum(), 2)} em '
                        f'{u["Pagamento"]:%d/%m}', "#3b6fd6"))
    if c_["cortes"]:
        bad.append((f'Cortou o dividendo em {c_["cortes"]} ano{"s" if c_["cortes"] > 1 else ""}', "#b7791f"))
    if pd.notna(info["payout"]) and info["payout"] > 100:
        bad.append(("Paga mais do que lucra", "#c23b3b"))
    h += '<div class="smb">' + "".join(f'<span style="color:{c__}">{esc(t_)}</span>' for t_, c__ in bad) + '</div>'
    d = '<details><summary>Critérios de Bazin, nota e renda</summary><div style="margin-top:6px">'
    for nome_c, ok, txt in avb[tk]["_bazin"]:
        ic = "✅" if ok else ("➖" if ok is None else "❌")
        d += f'<div style="margin:3px 0">{ic} <b>{esc(nome_c)}</b><div class="smsub">{esc(txt)}</div></div>'
    d += f'</div><div style="margin-top:8px"><b>Nota Bazin: {info["nota"]}/100</b></div>'
    pesos = {"Renda": 30, "Constância": 25, "Preço": 25, "Solidez": 20}
    for nm, val in info["comp"].items():
        d += (f'<div class="smr"><span class="n">{esc(nm)}</span><span class="b"><div style="width:'
              f'{val / pesos[nm] * 100:.0f}%;background:#1f8a4c"></div></span>'
              f'<span class="q">{val:.0f}/{pesos[nm]}</span></div>')
    if pd.notna(r["Dividendo médio 3a (R$)"]) and r["Dividendo médio 3a (R$)"] > 0:
        qtd = int(10000 // r["Preço (R$)"])
        ano_ = qtd * r["Dividendo médio 3a (R$)"]
        d += (f'<div class="smsub" style="margin-top:6px">R$ 10 mil hoje compram {qtd} ações, que rendem cerca de '
              f'R$ {_br(ano_, 0)} por ano (R$ {_br(ano_ / 12, 0)} por mês) se a média de 3 anos se repetir.</div>')
    return h + d + '</details></div>'


def listas_bazin(tab, info, ag):
    from html import escape as esc
    ab = tab[tab["Bazin aprovada"]]
    ql = dv.quase_la(tab, dy_min)
    vd = dv.venderia(tab)
    opcoes = {f"Aprovadas · {len(ab)}": "ab", f"Quase lá · {len(ql)}": "ql", f"Bazin venderia · {len(vd)}": "vd"}
    esc_l = st.segmented_control("Lista Bazin", list(opcoes), default=list(opcoes)[0], key="bz_lista",
                                 label_visibility="collapsed") or list(opcoes)[0]
    qual = opcoes[esc_l]
    if qual == "ab":
        if ab.empty:
            st.info("Nenhuma ação passa hoje. Bazin: se nada paga o mínimo, a renda fixa é a melhor escolha. "
                    "Veja a lista **Quase lá**.")
            return
        ordem = st.selectbox("Ordenar por", ["Nota Bazin", "Maior yield", "Maior margem até o teto",
                                             "Mais anos seguidos pagando", "Dividendos crescendo mais"], key="bz_ordem")
        ab = ab.assign(_n=ab["Ticker"].map(lambda t: info[t]["nota"]),
                       _s=ab["Ticker"].map(lambda t: info[t]["c"]["seguidos"]),
                       _g=ab["Ticker"].map(lambda t: info[t]["c"]["cagr5"]))
        chave = {"Nota Bazin": "_n", "Maior yield": "DY médio 3a %", "Maior margem até o teto": "Margem Bazin %",
                 "Mais anos seguidos pagando": "_s", "Dividendos crescendo mais": "_g"}[ordem]
        ab = ab.sort_values(chave, ascending=False, na_position="last")
        st.markdown(SM_CSS + "".join(_cartao_bazin(r, info[r["Ticker"]], ag) for _, r in ab.iterrows()),
                    unsafe_allow_html=True)
        with st.expander("Como ler a nota Bazin"):
            st.markdown(
                f"- **Renda (30 pontos):** yield médio de 3 anos; nota cheia em {_br(dy_min * 1.5, 0)}% ou mais.\n"
                "- **Constância (25):** anos seguidos pagando (8 ou mais = cheio), anos com dividendos nos "
                "últimos 10 e crescimento em 5 anos; perde pontos a cada corte forte (mais de 30%).\n"
                "- **Cresc./ano** compara a média dos 3 últimos anos com a média de 3 anos, cinco anos antes.\n"
                "- **Preço (25):** margem até o preço teto; nota cheia com 50% de margem.\n"
                "- **Solidez (20):** empresa com lucro, dívida não excessiva e payout de até 100% (quem paga mais "
                "do que lucra não sustenta o dividendo).\n\n"
                "Bazin olhava a **regularidade** antes do tamanho: um yield alto de um ano só costuma ser "
                "dividendo extraordinário.")
    elif qual == "ql":
        st.markdown("Boas pagadoras que **ainda não passam** em Bazin, quase sempre porque o preço está acima do teto. "
                    "Bazin esperava a queda: \"os crashes são salutares\" quando trazem o yield de volta ao mínimo.")
        if ql.empty:
            st.info("Nenhuma ação perto de passar.")
            return
        h = SM_CSS
        for _, r in ql.iterrows():
            fz = r["Falta cair %"]
            if pd.notna(fz) and fz > 0:
                txt = f'precisa cair {_br(fz, 0)}% até o teto de R$ {_br(r["Preço teto Bazin (R$)"])}'
                larg, cor_ = max(0, 100 - fz * 2), "#b7791f"
            else:
                txt, larg, cor_ = "já abaixo do teto; falta regularidade ou yield nos 3 anos", 100, "#3b6fd6"
            h += (f'<div class="smf"><div style="flex:1"><a class="tk" href="{link_acao(r["Ticker"])}" '
                  f'target="_self"><b>{esc(r["Ticker"])} ›</b></a> <span class="smsub">yield 3 anos '
                  f'{_br(r["DY médio 3a %"], 1)}% · nota {info[r["Ticker"]]["nota"]}</span>'
                  f'<div class="smsub">{esc(txt)}</div><div class="bar"><div style="width:{larg:.0f}%;'
                  f'background:{cor_}"></div></div></div><div style="text-align:right;white-space:nowrap">'
                  f'<b>R$ {_br(r["Preço (R$)"])}</b></div></div>')
        st.markdown(h, unsafe_allow_html=True)
    else:
        st.markdown(f"Pagaram menos de {dy_min:g}% nos **dois últimos anos**. A regra de venda de Bazin: quando o "
                    "yield fica abaixo do mínimo por dois períodos, a ação já cumpriu o papel e o dinheiro rende mais "
                    "em outra pagadora ou na renda fixa.")
        if vd.empty:
            st.success("Nenhuma ação na regra de venda.")
            return
        h = SM_CSS
        for _, r in vd.iterrows():
            ys = avb[r["Ticker"]]["_ys"]
            anos_ = avb[r["Ticker"]]["_anos"]
            hist_y = " · ".join(f"{a_}: {_br(y_, 1)}%" for a_, y_ in zip(anos_, ys) if pd.notna(y_))
            h += (f'<div class="smf"><div style="flex:1"><a class="tk" href="{link_acao(r["Ticker"])}" '
                  f'target="_self"><b style="color:#c23b3b">{esc(r["Ticker"])} ›</b></a> '
                  f'<span class="smsub">{esc(info[r["Ticker"]]["c"]["tendencia"].lower())}</span>'
                  f'<div class="smsub">{esc(hist_y)}</div></div><div style="text-align:right;white-space:nowrap">'
                  f'<b>{_br(r["DY 12m %"], 1)}%</b><div class="smsub">yield 12 meses</div></div></div>')
        st.markdown(h, unsafe_allow_html=True)


def agenda_bazin(ag, tab):
    from html import escape as esc
    cart_q = {c["t"]: c["q"] for c in st.session_state.get("cart", [])}
    st.subheader("📅 Agenda de proventos")
    st.caption("Anúncios na B3 com data com ainda por vir (quem tiver a ação no fim desse dia recebe) ou pagamento "
               "futuro. Atualizado todo dia.")
    if ag.empty:
        st.info("Nenhum provento anunciado com pagamento futuro para as ações analisadas.")
        return
    ag = ag[ag["Ticker"].isin(tab["Ticker"])]
    so_tempo = st.toggle("Só os que ainda dá tempo de garantir (data com futura)", value=False, key="bz_ag_tempo")
    if so_tempo:
        ag = ag[ag["Ainda dá tempo"]]
    if ag.empty:
        st.info("Nenhum provento com data com futura agora.")
        return
    preco_ = tab.set_index("Ticker")["Preço (R$)"]
    h = SM_CSS
    mes_atual = None
    for _, r in ag.iterrows():
        dp = r["Pagamento"]
        rot = f'{dv.MESES[dp.month - 1]}/{dp.year}' if pd.notna(dp) and dp else "sem data de pagamento"
        if rot != mes_atual:
            h += f'<div style="margin:12px 0 2px;font-weight:700;text-transform:capitalize">{rot}</div>'
            mes_atual = rot
        yld = r["Valor (R$)"] / preco_.get(r["Ticker"], np.nan) * 100
        tag = ('<span style="color:#1f8a4c;font-weight:600"> · ainda dá tempo</span>' if r["Ainda dá tempo"] else "")
        h += (f'<div class="smf"><div style="flex:1"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self">'
              f'<b>{esc(r["Ticker"])} ›</b></a> <span class="smsub">{esc(r["Tipo"])}</span>'
              f'<div class="smsub">data com {r["Data com"]:%d/%m/%Y}'
              + (f' · paga {dp:%d/%m/%Y}' if pd.notna(dp) and dp else "") + f'{tag}</div></div>'
              f'<div style="text-align:right;white-space:nowrap"><b>R$ {_br(r["Valor (R$)"], 4).rstrip("0").rstrip(",")}</b>'
              f'<div class="smsub">{_br(yld, 2)}% do preço</div>'
              + (f'<div class="smsub" style="color:#1f8a4c;font-weight:700">você: R$ {_br(r["Valor (R$)"] * cart_q[r["Ticker"]])}'
                 '</div>' if r["Ticker"] in cart_q else "") + '</div></div>')
    st.markdown(h, unsafe_allow_html=True)
    st.caption("JCP tem 15% de imposto retido na fonte; o valor mostrado é o bruto anunciado.")


# ---------------- Aba Bazin: resumo, sua carteira, preço teto e calendário ----------------
BZT_CSS = """<style>
.bzh{border:1px solid rgba(31,138,76,.35);background:rgba(31,138,76,.06);border-radius:14px;padding:12px 14px;margin:6px 0 10px}
.bzh.neg{border-color:rgba(194,59,59,.35);background:rgba(194,59,59,.05)}
.bzh .t{font-weight:800;font-size:1.02rem;margin-bottom:4px}
.bzh .l{font-size:.88rem;margin:5px 0;line-height:1.45;text-align:left}
.bzh .ch{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 2px}
.bzh .ch a{display:inline-block;border:1px solid rgba(31,138,76,.45);border-radius:12px;padding:3px 10px;font-size:.84rem;
text-decoration:none!important}
.bzh .ch a small{opacity:.7;margin-left:4px}
.bzt{padding:8px 0 10px;border-bottom:1px solid rgba(128,128,128,.15)}
.bzt .bzt-h{display:flex;align-items:baseline;gap:8px;font-size:.88rem}
.bzt .bzt-h .bzt-v{margin-left:auto;font-weight:800;white-space:nowrap}
.bzt .bzt-s{font-size:.76rem;opacity:.75}
.bzt .bzt-tr{position:relative;height:10px;border-radius:5px;background:rgba(128,128,128,.16);margin:7px 2px 0}
.bzt .bzt-ok{position:absolute;left:0;top:0;height:10px;border-radius:5px;background:rgba(31,138,76,.45)}
.bzt .bzt-pt{box-sizing:border-box;position:absolute;top:-3px;width:16px;height:16px;margin-left:-8px;border-radius:50%;
background:#3b6fd6;border:2px solid #fff;box-shadow:0 0 0 1px #3b6fd6;padding:0}
.bzcal{width:100%;border-collapse:collapse;font-size:.8rem;table-layout:fixed}
.bzcal th{font-size:.66rem;font-weight:600;opacity:.65;padding:2px 0;text-align:center}
.bzcal td{border:none;border-bottom:1px solid rgba(128,128,128,.12);padding:5px 0;text-align:center}
.bzcal td:first-child,.bzcal th:first-child{text-align:left;width:4.6rem}
.bzcal td a{text-decoration:none;font-weight:700}
.bzcal i{display:inline-block;width:11px;height:11px;border-radius:50%}
.bzcal tr.tot td{font-weight:800;border-bottom:none;padding-top:7px}
.bzcal tr.tot td.vz{color:#c23b3b}
.bzp{text-align:left}
.bzp .res{border-radius:20px;padding:14px;margin:4px 0 6px}
.bzp .res .hd{display:flex;align-items:center;gap:12px}
.bzp .res .hd .ic{width:46px;height:46px;flex:none;border-radius:14px;display:flex;align-items:center;justify-content:center;
font-size:1.45rem}
.bzp .res .hd small{display:block;font-size:.68rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.6}
.bzp .res .hd b{display:block;font-size:1.2rem;line-height:1.25}
.bzp .res .br{display:flex;gap:3px;height:10px;margin:13px 0 8px}
.bzp .res .br i{display:block;border-radius:99px}
.bzp .res .lg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.8rem;line-height:1.4}
.bzp .res .lg i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}
.bzp .res .tx{font-size:.8rem;line-height:1.45;opacity:.78;margin-top:9px;padding-top:9px;
border-top:1px solid rgba(128,128,128,.16)}
.bzp .gt{display:flex;align-items:center;gap:8px;margin:18px 0 8px;font-size:.95rem;font-weight:800}
.bzp .gt em{font-style:normal;font-size:.74rem;border-radius:999px;padding:1px 9px;color:#fff}
.bzp .gt small{font-size:.76rem;font-weight:500;opacity:.7;margin-left:auto}
.bzp .gs{display:grid;gap:9px}
.bzp .ac{border-radius:17px;padding:12px 13px 11px;min-width:0}
.bzp .ac .tp{display:flex;justify-content:space-between;align-items:center;gap:10px}
.bzp .ac .tp a{font-size:1.08rem;font-weight:800;text-decoration:none!important}
.bzp .ac .tp small{display:block;font-size:.76rem;opacity:.7;line-height:1.3}
.bzp .ac .tp .vl{text-align:right;white-space:nowrap}.bzp .ac .tp .vl b{font-size:1.08rem}
.bzp .ac .ms{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:10px}
.bzp .ac .ms div{border-radius:11px;padding:6px 8px 7px;background:rgba(128,128,128,.08);min-width:0}
.bzp .ac .ms small{display:block;font-size:.69rem;opacity:.75;line-height:1.3}
.bzp .ac .ms b{font-size:1.02rem;line-height:1.3}
.bzp .ac .pt{margin-top:11px;font-size:.76rem}
.bzp .ac .pt .l{display:flex;justify-content:space-between;gap:8px}.bzp .ac .pt .l span{opacity:.78}
.bzp .ac .pt .tr{position:relative;height:8px;border-radius:99px;background:rgba(128,128,128,.17);margin:8px 7px 3px}
.bzp .ac .pt .tr i{position:absolute;left:0;top:0;height:8px;border-radius:99px;background:rgba(31,138,76,.42)}
.bzp .ac .pt .tr u{box-sizing:border-box;position:absolute;top:-3px;width:14px;height:14px;margin-left:-7px;
border-radius:50%;background:#3b6fd6;border:2px solid #fff;box-shadow:0 0 0 1px #3b6fd6}
.bzp .ac .mt{margin-top:9px;font-size:.81rem;line-height:1.4}
.bzp .ac .mt div{display:flex;gap:7px;margin-top:3px}.bzp .ac .mt div>b{flex:none}
.bzp .ac .dc{border-radius:11px;padding:7px 10px;margin-top:9px;font-size:.8rem;line-height:1.4;background:rgba(59,111,214,.1)}
.bzp .fr{border-radius:14px;padding:9px 12px;margin-top:14px;font-size:.8rem;line-height:1.45;background:rgba(128,128,128,.08)}
@media (min-width:900px){.bzp .gs{grid-template-columns:repeat(2,minmax(0,1fr))}}
.bzme{display:flex;gap:10px;padding:9px 0;border-bottom:1px solid rgba(128,128,128,.15);font-size:.86rem}
.bzme .bzme-v{margin-left:auto;text-align:right;white-space:nowrap}
.bzme .bzme-st{display:inline-block;border-radius:9px;padding:0 7px;font-size:.72rem;font-weight:700;color:#fff;margin-top:3px}
.bzm{margin:4px 0 12px;text-align:left}
.bzm .hd{font-size:.68rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.6;margin-bottom:7px}
.bzm .g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
.bzm .g>div{border-radius:15px;padding:10px 11px;border:1px solid rgba(128,128,128,.13);min-width:0}
.bzm .g .i{width:32px;height:32px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:1.05rem}
.bzm .g b{display:block;font-size:.88rem;margin-top:8px;line-height:1.25}
.bzm .g span{display:block;font-size:.74rem;opacity:.72;line-height:1.4;margin-top:3px}
.bzm .g em{font-style:normal;font-weight:800;opacity:1}
@media (min-width:700px){.bzm .g{grid-template-columns:repeat(4,minmax(0,1fr))}}
.bzx{border-radius:20px;padding:14px 14px 12px;margin:6px 0 14px;text-align:left;box-shadow:0 3px 14px rgba(0,0,0,.05)}
.bzx .hd{display:flex;align-items:center;gap:12px}
.bzx .hd .ic{width:46px;height:46px;flex:none;border-radius:14px;display:flex;align-items:center;justify-content:center;
font-size:1.45rem}
.bzx .hd small{display:block;font-size:.68rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.6}
.bzx .hd b{display:block;font-size:1.2rem;line-height:1.25}
.bzx .tx{font-size:.86rem;line-height:1.5;opacity:.85;margin-top:9px}
.bzx .cmp{margin-top:12px;border-radius:15px;background:rgba(255,255,255,.75);border:1px solid rgba(128,128,128,.12);
padding:10px 12px}
.bzx .cmp .r{display:grid;grid-template-columns:7.2rem minmax(0,1fr) 3.4rem;gap:9px;align-items:center;margin:5px 0;
font-size:.78rem}
.bzx .cmp .r .bx{height:12px;border-radius:99px;background:rgba(128,128,128,.12);position:relative;overflow:hidden}
.bzx .cmp .r .bx i{position:absolute;left:0;top:0;bottom:0;border-radius:99px}
.bzx .cmp .r b{text-align:right;font-size:.95rem}
.bzx .cmp .v{font-size:.76rem;line-height:1.45;margin-top:8px;padding-top:8px;border-top:1px solid rgba(128,128,128,.12)}
.bzx .cmp .v span{opacity:.75}
.bzx .st{font-size:.68rem;font-weight:800;letter-spacing:.07em;text-transform:uppercase;opacity:.6;margin:14px 0 7px}
.bzx .pd{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px}
.bzx .pd a{display:block;border-radius:15px;padding:10px 10px 9px;text-decoration:none!important;color:inherit!important;
background:rgba(255,255,255,.8);border:1px solid rgba(31,138,76,.22);min-width:0}
.bzx .pd .m{display:flex;justify-content:space-between;align-items:center;font-size:1.15rem;line-height:1}
.bzx .pd .m em{font-style:normal;font-size:.68rem;font-weight:800;border-radius:999px;padding:2px 7px;
background:rgba(31,138,76,.12);color:#1f8a4c}
.bzx .pd .t{display:block;font-weight:800;font-size:.98rem;color:#1f8a4c;margin-top:5px}
.bzx .pd .nb{height:6px;border-radius:99px;background:rgba(128,128,128,.14);margin:7px 0 4px;overflow:hidden}
.bzx .pd .nb i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,#6fcf97 0%,#1f8a4c 100%)}
.bzx .pd small{display:block;font-size:.68rem;opacity:.72;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bzx .pd small b{opacity:1}
.bzx .al{display:flex;gap:10px;align-items:flex-start;border-radius:14px;padding:9px 11px;margin-top:9px;font-size:.82rem;
line-height:1.45}
.bzx .al .i2{font-size:1.15rem;line-height:1.15}
.bzx .al b.h{display:block;font-size:.86rem}
.bzx .al .tg{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
.bzx .al .tg a{border-radius:9px;padding:2px 9px;font-size:.76rem;font-weight:800;text-decoration:none!important;
background:rgba(255,255,255,.75);border:1px solid}
</style>"""


def _bz_falha(tk):
    """Critérios de Bazin em que a ação não passa, em poucas palavras."""
    curto = {"Cash-yield": f"últimos 12 meses abaixo de {dy_min:g}%",
             "3 últimos": f"algum dos 3 anos abaixo de {dy_min:g}%", "Dividendos regulares": "ano sem dividendo",
             "Preço abaixo": "preço acima do teto", "Endividamento": "dívida alta", "Empresa com lucro": "sem lucro"}
    out = []
    for nome, ok, _ in avb.get(tk, {}).get("_bazin") or []:
        if ok is False:
            out.append(next((v for k, v in curto.items() if nome.startswith(k)), nome.lower()))
    return "; ".join(out)


def _bz_metodo():
    """As regras do método de Bazin em quatro blocos (no lugar do parágrafo corrido)."""
    regras = [("💵", "#1f8a4c", "O dividendo é a razão", "a única razão para ter ações, segundo Bazin"),
              ("🏷️", "#3b6fd6", "Preço teto", f"no máximo <em>{_br(100 / dy_min, 2)}×</em> o dividendo anual "
                                             f"(yield de {dy_min:g}%)"),
              ("📅", "#b7791f", "Três anos pagando", f"pelo menos {dy_min:g}% ao ano, com regularidade e sem dívida "
                                                    "excessiva"),
              ("🚪", "#c23b3b", "Regra de venda", f"yield abaixo de {dy_min:g}% por dois anos seguidos")]
    return (BZT_CSS + '<div class="bzm"><div class="hd">📗 O método de Bazin em 4 regras</div><div class="g">'
            + "".join(f'<div style="background:linear-gradient(160deg,{_rgba_hex(c_, .1)} 0%,{_rgba_hex(c_, .02)} 70%)">'
                      f'<span class="i" style="background:{_rgba_hex(c_, .15)}">{i_}</span><b>{t_}</b><span>{d_}</span></div>'
                      for i_, c_, t_, d_ in regras) + '</div></div>')


def _bz_hoje(tab, ab, info, ag):
    """Resumo no topo: o que Bazin faria hoje."""
    from html import escape as esc
    dy_ab = ab["DY médio 3a %"].mean() if len(ab) else np.nan
    vd_ = dv.venderia(tab)
    ok_ = not ab.empty
    cor = "#1f8a4c" if ok_ else "#c23b3b"
    titulo = (f'{len(ab)} {"ação aprovada" if len(ab) == 1 else "ações aprovadas"}' if ok_ else "nenhuma ação passa")
    h = (f'<div class="bzx" style="background:linear-gradient(165deg,{_rgba_hex(cor, .12)} 0%,{_rgba_hex(cor, .02)} 60%);'
         f'border:1px solid {_rgba_hex(cor, .28)}"><div class="hd"><span class="ic" style="background:{_rgba_hex(cor, .15)}">'
         f'🧭</span><div><small>Bazin hoje</small><b style="color:{cor}">{titulo}</b></div></div>')
    if not ok_:
        h += (f'<div class="tx">Nenhuma ação paga {dy_min:g}% ao ano há 3 anos pelo preço de hoje. Para Bazin, então, o '
              f'dinheiro fica na renda fixa ({_br(taxa_rf, 1)}% ao ano) até o Sr. Mercado baixar os preços.</div>')
    else:
        h += ('<div class="tx">Passam em todos os critérios do livro. Quanto rendem em dividendos (média de 3 anos sobre '
              'o preço de hoje), contra a renda fixa:</div>')
        mx_ = max(dy_ab, taxa_rf, dy_min) * 1.1
        barras = [("Aprovadas por Bazin", dy_ab, "#1f8a4c"), ("Renda fixa", taxa_rf, "#3b6fd6"),
                  ("Mínimo de Bazin", dy_min, "#b7791f")]
        h += ('<div class="cmp">' + "".join(
            f'<div class="r"><span>{n_}</span><div class="bx"><i style="width:{v_ / mx_ * 100:.1f}%;background:{c_}"></i></div>'
            f'<b style="color:{c_}">{_br(v_, 1)}%</b></div>' for n_, v_, c_ in barras)
            + (f'<div class="v"><b style="color:#1f8a4c">✓ {_br(dy_ab - taxa_rf, 1)} p.p. acima da renda fixa.</b> '
               '<span>E o dividendo ainda cresce com o lucro; o juro não.</span></div>' if dy_ab >= taxa_rf else
               f'<div class="v"><b style="color:#b7791f">{_br(taxa_rf - dy_ab, 1)} p.p. abaixo da renda fixa.</b> '
               '<span>Bazin comparava sempre os dois: a ação compensa porque o dividendo de uma boa empresa cresce com o '
               'lucro, e o juro da renda fixa não.</span></div>') + '</div>')
        top = ab.assign(_n=ab["Ticker"].map(lambda t: info[t]["nota"])).sort_values("_n", ascending=False).head(3)
        med = ["🥇", "🥈", "🥉"]
        h += ('<div class="st">Melhores notas</div><div class="pd">' + "".join(
            f'<a href="{link_acao(r["Ticker"])}" target="_self"><span class="m">{med[k_]}<em>nota {r["_n"]}</em></span>'
            f'<span class="t">{esc(r["Ticker"])} ›</span><div class="nb"><i style="width:{min(max(r["_n"], 0), 100):.0f}%"></i></div>'
            f'<small>rende <b>{_br(r["DY médio 3a %"], 1)}%</b></small></a>'
            for k_, (_, r) in enumerate(top.iterrows())) + '</div>')
    prox = ag[ag["Ainda dá tempo"] & ag["Ticker"].isin(tab["Ticker"])].sort_values("Data com")
    if len(prox):
        u = prox.iloc[0]
        pr_ = tab.set_index("Ticker")["Preço (R$)"].get(u["Ticker"], np.nan)
        h += (f'<div class="al" style="background:rgba(59,111,214,.09)"><span class="i2">💰</span><div>'
              f'<b class="h" style="color:#3b6fd6">Próxima data com: {esc(u["Ticker"])} em {u["Data com"]:%d/%m}</b>'
              f'R$ {_br(u["Valor (R$)"], 4).rstrip("0").rstrip(",")} por ação'
              + (f' ({_br(u["Valor (R$)"] / pr_ * 100, 2)}% do preço)' if pd.notna(pr_) and pr_ else "")
              + '. Quem tiver a ação no fim desse dia recebe.</div></div>')
    if len(vd_):
        h += (f'<div class="al" style="background:rgba(194,59,59,.08)"><span class="i2">🚪</span><div>'
              f'<b class="h" style="color:#c23b3b">{len(vd_)} {"ação está" if len(vd_) == 1 else "ações estão"} na regra '
              f'de venda</b>Yield abaixo de {dy_min:g}% por 2 anos: Bazin trocaria por uma ação que pague mais.'
              '<div class="tg">' + "".join(f'<a href="{link_acao(t)}" target="_self" style="color:#c23b3b;'
                                           f'border-color:rgba(194,59,59,.35)">{esc(t)} ›</a>' for t in vd_["Ticker"].head(8))
              + ('<span style="font-size:.74rem;opacity:.7;align-self:center">e mais ' + str(len(vd_) - 8) + '</span>'
                 if len(vd_) > 8 else "") + '</div></div></div>')
    return BZT_CSS + h + '</div>'


def _bz_a_receber(cart):
    """Cartão com os proventos já anunciados na B3 que a carteira ainda vai receber (o próximo primeiro)."""
    hoje_ = pd.Timestamp.now(tz="America/Sao_Paulo").date()
    try:
        pv_ = ct.proventos(cart, do.proventos, hoje_)
    except Exception:
        pv_ = {"receber": [], "garantir": []}
    itens = [dict(x, garantido=True) for x in pv_["receber"]] + [dict(x, garantido=False) for x in pv_["garantir"]]
    data_ = lambda x: x["pagamento"] or x["data_com"]
    por_tk: dict = {}
    for x in sorted(itens, key=data_):
        p_ = por_tk.setdefault(x["t"], {"total": 0.0, "prox": data_(x), "garantido": x["garantido"]})
        p_["total"] += x["total"]
    total = sum(p_["total"] for p_ in por_tk.values())
    rs_ = lambda v: f"R$ {_br(v, 2 if abs(v) < 100 else 0)}"
    dm_ = lambda iso: f"{iso[8:10]}/{iso[5:7]}"
    ords = sorted(por_tk, key=lambda t: por_tk[t]["prox"])
    if ords:
        t0 = ords[0]
        leg = f"próximo: {t0} em {dm_(por_tk[t0]['prox'])}"
    else:
        leg = "proventos anunciados na B3"
    vals = {t: f"{rs_(por_tk[t]['total'])} · {'paga' if por_tk[t]['garantido'] else 'data com'} {dm_(por_tk[t]['prox'])}"
            for t in ords}
    return ("💸", "A receber", rs_(total) if ords else "R$ 0", leg, "#3b6fd6", ords,
            {"vals": vals, "vazio": "nenhum provento anunciado na B3 para as suas ações"})


def _bz_minha(tab, info, ag):
    """Ações da carteira do usuário pela ótica de Bazin, agrupadas pelo que ele faria com cada uma."""
    from html import escape as esc
    cart = st.session_state.get("cart", [])
    if not cart:
        return
    st.subheader("📂 Sua carteira pela ótica de Bazin")
    t_ = tab.set_index("Ticker")
    vd_ = set(dv.venderia(tab)["Ticker"])
    reais = lambda v: f"R$&nbsp;{_br(v, 2 if abs(v) < 100 else 0)}"
    pct_ = lambda v: f"{_br(v, 1)}%" if pd.notna(v) else "—"
    grupos = {"comprar": [], "manter": [], "vender": [], "sem": []}
    cores = {"comprar": "#1f8a4c", "manter": "#b7791f", "vender": "#c23b3b", "sem": "#6b7280"}
    renda, custo, fora, por_tk = 0.0, 0.0, [], []
    for c in sorted(cart, key=lambda x: -x["q"] * x["pm"]):
        tk = c["t"]
        if tk not in t_.index:
            fora.append(tk)
            continue
        l = t_.loc[tk]
        dm = l["Dividendo médio 3a (R$)"]
        r_ano = c["q"] * dm if pd.notna(dm) else 0.0
        renda += r_ano
        custo += c["q"] * c["pm"]
        yoc = dm / c["pm"] * 100 if pd.notna(dm) and c["pm"] else np.nan
        dy12, dy3 = l["DY 12m %"], l["DY médio 3a %"]
        teto = l.get("Preço teto Bazin (R$)")
        if tk in vd_:
            g_ = "vender"
            pq = [("✕", f"O dividendo, sobre o preço de hoje, ficou abaixo de {dy_min:g}% por 2 anos: é a regra de "
                        "venda de Bazin")]
        elif l["Bazin aprovada"]:
            g_ = "comprar"
            pq = [("✓", f"Paga mais de {dy_min:g}% ao ano há 3 anos")]
        elif pd.notna(dy3) and dy3 > 0:
            g_ = "manter"
            motivos = []
            for nome, ok, _ in avb.get(tk, {}).get("_bazin") or []:
                if ok is not False:
                    continue
                if nome.startswith("Cash-yield"):
                    motivos.append(f"Nos últimos 12 meses pagou só {pct_(dy12)} (o mínimo é {dy_min:g}%)")
                elif nome.startswith("3 últimos"):
                    motivos.append(f"Em algum dos 3 últimos anos pagou menos de {dy_min:g}%")
                elif nome.startswith("Preço abaixo"):
                    motivos.append("O preço passou do teto")
                elif nome.startswith("Dividendos regulares"):
                    motivos.append("Houve ano sem dividendo")
                elif nome.startswith("Endividamento"):
                    motivos.append("A dívida está alta")
                elif nome.startswith("Empresa com lucro"):
                    motivos.append("A empresa teve prejuízo")
                else:
                    motivos.append(esc(nome))
            pq = [("✕", m_) for m_ in motivos] or [("✕", "Não passa em todos os critérios de Bazin hoje")]
        else:
            g_ = "sem"
            pq = [("–", "Não pagou dividendos nos últimos anos: fica fora do método de Bazin")]
        prox = ag[(ag["Ticker"] == tk) & ag["Ainda dá tempo"]].sort_values("Data com")
        cor_ = cores[g_]
        x = (f'<div class="ac" style="background:linear-gradient(165deg,{_rgba_hex(cor_, .09)} 0%,{_rgba_hex(cor_, .015)} 65%);'
             f'border:1px solid {_rgba_hex(cor_, .26)}"><div class="tp"><div><a class="tk" href="{link_acao(tk)}" '
             f'target="_self">{esc(tk)} ›</a><small>{ofn.qtd(c["q"])}</small></div>'
             f'<div class="vl"><b>{reais(r_ano)}</b><small>por ano</small></div></div>')
        if g_ != "sem":
            tom = lambda v: "inherit" if pd.isna(v) else "#1f8a4c" if v >= dy_min else "#b7791f"
            x += '<div class="ms">' + "".join(
                f'<div><small>{n_}</small><b style="color:{tom(v_)}">{pct_(v_)}</b></div>'
                for n_, v_ in (("Rende hoje", dy12), ("Média 3 anos", dy3), ("Sobre o que pagou", yoc))) + '</div>'
        preco = l["Preço (R$)"]
        if pd.notna(teto) and teto > 0 and pd.notna(preco):
            esc_ = max(preco, teto) * 1.05
            dif = (1 - preco / teto) * 100
            x += (f'<div class="pt"><div class="l"><span>hoje R$&nbsp;{_br(preco)} · teto R$&nbsp;{_br(teto)}</span>'
                  f'<b style="color:{"#1f8a4c" if dif >= 0 else "#b7791f"}">{_br(abs(dif), 0)}% '
                  f'{"abaixo" if dif >= 0 else "acima"} do teto</b></div><div class="tr"><i style="width:{teto / esc_ * 100:.1f}%">'
                  f'</i><u style="left:{preco / esc_ * 100:.1f}%"></u></div></div>')
        x += '<div class="mt">' + "".join(f'<div><b style="color:{cor_}">{ic_}</b><span>{m_}</span></div>'
                                          for ic_, m_ in pq) + '</div>'
        if len(prox):
            x += (f'<div class="dc">💰 Data com em {prox.iloc[0]["Data com"]:%d/%m}: você recebe '
                  f'<b>{reais(prox.iloc[0]["Valor (R$)"] * c["q"])}</b></div>')
        por_tk.append((tk, r_ano, yoc, g_))
        grupos[g_].append(x + '</div>')
    n_ok = sum(len(v) for v in grupos.values())
    if not n_ok:
        st.caption("As ações da sua carteira não estão no universo analisado (mude o filtro do menu).")
        return
    yoc_t = renda / custo * 100 if custo else np.nan
    nv = len(grupos["vender"])
    cor = "#c23b3b" if nv else "#1f8a4c"
    rs_ = lambda v: f"R$ {_br(v, 2 if abs(v) < 100 else 0)}"
    p_renda = sorted((x for x in por_tk if x[1] > 0), key=lambda x: -x[1])
    p_yoc = sorted((x for x in por_tk if pd.notna(x[2]) and x[2] > 0), key=lambda x: -x[2])
    rot_g = {"comprar": "pode comprar", "manter": "manter", "vender": "venderia", "sem": "sem dividendos"}
    ordem_g = {"vender": 0, "comprar": 1, "manter": 2, "sem": 3}
    p_all = sorted(por_tk, key=lambda x: (ordem_g[x[3]], x[0]))
    atalhos([("💰", "Renda por ano", rs_(renda), f"≈ {rs_(renda / 12)} por mês", "#1f8a4c", [x[0] for x in p_renda],
              {"vals": {x[0]: f"{rs_(x[1])}/ano" for x in p_renda}, "vazio": "nenhuma paga dividendos"}),
             ("🎯", "Sobre o que pagou", pct_(yoc_t), f"mínimo de Bazin: {dy_min:g}%",
              "#1f8a4c" if pd.notna(yoc_t) and yoc_t >= dy_min else "#b7791f", [x[0] for x in p_yoc],
              {"vals": {x[0]: f"{_br(x[2], 1)}%" for x in p_yoc}, "vazio": "sem dividendos ainda"}),
             ("🧺", "Ações", n_ok, "na análise de Bazin", "#7c3aed", [x[0] for x in p_all],
              {"vals": {x[0]: rot_g[x[3]] for x in p_all}}),
             _bz_a_receber(cart)])
    cab = {"comprar": ("Pode comprar mais", "passa em tudo", "pode receber mais dinheiro", "podem receber mais dinheiro"),
           "manter": ("Manter, sem comprar mais", "falta critério", "fica, sem comprar mais", "ficam, sem comprar mais"),
           "vender": ("Bazin venderia", "regra de venda", "está na regra de venda", "estão na regra de venda"),
           "sem": ("Sem dividendos", "fora do método", "não paga dividendos", "não pagam dividendos")}
    usados = [g_ for g_ in ("vender", "comprar", "manter", "sem") if grupos[g_]]
    titulo = f"Venderia {nv} {'ação' if nv == 1 else 'ações'}" if nv else (
        "Nenhuma na regra de venda" if grupos["sem"] else "Manteria todas")
    h = (f'<div class="bzp"><div class="res" style="background:linear-gradient(165deg,{_rgba_hex(cor, .12)} 0%,'
         f'{_rgba_hex(cor, .02)} 60%);border:1px solid {_rgba_hex(cor, .28)}"><div class="hd"><span class="ic" '
         f'style="background:{_rgba_hex(cor, .15)}">📗</span><div><small>O que Bazin faria</small>'
         f'<b style="color:{cor}">{titulo}</b></div></div><div class="br">'
         + "".join(f'<i style="flex:{len(grupos[g_])};background:{cores[g_]}"></i>' for g_ in usados)
         + '</div><div class="lg">'
         + "".join(f'<span><i style="background:{cores[g_]}"></i><b>{len(grupos[g_])}</b> '
                   f'{cab[g_][2 if len(grupos[g_]) == 1 else 3]}</span>' for g_ in usados) + '</div>'
         f'<div class="tx">Bazin não vende porque o preço subiu: só quando o dividendo fica abaixo de {dy_min:g}% por '
         '2 anos ou a empresa piora.</div></div>')
    for g_ in usados:
        h += (f'<div class="gt" style="color:{cores[g_]}">{cab[g_][0]} <em style="background:{cores[g_]}">{len(grupos[g_])}'
              f'</em><small>{cab[g_][1]}</small></div><div class="gs">' + "".join(grupos[g_]) + '</div>')
    if fora:
        h += (f'<div class="fr">🔎 <b>Fora desta análise:</b> {esc(", ".join(fora))}. Não '
              f'{"está" if len(fora) == 1 else "estão"} no universo de ações escolhido na barra lateral.</div>')
    st.markdown(BZT_CSS + h + '</div>', unsafe_allow_html=True)
    st.caption(f"**Por ano:** sua quantidade × o dividendo médio de 3 anos. **Rende hoje:** dividendos de 12 meses ÷ preço "
               f"de hoje. **Sobre o que pagou:** dividendo médio ÷ seu preço médio. Verde = {dy_min:g}% ou mais. "
               "**Régua:** faixa verde até o preço teto, ponto azul no preço de hoje.")


def _bz_teto(tab):
    """Uma régua por ação: faixa verde até o preço teto, ponto azul no preço de hoje."""
    from html import escape as esc
    bz_ = tab[tab["Preço teto Bazin (R$)"].notna() & (tab["Preço teto Bazin (R$)"] > 0)]
    bz_ = bz_[bz_["Bazin aprovada"] | (bz_["Margem Bazin %"] > -40)].sort_values("Margem Bazin %", ascending=False)
    if bz_.empty:
        st.info("Nenhuma ação com dividendos suficientes para calcular o preço teto.")
        return
    n_ = st.segmented_control("Quantas", ["Top 10", "Todas"], default="Top 10", key="bz_teto_n",
                              label_visibility="collapsed") or "Top 10"
    if n_ == "Top 10":
        bz_ = bz_.head(10)
    h = BZT_CSS
    for _, r in bz_.iterrows():
        p_, t_ = r["Preço (R$)"], r["Preço teto Bazin (R$)"]
        esc_ = max(p_, t_) * 1.08
        m_ = r["Margem Bazin %"]
        if m_ >= 0:
            v_, cor_ = f"sobra {_br(m_, 0)}%", "#1f8a4c"
        else:
            v_, cor_ = f"falta cair {_br((1 - t_ / p_) * 100, 0)}%", "#b7791f"
        h += (f'<div class="bzt"><div class="bzt-h"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self">'
              f'<b>{esc(r["Ticker"])} ›</b></a><span class="bzt-s">hoje R$&nbsp;{_br(p_)} · teto R$&nbsp;{_br(t_)}</span>'
              f'<span class="bzt-v" style="color:{cor_}">{v_}</span></div>'
              + ("" if r["Bazin aprovada"] or m_ < 0 else
                 f'<div class="bzt-s">⚠️ não aprovada: {esc(_bz_falha(r["Ticker"]) or "algum critério")}</div>')
              + f'<div class="bzt-tr"><span class="bzt-ok" style="width:{t_ / esc_ * 100:.1f}%"></span>'
              f'<span class="bzt-pt" style="left:{p_ / esc_ * 100:.1f}%"></span></div></div>')
    st.markdown(h, unsafe_allow_html=True)
    st.caption(f"**Faixa verde:** de zero até o preço teto (dividendo médio de 3 anos ÷ {dy_min:g}%). **Ponto azul:** "
               "o preço de hoje. Ponto dentro do verde = preço bom para Bazin, se a empresa passar nos outros critérios. Margens muito altas costumam vir de um "
               "dividendo extraordinário que pode não se repetir: confira os 3 anos na análise individual.")


def _bz_calendario(tab, info, provs):
    """Em que meses cada aprovada costuma pagar, e uma combinação para receber todo mês."""
    from html import escape as esc
    ab = tab[tab["Bazin aprovada"]]
    ql = dv.quase_la(tab, dy_min)
    base = st.segmented_control("Calendário com", ["Aprovadas", "Aprovadas + quase lá"], default="Aprovadas",
                                key="bz_cal_base", label_visibility="collapsed") or "Aprovadas"
    tks = list(ab.assign(_n=ab["Ticker"].map(lambda t: info[t]["nota"])).sort_values("_n", ascending=False)["Ticker"])
    if base != "Aprovadas":
        tks += [t for t in ql["Ticker"] if t not in tks]
    cal = dv.calendario(tks, fund, provs)
    tks = [t for t in tks if cal.get(t)]
    if not tks:
        st.info("Sem histórico de pagamentos suficiente para montar o calendário.")
        return
    letras = [m[0].upper() for m in dv.MESES]
    h = BZT_CSS + '<table class="bzcal"><tr><th></th>' + "".join(f"<th>{l_}</th>" for l_ in letras) + '</tr>'
    cont = [0] * 12
    for t in tks:
        h += f'<tr><td><a class="tk" href="{link_acao(t)}" target="_self">{esc(t)}</a></td>'
        for m in range(1, 13):
            w = cal[t].get(m, 0)
            if w > 0:
                cont[m - 1] += 1
                a_ = .35 + min(w / .3, 1) * .65
                h += f'<td><i style="background:rgba(31,138,76,{a_:.2f})" title="{dv.MESES[m - 1]}: {w * 100:.0f}%"></i></td>'
            else:
                h += '<td></td>'
        h += '</tr>'
    h += '<tr class="tot"><td>Pagam</td>' + "".join(
        f'<td class="{"vz" if c_ == 0 else ""}">{c_ if c_ else "0"}</td>' for c_ in cont) + '</tr></table>'
    st.markdown(h, unsafe_allow_html=True)
    st.caption("Cada bolinha é um mês em que a empresa pagou no último ano (datas de pagamento dos proventos "
               "anunciados na B3; sem elas, os últimos 2 anos). Empresas mudam o calendário às vezes. Quanto mais escura, maior a parte da renda anual que cai naquele mês.")
    esc_, cob = dv.renda_todo_mes(tks, cal)
    vazios = [dv.MESES[m - 1] for m in range(1, 13) if m not in cob]
    if esc_:
        txt = (f"**Renda todo mês:** com **{', '.join(esc_)}** você recebe em **{len(cob)} dos 12 meses**"
               + (f"; nenhuma {'aprovada' if base == 'Aprovadas' else 'delas'} costuma pagar em {', '.join(vazios)}."
                  if vazios else ", sem nenhum mês vazio."))
        (st.success if not vazios else st.info)(txt)
        st.caption("Escolha que cobre o máximo de meses começando pelas melhores notas. Bazin não escolhia pela data "
                   "de pagamento: primeiro a ação precisa passar nos critérios; o calendário só ajuda a escolher entre "
                   "as aprovadas.")



MT_CSS = """<style>
.mtx{border:1px solid rgba(31,138,76,.35);border-radius:14px;padding:10px 13px;margin:6px 0 10px;text-align:left}
.mtx .pb{height:16px;border-radius:8px;background:rgba(128,128,128,.15);overflow:hidden;margin:6px 0 3px;position:relative}
.mtx .pb i{display:block;height:100%;background:#1f8a4c;border-radius:8px}
.mtx .pb span{position:absolute;right:6px;top:0;font-size:.7rem;font-weight:800;line-height:16px}
.mtx .k{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:8px 0 4px}
.mtx .k div{border-radius:10px;padding:7px 9px;background:rgba(128,128,128,.07);font-size:.76rem;line-height:1.3}
.mtx .k b{display:block;font-size:1.05rem;margin:2px 0}
.mtx .l{font-size:.86rem;line-height:1.5;margin:6px 0}
.mtx table{width:100%;border-collapse:collapse;font-size:.83rem;margin-top:4px}
.mtx td,.mtx th{padding:5px 3px;border:none;border-bottom:1px solid rgba(128,128,128,.14);text-align:right}
.mtx td:first-child,.mtx th:first-child{text-align:left}.mtx th{font-size:.7rem;opacity:.65;font-weight:600}
.mtv{border:1px solid rgba(31,138,76,.28);border-radius:20px;padding:14px 14px 12px;margin:6px 0 12px;text-align:left;
background:linear-gradient(170deg,rgba(31,138,76,.10) 0%,rgba(31,138,76,0) 42%);box-shadow:0 3px 14px rgba(0,0,0,.05)}
.mtv .hd{display:flex;align-items:center;gap:12px}
.mtv .hd .ic{width:46px;height:46px;flex:none;border-radius:14px;display:flex;align-items:center;justify-content:center;
font-size:1.45rem;background:rgba(31,138,76,.15)}
.mtv .hd small{display:block;font-size:.68rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.6}
.mtv .hd b{display:block;font-size:1.35rem;line-height:1.2;color:#1f8a4c}
.mtv .hd b span{font-size:.85rem;font-weight:700;opacity:.75}
.mtv .pg{margin:14px 0 4px;border-radius:15px;background:rgba(255,255,255,.75);border:1px solid rgba(128,128,128,.12);
padding:10px 12px}
.mtv .pg .tp{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:.8rem}
.mtv .pg .tp b{font-size:1.15rem;color:#1f8a4c}
.mtv .pg .tp em{font-style:normal;font-weight:800;border-radius:999px;padding:1px 9px;font-size:.74rem;
background:rgba(31,138,76,.12);color:#1f8a4c;white-space:nowrap}
.mtv .pb{position:relative;height:14px;border-radius:99px;background:rgba(128,128,128,.14);margin:9px 0 4px;overflow:hidden}
.mtv .pb i{position:absolute;left:0;top:0;bottom:0;border-radius:99px;background:linear-gradient(90deg,#6fcf97 0%,#1f8a4c 100%)}
.mtv .pb u{position:absolute;top:3px;bottom:3px;width:1px;background:rgba(128,128,128,.4)}
.mtv .pg .sc{display:flex;justify-content:space-between;font-size:.66rem;opacity:.6;font-weight:700}
.mtv .k4{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin-top:10px}
.mtv .k4>div{border-radius:15px;padding:10px 11px;min-width:0;border:1px solid rgba(128,128,128,.12)}
.mtv .k4 .i{width:32px;height:32px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:1.05rem}
.mtv .k4 small{display:block;font-size:.72rem;font-weight:800;margin-top:8px;opacity:.75}
.mtv .k4 b{display:block;font-size:1.22rem;line-height:1.2;margin-top:1px;white-space:nowrap}
.mtv .k4 span{display:block;font-size:.7rem;opacity:.68;line-height:1.35;margin-top:3px}
.mtv .sec{margin-top:14px;padding-top:11px;border-top:1px solid rgba(128,128,128,.14)}
.mtv .sec .t{font-weight:800;font-size:.9rem}.mtv .sec .s{font-size:.76rem;opacity:.7;line-height:1.45;margin-top:2px}
.mtv .ch{position:relative;display:flex;align-items:flex-end;gap:3px;height:110px;margin:12px 0 0;padding-top:4px}
.mtv .ch i{flex:1;min-width:0;border-radius:5px 5px 2px 2px;background:rgba(31,138,76,.35)}
.mtv .ch i.f{background:#1f8a4c}
.mtv .ch .ml{position:absolute;left:0;right:0;border-top:2px dashed #b7791f}
.mtv .ch .ml span{position:absolute;left:0;top:-17px;font-size:.64rem;font-weight:800;color:#b7791f;
background:rgba(255,255,255,.85);border-radius:5px;padding:0 4px}
.mtv .ax{display:flex;justify-content:space-between;font-size:.64rem;opacity:.65;font-weight:700;margin-top:4px}
.mtv .cp{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin-top:10px}
.mtv .cp>div{border-radius:13px;padding:8px 10px;background:rgba(128,128,128,.07);font-size:.72rem;line-height:1.35}
.mtv .cp b{display:block;font-size:1.05rem;margin-top:2px}
.mtv .ap{display:grid;grid-template-columns:5.2rem minmax(0,1fr) 4.4rem;gap:8px;align-items:center;padding:7px 0;
border-bottom:1px solid rgba(128,128,128,.1);font-size:.82rem}
.mtv .ap:last-child{border-bottom:none}
.mtv .ap .bx{height:10px;border-radius:99px;background:rgba(128,128,128,.12);position:relative;overflow:hidden}
.mtv .ap .bx i{position:absolute;left:0;top:0;bottom:0;border-radius:99px}
.mtv .ap .r{text-align:right;white-space:nowrap;font-weight:800}
.mtv .ap .r small{display:block;font-size:.64rem;font-weight:600;opacity:.65}
.mtv .ap>span:first-child{white-space:nowrap}
.mtv .ap .vc{display:table;font-style:normal;font-size:.6rem;font-weight:800;border-radius:6px;padding:0 5px;margin-top:2px;
background:rgba(31,138,76,.14);color:#1f8a4c}
.mtv .rf{display:flex;gap:10px;align-items:flex-start;border-radius:14px;padding:9px 11px;margin-top:12px;font-size:.8rem;
line-height:1.45;background:rgba(59,111,214,.08)}
.mtv .rf .i2{font-size:1.2rem;line-height:1.1}
@media (min-width:700px){.mtv .k4{grid-template-columns:repeat(4,minmax(0,1fr))}}
</style>"""


def _anos_ate(ini, apo, dy_, cr, meta, max_anos=50):
    """Primeiro ano em que a renda mensal reinvestindo chega à meta (None se não chegar em max_anos)."""
    if meta <= 0 or dy_ <= 0:
        return None
    sim = dv.bola_de_neve(ini, apo, dy_, cr, max_anos)
    ok = sim[sim["Reinveste"] & (sim["Renda mensal"] >= meta)]
    return int(ok["Ano"].iloc[0]) if len(ok) else None


def meta_dividendos(tab, dy_ab):
    """Viver de dividendos: quanto capital a meta pede, quanto a carteira já cobre e em quanto tempo chega lá."""
    st.subheader("🎯 Viver de dividendos")
    st.caption("O objetivo do livro de Bazin: uma renda mensal que vem só dos dividendos, sem vender nenhuma ação.")
    c1, c2 = st.columns(2)
    meta = c1.number_input("Quanto quer receber por mês (R$)", 0.0, 1e7, 3000.0, 500.0, key="mt_meta")
    apo = c2.number_input("Quanto consegue aportar por mês (R$)", 0.0, 1e7, 1000.0, 100.0, key="mt_apo")
    if meta <= 0:
        return
    y_ = float(dy_ab) if pd.notna(dy_ab) and dy_ab > 0 else float(dy_min)
    cap = meta * 12 / (y_ / 100)
    cap_min = meta * 12 / (dy_min / 100)
    cart = st.session_state.get("cart", [])
    try:
        t_ = (_carteira_base(cart)[0] if cart else tab).set_index("Ticker")
    except Exception:
        t_ = tab.set_index("Ticker")
    renda_c, valor_c = 0.0, 0.0
    for c in cart:
        if c["t"] in t_.index:
            l_ = t_.loc[c["t"]]
            dm_ = l_.get("Dividendo médio 3a (R$)")
            renda_c += c["q"] * (float(dm_) if pd.notna(dm_) else 0.0) / 12
            valor_c += c["q"] * float(l_["Preço (R$)"])
    prog = min(renda_c / meta * 100, 100) if meta else 0
    ano0 = pd.Timestamp.now(tz="America/Sao_Paulo").year
    anos_r = _anos_ate(valor_c, apo, y_, 0.0, meta)
    anos_c = _anos_ate(valor_c, apo, y_, 3.0, meta)
    t_anos = lambda n: (f"{n} ano{'s' if n > 1 else ''}") if n else "mais de 50 anos"
    h = (MT_CSS + '<div class="mtv"><div class="hd"><span class="ic">🎯</span><div><small>Sua meta de renda</small>'
         f'<b>R$ {_br(meta, 0)} <span>por mês</span></b></div></div>')
    if cart:
        h += ('<div class="pg"><div class="tp"><span>Sua carteira já paga <b>R$ ' + _br(renda_c) + '</b> por mês</span>'
              f'<em>{_br(renda_c / meta * 100, 1)}% da meta</em></div>'
              f'<div class="pb"><i style="width:{max(prog, 1.2):.1f}%"></i><u style="left:25%"></u><u style="left:50%"></u>'
              '<u style="left:75%"></u></div>'
              f'<div class="sc"><span>R$ 0</span><span>25%</span><span>50%</span><span>75%</span>'
              f'<span>R$ {_br(meta, 0)}</span></div></div>')
    else:
        h += ('<div class="pg"><div class="tp"><span>Cadastre suas ações em <b style="font-size:.85rem">Minha carteira</b> '
              'para ver quanto ela já paga por mês.</span></div></div>')
    k4 = [("🏦", "Capital necessário", f"R$ {_br(cap, 0)}", f"rendendo {_br(y_, 1)}% ao ano"
           + (", a média das aprovadas" if pd.notna(dy_ab) else ""), "#3b6fd6"),
          ("📗", "No mínimo de Bazin", f"R$ {_br(cap_min, 0)}", f"se as ações renderem só {dy_min:g}% ao ano", "#b7791f"),
          ("🧱", "Falta juntar", f"R$ {_br(max(cap - valor_c, 0), 0)}",
           "além da carteira de hoje" if cart else "começando do zero", "#7c3aed"),
          ("⏳", "Tempo até a meta", t_anos(anos_c),
           (f"em {ano0 + anos_c}, " if anos_c else "") + f"aportando R$ {_br(apo, 0)} por mês e reinvestindo", "#1f8a4c")]
    h += '<div class="k4">' + "".join(
        f'<div style="background:linear-gradient(160deg,{_rgba_hex(c_, .1)} 0%,{_rgba_hex(c_, .02)} 70%)">'
        f'<span class="i" style="background:{_rgba_hex(c_, .15)}">{i_}</span><small>{t_}</small>'
        f'<b style="color:{c_}">{v_}</b><span>{d_}</span></div>' for i_, t_, v_, d_, c_ in k4) + '</div>'
    # o caminho até a meta, ano a ano
    if anos_c:
        sim_ = dv.bola_de_neve(valor_c, apo, y_, 3.0, anos_c)
        sim_ = sim_[sim_["Reinveste"]].sort_values("Ano")
        rendas = [renda_c] + sim_["Renda mensal"].tolist()
        top_ = max(max(rendas), meta) * 1.08 or 1
        barras = "".join(f'<i class="{"f" if k_ == len(rendas) - 1 else ""}" style="height:{max(r_ / top_ * 100, 1.5):.1f}%"'
                         f' title="{ano0 + k_}: R$ {_br(r_, 0)} por mês"></i>' for k_, r_ in enumerate(rendas))
        h += ('<div class="sec"><div class="t">📈 Sua renda por mês, ano a ano</div>'
              '<div class="s">Aportando todo mês e reinvestindo os dividendos, com eles crescendo 3% ao ano.</div>'
              f'<div class="ch">{barras}<div class="ml" style="bottom:{meta / top_ * 100:.1f}%"><span>meta R$ {_br(meta, 0)}</span></div></div>'
              f'<div class="ax"><span>hoje · R$ {_br(renda_c, 0)}</span><span>{ano0 + anos_c} · R$ {_br(rendas[-1], 0)}</span></div>')
        if anos_r:
            h += ('<div class="cp">'
                  f'<div>📈 Dividendos crescendo 3% ao ano (perto da inflação)<b style="color:#1f8a4c">{t_anos(anos_c)}</b></div>'
                  f'<div>➖ Dividendos parados no valor de hoje<b style="color:#b7791f">{t_anos(anos_r)}</b></div></div>')
        h += '</div>'
    # o que muda com mais aporte
    lin = []
    for a_ in sorted({apo, apo * 1.5, apo * 2, apo + 500}):
        if a_ <= 0:
            continue
        lin.append((a_, _anos_ate(valor_c, a_, y_, 3.0, meta)))
    if len(lin) > 1:
        mx_ = max((an_ or 50) for _, an_ in lin) or 1
        h += ('<div class="sec"><div class="t">💪 E se aportar mais?</div>'
              '<div class="s">Quanto antes a meta chega com cada aporte por mês.</div>'
              + "".join(f'<div class="ap"><span style="font-weight:{800 if abs(a_ - apo) < .01 else 600}">R$ {_br(a_, 0)}'
                        + ('<em class="vc">você</em>' if abs(a_ - apo) < .01 else "") + '</span>'
                        f'<div class="bx"><i style="width:{(an_ or 50) / mx_ * 100:.1f}%;background:'
                        f'{"#1f8a4c" if abs(a_ - apo) < .01 else "rgba(31,138,76,.45)"}"></i></div>'
                        f'<span class="r">{t_anos(an_)}<small>{("em " + str(ano0 + an_)) if an_ else ""}</small></span></div>'
                        for a_, an_ in lin) + '</div>')
    rf_ = meta * 12 / (taxa_rf / 100) if taxa_rf else np.nan
    if pd.notna(rf_):
        h += (f'<div class="rf"><span class="i2">🏛️</span><div><b>E na renda fixa?</b> A {_br(taxa_rf, 1)}% ao ano, a mesma '
              f'renda pediria <b>R$ {_br(rf_, 0)}</b>, mas sem crescer com o tempo: a inflação come o juro. Bazin prefere o '
              'dividendo de boas empresas porque ele tende a acompanhar o lucro.</div></div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)
    st.caption("Renda bruta pela média de dividendos dos 3 últimos anos, com o yield constante sobre o preço. Não "
               "considera impostos, custos nem cortes de dividendos. Simulação, não promessa.")


CA_CSS = """<style>
.cah{color:#fff;border-radius:16px 16px 0 0;padding:16px 16px 30px;margin-top:8px;text-align:left;position:relative;
overflow:hidden}
.cah:before,.cah:after{content:"";position:absolute;border-radius:50%;background:rgba(255,255,255,.12)}
.cah:before{width:150px;height:150px;right:-40px;top:-60px}.cah:after{width:90px;height:90px;right:60px;bottom:-50px}
.cah .ic{position:absolute;right:18px;top:20px;font-size:1.6rem;z-index:1;width:50px;height:50px;border-radius:50%;
background:rgba(255,255,255,.92);display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,.15)}
.cah small{opacity:.85;font-size:.86rem}.cah b{display:block;font-size:1.5rem;margin-top:4px}
.cab{background:var(--background-color,#fff);border:1px solid rgba(128,128,128,.22);border-top:none;
border-radius:0 0 16px 16px;margin-top:-16px;padding:16px 14px 10px;position:relative;text-align:left}
.cab .tg{display:flex;align-items:center;gap:10px;background:rgba(128,128,128,.09);border-radius:12px;padding:11px 13px;
font-weight:700;font-size:.92rem}
.cab .rt{display:flex;justify-content:space-between;margin:16px 0 4px}
.cab .rt div{line-height:1.3}.cab .rt div:last-child{text-align:right}
.cab .rt b{font-size:.92rem;display:block}.cab .rt span{font-size:1.15rem;font-weight:600}
.cab .pe{font-size:.82rem;margin:4px 0 8px}
.cab .av{font-size:.78rem;opacity:.75;line-height:1.45}
.cab h5{font-size:1.08rem;font-weight:800;margin:16px 0 8px;padding:0}
.cab .ch{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
.cab .ch span{background:#1f4a50;color:#fff;border-radius:6px;padding:2px 9px;font-size:.8rem}
.cab .ds{font-size:.88rem;line-height:1.55}
.cab .it{display:flex;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid rgba(128,128,128,.18)}
.cab .it:last-child{border-bottom:none}
.cab .lg{flex:none;width:38px;height:38px;border-radius:9px;color:#fff;font-weight:800;font-size:.78rem;
display:flex;align-items:center;justify-content:center}
.cab .it .nm{flex:1;line-height:1.3}.cab .it .nm b{font-size:.9rem;text-transform:uppercase}
.cab .it .nm a{text-decoration:none}
.cab .it .nm small{display:block;font-size:.74rem;opacity:.7}
.cab .it .pc{text-align:right;line-height:1.2}.cab .it .pc b{font-size:1.05rem;display:block}.cab .it .pc small{font-size:.74rem}
.cab.so{border-top:1px solid rgba(128,128,128,.22);border-radius:16px;margin-top:4px}
.cab .kp{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:4px 0 6px}
.cab .kp div{background:rgba(128,128,128,.08);border-radius:10px;padding:7px 10px;font-size:.74rem;line-height:1.3}
.cab .kp b{display:block;font-size:1.05rem;margin:1px 0}
.cab .sb{display:flex;height:12px;border-radius:6px;overflow:hidden;margin:4px 0 4px}
.cab .cas{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:.76rem;background:none;padding:0}.cab .cas i{display:inline-block;width:9px;height:9px;
border-radius:50%;margin-right:4px}
.cab .it .nm .vc{display:inline-block;background:#1f8a4c;color:#fff;border-radius:7px;padding:0 6px;font-size:.66rem;
font-weight:700;margin-left:4px;vertical-align:middle;text-transform:none}
.cab .it .pc .r{display:block;font-size:.74rem;font-weight:700;margin-top:2px}
.cab .lv3{display:grid;grid-template-columns:1.3fr 1fr 1fr 1fr;gap:0;font-size:.8rem;margin-top:4px}
.cab .lv3 span{padding:6px 3px;border-bottom:1px solid rgba(128,128,128,.14);text-align:right}
.cab .lv3 span:nth-child(4n+1){text-align:left;font-weight:700}.cab .lv3 .hd{font-size:.68rem;opacity:.65;font-weight:600!important}
.cab .lv3 .on{background:rgba(31,138,76,.08)}
.cab .lv3 .lt{font-size:.72rem;opacity:.7;font-weight:500}
</style>"""
_CA_CORES = ["#e8590c", "#1c4f9c", "#2b8a3e", "#c2255c", "#5f3dc4", "#0b7285", "#495057"]


def _ca_escolher(tab, info, tipo, n=5, max_setor=2):
    """Escolhe as ações de cada carteira automatizada, no máximo `max_setor` por setor."""
    t_ = tab.assign(_nb=tab["Ticker"].map(lambda x: info[x]["nota"]), _ng=tab["Ticker"].map(NOTAS["Nota"]))
    if tipo == "div":
        c = t_[t_["Bazin aprovada"]].sort_values(["_nb", "DY médio 3a %"], ascending=False)
    elif tipo == "valor":
        c = t_[t_["Bazin aprovada"] & t_["Aprovada Graham"]].sort_values("_ng", ascending=False)
    else:
        c = t_[t_["Bazin aprovada"] & (t_["Da máx. 52s %"] <= -15)].sort_values("Margem Bazin %", ascending=False)
    c = c.assign(_ql=False)
    if tipo == "div":
        # completa até 5 com as "quase lá": yield de 3 anos de pelo menos 5% e a melhor nota Bazin
        q_ = t_[~t_["Bazin aprovada"] & (t_["DY médio 3a %"] >= 5)].sort_values("_nb", ascending=False)
        c = pd.concat([c, q_.assign(_ql=True)])
    out, por_setor = [], {}
    for _, r in c.iterrows():
        if por_setor.get(r["Setor"], 0) >= max_setor:
            continue
        out.append(r)
        por_setor[r["Setor"]] = por_setor.get(r["Setor"], 0) + 1
        if len(out) == n:
            break
    return pd.DataFrame(out)


def _ca_rentab(tks, ano):
    """Rentabilidade no ano, pesos iguais: preço do 1º pregão do ano até hoje mais os dividendos com data ex no ano."""
    rs = []
    for tk in tks:
        c = dados.get(tk, {}).get("Close") if tk in dados else None
        if c is None or c.dropna().empty:
            continue
        c = c.dropna()
        ant = c[c.index < pd.Timestamp(f"{ano}-01-01")]
        if ant.empty:
            continue
        p0 = float(ant.iloc[-1])
        dv_ = sum(v for d, v in (fund.get(tk, {}).get("div_datas") or []) if str(d)[:4] == str(ano))
        rs.append((float(c.iloc[-1]) + dv_) / p0 - 1)
    ib = ibov_hist()
    ib = ib.dropna() if ib is not None else None
    ri = np.nan
    if ib is not None and len(ib):
        ia = ib[ib.index < pd.Timestamp(f"{ano}-01-01")]
        if len(ia):
            ri = (float(ib.iloc[-1]) / float(ia.iloc[-1]) - 1) * 100
    return (np.mean(rs) * 100 if rs else np.nan), ri, len(rs)


def _ca_serie(tks, ini):
    """Carteira de pesos iguais comprada em `ini` (sem rebalancear), com os dividendos somados ao preço, e o
    Ibovespa no mesmo período. As duas em base 100. Devolve (carteira, ibovespa, retorno por ação em %)."""
    ini = pd.Timestamp(ini)
    cols, por = {}, {}
    for tk in tks:
        c = dados.get(tk, {}).get("Close") if tk in dados else None
        if c is None:
            continue
        c = c.dropna()
        if getattr(c.index, "tz", None) is not None:
            c.index = c.index.tz_localize(None)
        c = c[c.index >= ini]
        if len(c) < 5:
            continue
        dv_ = pd.Series(0.0, index=c.index)
        for d, v in (fund.get(tk, {}).get("div_datas") or []):
            d = pd.Timestamp(d)
            if d >= ini and d <= c.index[-1]:
                dv_.iloc[dv_.index.searchsorted(d)] += v
        tr = (c + dv_.cumsum()) / float(c.iloc[0])
        cols[tk] = tr
        por[tk] = (float(tr.iloc[-1]) - 1) * 100
    if not cols:
        return None, None, {}
    df = pd.DataFrame(cols).sort_index().ffill().bfill()
    cart = df.mean(axis=1) * 100
    ib = ibov_hist()
    ibs = None
    if ib is not None:
        ib = ib.dropna()
        ib = ib[ib.index >= ini]
        if len(ib) > 2:
            ibs = ib / float(ib.iloc[0]) * 100
    return cart, ibs, por


def carteiras_automatizadas(tab, info):
    """Indicações: carteiras automatizadas de 5 ações com pesos iguais, montadas pelos critérios de Bazin."""
    from html import escape as esc
    st.subheader("⭐ Indicações: carteiras automatizadas")
    st.caption("Três carteiras de 5 ações com pesos iguais, montadas sozinhas pelos critérios do app e refeitas todo "
               "dia. Escolha uma para ver a estratégia e a composição.")
    tipos = {"Dividendos": ("div", "Boas pagadoras de dividendos", "💲",
                            ["Risco alto", "Ações", "Longo prazo", "Renda"],
                            "Carteira com as cinco ações de maior nota Bazin entre as aprovadas pelo livro: pagaram pelo "
                            f"menos {dy_min:g}% ao ano em dividendos nos três últimos anos, com regularidade, lucro e "
                            "dívida sob controle, e estão abaixo do preço teto. Os papéis têm pesos iguais, como Bazin "
                            "recomenda, e no máximo duas ações por setor."),
             "Valor e renda": ("valor", "Aprovadas pelos dois livros", "📚",
                               ["Risco moderado", "Ações", "Longo prazo", "Valor"],
                               "Carteira com as ações que passam ao mesmo tempo nos critérios de Graham (investidor "
                               "defensivo, com margem de segurança) e de Bazin (dividendos), ordenadas pela nota geral "
                               "do app. Pesos iguais e no máximo duas ações por setor."),
             "Renda em promoção": ("promo", "Pagadoras com o Sr. Mercado deprimido", "🏷️",
                                   ["Risco alto", "Ações", "Longo prazo", "Oportunidade"],
                                   "Carteira com as pagadoras aprovadas por Bazin que caíram 15% ou mais desde a máxima "
                                   "de 52 semanas, ordenadas pelo maior desconto até o preço teto. É a ideia de Graham "
                                   "de comprar quando o Sr. Mercado está pessimista. Pesos iguais e no máximo duas por "
                                   "setor.")}
    esc_ = st.segmented_control("Carteira", list(tipos), default="Dividendos", key="ca_tipo",
                                label_visibility="collapsed") or "Dividendos"
    tipo, sub, ic, tags, desc = tipos[esc_]
    comp = _ca_escolher(tab, info, tipo)
    hoje_ = pd.Timestamp.now(tz="America/Sao_Paulo")
    ano = hoje_.year if hoje_.dayofyear > 15 else hoje_.year - 1
    cor_ca, grad_ca = {"div": ("#1f8a4c", "linear-gradient(135deg,#167a41 0%,#2fae66 100%)"),
                       "valor": ("#2f5fd0", "linear-gradient(135deg,#2a54bd 0%,#5a8cf0 100%)"),
                       "promo": ("#7a4cc2", "linear-gradient(135deg,#6a3fb5 0%,#a77be0 100%)")}[tipo]
    h = CA_CSS + (f'<div class="cah" style="background:{grad_ca}"><span class="ic">{ic}</span>'
                  f'<small>Carteira automatizada</small><b>{esc(esc_)}</b></div><div class="cab">')
    h += f'<div class="tg"><span style="font-size:1.2rem">{ic}</span>{esc(sub)}</div>'
    if comp.empty:
        st.markdown(h + '<div class="ds" style="margin-top:12px">Nenhuma ação passa nos critérios desta carteira hoje. '
                    'Quando nada passa, Bazin deixa o dinheiro na renda fixa e espera.</div></div>',
                    unsafe_allow_html=True)
        return
    seta = lambda v: (f'<span style="color:{"#1f8a4c" if v >= 0 else "#c23b3b"}">{"↑" if v >= 0 else "↓"}'
                      f'{_br(abs(v), 1)}%</span>') if pd.notna(v) else '<span>—</span>'
    per_ = st.session_state.get("ca_per") or "No ano"
    ini_ = {"No ano": pd.Timestamp(f"{ano}-01-01"), "12 meses": hoje_.tz_localize(None).normalize() - pd.DateOffset(years=1),
            "3 anos": hoje_.tz_localize(None).normalize() - pd.DateOffset(years=3)}[per_]
    cart_s, ib_s, por_ = _ca_serie(list(comp["Ticker"]), ini_)
    rc = float(cart_s.iloc[-1]) - 100 if cart_s is not None else np.nan
    ri = float(ib_s.iloc[-1]) - 100 if ib_s is not None else np.nan
    rot_ = {"No ano": str(ano), "12 meses": "12 meses", "3 anos": "3 anos"}[per_]
    h += (f'<div class="rt"><div><b>Rentabilidade {rot_}</b>{seta(rc)}</div><div><b>Ibovespa {rot_}</b>{seta(ri)}</div></div>'
          f'<div class="pe">Período: {ini_:%m/%Y} a {hoje_:%m/%Y}'
          + (f' · <b style="color:{"#1f8a4c" if rc >= ri else "#c23b3b"}">{_br(abs(rc - ri), 1)} pontos '
             f'{"acima" if rc >= ri else "abaixo"} do Ibovespa</b>' if pd.notna(rc) and pd.notna(ri) else "") + '</div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)
    st.segmented_control("Período", ["No ano", "12 meses", "3 anos"], default="No ano", key="ca_per",
                         label_visibility="collapsed")
    if cart_s is not None:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=cart_s.index, y=cart_s - 100, name="Carteira", line=dict(color=cor_ca, width=2.5),
                                 hovertemplate="%{y:+.1f}%<extra>Carteira</extra>"))
        if ib_s is not None:
            fig.add_trace(go.Scatter(x=ib_s.index, y=ib_s - 100, name="Ibovespa", line=dict(color="#9aa4b2", width=1.6),
                                     hovertemplate="%{y:+.1f}%<extra>Ibovespa</extra>"))
        fig.add_hline(y=0, line_color="rgba(128,128,128,.4)", line_width=1)
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), yaxis_ticksuffix="%", hovermode="x unified",
                          xaxis=dict(tickformat="%m/%Y", hoverformat="%d/%m/%Y"),
                          legend=dict(orientation="h", y=1.08, x=0))
        mostrar(fig, 300, 250)
    st.caption("Simulação: a composição de hoje comprada em pesos iguais no início do período, sem rebalancear, com os "
               "dividendos somados. A carteira é refeita todo dia, então não é o resultado de uma carteira real. "
               "Desempenho passado não garante resultado futuro.")

    n = len(comp)
    tem_ = {c["t"] for c in st.session_state.get("cart", [])}
    h = CA_CSS + '<div class="cab so">'
    h += (f'<h5 style="margin-top:2px">Estratégia</h5><div class="ch">' + "".join(f'<span style="background:{cor_ca}">{esc(t)}</span>' for t in tags)
          + f'</div><div class="ds">{esc(desc)}</div>')
    # indicadores
    dy_m = comp["DY médio 3a %"].mean()
    mg_m = comp["Margem Bazin %"].mean()
    renda10 = 10000 * dy_m / 100 / 12 if pd.notna(dy_m) else np.nan
    h += ('<h5>Indicadores</h5><div class="kp">'
          f'<div>Yield médio (3 anos)<b>{_br(dy_m, 1)}%</b>{"acima" if dy_m >= taxa_rf else "abaixo"} da renda fixa '
          f'({_br(taxa_rf, 1)}%)</div>'
          f'<div>Renda por R$ 10 mil<b>R$ {_br(renda10, 0)}/mês</b>em média, antes de impostos</div>'
          f'<div>Nota Bazin média<b>{_br(comp["_nb"].mean(), 0)}</b>de 0 a 100</div>'
          f'<div>Folga até o teto<b>{_pct(mg_m, 0) if pd.notna(mg_m) else "—"}</b>em média, preço × teto de Bazin</div>'
          '</div>')
    # setores
    st_ = comp["Setor"].value_counts()
    pal_ = [cor_ca, "#3b8f8a", "#d08c3c", "#c25b5b", "#5b7fd6", "#8a8f98"]
    h += ('<div class="sb">' + "".join(f'<span style="width:{v / n * 100:.1f}%;background:{pal_[i % 6]}"></span>'
                                       for i, v in enumerate(st_.values)) + '</div><div class="cas">'
          + "".join(f'<span><i style="background:{pal_[i % 6]}"></i>{esc(k)} {_br(v / n * 100, 0)}%</span>'
                    for i, (k, v) in enumerate(st_.items())) + '</div>')
    # composição
    ja = [t for t in comp["Ticker"] if t in tem_]
    h += (f'<h5>Composição atual da carteira</h5><div style="font-size:.88rem;margin:-4px 0 2px">{n} ativos'
          + (f' · você já tem {len(ja)}' if ja else "") + '</div>')
    for i, (_, r) in enumerate(comp.iterrows()):
        tk = r["Ticker"]
        nm = nome_empresa(tk) or tk
        rr = por_.get(tk, np.nan)
        mb = r["Margem Bazin %"]
        h += (f'<div class="it"><span class="lg" style="background:{_CA_CORES[i % 7]}">{esc(tk[:4])}</span>'
              f'<span class="nm"><a href="{link_acao(tk)}" target="_self"><b>{esc(nm)}</b></a>'
              + ('<span class="vc">você tem</span>' if tk in tem_ else "")
              + f'<small>{esc(tk)} · {esc(r["Setor"])} · R$&nbsp;{_br(r["Preço (R$)"])}</small>'
              f'<small>yield 3 anos {_br(r["DY médio 3a %"], 1)}% · nota Bazin {r["_nb"]} · '
              f'teto R$ {_br(r["Preço teto Bazin (R$)"])}'
              + (f' ({_pct(mb, 0)} de folga)' if pd.notna(mb) and mb > 0 else "") + '</small>'
              + (f'<small style="color:#b7791f;opacity:1">quase lá: {esc(_bz_falha(tk) or "não passa em todos os critérios")}'
                 '</small>' if r.get("_ql") else "") + '</span>'
              f'<span class="pc"><b>{_br(100 / n, 0)}%</b><small>da carteira</small>'
              + (f'<span class="r" style="color:{"#1f8a4c" if rr >= 0 else "#c23b3b"}">{_pct(rr, 1)} {esc(rot_)}</span>'
                 if pd.notna(rr) else "") + '</span></div>')
    # as três lado a lado
    linhas3 = []
    for nome3, v3 in tipos.items():
        c3 = comp if nome3 == esc_ else _ca_escolher(tab, info, v3[0])
        if c3.empty:
            linhas3.append((nome3, np.nan, np.nan, 0))
            continue
        s3 = cart_s if nome3 == esc_ else _ca_serie(list(c3["Ticker"]), ini_)[0]
        linhas3.append((nome3, (float(s3.iloc[-1]) - 100) if s3 is not None else np.nan, c3["DY médio 3a %"].mean(),
                        len(c3)))
    h += ('<h5>As três carteiras</h5><div class="lv3"><span class="hd">Carteira</span><span class="hd">'
          f'{esc(rot_)}</span><span class="hd">Yield</span><span class="hd">Ações</span>'
          + "".join(f'<span class="{"on" if nm3 == esc_ else ""}">{esc(nm3)}</span>'
                    f'<span class="{"on" if nm3 == esc_ else ""}">{_pct(r3, 1) if pd.notna(r3) else "—"}</span>'
                    f'<span class="{"on" if nm3 == esc_ else ""}">{(_br(y3, 1) + "%") if pd.notna(y3) else "—"}</span>'
                    f'<span class="{"on" if nm3 == esc_ else ""}">{n3}</span>' for nm3, r3, y3, n3 in linhas3)
          + f'<span class="lt">Ibovespa</span><span class="lt">{_pct(ri, 1) if pd.notna(ri) else "—"}</span>'
          '<span class="lt"></span><span class="lt"></span></div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)
    if comp["_ql"].any():
        st.caption(f"Só {int((~comp['_ql']).sum())} ações passam em todos os critérios de Bazin hoje; a carteira foi "
                   "completada com as de melhor nota que rendem pelo menos 5% (marcadas como “quase lá”).")
    if n < 5:
        st.caption(f"Só {n} ações passam nos critérios desta carteira hoje; o peso é dividido entre elas.")
    with st.expander("➜ Simular investimento nesta carteira"):
        v_ = st.number_input("Quanto investir (R$)", 0.0, 1e9, 5000.0, 500.0, key=f"ca_val_{tipo}")
        cota = v_ / n
        lin, tot_i, tot_d = [], 0.0, 0.0
        for _, r in comp.iterrows():
            q_ = int(cota // r["Preço (R$)"])
            dm_ = r["Dividendo médio 3a (R$)"] if pd.notna(r["Dividendo médio 3a (R$)"]) else 0
            lin.append((r["Ticker"], q_, q_ * r["Preço (R$)"], q_ * dm_))
            tot_i += q_ * r["Preço (R$)"]
            tot_d += q_ * dm_
        st.markdown(CA_CSS + '<div class="cab" style="border-radius:12px;border-top:1px solid rgba(128,128,128,.22);'
                    'margin:0;padding:6px 12px">' + "".join(
                        f'<div class="it"><span class="nm"><b>{esc(t_)}</b><small>{q_} ações</small></span>'
                        f'<span class="pc"><b>R$ {_br(i_)}</b><small>R$ {_br(d_)}/ano em dividendos</small></span></div>'
                        for t_, q_, i_, d_ in lin) + '</div>', unsafe_allow_html=True)
        st.caption(f"Total R$ {_br(tot_i)} (sobra R$ {_br(v_ - tot_i)}) · dividendos estimados R$ {_br(tot_d)} por ano, "
                   f"cerca de R$ {_br(tot_d / 12)} por mês, pela média de 3 anos. Compre pelo app da sua corretora; "
                   "abaixo de 100 ações, use o código com F (fracionário).")
    st.caption("Indicação automática pelos critérios dos livros de Graham e Bazin, com os dados da CVM, da B3 e do "
               "Yahoo. Não é recomendação de investimento: confira cada empresa na análise individual.")


def simulador_bola_de_neve(dy_padrao):
    st.subheader("❄️ Bola de neve: reinvestir os dividendos")
    st.caption("Bazin: o investidor que reinveste os dividendos compra mais ações, que pagam mais dividendos, "
               "que compram mais ações. Simulação simples, com yield constante sobre o preço.")
    c1, c2 = st.columns(2)
    ini = c1.number_input("Valor inicial (R$)", 0.0, 1e9, 10000.0, 1000.0, key="bn_ini")
    apo = c2.number_input("Aporte por mês (R$)", 0.0, 1e8, 500.0, 100.0, key="bn_apo")
    c3, c4 = st.columns(2)
    dy_ = c3.number_input("Yield (% ao ano)", 0.0, 30.0, float(round(dy_padrao, 1)), 0.5, key="bn_dy")
    cr = c4.number_input("Crescimento dos dividendos (% ao ano)", -10.0, 20.0, 3.0, 0.5, key="bn_cr",
                         help="Quanto o dividendo por ação cresce por ano. O preço acompanha.")
    anos_ = st.slider("Anos", 1, 40, 20, key="bn_anos")
    sim = dv.bola_de_neve(ini, apo, dy_, cr, anos_)
    re_, sa = sim[sim["Reinveste"]].iloc[-1], sim[~sim["Reinveste"]].iloc[-1]
    mult = re_["Renda mensal"] / sa["Renda mensal"] if sa["Renda mensal"] else np.nan
    atalhos([("❄️", "Reinvestindo", f"R$ {_br(re_['Renda mensal'], 0)}", f"de renda por mês daqui a {anos_} anos",
              "#1f8a4c", [], {"vazio": f"{_br(mult, 1)}× a renda sem reinvestir" if pd.notna(mult) else ""}),
             ("💸", "Sem reinvestir", f"R$ {_br(sa['Renda mensal'], 0)}", f"de renda por mês daqui a {anos_} anos",
              "#6b7280", [], {"vazio": f"e R$ {_br(sa['Dividendos sacados'], 0)} já sacados no caminho"}),
             ("🏦", "Patrimônio", f"R$ {_br(re_['Patrimônio'], 0)}", f"reinvestindo, daqui a {anos_} anos", "#3b6fd6", [],
              {"vazio": f"R$ {_br(re_['Investido'], 0)} saíram do seu bolso"})])
    fig = go.Figure()
    for reinv, nome_, cor_ in ((True, "Reinvestindo", "#1f8a4c"), (False, "Sem reinvestir", "#8a8f98")):
        d_ = sim[sim["Reinveste"] == reinv]
        fig.add_trace(go.Bar(x=d_["Ano"], y=d_["Renda mensal"], name=nome_, marker_color=cor_,
                             hovertemplate="Ano %{x}: R$ %{y:,.0f} por mês<extra>" + nome_ + "</extra>"))
    meta_ = float(st.session_state.get("mt_meta") or 0)
    if meta_ > 0:
        fig.add_hline(y=meta_, line_dash="dot", line_color="#d07a00",
                      annotation_text=f"sua meta: R$ {_br(meta_, 0)}/mês", annotation_position="top left")
    fig.update_layout(barmode="group", margin=dict(l=10, r=10, t=30, b=10), title="Renda mensal em dividendos",
                      yaxis_tickprefix="R$ ", xaxis_title="Ano", legend=dict(orientation="h", y=-0.25))
    mostrar(fig, 380, 320)
    st.caption("Valores em reais de hoje só se o crescimento dos dividendos acompanhar a inflação. Não considera "
               "impostos, custos nem cortes de dividendos.")


# ---------------- Ficha da ação (análise individual) ----------------
FI_CSS = """<style>
.fi{border:1px solid rgba(128,128,128,.25);border-radius:14px;padding:12px 14px;margin:6px 0 12px}
.fi .top{display:flex;align-items:flex-end;gap:10px;flex-wrap:wrap}
.fi .p{font-size:1.7rem;font-weight:800;line-height:1}.fi .v{font-weight:700}
.fi .nt{margin-left:auto;text-align:center;border-radius:12px;padding:4px 10px;color:#fff;line-height:1.1}
.fi .nt b{font-size:1.4rem;display:block}.fi .nt span{font-size:.68rem;opacity:.9}
.fi .bd{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.fi .bd span{font-size:.78rem;border-radius:10px;padding:2px 9px;border:1px solid;white-space:nowrap}
.pr{width:100%;border-collapse:collapse;font-size:.86rem}.pr td,.pr th{padding:6px 4px;text-align:right;
border-bottom:1px solid rgba(128,128,128,.16)}.pr td:first-child,.pr th:first-child{text-align:left}
.pr th{font-size:.7rem;text-transform:uppercase;opacity:.65}.pr tr.eu td{background:rgba(59,111,214,.1);font-weight:700}
.hl{display:flex;gap:10px;padding:6px 0;border-bottom:1px solid rgba(128,128,128,.14);font-size:.9rem}
.hl .d{opacity:.65;width:84px;flex:none}
.lk a{display:inline-block;margin:4px 6px 4px 0;padding:5px 12px;border-radius:16px;font-size:.85rem;
border:1px solid rgba(128,128,128,.35);text-decoration:none!important}
</style>"""


def _cor_nota(n):
    return "#1f8a4c" if n >= 60 else "#b7791f" if n >= 40 else "#c23b3b"


def ficha_topo(tk):
    from html import escape as esc
    l = tab.set_index("Ticker").loc[tk]
    n = NOTAS.loc[tk, "Nota"]
    pp = fi.pares(tab, GRUPO, tk, NOTAS)
    pos = int(pp.index[pp["Ticker"] == tk][0]) + 1
    cor_d = "#1f8a4c" if l["Dia %"] >= 0 else "#c23b3b"
    bad = []
    cg = g.CURTO.get(l["Classificação de Graham"], l["Classificação de Graham"])
    bad.append((f"Graham: {cg}", "#1f8a4c" if l["Aprovada Graham"] else "#6b7280"))
    cb = l["Classificação Bazin"]
    cb = cb.removeprefix("Bazin: ") if cb.startswith("Bazin: ") else cb.split(":")[0].lower()
    bad.append((f"Bazin: {cb}", "#1f8a4c" if l["Bazin aprovada"] else "#6b7280"))
    if l["Sr. Mercado"].startswith("Sr. Mercado deprimido"):
        bad.append(("Sr. Mercado deprimido", "#7c3aed"))
    bad.append((f"{pos}º de {len(pp)} no setor", "#6b7280"))
    h = (FI_CSS + f'<div class="fi"><div class="top"><span class="p">R$ {_br(l["Preço (R$)"])}</span>'
         f'<span class="v" style="color:{cor_d}">{_pct(l["Dia %"], 2)} {ROT_DIA}</span>'
         f'<span class="cr">{_pct(l["12 meses %"], 0)} em 12 meses · {_pct(l["Da máx. 52s %"], 0)} da máxima</span>'
         f'<span class="nt" style="background:{_cor_nota(n)}"><b>{n:.0f}</b><span>nota de 0 a 100</span></span></div>'
         '<div class="bd">' + "".join(f'<span style="color:{c};border-color:{c}">{esc(t)}</span>' for t, c in bad)
         + '</div></div>')
    st.markdown(h, unsafe_allow_html=True)


def _radar(series, altura_pc=400, altura_cel=370):
    eixos = list(fi.EIXOS)
    rot = {"Margem de Graham": "Margem<br>Graham", "Lucro × renda fixa": "Lucro ×<br>renda fixa",
           "Preço × teto": "Preço ×<br>teto"}
    th = [rot.get(e, e) for e in eixos]
    fig = go.Figure()
    for nome_, vals, cor, tracejado in series:
        v = [vals[e] for e in eixos]
        fig.add_trace(go.Scatterpolar(r=v + v[:1], theta=th + th[:1], name=nome_, fill="toself",
                                      line=dict(color=cor, width=2, dash="dash" if tracejado else "solid"),
                                      fillcolor=cor.replace("rgb", "rgba").replace(")", ",.12)") if cor.startswith("rgb")
                                      else None, opacity=1,
                                      hovertemplate="%{theta}: %{r:.0f}<extra>" + nome_ + "</extra>"))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 100], tickvals=[25, 50, 75], tickfont_size=9,
                                                 showline=False),
                                 angularaxis=dict(tickfont_size=10 if CELULAR else 12)),
                      legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center"),
                      margin=dict(l=55, r=55, t=30, b=45))
    mostrar(fig, altura_pc, altura_cel)


RX_CSS = """<style>
.rxi{font-size:.9rem;line-height:1.45;margin:0 0 10px}
.rxg{display:flex;align-items:center;gap:12px;border-radius:12px;padding:10px 12px;margin:0 0 12px;
background:rgba(128,128,128,.08)}
.rxg .rx-n{flex:0 0 auto;width:58px;height:58px;border-radius:50%;color:#fff;display:flex;flex-direction:column;
align-items:center;justify-content:center;font-weight:800;font-size:1.35rem;line-height:1}
.rxg .rx-n small{font-size:.55rem;font-weight:600;opacity:.9}.rxg .rx-t{font-size:.88rem;line-height:1.4}
.rxc{border:1px solid rgba(128,128,128,.22);border-radius:12px;padding:9px 12px;margin:0 0 9px}
.rxc .rx-h{display:flex;align-items:baseline;gap:8px}.rxc .rx-q{font-weight:700;flex:1 1 auto;font-size:.95rem}
.rxc .rx-v{font-weight:800;font-size:1.05rem}.rxc .rx-e{font-size:.74rem;opacity:.65;margin-top:-1px}
.rx-b{position:relative;height:10px;border-radius:5px;background:rgba(128,128,128,.17);margin:8px 0 3px}
.rx-b i{position:absolute;left:0;top:0;height:10px;border-radius:5px}
.rx-b b{position:absolute;top:-4px;width:3px;height:18px;border-radius:2px;background:#7a7a7a}
.rx-b em{position:absolute;top:-3px;width:1px;height:16px;background:rgba(128,128,128,.55)}
.rx-l{display:flex;justify-content:space-between;font-size:.68rem;opacity:.6}
.rxc .rx-d{font-size:.86rem;line-height:1.42;margin-top:5px}.rxc .rx-s{font-size:.8rem;opacity:.78;margin-top:3px}
.rx-k{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:.75rem;opacity:.8;margin:2px 0 10px}
.rx-k span{display:inline-flex;align-items:center;gap:4px}
</style>"""


def raio_x(tk):
    """Raio-X da ação em 6 notas de 0 a 100, cada uma explicada como uma pergunta simples."""
    from html import escape as esc
    st.subheader("🧭 Raio-X em 6 notas")
    pp = fi.pares(tab, GRUPO, tk, NOTAS)
    n = NOTAS.loc[tk].drop("Nota").to_dict()
    med = NOTAS.loc[pp["Ticker"]].drop(columns="Nota").median().to_dict()
    l = tab.set_index("Ticker").loc[tk]
    nota = NOTAS.loc[tk, "Nota"]
    setor_ = GRUPO[tab["Ticker"] == tk].iloc[0]
    nm = lambda v: "ótimo" if v >= 75 else "bom" if v >= 60 else "regular" if v >= 40 else "fraco"
    R = lambda v: "R$&nbsp;" + _br(v)

    def ok(v):
        return pd.notna(v)

    mg, ng = l.get("Margem de Graham %"), l.get("Nº de Graham (R$)")
    pl_ = l.get("P/L")
    lp = 100 / pl_ if ok(pl_) and pl_ > 0 else np.nan
    dy3, mb = l.get("DY médio 3a %"), l.get("Margem Bazin %")
    teto_ = l.get("Preço teto Bazin (R$)")
    qd_ = l.get("Da máx. 52s %")
    crit = l.get("Critérios defensivos", 0)
    preco_ = l["Preço (R$)"]
    # pergunta, o número por trás, régua (0 / 50 / 100)
    info = {
        "Margem de Graham": (
            "Está barata pela conta de Graham?",
            (f"O valor de Graham (√22,5 × LPA × VPA) é {R(ng)}: {_br(abs(mg), 0)}% "
             f"{'acima' if mg >= 0 else 'abaixo'} do preço de {R(preco_)}."
             + (" Quanto mais o valor supera o preço, maior a margem de segurança." if mg >= 0 else
                " O preço já está acima do valor: sem margem de segurança."))
            if ok(mg) and ok(ng) else "Sem número de Graham: a empresa não tem lucro ou patrimônio positivo.",
            ("50% acima do valor", "no valor", "50% abaixo")),
        "Qualidade": (
            "A empresa é sólida?",
            f"Cumpre {int(crit)} dos 7 critérios do investidor defensivo de Graham (tamanho, finanças, lucros, "
            "dividendos, crescimento, P/L e P/VPA).",
            ("0 de 7", "3,5 de 7", "7 de 7")),
        "Lucro × renda fixa": (
            "O lucro rende mais que a renda fixa?",
            (f"Lucro de {_br(lp, 1)}% sobre o preço por ano (o inverso do P/L de {_br(pl_, 1)}), contra "
             f"{_br(taxa_rf, 1)}% da renda fixa. "
             + ("Ganha da renda fixa." if lp >= taxa_rf else "Perde para a renda fixa: o risco da ação não compensa."))
            if ok(lp) else "Sem lucro nos últimos 12 meses: a nota é zero.",
            ("lucro zero", "igual à renda fixa", "o dobro")),
        "Yield": (
            "Paga bons dividendos?",
            (f"Dividend yield médio de {_br(dy3, 1)}% nos últimos 3 anos; Bazin pede no mínimo {dy_min:g}%."
             if ok(dy3) and dy3 > 0 else "Não pagou dividendos nos últimos 3 anos."),
            ("0%", f"{dy_min:g}% (mínimo)", f"{2 * dy_min:g}% ou mais")),
        "Preço × teto": (
            "Está abaixo do preço teto de Bazin?",
            (f"O teto (dividendo médio × 16,67) é {R(teto_)}: {_br(abs(mb), 0)}% "
             f"{'acima' if mb >= 0 else 'abaixo'} do preço de hoje."
             + (" Dá para comprar pelo critério de Bazin." if mb >= 0 else " Está cara para Bazin."))
            if ok(mb) and ok(teto_) else "Sem dividendos, não há preço teto: a nota é zero.",
            ("50% acima do teto", "no teto", "50% abaixo")),
        "Desconto": (
            "Quanto caiu da máxima do ano?",
            (f"Está {_br(abs(qd_), 0)}% abaixo da máxima de 52 semanas. Vale metade na nota geral: queda sem "
             "valor por trás não é virtude, só oportunidade se as outras notas forem boas.") if ok(qd_) else "Sem dados.",
            ("na máxima", "−25%", "−50% ou mais")),
    }
    curto = {"Margem de Graham": "preço pela conta de Graham", "Qualidade": "solidez da empresa",
             "Lucro × renda fixa": "lucro contra a renda fixa", "Yield": "dividendos",
             "Preço × teto": "preço contra o teto de Bazin", "Desconto": "queda desde a máxima"}
    ordem = sorted(n, key=lambda k: -n[k])
    fortes = [k for k in ordem if n[k] >= 60][:2]
    fracas = [k for k in ordem[::-1] if n[k] < 40][:2]
    resumo = (f"Nota geral <b>{nota:.0f}</b> ({nm(nota)}), a média das 6 notas abaixo. "
              + (f"✅ Vai bem em: {' e '.join(curto[k] for k in fortes)}. " if fortes else "")
              + (f"⚠️ Vai mal em: {' e '.join(curto[k] for k in fracas)}." if fracas else ""))
    h = (RX_CSS + '<div class="rxi">Cada nota responde a uma pergunta dos livros e vai de <b>0</b> (ruim) a '
         '<b>100</b> (ótimo). <b>50</b> é o limite do livro: na conta de Graham, no teto de Bazin, no yield mínimo '
         'ou empatado com a renda fixa.</div>'
         f'<div class="rxg"><div class="rx-n" style="background:{_cor_nota(nota)}">{nota:.0f}<small>de 100</small></div>'
         f'<div class="rx-t">{resumo}</div></div>'
         f'<div class="rx-k"><span><i style="display:inline-block;width:14px;height:8px;border-radius:3px;'
         f'background:linear-gradient(90deg,#c23b3b,#b7791f,#1f8a4c)"></i>nota de {esc(tk)}</span><span><i style="display:inline-block;width:3px;height:12px;'
         f'background:#7a7a7a"></i>ação típica do setor ({esc(setor_)})</span><span><i style="display:inline-block;'
         'width:1px;height:12px;background:rgba(128,128,128,.7)"></i>50 = limite do livro</span></div>')
    for k in fi.EIXOS:
        v, m_ = n[k], med.get(k, 0)
        q, det_, (r0, r5, r1) = info[k]
        dif = v - m_
        comp = ("bem acima" if dif >= 15 else "um pouco acima" if dif >= 5 else "bem abaixo" if dif <= -15 else
                "um pouco abaixo" if dif <= -5 else "parecida com")
        h += (f'<div class="rxc"><div class="rx-h"><span class="rx-q">{esc(q)}</span>'
              f'<span class="rx-v" style="color:{_cor_nota(v)}">{v:.0f}</span></div>'
              f'<div class="rx-e">{esc(k)} · '
              f'{("queda grande" if v >= 60 else "queda média" if v >= 30 else "queda pequena") if k == "Desconto" else nm(v)}</div>'
              f'<div class="rx-b"><i style="width:{max(v, 1.5):.0f}%;background:{_cor_nota(v)}"></i>'
              f'<em style="left:50%"></em><b style="left:calc({m_:.0f}% - 1px)"></b></div>'
              f'<div class="rx-l"><span>0 · {esc(r0)}</span><span>50 · {esc(r5)}</span><span>100 · {esc(r1)}</span></div>'
              f'<div class="rx-d">{det_}</div>'
              f'<div class="rx-s">No setor, a nota típica é {m_:.0f}: {esc(tk)} está '
              f'{"na média" if comp == "parecida com" else comp}.</div></div>')
    st.markdown(h, unsafe_allow_html=True)
    with st.expander("📊 Ver as 6 notas num gráfico só (teia)"):
        st.markdown("**Como ler:** cada ponta da teia é uma das notas acima. O centro é 0 e a borda é 100: quanto "
                    f"**maior a área azul**, melhor a ação pelos livros. A linha **cinza tracejada** é a ação típica "
                    f"do setor; onde o azul passa do cinza, {tk} é melhor que o setor.")
        _radar([(tk, n, "rgb(59,111,214)", False), ("Típica do setor", med, "rgb(150,150,150)", True)])
        st.caption("A nota geral é a média das 6, com o desconto valendo metade. É um resumo visual: não substitui "
                   "a aprovação pelos critérios completos de Graham e Bazin.")


def comparar_setor(tk):
    from html import escape as esc
    pp = fi.pares(tab, GRUPO, tk, NOTAS)
    grp = GRUPO[tab["Ticker"] == tk].iloc[0]
    st.subheader(f"👥 Entre os pares · {grp}")
    if len(pp) < 2:
        st.caption("Única ação do setor na análise.")
        return
    h = (FI_CSS + '<table class="pr"><tr><th>Ação</th><th>Nota</th><th>Margem G.</th><th>Yield 3a</th>'
         '<th>Da máx.</th></tr>')
    for _, r in pp.iterrows():
        cls = ' class="eu"' if r["Ticker"] == tk else ""
        estrela = " ★" if r["Selo"] else ""
        h += (f'<tr{cls}><td><a class="tk" href="{link_acao(r["Ticker"])}" target="_self">{esc(r["Ticker"])}</a>'
              f'{estrela}</td><td style="color:{_cor_nota(r["Nota"])}"><b>{r["Nota"]:.0f}</b></td>'
              f'<td>{_pct(r["Margem de Graham %"], 0) if pd.notna(r["Margem de Graham %"]) else "—"}</td>'
              f'<td>{_br(r["DY médio 3a %"], 1) + "%" if pd.notna(r["DY médio 3a %"]) else "—"}</td>'
              f'<td>{_pct(r["Da máx. 52s %"], 0)}</td></tr>')
    st.markdown(h + '</table>', unsafe_allow_html=True)
    pos = int(pp.index[pp["Ticker"] == tk][0]) + 1
    melhor = pp.iloc[0]
    txt = (f"{tk} é a **{pos}ª de {len(pp)}** do setor pela nota." +
           (f" A mais bem avaliada é **{melhor['Ticker']}** ({melhor['Nota']:.0f})." if melhor["Ticker"] != tk else
            " É a mais bem avaliada do setor."))
    st.caption(txt + " ★ = aprovada por Graham ou Bazin. Toque no ticker para abrir a análise.")


def historico_acao(tk):
    from html import escape as esc
    _, hist = carregar_alertas()
    ev = fi.historico(hist, tk, float(tab.set_index("Ticker").loc[tk, "Preço (R$)"]))
    st.subheader("🔔 Histórico nos alertas")
    if not ev:
        st.caption("Esta ação ainda não entrou na lista de alertas (ações em promoção pelos livros).")
        return
    h = FI_CSS
    for e in ev[::-1][:8]:
        extra = ""
        if pd.notna(e["desde"]):
            c = "#1f8a4c" if e["desde"] >= 0 else "#c23b3b"
            extra = f' · <b style="color:{c}">{_pct(e["desde"], 1)}</b> desde então'
        h += (f'<div class="hl"><span class="d">{e["data"]:%d/%m/%Y}</span><span>{"🟢" if e["evento"].startswith("Entrou") else "⚪"} '
              f'{esc(e["evento"])}{" (" + esc(e["selo"]) + ")" if e["selo"] else ""}'
              f'{" a R$ " + _br(e["preco"]) if pd.notna(e["preco"]) else ""}{extra}</span></div>')
    st.markdown(h, unsafe_allow_html=True)


def links_acao(tk):
    from html import escape as esc
    st.subheader("🔗 Para ir além")
    st.markdown(FI_CSS + '<div class="lk">' + "".join(
        f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)} ↗</a>' for t, u in fi.links(tk, nome_empresa(tk)))
        + '</div>', unsafe_allow_html=True)
    st.caption("Graham recomenda ler os relatórios da empresa antes de comprar: fatos relevantes, resultados "
               "trimestrais e notícias que possam ameaçar o lucro ou os dividendos.")


def comparar_duas():
    from html import escape as esc
    todas = sorted(tab["Ticker"])
    fmt_ = lambda t_: f"{t_} · {nome_empresa(t_)}" if nome_empresa(t_) else t_
    ordem = list(NOTAS["Nota"].sort_values(ascending=False).index)
    c1, c2 = st.columns(2)
    t1 = c1.selectbox("Ação 1", todas, index=todas.index(ordem[0]), key="cmp_a", format_func=fmt_)
    t2 = c2.selectbox("Ação 2", todas, index=todas.index(ordem[1] if len(ordem) > 1 else ordem[0]), key="cmp_b",
                      format_func=fmt_)
    if t1 == t2:
        st.info("Escolha duas ações diferentes.")
        return
    r1, r2 = tab.set_index("Ticker").loc[t1], tab.set_index("Ticker").loc[t2]
    _radar([(t1, NOTAS.loc[t1].drop("Nota").to_dict(), "rgb(59,111,214)", False),
            (t2, NOTAS.loc[t2].drop("Nota").to_dict(), "rgb(183,121,31)", False)])
    # (rótulo, coluna, maior é melhor?, formato)
    itens = [("Nota (0–100)", None, True, lambda v: f"{v:.0f}"),
             ("Preço", "Preço (R$)", None, lambda v: f"R$ {_br(v)}"),
             ("Margem de Graham", "Margem de Graham %", True, lambda v: _pct(v, 0)),
             ("P/L", "P/L", False, lambda v: _br(v, 1)),
             ("P/VPA", "P/VPA", False, lambda v: _br(v, 2)),
             ("Critérios defensivos", "Critérios defensivos", True, lambda v: f"{v:.0f} de 7"),
             ("Yield médio 3a", "DY médio 3a %", True, lambda v: f"{_br(v, 1)}%"),
             ("Margem Bazin", "Margem Bazin %", True, lambda v: _pct(v, 0)),
             ("Da máxima 52s", "Da máx. 52s %", None, lambda v: _pct(v, 0)),
             ("12 meses", "12 meses %", None, lambda v: _pct(v, 0))]
    h = (FI_CSS + f'<table class="pr"><tr><th></th><th>{esc(t1)}</th><th>{esc(t2)}</th></tr>')
    pts = [0, 0]
    for rot, col, maior, fm in itens:
        v1 = NOTAS.loc[t1, "Nota"] if col is None else r1[col]
        v2 = NOTAS.loc[t2, "Nota"] if col is None else r2[col]
        if col == "P/L":
            v1, v2 = (v1 if pd.notna(v1) and v1 > 0 else np.nan), (v2 if pd.notna(v2) and v2 > 0 else np.nan)
        m1 = m2 = ""
        if maior is not None and pd.notna(v1) and pd.notna(v2) and v1 != v2:
            melhor1 = (v1 > v2) == maior
            m1, m2 = (" ✓", "") if melhor1 else ("", " ✓")
            pts[0 if melhor1 else 1] += 1
        h += (f'<tr><td>{esc(rot)}</td><td>{fm(v1) if pd.notna(v1) else "—"}<b style="color:#1f8a4c">{m1}</b></td>'
              f'<td>{fm(v2) if pd.notna(v2) else "—"}<b style="color:#1f8a4c">{m2}</b></td></tr>')
    h += (f'<tr><td>Livros</td><td>{esc(r1["Selo"] or "—")}</td><td>{esc(r2["Selo"] or "—")}</td></tr></table>')
    st.markdown(h, unsafe_allow_html=True)
    venc = t1 if pts[0] > pts[1] else t2 if pts[1] > pts[0] else None
    st.markdown(f"**{venc}** leva vantagem em {max(pts)} de {sum(pts)} critérios comparáveis pelos livros."
                if venc else f"Empate: cada uma vence em {pts[0]} critérios.")
    # preço base 100 em 12 meses
    s1, s2 = dados[t1]["Close"].iloc[-252:], dados[t2]["Close"].iloc[-252:]
    fig = go.Figure()
    for t_, s_, c_ in ((t1, s1, "#3b6fd6"), (t2, s2, "#b7791f")):
        s_ = s_.dropna()
        if len(s_):
            fig.add_trace(go.Scatter(x=s_.index, y=s_ / s_.iloc[0] * 100, name=t_, mode="lines",
                                     line=dict(color=c_, width=2), hovertemplate="%{x|%d/%m/%y}: %{y:.0f}<extra>"
                                     + t_ + "</extra>"))
    fig.add_hline(y=100, line_color="#9aa4b2", line_width=1)
    fig.update_layout(title="Preço nos últimos 12 meses (base 100)", margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.15), hovermode="closest")
    mostrar(fig, 380, 320)
    st.markdown(f"[Abrir análise completa de {t1} ›]({link_acao(t1)})  ·  [de {t2} ›]({link_acao(t2)})")


AI_CSS = """<style>
.aix{border:1px solid rgba(128,128,128,.22);border-radius:16px;padding:10px 12px 9px;margin:4px 0 6px;text-align:left;
box-shadow:0 2px 10px rgba(0,0,0,.04)}
.aix .h{font-size:.7rem;font-weight:800;opacity:.55;text-transform:uppercase;letter-spacing:.05em;margin-bottom:7px}
.aix .ch{display:flex;flex-wrap:wrap;gap:6px}
.aix .ch a{display:inline-flex;align-items:center;gap:4px;border:1px solid rgba(128,128,128,.28);border-radius:12px;
padding:3px 10px;font-size:.79rem;font-weight:700;text-decoration:none!important;color:inherit!important;
background:rgba(128,128,128,.04)}
.aian{display:block;height:0;scroll-margin-top:64px}
[data-testid="stElementContainer"]:has(.aian){margin-bottom:-1rem}
.aitop{position:fixed;left:14px;bottom:20px;z-index:999;background:#257de0;color:#fff!important;border-radius:20px;
padding:8px 14px;font-size:.8rem;font-weight:800;box-shadow:0 4px 14px rgba(0,0,0,.22);text-decoration:none!important}
.ainv{font-size:.78rem;opacity:.7;margin:-4px 0 2px;text-align:left}
</style>"""
_AI_SECOES = [("parecer", "🧾 Parecer"), ("queda", "🔍 Por que caiu"), ("livros", "📚 Graham e Bazin"),
              ("pontos", "✅ Pontos fortes"), ("simular", "🛒 Reavaliar e simular"), ("graham", "📘 Critérios de Graham"),
              ("bazin", "📗 Critérios de Bazin"), ("grafico", "📈 Gráfico"), ("raiox", "🧭 Raio-X"),
              ("pares", "👥 Entre os pares"), ("alertas", "🔔 Alertas e links")]


def _ancora(nome, k=""):
    """Marca invisível para o índice da análise pular até a seção."""
    st.markdown(f'<span class="aian" id="ai-{nome}{k}"></span>', unsafe_allow_html=True)


def _indice_analise(k=""):
    h = (AI_CSS + '<div class="aix"><div class="h">Nesta análise · toque para ir</div><div class="ch">'
         + "".join(f'<a href="#ai-{n_}{k}" target="_self">{t_}</a>' for n_, t_ in _AI_SECOES) + '</div></div>')
    if not k:
        h += '<a class="aitop" href="#ai-topo" target="_self">↑ Índice</a>'
    st.markdown(h, unsafe_allow_html=True)


def _det_mover(opcoes, passo):
    i_ = opcoes.index(st.session_state["det_tk"]) if st.session_state.get("det_tk") in opcoes else 0
    st.session_state["det_tk"] = opcoes[min(max(i_ + passo, 0), len(opcoes) - 1)]


def aba_analise_individual():
    modo = st.segmented_control("Modo", ["🔎 Uma ação", "⚖️ Comparar duas"], default="🔎 Uma ação", key="det_modo",
                                label_visibility="collapsed") or "🔎 Uma ação"
    if modo == "⚖️ Comparar duas":
        comparar_duas()
        return
    listas = ["⭐ Melhores notas", "📂 Minha carteira", "🏷️ Em promoção", "📉 Maiores quedas", "🎛️ Filtros da lateral"]
    lista = st.pills("Lista", listas, default=listas[0], key="det_lista", label_visibility="collapsed") or listas[0]
    if lista == listas[1]:
        opcoes = [c_["t"] for c_ in st.session_state.get("cart", []) if _analisavel(c_["t"])]
        vazio = "Sua carteira está vazia: adicione ações na aba Minha carteira."
    elif lista == listas[2]:
        opcoes = list(pl.indicadas(tab)["Ticker"]) if len(tab) else []
        vazio = "Nenhuma ação em promoção pelos livros agora."
    elif lista == listas[3]:
        opcoes = list(tab.sort_values("Pontuação de queda", ascending=False)["Ticker"])
        vazio = ""
    elif lista == listas[4]:
        opcoes = list(f["Ticker"]) if len(f) else []
        vazio = "Nenhuma ação passa nos filtros da lateral."
    else:
        opcoes, vazio = [], ""
    if not opcoes:
        if vazio:
            st.info(vazio + " Mostrando as melhores notas.")
        opcoes = list(NOTAS["Nota"].sort_values(ascending=False).index)
    if st.session_state.get("det_tk") not in opcoes:
        st.session_state["det_tk"] = opcoes[0]
    i = opcoes.index(st.session_state["det_tk"])

    def rotulo(t_):
        nm_ = nome_empresa(t_)
        nt_ = f" · nota {NOTAS.loc[t_, 'Nota']:.0f}" if t_ in NOTAS.index else ""
        return f"{t_}" + (f" · {nm_}" if nm_ else "") + nt_
    st.markdown('<span class="aian" id="ai-topo"></span>', unsafe_allow_html=True)
    with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False):
        st.button(":material/chevron_left:", key="det_ant", disabled=i == 0, help="Ação anterior", on_click=_det_mover, args=(opcoes, -1))
        tk = st.selectbox("Ação", opcoes, key="det_tk", format_func=rotulo, label_visibility="collapsed",
                          width="stretch")
        st.button(":material/chevron_right:", key="det_prox", disabled=i == len(opcoes) - 1, help="Próxima ação", on_click=_det_mover,
                  args=(opcoes, 1))
    st.markdown(f'<div class="ainv">{opcoes.index(tk) + 1} de {len(opcoes)} em {lista.split(" ", 1)[1]}</div>', unsafe_allow_html=True)
    with _universo_com(tk):
        analise_individual(tk)


# ---------------- Ações em promoção ----------------
PM_CSS = """<style>
.rg{position:relative;height:26px;margin:10px 4px 2px}
.rg .tr{position:absolute;top:10px;left:0;right:0;height:6px;border-radius:3px;background:rgba(128,128,128,.18)}
.rg .ok{position:absolute;top:10px;left:0;height:6px;border-radius:3px;background:rgba(31,138,76,.45)}
.rg .lm{position:absolute;top:4px;width:2px;height:18px;background:#1f8a4c}
.rg .mx{position:absolute;top:7px;width:2px;height:12px;background:#8a8f98}
.rg .rgpt{box-sizing:border-box;padding:0;position:absolute;top:6px;width:14px;height:14px;margin-left:-7px;border-radius:50%;background:#3b6fd6;
border:2px solid #fff;box-shadow:0 0 0 1px #3b6fd6}
.rgl{display:flex;flex-wrap:wrap;gap:2px 12px;font-size:.74rem;opacity:.8;margin:0 2px 6px}
.rgl i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px;vertical-align:middle}
.pmnt{margin-left:auto;border-radius:10px;padding:2px 9px;color:#fff;font-weight:800;font-size:1.05rem;line-height:1.1;
text-align:center}.pmnt span{display:block;font-size:.6rem;font-weight:600;opacity:.9}
.mira{display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid rgba(128,128,128,.15);font-size:.88rem}
.mira .tkc{width:78px;flex:none}.mira .bb{flex:1;height:8px;border-radius:4px;background:rgba(128,128,128,.15);
position:relative}.mira .bb span{position:absolute;left:0;top:0;height:8px;border-radius:4px;background:#b7791f}
.mira .q{width:92px;text-align:right;flex:none}
.sl.nova{background:#7c3aed}.sl.um{background:#59b36b}.sl.promo{background:#d07a00}
.pmc{display:flex;flex-wrap:wrap;gap:4px 5px;margin:6px 0 2px}
.pmc span{display:inline-block;border-radius:7px;padding:2px 8px;font-size:.76rem;font-weight:600;line-height:1.35}
details.pmx{margin-top:6px}details.pmx>summary{font-size:.86rem;font-weight:600;color:#3b6fd6;cursor:pointer;
padding:4px 0;list-style-position:inside}
details.pmx .pmxh{font-size:.72rem;font-weight:700;opacity:.6;text-transform:uppercase;letter-spacing:.03em;margin:8px 0 2px}
.pmi{margin:6px 0 0;font-size:.84rem;line-height:1.5;background:rgba(128,128,128,.07);border-radius:8px;padding:5px 9px}
.pml{width:100%;border-collapse:collapse;font-size:.86rem}
.pml td{border:none;border-bottom:1px solid rgba(128,128,128,.15);padding:7px 3px;text-align:right;white-space:nowrap}
.pml td:nth-child(2){text-align:left}.pml td:first-child{opacity:.55;text-align:left;width:1.6rem}
.pml th{font-size:.68rem;font-weight:600;opacity:.65;text-align:right;padding:2px 3px}.pml th:nth-child(2){text-align:left}
.pml small{display:block;font-size:.7rem;opacity:.7;white-space:normal}
.pmo{display:flex;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid rgba(128,128,128,.15);font-size:.86rem}
.pmo .pmo-v{margin-left:auto;text-align:right;white-space:nowrap}.pmo a.tk{white-space:nowrap;flex:none}
.ofq{margin:8px 0 0;font-size:.86rem;line-height:1.45;border:1.5px solid rgba(59,111,214,.3);border-radius:12px;
padding:10px 12px;text-align:left;background:rgba(59,111,214,.03)}.ofq a{text-decoration:none;font-weight:600}
.ofq .ofh{font-size:.74rem;font-weight:800;opacity:.65;text-transform:uppercase;letter-spacing:.03em;margin:0 0 4px;
display:flex;justify-content:space-between}
.ofq .ofsec{border-top:1px solid rgba(128,128,128,.18);padding-top:8px;margin-top:8px}
.ofq .ofsec:first-of-type{border-top:none;padding-top:0}
.ofq .oft{font-weight:700;font-size:.9rem;margin-bottom:3px}
.ofq .ofbig{font-size:1.05rem;font-weight:800}
.ofb{display:flex;align-items:flex-end;gap:3px;height:76px;margin:8px 0 2px}
.ofb .c{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;min-width:0}
.ofb .c i{display:block;width:78%;border-radius:3px 3px 0 0;min-height:2px}
.ofb .c .v{font-size:.6rem;opacity:.75;white-space:nowrap;margin-bottom:1px}
.ofb .c .n{font-size:.6rem;opacity:.6;margin-top:2px;white-space:nowrap}
.ofg{display:grid;grid-template-columns:repeat(3,1fr);gap:4px 8px;margin:6px 0 2px}
.ofg div{font-size:.72rem;opacity:.75;line-height:1.25}.ofg b{display:block;font-size:.92rem;opacity:1;color:inherit}
.ofk{display:flex;flex-wrap:wrap;gap:4px;margin:3px 0 4px}.ofk span{border-radius:7px;padding:1px 7px;font-size:.74rem;
font-weight:700;background:rgba(128,128,128,.12)}
.ofl{margin:5px 0;padding:5px 0 0;border-top:1px dashed rgba(128,128,128,.2)}.ofl:first-of-type{border-top:none}
.ofl .dt{font-size:.74rem;opacity:.6;margin-right:4px}
.ofh2{display:flex;justify-content:space-between;font-size:.8rem;padding:3px 0;border-bottom:1px solid rgba(128,128,128,.12)}
.ofs{display:inline-block;font-size:.62rem;font-weight:800;border-radius:5px;padding:0 4px;background:rgba(59,111,214,.14);
color:#3b6fd6;vertical-align:1px}
.ofn{display:flex;gap:8px;padding:8px 0;border-bottom:1px solid rgba(128,128,128,.15);font-size:.85rem;text-align:left}
.ofn .dt{flex:none;width:2.8rem;opacity:.6;font-size:.78rem;padding-top:1px}
.ofn .tx{flex:1}.ofn .tx a{text-decoration:none}
.ofn .tm{display:inline-block;border-radius:9px;padding:0 7px;font-size:.7rem;font-weight:700;margin-right:4px}.pmo a.tk{white-space:nowrap;flex:none}
</style>"""


def _info_promo(tk, r, desde, cart_q):
    """Linhas curtas do cartão: critérios cumpridos, desde quando está na lista, carteira e próximo provento."""
    lin = []
    nd = r.get("Critérios defensivos")
    nb = sum(1 for _, v, _ in (avb.get(tk, {}).get("_bazin") or []) if v)
    tb = sum(1 for _, v, _ in (avb.get(tk, {}).get("_bazin") or []) if v is not None)
    if pd.notna(nd):
        lin.append(f"📘 Graham: {int(nd)} de 7 critérios" + (f" · 📗 Bazin: {nb} de {tb}" if tb else ""))
    if tk in desde:
        d_, p_, inicio = desde[tk]
        var = (r["Preço (R$)"] / p_ - 1) * 100 if p_ else np.nan
        lin.append(f"🕒 Na lista desde {d_:%d/%m}" + (" (início dos alertas)" if inicio else "")
                   + (f" · {_pct(var, 1)} desde então" if pd.notna(var) else ""))
    if cart_q:
        lin.append(f"📂 Na sua carteira: {_br(cart_q, 0)} ações")
    return lin


_DM = lambda iso: f"{iso[8:10]}/{iso[5:7]}"


def _quadro_oficial(o, preco, qtd=None):
    """Quadro do cartão com o que a CVM e a B3 dizem da empresa: lucro trimestre a trimestre, comunicados e
    proventos."""
    from html import escape as esc
    if not o:
        return ""
    curto = lambda v: of._bi(v).replace("R$ ", "")
    reais = lambda v: "R$ " + (_br(v, 4).rstrip("0").rstrip(",") if v < 1 else _br(v, 2))
    sec = []
    b = o.get("balanco") or {}
    if b:
        cor = qd.COR_TOM[b["tom"]]
        h = (f'<div class="oft">📊 Lucro <span class="ofs">CVM</span> '
             f'<span style="font-weight:400;opacity:.7">· balanço do {b["trimestre"]}</span></div>')
        if b["prejuizo"]:
            h += (f'<div><span class="ofbig" style="color:{cor}">Prejuízo de {curto(abs(b["lucro_3m"]))}</span> '
                  f'no trimestre</div>')
        else:
            h += f'<div><span class="ofbig">{curto(b["lucro_3m"])}</span> no trimestre'
            if pd.notna(b["var_3m"]):
                h += (f' · <b style="color:{cor}">{_pct(b["var_3m"], 0)}</b> contra o {b["nome_ant"]}')
            h += '</div>'
        ser = b.get("serie") or []
        if len(ser) >= 3:
            mx = max(abs(v_) for _, v_ in ser) or 1
            ult_n, ant_n = ser[-1][0], b.get("nome_ant")
            cols = ""
            for nm, v_ in ser:
                c_ = ("#c23b3b" if v_ < 0 else (cor if b["tom"] != "neutro" else "#3b6fd6") if nm == ult_n
                      else "#8a8f98" if nm == ant_n
                      else "rgba(59,111,214,.45)")
                cols += (f'<div class="c"><span class="v">{curto(v_)}</span>'
                         f'<i style="height:{max(abs(v_) / mx * 52, 2):.0f}px;background:{c_}"></i>'
                         f'<span class="n" style="{"font-weight:800;opacity:.9" if nm == ult_n else ""}">{nm}</span></div>')
            h += f'<div class="ofb">{cols}</div>'
            h += (f'<div style="font-size:.72rem;opacity:.65">Lucro de cada trimestre. Em cinza, o mesmo trimestre do '
                  f'ano anterior, para comparar.</div>')
        cel = []
        if b.get("lucro_ttm") is not None:
            cel.append(("Últimos 12 meses", curto(b["lucro_ttm"])
                        + (f' <span style="font-weight:600;font-size:.76rem">({_pct(b["var_ttm"], 0)})</span>'
                           if pd.notna(b.get("var_ttm")) else "")))
        if pd.notna(b.get("roe")):
            cel.append(("ROE 12 meses", f'{_br(b["roe"], 1)}%'))
        if b.get("patrimonio"):
            cel.append(("Patrimônio", curto(b["patrimonio"])))
        if cel:
            h += '<div class="ofg">' + "".join(f'<div>{a_}<b>{b_}</b></div>' for a_, b_ in cel) + '</div>'
        an = b.get("anual") or []
        if an:
            h += ('<div style="font-size:.76rem;opacity:.8;margin-top:3px"><b>Lucro por ano:</b> '
                  + " · ".join(f'{a_} <span style="color:{"#c23b3b" if v_ < 0 else "inherit"}">{curto(v_)}</span>'
                               for a_, v_ in an) + '</div>')
        if pd.notna(b.get("roe")):
            h += (f'<div style="font-size:.76rem;opacity:.8">ROE = lucro de 12 meses sobre o patrimônio. Graham e '
                  f'Bazin preferem empresas que ganham bem sobre o próprio capital (acima de ~10%).</div>')
        sec.append(h)
    d = o.get("docs") or {}
    if d:
        h = '<div class="oft">📄 Comunicados <span class="ofs">CVM</span> <span style="font-weight:400;opacity:.7">· últimos 30 dias</span></div>'
        if d.get("n"):
            ch = [(f'{d["n"]} documento{"s" if d["n"] > 1 else ""}', "inherit")]
            if d["ruins"]:
                ch.append((f'{d["ruins"]} negativo{"s" if d["ruins"] > 1 else ""}', qd.COR_TOM["ruim"]))
            if d["atencao"]:
                ch.append((f'{d["atencao"]} pede{"m" if d["atencao"] > 1 else ""} leitura', qd.COR_TOM["atencao"]))
            if d.get("bons"):
                ch.append((f'{d["bons"]} positivo{"s" if d["bons"] > 1 else ""}', qd.COR_TOM["bom"]))
            h += '<div class="ofk">' + "".join(f'<span style="color:{c_}">{esc(t_)}</span>' for t_, c_ in ch) + '</div>'
            vistos, mostra = set(), []
            for x in d["itens"]:
                k_ = (x["assunto"] or x["tipo"]).strip().lower()
                if k_ not in vistos:
                    vistos.add(k_)
                    mostra.append(x)
                if len(mostra) == 3:
                    break
            for j_, x in enumerate(mostra):
                cor = qd.COR_TOM[x["tom"]]
                h += (f'<div class="ofl"><span class="dt">{_DM(x["data"])}</span>'
                      f'<b style="color:{cor}">{esc(x["tema"])}</b><br>'
                      f'<a href="{esc(x["link"])}" target="_blank">{esc((x["assunto"] or x["tipo"])[:90])} ›</a>'
                      + _resumo_doc(x, 220 if j_ == 0 else 120) + '</div>')
            resto = d["n"] - len(mostra)
            if resto > 0:
                h += (f'<div style="font-size:.76rem;opacity:.7">+ {resto} outro{"s" if resto > 1 else ""} '
                      f'(repetidos ou menos importantes) na análise completa.</div>')
        else:
            h += '<div>Nenhum comunicado relevante: só documentos de rotina.</div>'
        sec.append(h)
    p_ = o.get("b3") or {}
    if p_:
        h = '<div class="oft">💵 Proventos <span class="ofs">B3</span></div>'
        if p_.get("proxima"):
            x = p_["proxima"]
            h += (f'<div style="background:rgba(31,138,76,.1);border-radius:8px;padding:5px 8px;margin:2px 0 5px">'
                  f'<b style="color:#1f8a4c">Próxima data com: {_DM(x["data_com"])}</b> · {esc(x["tipo"])} de '
                  f'{reais(x["valor"])} por ação ({_br(x["yield"], 2)}% do preço)'
                  + (f', paga {_DM(x["pagamento"])}' if x.get("pagamento") else "")
                  + (f'<br><b>Você recebe R$&nbsp;{_br(x["valor"] * qtd)}</b>' if qtd else
                     '<br>Quem tiver a ação até essa data recebe.') + '</div>')
        if p_.get("soma_ano"):
            per_ = "Últimos 12 meses" if p_.get("ano_completo") else f'Desde {_DM(p_["desde"])}'
            cel = [(per_, f'{reais(p_["soma_ano"])}<span style="font-weight:600;font-size:.72rem"> /ação</span>'),
                   ("Rendeu", f'{_br(p_["yield_ano"], 1)}% do preço' if pd.notna(p_.get("yield_ano")) else "—"),
                   ("Pagamentos", f'{p_["datas_ano"]} data{"s" if p_["datas_ano"] > 1 else ""} com')]
            h += '<div class="ofg">' + "".join(f'<div>{a_}<b>{b_}</b></div>' for a_, b_ in cel) + '</div>'
            if qtd:
                h += (f'<div style="font-size:.82rem">Com suas {_br(qtd, 0)} ações: '
                      f'<b>R$&nbsp;{_br(p_["soma_ano"] * qtd)}</b> no período.</div>')
            if not p_.get("ano_completo"):
                h += ('<div style="font-size:.72rem;opacity:.65">A B3 só traz os proventos a partir dessa data; o '
                      'ano completo está na análise.</div>')
        hist = p_.get("hist") or []
        if hist:
            h += ('<div style="margin-top:5px;font-size:.74rem;font-weight:700;opacity:.65">ÚLTIMOS ANÚNCIOS</div>'
                  + "".join(f'<div class="ofh2"><span>Data com {_DM(x["data_com"])} · {esc(x["tipo"])}</span>'
                            f'<span><b>{reais(x["valor"])}</b>'
                            + (f' <span style="opacity:.6">pago {_DM(x["pagamento"])}</span>' if x.get("pagamento") else "")
                            + '</span></div>' for x in hist[:4]))
        sec.append(h)
    if not sec:
        return ""
    return ('<div class="ofq"><div class="ofh"><span>🏛️ Dados oficiais</span>'
            '<span style="font-weight:600;text-transform:none">CVM e B3</span></div>'
            + "".join(f'<div class="ofsec">{x}</div>' for x in sec) + '</div>')


def _cartao_promo(pos, r, novas_, desde=None, cart_q=None, ofi=None):
    from html import escape as esc
    tk = r["Ticker"]
    nome_ = nome_empresa(tk)
    selo = (f'<span class="sl">{esc(r["Selo"])}</span>' if r["Selo"] == "Graham + Bazin"
            else f'<span class="sl um">{esc(r["Selo"])}</span>')
    if r["Em promoção"]:
        selo += '<span class="sl promo">Promoção</span>'
    if tk in novas_:
        selo += '<span class="sl nova">Nova</span>'
    n = r.get("Nota", np.nan)
    nt = (f'<span class="pmnt" style="background:{_cor_nota(n)}">{n:.0f}<span>nota</span></span>'
          if pd.notna(n) else "")
    h = (f'<div class="sm"><div class="smh"><span style="opacity:.55;font-weight:700">#{pos}</span>'
         f'<a class="tk" href="{link_acao(tk)}" target="_self"><b>{esc(tk)} ›</b></a>{nt}</div>'
         f'<div class="cr">{esc(nome_ + " · " if nome_ else "")}{esc(r["Setor"])}</div>'
         f'<div style="display:flex;flex-wrap:wrap;gap:4px 6px;margin-top:4px">{selo}</div>')
    px_, lim_, mx_ = r["Preço (R$)"], r["Comprar até (R$)"], r["Máx. 52s (R$)"]
    pm_ = next((c_.get("pm") for c_ in st.session_state.get("cart", []) if c_.get("t") == tk), None)
    pts_ = [("hoje", px_, "currentColor"), ("comprar até", lim_, "#1f8a4c")]
    if pm_:
        pts_.append(("você pagou", pm_, "#6b7280"))
    pts_.append(("máx. 52s", mx_, "#8a8f98"))
    h += _regua_precos(pts_, lim_)
    quem_ = {"Graham + Bazin": "o menor entre o número de Graham e o preço teto de Bazin (os dois livros aprovam)",
             "Graham": "o maior preço que Graham aceita pagar (número de Graham)",
             "Bazin": "o maior preço que Bazin aceita pagar (preço teto)"}.get(r["Selo"], "o preço máximo dos livros")
    txt_ = (f"A parte <b style='color:#1f8a4c'>verde</b> vai até R$&nbsp;{_br(lim_)}, {quem_}. Hoje 1 ação custa "
            f"R$&nbsp;{_br(px_)}: o preço ainda pode subir <b>{_br(r['Folga %'], 0)}%</b> e continuar em promoção.")
    if pd.notna(r["Da máx. 52s %"]) and r["Da máx. 52s %"] < -1:
        txt_ += f" Está {_br(abs(r['Da máx. 52s %']), 0)}% abaixo da máxima de 52 semanas."
    if pm_:
        d_pm = (px_ / pm_ - 1) * 100
        txt_ += (f" Você pagou R$&nbsp;{_br(pm_)}"
                 + (", quase o mesmo." if abs(d_pm) < 0.5 else f"; hoje vale {_br(abs(d_pm), 1)}% "
                    f"{'mais' if d_pm > 0 else 'menos'}."))
    h += f'<div class="cxe">{txt_}</div>'
    cel = [("Pode subir", _pct(r["Folga %"], 0)),
           ("Dividendos", f'{_br(r["DY médio 3a %"], 1)}%' if pd.notna(r["DY médio 3a %"]) else "—"),
           ("P/L", _br(r["P/L"], 1) if pd.notna(r["P/L"]) and r["P/L"] > 0 else "—"),
           ("Da máxima", _pct(r["Da máx. 52s %"], 0))]
    h += '<div class="smd">' + "".join(f'<div><span class="cr">{esc(a_)}</span><br><b>{esc(b_)}</b></div>'
                                      for a_, b_ in cel) + '</div>'
    # resumo em etiquetas: balanço (CVM), comunicados (CVM), proventos (B3), por que caiu e carteira
    o_ = (ofi or {}).get(tk) or {}
    chips = []
    b_ = o_.get("balanco") or {}
    if b_:
        if b_.get("prejuizo"):
            chips.append(("#c23b3b", f"📊 Prejuízo no {b_['trimestre']}"))
        elif pd.notna(b_.get("var_3m")):
            chips.append((qd.COR_TOM[b_["tom"]], f"📊 Lucro {b_['trimestre']} {_pct(b_['var_3m'], 0)}"))
    d_ = o_.get("docs") or {}
    if d_.get("ruins"):
        chips.append(("#c23b3b", f"📄 {d_['ruins']} comunicado{'s' if d_['ruins'] > 1 else ''} negativo"
                                 f"{'s' if d_['ruins'] > 1 else ''}"))
    elif d_.get("atencao"):
        chips.append(("#d07a00", f"📄 {d_['atencao']} comunicado{'s' if d_['atencao'] > 1 else ''} para ler"))
    p_ = o_.get("b3") or {}
    if p_.get("proxima"):
        chips.append(("#1f8a4c", f"💵 {p_['proxima']['tipo']}: data com {_DM(p_['proxima']['data_com'])}"))
    q_ = _queda(tk)
    if q_:
        chips.append(({"bom": "#1f8a4c", "ruim": "#c23b3b", "atencao": "#d07a00", "neutro": "#6b7280"}[q_["tom"]],
                      f"🔍 Caiu: {q_['curto']}"))
    if cart_q:
        chips.append(("#3b6fd6", f"📂 Você tem {ofn.qtd(cart_q)}"))
    if chips:
        h += '<div class="pmc">' + "".join(f'<span style="color:{c_};background:{c_}1a">{esc(t_)}</span>'
                                           for c_, t_ in chips) + '</div>'
    # detalhes recolhidos
    det = ""
    info_ = _info_promo(tk, r, desde or {}, None)
    if info_:
        det += '<div class="pmi">' + "".join(f"<div>{esc(x)}</div>" for x in info_) + '</div>'
    det += ('<div class="pmxh">Por que está na lista</div><ul style="margin:2px 0 0;padding-left:1.1rem;'
            'font-size:.85rem">' + "".join(f"<li>{esc(x)}</li>" for x in r["Motivos"]) + '</ul>')
    det += _quadro_oficial(o_, px_)
    if q_:
        cor_q = {"bom": "#1f8a4c", "ruim": "#c23b3b", "atencao": "#d07a00", "neutro": "#6b7280"}[q_["tom"]]
        det += (f'<div style="margin-top:6px;font-size:.86rem">🔍 Por que caiu: <b style="color:{cor_q}">'
                f'{esc(q_["curto"])}</b>' + ((f' · {len(q_["fatos"])} fatos relevantes' if len(q_["fatos"]) > 1
                                              else ' · 1 fato relevante') if q_["fatos"] else "") + '</div>')
    try:
        pr_ = pc.parecer(tab.set_index("Ticker").loc[tk], aval[tk], avb[tk], taxa_rf, dy_min)
        at_ = pr_.get("atencao") or []
    except Exception:
        at_ = []
    if at_:
        det += ('<div class="pmxh">⚠️ Pontos de atenção</div><ul style="margin:2px 0 0;padding-left:1.1rem;'
                'font-size:.86rem">' + "".join(f"<li>{esc(x)}</li>" for x in at_[:4]) + '</ul>')
    h += (f'<details class="pmx"><summary>Critérios, dados oficiais e pontos de atenção'
          f'{f" ({len(at_)})" if at_ else ""}</summary>{det}</details>')
    h += f'<div style="margin-top:4px;font-size:.88rem"><a class="tk" href="{link_acao(tk)}" target="_self">Abrir análise completa ›</a></div>'
    return h + '</div>'


def _novidades_oficiais(ofi, hoje_d, titulo="📰 Novidades oficiais (CVM e B3)", de_quem="da lista", dias=15,
                        key="of_so_imp"):
    """Feed dos últimos dias: documentos entregues à CVM e proventos anunciados na B3 pelas ações dadas."""
    from html import escape as esc
    ev = of.novidades(ofi, hoje_d, dias)
    res_ = {d["link"]: d.get("resumo") or "" for r_ in ofi.values() for d in (r_.get("docs") or {}).get("itens", [])}
    for e in ev:                                   # resumo do documento, pelo link (vale mesmo com módulo antigo em memória)
        e["resumo"] = e.get("resumo") or res_.get(e.get("link"), "")
    if titulo:
        st.subheader(titulo)
    if not ev:
        st.caption(f"Nenhum documento relevante na CVM nem anúncio de provento na B3 nos últimos {dias} dias para as "
                   f"ações {de_quem}.")
        return
    so_imp = st.toggle("Só o que pede atenção", value=False, key=key)
    if so_imp:
        ev = [e for e in ev if e["tom"] in ("ruim", "atencao")]
    n_vis, n_max = 5, 30

    def _ev_html(lista):
        h = ""
        for e in lista:
            cor = qd.COR_TOM[e["tom"]]
            txt = esc(e["texto"][:110])
            txt = f'<a href="{esc(e["link"])}" target="_blank">{txt}</a>' if e.get("link") else txt
            h += (f'<div class="ofn"><span class="dt">{_DM(e["data"])}</span><span class="tx">'
                  f'<a class="tk" href="{link_acao(e["ticker"])}" target="_self"><b>{esc(e["ticker"])} ›</b></a> '
                  f'<span class="ofs">{e["fonte"]}</span> <span class="tm" style="color:{cor};background:{cor}1f">'
                  f'{esc(e["tema"])}</span><br>{txt}{_resumo_doc(e)}</span></div>')
        return h
    st.markdown(PM_CSS + _ev_html(ev[:n_vis]), unsafe_allow_html=True)
    if len(ev) > n_vis:
        with st.expander(f"Ver mais {min(len(ev), n_max) - n_vis} novidade{'s' if min(len(ev), n_max) - n_vis > 1 else ''}"):
            st.markdown(PM_CSS + _ev_html(ev[n_vis:n_max]), unsafe_allow_html=True)
    if not ev:
        st.caption(f"Nada que peça atenção nos últimos {dias} dias.")
    elif len(ev) > n_max:
        st.caption(f"E mais {len(ev) - n_max} nos últimos {dias} dias (veja na análise de cada ação).")
    ult_ = do.documentos(next(iter(ofi)))[1]
    st.caption("Documentos entregues à CVM (fatos relevantes, comunicados e avisos; os rotineiros ficam de fora), "
               "com a cor pelo assunto: vermelho costuma pesar no preço, laranja pede leitura, verde costuma ser bom. "
               "Toque no título para abrir o documento na CVM. O resumo é tirado do próprio texto do documento (as "
               "primeiras frases em que a empresa diz o que está comunicando)."
               + (f" CVM até {_DM(ult_)}" if ult_ else "")
               + (f" · B3 de {_DM(do.atualizado('b3'))}." if do.atualizado("b3") else "."))


LL_CSS = """<style>
.llx{border:1px solid rgba(128,128,128,.25);border-radius:14px;padding:6px 12px;margin:8px 0;text-align:left}
.llx .hd{font-weight:800;font-size:.98rem;padding:6px 0 2px}
.llx .r{display:grid;grid-template-columns:1.5rem 1fr;gap:4px;padding:7px 0;border-bottom:1px solid rgba(128,128,128,.12);
font-size:.86rem;line-height:1.5}.llx .r:last-child{border-bottom:none}
.llx .pd{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;margin:4px 0 2px}
.llx .pd div{border-radius:10px;padding:6px 8px;background:rgba(128,128,128,.07);font-size:.76rem;line-height:1.3}
.llx .pd b{display:block;font-size:.95rem;margin:1px 0}.llx a{text-decoration:none;font-weight:700}
.llx .sb{display:flex;height:12px;border-radius:6px;overflow:hidden;margin:5px 0 3px}
.llx .sb span{display:block;height:100%}
.llx .sk{display:flex;flex-wrap:wrap;gap:2px 10px;font-size:.74rem;opacity:.85}
.llx .sk i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:3px}
</style>"""
_PAL_SET = ["#3b6fd6", "#1f8a4c", "#d07a00", "#7c3aed", "#c23b3b", "#0e9aa7", "#8a8f98"]


def _leitura_lista(ind0, ofi, novas_, hist_al):
    """Leitura da lista: pódio por critério, concentração por setor, movimento da semana, sua carteira e o que
    conferir antes de comprar."""
    from html import escape as esc
    lk = lambda t_: f'<a href="{link_acao(t_)}" target="_self">{esc(t_)} ›</a>'
    pod = []
    if ind0["Nota"].notna().any():
        r = ind0.loc[ind0["Nota"].idxmax()]
        pod.append(("🏆 Melhor nota", r["Ticker"], f'nota {r["Nota"]:.0f}'))
    r = ind0.loc[ind0["Folga %"].idxmax()]
    pod.append(("🏷️ Mais barata", r["Ticker"], f'pode subir {_pct(r["Folga %"], 0)}'))
    if ind0["DY médio 3a %"].notna().any():
        r = ind0.loc[ind0["DY médio 3a %"].idxmax()]
        pod.append(("💵 Mais dividendos", r["Ticker"], f'{_br(r["DY médio 3a %"], 1)}% ao ano'))
    if ind0["Da máx. 52s %"].notna().any():
        r = ind0.loc[ind0["Da máx. 52s %"].idxmin()]
        pod.append(("🎭 Mais deprimida", r["Ticker"], f'{_pct(r["Da máx. 52s %"], 0)} da máxima'))
    h = (LL_CSS + '<div class="llx"><div class="hd">📌 Leitura da lista</div><div class="pd">'
         + "".join(f'<div>{a_}<b>{lk(t_)}</b>{esc(c_)}</div>' for a_, t_, c_ in pod) + '</div>')
    # setores
    cs = ind0["Setor"].value_counts()
    n = len(ind0)
    h += ('<div class="r"><span>🏭</span><div><b>Setores</b>'
          '<div class="sb">' + "".join(f'<span style="width:{v / n * 100:.1f}%;background:{_PAL_SET[i % 7]}"></span>'
                                       for i, (k_, v) in enumerate(cs.items())) + '</div><div class="sk">'
          + "".join(f'<span><i style="background:{_PAL_SET[i % 7]}"></i>{esc(k_)} {v}</span>' for i, (k_, v) in enumerate(cs.items()))
          + '</div>'
          + (f'<div style="margin-top:3px">{cs.iloc[0]} de {n} são de <b>{esc(cs.index[0])}</b>: comprar todas concentraria '
             'o risco num setor só. Graham pede diversificação.</div>' if n >= 3 and cs.iloc[0] / n > 0.5 else '')
          + '</div></div>')
    # semana
    nv = sorted(novas_ & set(ind0["Ticker"]))
    try:
        sa = pm.sairam(hist_al, tab, set(ind0["Ticker"]), dias=7)
    except Exception:
        sa = pd.DataFrame()
    if nv or len(sa):
        h += ('<div class="r"><span>📈</span><div><b>Nesta semana</b><br>'
              + (f'Entraram {len(nv)}: ' + ", ".join(lk(t_) for t_ in nv[:8]) if nv else "Nenhuma entrou")
              + (f'. Saíram {len(sa)}: ' + ", ".join(lk(t_) for t_ in sa["Ticker"][:8]) if len(sa) else ". Nenhuma saiu")
              + '.</div></div>')
    # sua carteira
    cart_q = {c["t"]: c["q"] for c in st.session_state.get("cart", [])}
    if cart_q:
        tem = [t_ for t_ in ind0["Ticker"] if t_ in cart_q]
        h += ('<div class="r"><span>📂</span><div><b>Sua carteira</b><br>'
              + (f'Você tem {len(tem)} das {n} da lista ({", ".join(lk(t_) for t_ in tem[:8])}): ainda dá para comprar mais '
                 'delas. ' if tem else 'Você não tem nenhuma das ações da lista. ')
              + (f'{n - len(tem)} seriam novas para diversificar.' if n - len(tem) else '') + '</div></div>')
    # conferir antes
    luc = [t_ for t_ in ind0["Ticker"] if (ofi.get(t_, {}).get("balanco") or {}).get("var_3m", 0) is not None
           and (ofi.get(t_, {}).get("balanco") or {}).get("var_3m", 0) <= -20]
    neg = [t_ for t_ in ind0["Ticker"] if (ofi.get(t_, {}).get("docs") or {}).get("alerta")]
    if luc or neg:
        h += ('<div class="r"><span>🔍</span><div><b>Confira antes de comprar</b><br>'
              + (f'Lucro do último trimestre caiu mais de 20%: {", ".join(lk(t_) for t_ in luc)}. ' if luc else '')
              + (f'Comunicado na CVM que pede leitura: {", ".join(lk(t_) for t_ in neg)}. ' if neg else '')
              + 'Promoção com o lucro caindo pode ser armadilha: o preço cai junto com o valor.</div></div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)


def acoes_em_promocao():
    from html import escape as esc
    ind0 = pl.indicadas(tab)
    _, hist_al = carregar_alertas()
    novas_ = pm.novas(hist_al)
    escopo = "dos 5 setores do BESST" if so_besst else "do universo escolhido no menu"
    st.markdown(
        f"Ações {escopo} que **O Investidor Inteligente** e **Faça Fortuna com Ações** indicam comprar hoje. "
        "Cada uma passa nos critérios de pelo menos um dos livros **e** ainda está abaixo do preço máximo de "
        "compra: o número de Graham, o preço teto de Bazin ou o menor dos dois quando ambos aprovam.")
    hoje_d = pd.Timestamp.now(tz="America/Sao_Paulo").date()
    pr_all = tab.set_index("Ticker")["Preço (R$)"]
    ofi = {t_: of.resumo(t_, do.cvm(t_), do.documentos(t_)[0], do.proventos(t_), float(pr_all.get(t_, np.nan)), hoje_d)
           for t_ in ind0["Ticker"]} if not ind0.empty else {}
    if ind0.empty:
        st.info("Nenhuma ação passa hoje. Graham e Bazin concordam: quando nada está barato, fique na renda fixa "
                "e espere o Sr. Mercado ficar deprimido.")
    else:
        ind0 = ind0.assign(Nota=ind0["Ticker"].map(NOTAS["Nota"]),
                           **{"Lucro tri %": ind0["Ticker"].map(lambda t_: ofi[t_]["balanco"].get("var_3m", np.nan)
                                                                 if ofi[t_]["balanco"] else np.nan)})
        dois = ind0[ind0["Selo"] == "Graham + Bazin"]
        por_nota = ind0.sort_values("Nota", ascending=False)
        dois_n = dois.assign(Nota=dois["Ticker"].map(NOTAS["Nota"])).sort_values("Nota", ascending=False)
        dep_ = ind0[ind0["Em promoção"]].sort_values("Da máx. 52s %")
        por_dy = ind0.dropna(subset=["DY médio 3a %"]).sort_values("DY médio 3a %", ascending=False)
        dy_m = ind0["DY médio 3a %"].mean()
        atalhos([("🏷️", "Indicadas", len(ind0), f"de {len(tab)} analisadas, por nota", "#1f8a4c",
                  list(por_nota["Ticker"]),
                  {"vals": {r.Ticker: f"nota {r.Nota:.0f}" for r in por_nota.itertuples() if pd.notna(r.Nota)}}),
                 ("📚", "Os dois livros aprovam", len(dois), "Graham e Bazin juntos", "#3b6fd6",
                  list(dois_n["Ticker"]),
                  {"vals": {t_: f"folga {_br(f_, 0)}%" for t_, f_ in zip(dois_n["Ticker"], dois_n["Folga %"])
                            if pd.notna(f_)}}),
                 ("🎭", "Sr. Mercado deprimido", len(dep_), "caíram e têm valor", "#7c3aed", list(dep_["Ticker"])),
                 ("💰", "Yield médio", f"{_br(dy_m, 1)}%" if pd.notna(dy_m) else "—",
                  f"renda fixa paga {_br(taxa_rf, 1)}%",
                  "#0e7c86" if pd.notna(dy_m) and dy_m >= dy_min else "#b7791f", list(por_dy["Ticker"]),
                  {"vals": {r.Ticker: f"{_br(r._2, 1)}% ao ano" for r in por_dy[["Ticker", "DY médio 3a %"]].itertuples()},
                   "vazio": "sem dados de proventos"})])
        _leitura_lista(ind0, ofi, novas_, hist_al)
        top = ind0.sort_values("Nota", ascending=False).iloc[0]
        st.success(f"**Destaque do dia: {top['Ticker']}**" + (f" ({nome_empresa(top['Ticker'])})" if nome_empresa(top['Ticker']) else "")
                   + f": nota {top['Nota']:.0f}, {top['Selo']}, preço R$ {_br(top['Preço (R$)'])} contra limite de "
                   f"R$ {_br(top['Comprar até (R$)'])} ({_pct(top['Folga %'], 0)} de folga)"
                   + (f" e yield de {_br(top['DY médio 3a %'], 1)}%." if pd.notna(top["DY médio 3a %"]) else ".")
                   + ((lambda b_: f" Último balanço na CVM ({b_['trimestre']}): lucro {_pct(b_['var_3m'], 0)} contra "
                                  f"{b_['nome_ant']}." if b_ and pd.notna(b_.get('var_3m')) else "")
                      (ofi[top["Ticker"]]["balanco"])))
        if novas_ & set(ind0["Ticker"]):
            st.caption("🆕 Entraram na lista nos últimos 7 dias: " + ", ".join(sorted(novas_ & set(ind0["Ticker"]))))

        c1, c2 = st.columns(2)
        ordem = c1.selectbox("Ordenar por", pm.ORDENS, key="pm_ordem")
        setores_ = ["Todos os setores"] + sorted(ind0["Setor"].unique())
        setor = c2.selectbox("Setor", setores_, key="pm_setor")
        filtros = st.pills("Filtros", pm.FILTROS, selection_mode="multi", key="pm_filtros",
                           label_visibility="collapsed") or []
        ind = pm.ordenar(pm.filtrar(ind0, filtros, None if setor == setores_[0] else setor, novas_, ofi), ordem,
                         NOTAS["Nota"])
        desde_ = pm.desde_quando(hist_al)
        cart_q = {c["t"]: c["q"] for c in st.session_state.get("cart", [])}
        vista = st.segmented_control("Ver como", ["Cartões", "Lista rápida", "Mapa"], default="Cartões",
                                     key="pm_vista") or "Cartões"
        st.markdown(PM_CSS, unsafe_allow_html=True)
        if ind.empty:
            st.info("Nenhuma ação com esses filtros.")
        elif vista == "Lista rápida":
            h = ('<table class="pml"><tr><th></th><th>Ação</th><th>Nota</th><th>Folga</th><th>Yield</th>'
                 '<th>Da máx.</th></tr>')
            for i, (_, r) in enumerate(ind.iterrows()):
                tk_ = r["Ticker"]
                marca = ("★ " if r["Selo"] == "Graham + Bazin" else "") + ("🆕 " if tk_ in novas_ else "") \
                    + ("📂 " if tk_ in cart_q else "")
                h += (f'<tr><td>{i + 1}</td><td><a class="tk" href="{link_acao(tk_)}" target="_self"><b>{esc(tk_)} ›</b>'
                      f'</a><small>{esc(marca + r["Selo"])}'
                      + ((lambda b_: f' · lucro {b_["trimestre"]} <b style="color:{qd.COR_TOM[b_["tom"]]}">'
                                     f'{_pct(b_["var_3m"], 0)}</b>' if b_ and pd.notna(b_.get("var_3m")) else "")
                         (ofi.get(tk_, {}).get("balanco")))
                      + (' · <b style="color:#c23b3b">⚠ CVM</b>' if ofi.get(tk_, {}).get("docs", {}).get("alerta") else "")
                      + (' · 💵' if ofi.get(tk_, {}).get("b3", {}).get("proxima") else "")
                      + '</small></td>'
                      f'<td style="color:{_cor_nota(r["Nota"])};font-weight:800">{r["Nota"]:.0f}</td>'
                      f'<td><b>{_pct(r["Folga %"], 0)}</b></td>'
                      f'<td>{_br(r["DY médio 3a %"], 1) + "%" if pd.notna(r["DY médio 3a %"]) else "—"}</td>'
                      f'<td>{_pct(r["Da máx. 52s %"], 0)}</td></tr>')
            st.markdown(h + '</table>', unsafe_allow_html=True)
            st.caption("★ os dois livros aprovam · 🆕 entrou na semana · 📂 já está na sua carteira · lucro do último "
                       "trimestre contra o mesmo do ano anterior (CVM) · ⚠ CVM: documento negativo em 30 dias · 💵 data "
                       "com anunciada na B3. **Folga:** quanto "
                       "o preço ainda pode subir até o máximo de compra. Toque no ticker para abrir a análise.")
        elif vista == "Mapa":
            cor_s = {"Graham + Bazin": "#1f8a4c", "Graham": "#3b6fd6", "Bazin": "#d07a00"}
            fig = go.Figure()
            for selo_, d_ in ind.groupby("Selo"):
                fig.add_trace(go.Scatter(
                    x=d_["Folga %"], y=d_["DY médio 3a %"], mode="markers+text", name=selo_, text=d_["Ticker"],
                    textposition="top center", textfont=dict(size=10),
                    marker=dict(size=(d_["Nota"].fillna(40) / 5).clip(lower=8), color=cor_s.get(selo_, "#8a8f98"),
                                line=dict(color="white", width=1), opacity=.85),
                    customdata=d_["Nota"].round(0),
                    hovertemplate="%{text}: folga %{x:.0f}%, yield %{y:.1f}%, nota %{customdata:.0f}<extra></extra>"))
            fig.add_hline(y=dy_min, line_dash="dot", line_color="#6b7280",
                          annotation_text=f"yield mínimo de Bazin ({dy_min:g}%)", annotation_position="bottom right")
            fig.update_layout(title="Mapa das promoções", xaxis_title="Folga até o preço máximo (%)",
                              yaxis_title="Yield médio de 3 anos (%)", margin=dict(l=10, r=10, t=40, b=10),
                              legend=dict(orientation="h", y=-0.25), xaxis_ticksuffix="%", yaxis_ticksuffix="%")
            mostrar(fig, 440, 400)
            st.caption("**Quanto mais para cima e para a direita, melhor:** mais dividendos e mais espaço até o preço "
                       "máximo de compra. O tamanho da bolinha é a nota; a cor, qual livro aprova.")
        else:
            st.markdown(CX_CSS, unsafe_allow_html=True)
            st.markdown(SM_CSS + "".join(_cartao_promo(i + 1, r, novas_, desde_, cart_q.get(r["Ticker"]), ofi)
                                         for i, (_, r) in enumerate(ind.iterrows())), unsafe_allow_html=True)
            st.caption("**Pode subir:** quanto o preço ainda pode subir até o limite dos livros. **Dividendos:** "
                       "média dos últimos 3 anos sobre o preço de hoje. **Nota:** o raio-X de 0 a 100 da análise "
                       "individual. **Etiquetas:** último balanço na CVM (lucro contra o mesmo trimestre do ano "
                       "anterior), comunicados à CVM nos últimos 30 dias que pedem leitura, próxima data com "
                       "anunciada na B3 e o motivo da queda. Toque em “Critérios, dados oficiais e pontos de "
                       "atenção” para ver os detalhes de cada ação.")

    # ---- Novidades oficiais ----
    if ofi:
        _novidades_oficiais(ofi, hoje_d)

    # ---- Na mira ----
    mira = pm.na_mira(tab)
    st.subheader("🎯 Na mira: aprovadas, mas ainda caras")
    if mira.empty:
        st.caption("Nenhuma ação aprovada está acima do preço máximo de compra.")
    else:
        st.caption("Passam nos critérios de um dos livros, mas o preço ainda não deixa margem. Mostra quanto precisam "
                   "cair para entrar na lista acima.")
        mx = max(float(mira["Falta cair %"].max()), 1)
        h = PM_CSS
        for _, r in mira.head(12).iterrows():
            h += (f'<div class="mira"><span class="tkc"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self">'
                  f'<b>{esc(r["Ticker"])}</b></a><br><span class="cr" style="font-size:.72rem">{esc(r["Selo"])}</span></span>'
                  f'<span class="bb"><span style="width:{r["Falta cair %"] / mx * 100:.0f}%"></span></span>'
                  f'<span class="q"><b>−{_br(r["Falta cair %"], 0)}%</b><br><span class="cr" style="font-size:.72rem">'
                  f'até R$ {_br(r["Comprar até (R$)"])}</span></span></div>')
        st.markdown(h, unsafe_allow_html=True)

    # ---- Saíram da lista ----
    sai = pm.sairam(hist_al, tab, set(ind0["Ticker"]) if not ind0.empty else set())
    if not sai.empty:
        st.subheader("🚪 Saíram da lista (30 dias)")
        h = PM_CSS
        for _, r in sai.iterrows():
            h += (f'<div class="pmo"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self"><b>{esc(r["Ticker"])} ›</b>'
                  f'</a><span class="cr">{r["Data"]:%d/%m} · {esc(r["Motivo"])}</span><span class="pmo-v">'
                  f'R$ {_br(r["Preço hoje"])}<br><span class="cr">{_pct(r["Desde a saída %"], 1)} desde a saída</span>'
                  f'</span></div>')
        st.markdown(h, unsafe_allow_html=True)
        st.caption("Pelos alertas diários. Quem tem a ação não precisa vender só porque ela saiu: veja a regra de venda "
                   "em “Quando vender, segundo os livros”, no fim da página.")

    if ind0.empty:
        return

    # ---- Carteira ----
    st.subheader("🧺 Monte a carteira")
    st.caption("Graham (cap. 5) pede de 10 a 30 ações; Bazin divide o dinheiro em partes iguais entre as aprovadas. "
               "A carteira usa as ações da lista, na ordem escolhida acima.")
    base_c = ind if not ind.empty else pm.ordenar(ind0, "Melhor nota", NOTAS["Nota"])
    c1, c2 = st.columns(2)
    valor_c = c1.number_input("Valor a investir (R$)", 0.0, 1e9, 10000.0, 500.0, key="valor_comprar")
    cart_q2 = {c["t"]: c["q"] for c in st.session_state.get("cart", [])}
    op_m = ["Cotas iguais", "Pela nota"] + (["Completar carteira"] if cart_q2 else [])
    modo = c2.segmented_control("Divisão", op_m, default="Cotas iguais", key="pm_modo2") or "Cotas iguais"
    if modo.startswith("Completar"):
        st.caption("O dinheiro vai primeiro para as ações da lista em que você tem menos (ou nenhuma), até todas "
                   "ficarem com o mesmo valor. É a divisão em partes iguais de Bazin, contando o que você já tem.")
    qtd = st.slider("Quantas ações", 1, len(base_c), min(len(base_c), 30), key="qtd_comprar") \
        if len(base_c) > 1 else 1
    cc = pm.dividir(base_c.head(qtd), valor_c, modo, cart_q2)
    if modo.startswith("Completar"):
        cc = cc[cc["Ações"] > 0].sort_values("Investido (R$)", ascending=False)
        if cc.empty:
            st.info("Com esse valor não dá para comprar nenhuma ação inteira: aumente o valor.")
            return
    ti, td = cc["Investido (R$)"].sum(), cc["Dividendos/ano (R$)"].sum()
    cartoes([("Ações", f"{len(cc)}", f"{cc['Setor'].nunique()} setor{'es' if cc['Setor'].nunique() > 1 else ''}", None),
             ("Investido", f"R$ {_br(ti, 0)}", f"sobra R$ {_br(valor_c - ti, 0)} (ações inteiras)", None),
             ("Dividendos/ano", f"R$ {_br(td, 0)}", f"{_br(td / ti * 100, 1)}% ao ano" if ti else "", "verde"),
             ("Por mês, em média", f"R$ {_br(td / 12, 0)}", "se a média de 3 anos se repetir", None)])
    col_ = (["Ticker", "Peso %", "Ações", "Investido (R$)", "Dividendos/ano (R$)"] if CELULAR else
            ["Ticker", "Peso %", "Preço (R$)", "Ações", "Investido (R$)", "Dividendos/ano (R$)"])
    if "Já tenho (R$)" in cc:
        col_.insert(1, "Já tenho (R$)")
    st.dataframe(cc[col_],
                 hide_index=True, width="stretch",
                 column_config={
                     "Peso %": st.column_config.ProgressColumn("Peso", min_value=0, max_value=float(cc["Peso %"].max()),
                                                               format="%.0f%%"),
                     "Preço (R$)": st.column_config.NumberColumn("Preço", format="R$ %.2f"),
                     "Investido (R$)": st.column_config.NumberColumn("Investido", format="R$ %.2f"),
                     "Já tenho (R$)": st.column_config.NumberColumn("Já tenho", format="R$ %.0f"),
                     "Dividendos/ano (R$)": st.column_config.NumberColumn("Dividendos/ano", format="R$ %.2f")})
    porset = cc.groupby("Setor")["Investido (R$)"].sum().sort_values()
    if ti > 0 and len(porset) > 0:
        pct_s = porset / ti * 100
        fig = go.Figure(go.Bar(x=pct_s.values, y=pct_s.index, orientation="h",
                               marker_color=["#c23b3b" if v > 40 else "#3b6fd6" for v in pct_s.values],
                               text=[f"{v:.0f}%" for v in pct_s.values], textposition="auto",
                               hovertemplate="%{y}: %{x:.0f}%<extra></extra>"))
        fig.update_layout(title="Quanto fica em cada setor", margin=dict(l=10, r=10, t=40, b=10),
                          xaxis_ticksuffix="%", xaxis_range=[0, 100])
        mostrar(fig, 60 + 38 * len(pct_s) + 40, 60 + 34 * len(pct_s) + 40)
        if pct_s.max() > 40:
            st.warning(f"**{pct_s.idxmax()}** concentra {pct_s.max():.0f}% da carteira. Graham recomenda "
                       "diversificar: um problema no setor afetaria quase tudo.")
    if len(cc) < 10:
        st.warning(f"Só {len(cc)} ações. Os dois livros pedem pelo menos 10 para diluir o risco: complete a "
                   "carteira aos poucos, conforme novas ações entrarem nesta lista, e mantenha o resto na "
                   "renda fixa enquanto isso." + (" Desligar a chave do BESST no menu amplia a busca."
                                                 if so_besst else ""))
    exp_ = ind0[["Ticker", "Setor", "Nível", "Selo", "Em promoção", "Nota", "Preço (R$)", "Comprar até (R$)",
                 "Folga %", "Nº de Graham (R$)", "Margem de Graham %", "Preço teto Bazin (R$)", "Margem Bazin %",
                 "DY médio 3a %", "Da máx. 52s %", "Classificação de Graham", "Classificação Bazin"]]
    st.download_button("Baixar lista (CSV)", exp_.round(2).to_csv(index=False, sep=";", decimal=",")
                       .encode("utf-8-sig"), "acoes_para_comprar.csv", "text/csv")


# ---------------- Por que caiu ----------------
QD_CSS = """<style>
.qdp{display:grid;grid-template-columns:7.5rem 1fr 3.6rem;gap:6px 8px;align-items:center;font-size:.86rem;margin:6px 0}
.qdp .bx{height:12px;border-radius:6px;background:rgba(128,128,128,.12);position:relative;overflow:hidden}
.qdp .bx i{position:absolute;top:0;bottom:0;border-radius:6px}
.qdp b{text-align:right}
.qdd{border-left:3px solid rgba(128,128,128,.35);padding:4px 0 4px 10px;margin:8px 0;font-size:.86rem;text-align:left}
.qdd .h{font-weight:700}.qdd a{text-decoration:none}
.qdl{margin:4px 0;padding-left:0;list-style:none;font-size:.86rem;text-align:left}.qdl li{margin:5px 0}
.qdl .dt{opacity:.65;font-size:.78rem;margin-right:4px}
.qdg{border:1px solid rgba(128,128,128,.22);border-radius:12px;padding:4px 11px;margin:10px 0;text-align:left}
.qdg .hd{font-weight:800;font-size:.95rem;padding:6px 0 2px}
.qdg .r{display:grid;grid-template-columns:1.5rem 1fr;gap:4px;padding:7px 0;border-bottom:1px solid rgba(128,128,128,.12);
font-size:.86rem;line-height:1.45}.qdg .r:last-child{border-bottom:none}
.qdg .r .t{font-weight:700}.qdg .r .t i{display:inline-block;width:8px;height:8px;border-radius:50%;margin:0 5px 1px 0}
.qdw{display:flex;height:16px;border-radius:8px;overflow:hidden;margin:6px 0 3px}
.qdw span{display:block;height:100%}
.qdk{display:flex;flex-wrap:wrap;gap:2px 12px;font-size:.76rem;opacity:.85;margin-bottom:4px}
.qdk i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.qdv{width:100%;border-collapse:collapse;font-size:.85rem;margin:4px 0}
.qdv td,.qdv th{padding:6px 4px;border-bottom:1px solid rgba(128,128,128,.14);text-align:right}
.qdv td{white-space:nowrap}.qdv td:first-child{white-space:normal}
.qdv th{font-size:.72rem;font-weight:600;opacity:.65}.qdv td:first-child,.qdv th:first-child{text-align:left}
.qdx{font-size:.86rem;line-height:1.5;margin:6px 0;text-align:left}
</style>"""
_MEMO_QUEDA: dict = {}


def _queda(tk):
    if tk not in _MEMO_QUEDA:
        try:
            g_ = GRUPO.get(tab.index[tab["Ticker"] == tk][0]) if tk in set(tab["Ticker"]) else None
            pares = {t: dados[t]["Close"] for t in tab.loc[GRUPO == g_, "Ticker"] if t in dados} if g_ else {}
            if len(pares) < 3:
                # ação fora do universo do menu (ex.: da carteira): compara com as empresas do setor dela
                st_ = next((n_ for n_, v_ in a.SETORES.items() if tk in v_), None)
                if st_:
                    try:
                        d_p, _ = carregar(tuple(sorted(a.SETORES[st_])))
                        pares = {t: d_p[t]["Close"] for t in d_p if "Close" in d_p[t]}
                        g_ = st_
                    except Exception:
                        pass
            l_ = tab.set_index("Ticker").loc[tk]
            docs, _ = do.documentos(tk)
            _MEMO_QUEDA[tk] = qd.explicar(tk, dados[tk]["Close"], ibov_hist(), pares, fund.get(tk, {}), docs,
                                          avb.get(tk, {}), bool(l_["Aprovada Graham"]), bool(l_["Bazin aprovada"]),
                                          g_ or l_["Setor"])
        except Exception:
            _MEMO_QUEDA[tk] = {}
    return _MEMO_QUEDA[tk]


def _chip_tema(d):
    from html import escape as esc
    c = qd.COR_TOM.get(d.get("tom", "neutro"), "#6b7280")
    return (f'<span style="display:inline-block;border-radius:9px;padding:0 7px;font-size:.72rem;font-weight:700;'
            f'color:{c};background:{c}1f;margin-right:4px">{esc(d.get("tema", ""))}</span>')


def _resumo_doc(d, n=None):
    """Resumo do documento (tirado do próprio PDF pela atualização diária), logo abaixo do link."""
    from html import escape as esc
    r = (d.get("resumo") or "").strip()
    if not r:
        return ""
    if n and len(r) > n:
        r = r[:n].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    return (f'<div style="font-size:.82rem;line-height:1.45;opacity:.85;margin:3px 0 2px;text-align:left">'
            f'<b style="opacity:.75">Resumo:</b> {esc(r)}</div>')


def _link_doc(d):
    from html import escape as esc
    return (f'{qd.ICONE_DOC.get(d["categoria"], "📄")} <a href="{esc(d["link"])}" target="_blank">'
            f'{esc(d["assunto"] or d["tipo"] or d["categoria"])}</a>')


def _grafico_queda(tk, e):
    s_ = e["serie"]
    if s_ is None or s_.empty or len(s_) < 3:
        return
    fig = go.Figure()
    cores = {tk: "#c23b3b" if s_[tk].iloc[-1] < 100 else "#1f8a4c", "Ibovespa": "#8a8f98", "Setor": "#3b6fd6"}
    for col in s_.columns:
        fig.add_trace(go.Scatter(x=s_.index, y=s_[col], name=col if col != tk else tk, mode="lines",
                                 line=dict(color=cores.get(col, "#999"), width=3 if col == tk else 1.6,
                                           dash="dot" if col == "Setor" else None),
                                 hovertemplate=f"{col}: %{{y:.0f}}<extra></extra>"))
    # documentos e dividendos marcados sobre a linha da ação
    docs_m = [d for d in e["todos_docs"] if d["tom"] in ("ruim", "atencao") or d["categoria"] == "Fato Relevante"]
    if docs_m:
        xs = [s_.index[s_.index.get_indexer([pd.Timestamp(d["data"])], method="nearest")[0]] for d in docs_m]
        fig.add_trace(go.Scatter(
            x=xs, y=[float(s_.loc[x, tk]) for x in xs], mode="markers", name="Comunicado",
            marker=dict(size=11, color=[qd.COR_TOM[d["tom"]] for d in docs_m], symbol="diamond",
                        line=dict(color="white", width=1.5)),
            text=[f'{d["data"][8:10]}/{d["data"][5:7]} · {d["tema"]}<br>{(d["assunto"] or d["tipo"])[:60]}' for d in docs_m],
            hovertemplate="%{text}<extra></extra>"))
    if e["divs"]:
        xs = [s_.index[s_.index.get_indexer([d], method="nearest")[0]] for d, _ in e["divs"]]
        fig.add_trace(go.Scatter(
            x=xs, y=[float(s_.loc[x, tk]) for x in xs], mode="markers", name="Dividendo",
            marker=dict(size=9, color="#1f8a4c", symbol="triangle-down", line=dict(color="white", width=1)),
            text=[f"{d:%d/%m} · dividendo R$ {_br(v)}" for d, v in e["divs"]], hovertemplate="%{text}<extra></extra>"))
    fig.add_hline(y=100, line=dict(color="rgba(128,128,128,.5)", width=1, dash="dash"))
    fig.update_xaxes(tickformat="%m/%y")
    fig.update_layout(title="O que aconteceu (base 100 no início do período)", margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.15), hovermode="closest", plot_bgcolor="rgba(0,0,0,0)")
    mostrar(fig, 360, 320)
    st.caption("♦ Comunicados que pedem atenção (cor pelo assunto) · ▼ datas de dividendo. Toque num marcador para "
               "ver o assunto.")


_COR_TOM_QD = {"bom": "#1f8a4c", "ruim": "#c23b3b", "atencao": "#d07a00", "neutro": "#8a8f98"}


def _qd_diagnostico(tk, e):
    """Quadro com cada causa possível da queda (mercado, setor, empresa, lucro, dividendos, CVM) e o peso de cada uma."""
    from html import escape as esc
    p_ = e["partes"]
    linhas = []
    # peso das causas: só as partes que puxaram para baixo
    neg = {k: -min(v, 0) for k, v in p_.items()}
    tot = sum(neg.values())
    cores = {"Ibovespa": "#8a8f98", "Setor": "#d07a00", "Própria empresa": "#c23b3b"}
    nomes = {"Ibovespa": "Mercado", "Setor": "Setor", "Própria empresa": "Própria empresa"}
    peso = ""
    if tot >= 1:
        peso = ('<div class="qdw">' + "".join(f'<span style="width:{v / tot * 100:.1f}%;background:{cores[k]}"></span>'
                                             for k, v in neg.items() if v > 0) + '</div><div class="qdk">'
                + "".join(f'<span><i style="background:{cores[k]}"></i>{nomes[k]} {v / tot * 100:.0f}%</span>'
                          for k, v in neg.items() if v > 0)
                + "".join(f'<span>{nomes[k]} ajudou ({_pct(v, 0)})</span>' for k, v in p_.items() if v >= 1)
                + '</div>')
    ib, se_, pr = e["ibov"], e["setor"], p_["Própria empresa"]
    if pd.notna(ib):
        linhas.append(("🌎", "Mercado", "ruim" if ib <= -5 else "bom" if ib >= 0 else "neutro",
                       f"O Ibovespa variou {_pct(ib, 0)} no mesmo período."
                       + (" Quando o mercado todo cai, o motivo costuma ser juros, dólar ou humor dos investidores, "
                          "não a empresa." if ib <= -5 else "")))
    if pd.notna(se_):
        dif = se_ - (ib if pd.notna(ib) else 0)
        linhas.append(("🏭", "Setor", "ruim" if dif <= -5 else "bom" if dif >= 3 else "neutro",
                       f"Mediana de {e['n_pares']} ações de {esc(e['setor_nome'])}: {_pct(se_, 0)}, "
                       f"{_br(abs(dif), 0)} pontos {'pior' if dif < 0 else 'melhor'} que o Ibovespa."))
    else:
        linhas.append(("🏭", "Setor", "neutro", "Poucas ações do setor no app para comparar: a parte do setor fica "
                                                "junto com a do mercado."))
    ref_ = "setor" if pd.notna(se_) else "Ibovespa"
    if pr <= -8:
        txt_p = (f"Caiu {_br(abs(pr), 0)} pontos além do {ref_}: boa parte do motivo é da própria empresa. É aqui "
                 "que valem os números e os comunicados abaixo.")
    elif pr >= 3:
        txt_p = f"Foi {_br(pr, 0)} pontos melhor que o {ref_}: a empresa segurou melhor."
    else:
        txt_p = f"Caiu parecido com o {ref_} (diferença de {_br(abs(pr), 0)} pontos): o motivo não parece ser a empresa."
    linhas.append(("🏢", "Só da empresa", "ruim" if pr <= -8 else "bom" if pr >= 3 else "neutro", txt_p))
    luc = [(c_, t_) for c_, t_ in e["numeros"] if "ucro" in t_ or "rejuízo" in t_]
    div = [(c_, t_) for c_, t_ in e["numeros"] if "ividend" in t_]
    if luc:
        tm = "ruim" if any(c_ == "ruim" for c_, _ in luc) else "bom" if all(c_ == "bom" for c_, _ in luc) else "neutro"
        linhas.append(("📊", "Lucro (CVM)", tm, "; ".join(esc(t_) for _, t_ in luc) + "."))
    else:
        linhas.append(("📊", "Lucro (CVM)", "neutro", "Sem balanço trimestral recente na CVM para comparar."))
    dtx = [esc(t_) for _, t_ in div]
    if e["div_pct"] >= 0.5 and pd.notna(e["total"]):
        dtx.append(f"no período, {_br(e['div_pct'], 1)}% do preço foi pago aos acionistas; com esse dinheiro, o "
                   f"resultado real foi {_pct(e['total'], 1)} e não {_pct(e['acao'], 1)}")
    if dtx:
        td = "ruim" if any(c_ == "ruim" for c_, _ in div) else "bom" if div else "neutro"
        linhas.append(("💵", "Dividendos (B3)", td, _maiusc_html("; ".join(dtx)) + "."))
    nd, nn = len(e["todos_docs"]), len(e["negativos"])
    nf = len(e["fatos"])
    if nd:
        top = ", ".join(k.lower() for k, _ in sorted(e["temas"].items(), key=lambda x: -x[1])[:3]).replace("jcp", "JCP")
        tc = "ruim" if nn else "atencao" if nf else "neutro"
        linhas.append(("📑", "Comunicados (CVM)", tc,
                       f"{nd} documento{'s' if nd > 1 else ''} no período"
                       + (f", <b style='color:#c23b3b'>{nn} negativo{'s' if nn > 1 else ''}</b>" if nn else "")
                       + (f", {nf} fato{'s' if nf > 1 else ''} relevante{'s' if nf > 1 else ''}" if nf else "")
                       + (f". Assuntos: {esc(top)}." if top else ".")))
    else:
        linhas.append(("📑", "Comunicados (CVM)", "neutro", "Nenhum fato relevante ou comunicado no período: se houve "
                                                           "notícia, ela não veio da empresa."))
    h = (f'<div class="qdg"><div class="hd">🧭 Diagnóstico da queda</div>'
         f'<div class="cr">Queda de {_pct(e["acao"], 0)} {esc(e["janela"])}. Quanto pesou cada causa:</div>{peso}')
    for ic, rot, tm, tx in linhas:
        h += (f'<div class="r"><span>{ic}</span><div><span class="t"><i style="background:{_COR_TOM_QD[tm]}"></i>'
              f'{rot}</span><br>{tx}</div></div>')
    return h + '</div>'


def _maiusc_html(t):
    return t[:1].upper() + t[1:]


QO_CSS = """<style>
.qov{border-radius:20px;padding:14px 15px 12px;margin:6px 0 12px;text-align:left;box-shadow:0 3px 14px rgba(0,0,0,.05)}
.qov .hd{display:flex;align-items:center;gap:12px}
.qov .hd .ic{width:46px;height:46px;flex:none;border-radius:14px;display:flex;align-items:center;justify-content:center;
font-size:1.45rem}
.qov .hd small{display:block;font-size:.68rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.6}
.qov .hd b{display:block;font-size:1.13rem;line-height:1.25;margin-top:1px}
.qov .tx{font-size:.9rem;line-height:1.55;margin:10px 0 0;opacity:.88}
.qov .k3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:11px}
.qov .k3>div{border-radius:13px;background:rgba(255,255,255,.72);border:1px solid rgba(128,128,128,.12);padding:8px 10px;
min-width:0}
.qov .k3 small{display:block;font-size:.66rem;font-weight:700;opacity:.62;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.qov .k3 b{display:block;font-size:1.08rem;line-height:1.2;margin-top:2px;white-space:nowrap}
.qov .jn{font-size:.7rem;opacity:.6;margin-top:5px}
.qov .ev{margin-top:12px;border-radius:14px;background:rgba(255,255,255,.6);border:1px solid rgba(128,128,128,.12);
padding:4px 11px}
.qov .ev .h{font-size:.68rem;font-weight:800;letter-spacing:.07em;text-transform:uppercase;opacity:.6;padding:6px 0 2px}
.qov .ev .r{display:grid;grid-template-columns:22px minmax(0,1fr) auto;gap:8px;align-items:start;padding:7px 0;
border-top:1px solid rgba(128,128,128,.12);font-size:.83rem;line-height:1.4}
.qov .ev .r:nth-child(2){border-top:none}
.qov .ev .r .m{font-size:.95rem;line-height:1.2;text-align:center}
.qov .ev .r em{font-style:normal;font-size:.62rem;font-weight:800;letter-spacing:.04em;border-radius:6px;padding:1px 6px;
background:rgba(128,128,128,.12);white-space:nowrap;margin-top:2px}
.qov .lc{display:flex;gap:9px;align-items:flex-start;border-radius:13px;padding:9px 11px;margin-top:10px;font-size:.84rem;
line-height:1.45;background:rgba(59,111,214,.08)}
.qof{border:1px solid rgba(128,128,128,.22);border-radius:18px;padding:12px 13px 10px;margin:12px 0;text-align:left;
box-shadow:0 2px 10px rgba(0,0,0,.04)}
.qof .hd{display:flex;align-items:center;gap:10px}
.qof .hd .ic{width:38px;height:38px;flex:none;border-radius:12px;display:flex;align-items:center;justify-content:center;
font-size:1.2rem;background:rgba(59,111,214,.12)}
.qof .hd b{display:block;font-size:1rem}.qof .hd small{display:block;font-size:.74rem;opacity:.65;line-height:1.35}
.qof .cc{border-radius:12px;padding:9px 11px;margin:10px 0 4px;font-size:.86rem;line-height:1.5}
.qof .sc{margin-top:12px;padding-top:10px;border-top:1px solid rgba(128,128,128,.14)}
.qof .sc .t{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-weight:800;font-size:.88rem}
.qof .sc .t em{font-style:normal;font-size:.62rem;font-weight:800;border-radius:6px;padding:1px 6px;
background:rgba(128,128,128,.12);opacity:.8}
.qof .sc .s{font-size:.8rem;opacity:.75;line-height:1.45;margin:3px 0 0}
.qof .qb{display:flex;align-items:stretch;gap:4px;margin:10px 0 2px}
.qof .qb>div{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center}
.qof .qb .zp,.qof .qb .zn{width:100%;display:flex;justify-content:center}
.qof .qb .zp{align-items:flex-end}.qof .qb .zn{align-items:flex-start}
.qof .qb .zp i,.qof .qb .zn i{display:block;width:72%;max-width:34px}
.qof .qb .zp i{border-radius:6px 6px 2px 2px}.qof .qb .zn i{border-radius:2px 2px 6px 6px}
.qof .qb .bs{width:100%;height:1px;background:rgba(128,128,128,.45)}
.qof .qb .v{font-size:.6rem;font-weight:700;white-space:nowrap;line-height:1.3}
.qof .qb .n{font-size:.62rem;opacity:.65;white-space:nowrap;margin-top:3px}
.qof .qb .n.q{opacity:1;font-weight:800;color:#1f8a4c}
.qof .lg{font-size:.68rem;opacity:.7;display:flex;flex-wrap:wrap;gap:4px 12px;margin-top:4px}
.qof .lg i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:4px;vertical-align:-1px}
.qof .k4{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-top:8px}
.qof .k4>div{border-radius:12px;background:rgba(128,128,128,.07);padding:8px 10px;min-width:0}
.qof .k4 small{display:block;font-size:.66rem;font-weight:700;opacity:.62;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.qof .k4 b{display:block;font-size:1rem;line-height:1.2;margin-top:2px;white-space:nowrap}
.qof .k4 span{display:block;font-size:.66rem;margin-top:2px;line-height:1.3}
.qof .pv{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:2px 10px;align-items:center;padding:6px 0;
border-bottom:1px solid rgba(128,128,128,.1);font-size:.8rem}
.qof .pv:last-of-type{border-bottom:none}
.qof .pv .d{font-weight:800;white-space:nowrap}.qof .pv .tp{opacity:.75;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.qof .pv b{white-space:nowrap}
.qof .pv .nq{grid-column:2 / 4;font-size:.68rem;font-weight:700;color:#7c3aed}
@media (min-width:700px){.qof .k4{grid-template-columns:repeat(4,minmax(0,1fr))}}
</style>"""


def _qd_dados_oficiais(tk, e, l_):
    """Junta o que a CVM (balanços) e a B3 (proventos) informam da empresa, para fundamentar o diagnóstico."""
    from datetime import date as _date
    hoje_ = _date.today()
    c_ = do.cvm(tk) or {}
    f_ = fund.get(tk, {}) or {}
    out = {"lucro": e.get("lucro") or {}, "fin": False, "conc": False}
    setor_ = str(l_["Setor"]) if l_ is not None else ""
    out["fin"], out["conc"] = setor_ in g.FINANCEIRAS, setor_ in g.CONCESSIONARIAS
    # lucro por trimestre (ITR) e por ano (DFP)
    tri = of.serie_trimestres(f_ if f_.get("trimestres") else c_, 8)
    ini = pd.Timestamp(e["inicio"]).normalize()
    def _divulgado(nm):    # "3T26" -> prazo da CVM para entregar: 45 dias após o trimestre (ITR), 90 no 4º (DFP)
        q_, a_ = int(nm[0]), 2000 + int(nm[2:4])
        fim_ = pd.Timestamp(a_, q_ * 3, 1) + pd.offsets.MonthEnd(0)
        return fim_ + pd.Timedelta(days=90 if q_ == 4 else 45)
    out["tri"] = [(nm, v, _divulgado(nm) >= ini) for nm, v in tri]
    anos_, luc_ = (f_.get("anos_lucros") or c_.get("anos_lucros") or []), (f_.get("lucros") or c_.get("lucros") or [])
    out["anual"] = list(zip(anos_, luc_))[-10:] if len(anos_) == len(luc_) else []
    # balanço
    pl_ = c_.get("pl")
    out["ref"] = c_.get("balanco_ref")
    out["pl"] = pl_ if pl_ is not None and np.isfinite(pl_) and pl_ > 0 else None
    ttm = out["lucro"].get("ttm")
    out["roe"] = ttm / out["pl"] * 100 if out["pl"] and ttm is not None else np.nan
    ac_, pc_, dlp_ = c_.get("ac"), c_.get("pc"), c_.get("dlp")
    ok_ = lambda v: v is not None and np.isfinite(v)
    out["liq"] = ac_ / pc_ if ok_(ac_) and ok_(pc_) and pc_ > 0 else np.nan
    out["dlp_pl"] = dlp_ / out["pl"] if ok_(dlp_) and out["pl"] else np.nan
    out["receita"] = c_.get("receita")
    # proventos da B3
    preco_ = float(l_["Preço (R$)"]) if l_ is not None else np.nan
    prov_ = do.proventos(tk)
    b3_ = of.proventos_b3(prov_, preco_, hoje_) if prov_ else {}
    out["b3"] = b3_
    itens_ = [i for i in (prov_ or {}).get("itens") or [] if len(i) >= 3]
    # anúncios feitos durante a queda (data do anúncio dentro da janela)
    ini_iso = ini.date().isoformat()
    an_ = {}
    for i in itens_:
        if len(i) > 4 and i[4] and i[4] >= ini_iso:
            an_.setdefault(i[4], 0.0)
            an_[i[4]] += float(i[1])
    out["anuncios_queda"] = sorted(an_.items())
    out["preco"] = preco_
    return out


def _qd_unid(vs):
    """Escala comum para os valores do gráfico de lucro: bilhões ou milhões."""
    mx = max((abs(v) for v in vs), default=0)
    return (1e9, "R$ bi") if mx >= 1e9 else (1e6, "R$ mi")


def _qd_lucro_txt(o):
    """Frase curta do lucro, com a fonte (para o quadro do veredito)."""
    lr = o["lucro"]
    t, t0, q, q0 = lr.get("ttm"), lr.get("ttm_ant"), lr.get("3m"), lr.get("3m_ant")
    if t is not None and t <= 0:
        return "ruim", f"Prejuízo de {of._bi(t)} nos últimos 12 meses"
    if t is not None and t0 and t0 > 0:
        v = (t / t0 - 1) * 100
        return ("bom" if v >= -5 else "ruim" if v <= -20 else "neutro",
                f"Lucro de 12 meses {of._bi(t)}, {_pct(v, 0)} contra os 12 meses anteriores")
    if q is not None and q0 and q0 > 0:
        v = (q / q0 - 1) * 100
        return ("bom" if v >= -5 else "ruim" if v <= -20 else "neutro",
                f"Lucro do {lr['nome']} {of._bi(q)}, {_pct(v, 0)} contra o {lr['nome_ant']}")
    if q is not None:
        return ("ruim" if q <= 0 else "neutro"), f"{'Prejuízo' if q <= 0 else 'Lucro'} do {lr['nome']}: {of._bi(q)}"
    return None


def _qd_veredito(tk, e, o):
    """Veredito do Por que caiu: título, frase, a queda contra o mercado e o setor e as provas (CVM e B3)."""
    from html import escape as esc
    cor = {"bom": "#1f8a4c", "ruim": "#c23b3b", "atencao": "#b7791f", "neutro": "#6b7280"}[e["tom"]]
    ico = {"bom": "🎭", "ruim": "⚠️", "atencao": "🔎", "neutro": "⚖️"}[e["tom"]]
    h = (f'<div class="qov" style="background:linear-gradient(165deg,{_rgba_hex(cor, .13)} 0%,{_rgba_hex(cor, .03)} 62%);'
         f'border:1px solid {_rgba_hex(cor, .3)}"><div class="hd"><span class="ic" style="background:{_rgba_hex(cor, .16)}">'
         f'{ico}</span><div><small>Veredito da queda</small><b style="color:{cor}">{esc(e["titulo"])}</b></div></div>'
         f'<div class="tx">{esc(e["frase"])}</div>')
    k3 = [("Esta ação", e["acao"]), ("Ibovespa", e["ibov"]), ("Setor", e["setor"])]
    h += ('<div class="k3">' + "".join(
        f'<div><small>{esc(a_)}</small><b style="color:{"#c23b3b" if pd.notna(v_) and v_ < 0 else "#1f8a4c" if pd.notna(v_) else "inherit"}">'
        f'{_pct(v_, 0) if pd.notna(v_) else "—"}</b></div>' for a_, v_ in k3)
        + f'</div><div class="jn">Variação {esc(e["janela"])}'
        + (f'; setor pela mediana de {e["n_pares"]} ações de {esc(e["setor_nome"])}' if e["n_pares"] >= 2 else "")
        + '. Cotações da B3.</div>')
    # provas: cada uma com a fonte
    ev = []
    lt = _qd_lucro_txt(o)
    if lt:
        ev.append((lt[0], "📊", lt[1] + ".", "CVM"))
    if pd.notna(o["roe"]):
        ev.append(("bom" if o["roe"] >= 12 else "neutro" if o["roe"] >= 6 else "ruim", "🏦",
                   f"Retorno sobre o patrimônio (ROE) de {_br(o['roe'], 1)}% em 12 meses.", "CVM"))
    b3_ = o["b3"]
    if b3_ and b3_.get("soma_ano"):
        ev.append(("bom", "💵", f"R$ {_br(b3_['soma_ano'], 2)} por ação em proventos "
                               + ("no último ano" if b3_.get("ano_completo") else f"desde {b3_['desde'][8:10]}/{b3_['desde'][5:7]}/{b3_['desde'][:4]}")
                               + (f" ({_br(b3_['yield_ano'], 1)}% do preço de hoje)" if pd.notna(b3_.get("yield_ano")) else "")
                               + (f"; {len(o['anuncios_queda'])} anúncio{'s' if len(o['anuncios_queda']) > 1 else ''} durante a queda"
                                  if o["anuncios_queda"] else "") + ".", "B3"))
    elif b3_ and not b3_.get("soma_ano"):
        ev.append(("neutro", "💵", "Nenhum provento anunciado na B3 no período coberto.", "B3"))
    nd, nn, nf = len(e["todos_docs"]), len(e["negativos"]), len(e["fatos"])
    ev.append(("ruim" if nn else "atencao" if nf else "bom", "📑",
               (f"{nd} documento{'s' if nd != 1 else ''} entregue{'s' if nd != 1 else ''} durante a queda: "
                + (f"{nn} com notícia negativa" if nn else "nenhum com notícia negativa")
                + (f", {nf} fato{'s' if nf > 1 else ''} relevante{'s' if nf > 1 else ''}" if nf else "") + "."
                if nd else "Nenhum fato relevante ou comunicado durante a queda."), "CVM"))
    cor_ev = {"bom": "#1f8a4c", "ruim": "#c23b3b", "atencao": "#d07a00", "neutro": "#8a8f98"}
    marca = {"bom": "✓", "ruim": "✗", "atencao": "!", "neutro": "·"}
    h += ('<div class="ev"><div class="h">Em que se baseia</div>' + "".join(
        f'<div class="r"><span class="m">{ic_}</span><div><b style="color:{cor_ev[t_]}">{marca[t_]}</b> {esc(tx_)}</div>'
        f'<em>{fo_}</em></div>' for t_, ic_, tx_, fo_ in ev) + '</div>')
    lic_ = next((t_ for r_, t_ in e["itens"] if "Graham" in r_), "")
    if lic_:
        h += f'<div class="lc"><span>📘</span><div><b>Graham:</b> {esc(lic_)}</div></div>'
    return h + '</div>'


def _qd_oficiais(tk, e, o):
    """Os números oficiais, em detalhe: lucro por trimestre (CVM), saúde do balanço (CVM) e proventos (B3)."""
    from html import escape as esc
    secs = []
    # ---- lucro por trimestre ----
    tri = o["tri"]
    if len(tri) >= 3:
        div_, un_ = _qd_unid([v for _, v, _ in tri])
        mx = max(abs(v) for _, v, _ in tri) or 1
        tem_neg = any(v < 0 for _, v, _ in tri)
        hp, hn = 74, (30 if tem_neg else 0)
        cols = ""
        for nm, v, na_q in tri:
            cor_ = ("#c23b3b" if v < 0 else "#1f8a4c") if na_q else ("rgba(194,59,59,.38)" if v < 0 else "rgba(31,138,76,.38)")
            hb = max(abs(v) / mx * (hp if v >= 0 else max(hn, 1)), 2) if v else 1
            vtx = _br(v / div_, 1 if abs(v / div_) < 100 else 0)
            cols += ('<div>' + (f'<div class="v" style="color:{cor_ if v >= 0 else "transparent"}">{vtx}</div>')
                     + f'<div class="zp" style="height:{hp}px">' + (f'<i style="height:{hb:.0f}px;background:{cor_}"></i>' if v >= 0 else "")
                     + '</div><div class="bs"></div>'
                     + (f'<div class="zn" style="height:{hn}px">' + (f'<i style="height:{hb:.0f}px;background:{cor_}"></i>' if v < 0 else "") + '</div>' if hn else "")
                     + (f'<div class="v" style="color:#c23b3b">{vtx}</div>' if v < 0 else "")
                     + f'<div class="n{" q" if na_q else ""}">{nm}</div></div>')
        lr = o["lucro"]
        txt = []
        if lr.get("3m") is not None and lr.get("3m_ant"):
            q, q0 = lr["3m"], lr["3m_ant"]
            txt.append(f"Último trimestre ({lr['nome']}): <b>{of._bi(q)}</b>"
                       + (f", {_pct((q / q0 - 1) * 100, 0)} contra o {lr['nome_ant']}" if q0 > 0 and q > 0 else ""))
        if lr.get("ttm") is not None:
            t, t0 = lr["ttm"], lr.get("ttm_ant")
            txt.append(f"Últimos 12 meses: <b>{of._bi(t)}</b>"
                       + (f", {_pct((t / t0 - 1) * 100, 0)} contra os 12 meses anteriores" if t0 and t0 > 0 and t > 0 else ""))
        an = [(a_, v_) for a_, v_ in o["anual"] if v_ is not None]
        if len(an) >= 3:
            pos_ = sum(1 for _, v_ in an if v_ > 0)
            txt.append(f"Balanços anuais: lucro em <b>{pos_} de {len(an)}</b> anos ({an[0][0]} a {an[-1][0]}); "
                       f"{an[-3][0]}: {of._bi(an[-3][1])} · {an[-2][0]}: {of._bi(an[-2][1])} · {an[-1][0]}: {of._bi(an[-1][1])}")
        n_q = sum(1 for *_, x in tri if x)
        secs.append(f'<div class="sc"><div class="t">📊 Lucro por trimestre <em>CVM · ITR e DFP</em></div>'
                    f'<div class="qb">{cols}</div><div class="lg"><span>Valores em {un_}</span>'
                    + (f'<span><i style="background:#1f8a4c"></i>divulgado durante a queda</span>'
                       f'<span><i style="background:rgba(31,138,76,.38)"></i>antes dela</span>' if n_q else "")
                    + '</div>' + "".join(f'<div class="s">{x}</div>' for x in txt) + '</div>')
    # ---- saúde do balanço ----
    k4 = []
    if o["pl"]:
        k4.append(("Patrimônio líquido", of._bi(o["pl"]), "o que é dos acionistas", "#6b7280"))
    if pd.notna(o["roe"]):
        r_ = o["roe"]
        k4.append(("ROE 12 meses", f"{_br(r_, 1)}%", "lucro sobre o patrimônio",
                   "#1f8a4c" if r_ >= 12 else "#b7791f" if r_ >= 6 else "#c23b3b"))
    if not o["fin"]:
        if pd.notna(o["liq"]):
            lq = o["liq"]
            k4.append(("Liquidez corrente", _br(lq, 2), "Graham pede 2 (1,5 no cap. 15)" if not o["conc"] else "ativo ÷ passivo de curto prazo",
                       "#1f8a4c" if lq >= 2 else "#b7791f" if lq >= 1 else "#c23b3b"))
        if pd.notna(o["dlp_pl"]):
            dp_ = o["dlp_pl"]
            lim_ = 2 if o["conc"] else 1
            k4.append(("Dívida ÷ patrimônio", _br(dp_, 2), f"dívida de longo prazo; até {lim_} é confortável",
                       "#1f8a4c" if dp_ <= lim_ * .6 else "#b7791f" if dp_ <= lim_ else "#c23b3b"))
    if k4:
        ref = o.get("ref")
        secs.append(f'<div class="sc"><div class="t">🏦 Saúde do balanço <em>CVM{(" · " + ref[8:10] + "/" + ref[5:7] + "/" + ref[:4]) if ref else ""}</em></div>'
                    '<div class="k4">' + "".join(f'<div><small>{a_}</small><b>{b_}</b><span style="color:{c_}">{d_}</span></div>'
                                                 for a_, b_, d_, c_ in k4) + '</div>'
                    + ('<div class="s">Em bancos, dívida e liquidez não se leem como nas outras empresas (o dinheiro dos '
                       'clientes é passivo): Graham os trata à parte e olha o lucro e o patrimônio.</div>' if o["fin"] else "")
                    + '</div>')
    # ---- proventos da B3 ----
    b3_ = o["b3"]
    if b3_ and b3_.get("hist"):
        lin = ""
        for x in b3_["hist"][:5]:
            dc = x["data_com"]
            pg = x.get("pagamento")
            lin += (f'<div class="pv"><span class="d">{dc[8:10]}/{dc[5:7]}/{dc[2:4]}</span>'
                    f'<span class="tp">{esc(x["tipo"])}' + (f' · paga {pg[8:10]}/{pg[5:7]}' if pg else "") + '</span>'
                    f'<b>R$ {_br(x["valor"], 4 if x["valor"] < 0.1 else 2)}</b></div>')
        res_ = []
        if b3_.get("soma_ano"):
            res_.append(f"Soma {'do último ano' if b3_.get('ano_completo') else 'desde ' + b3_['desde'][8:10] + '/' + b3_['desde'][5:7] + '/' + b3_['desde'][:4]}: "
                        f"<b>R$ {_br(b3_['soma_ano'], 2)} por ação</b>"
                        + (f" ({_br(b3_['yield_ano'], 1)}% do preço de hoje)" if pd.notna(b3_.get("yield_ano")) else "") + ".")
        if o["anuncios_queda"]:
            d0, v0 = o["anuncios_queda"][-1]
            res_.append(f"<b style='color:#7c3aed'>A empresa anunciou proventos durante a queda</b> (último em {d0[8:10]}/{d0[5:7]}, "
                        f"R$ {_br(v0, 2)} por ação): quem distribui dinheiro mostra que o caixa segue de pé.")
        if b3_.get("proxima"):
            px_ = b3_["proxima"]
            res_.append(f"Próxima data com: <b>{px_['data_com'][8:10]}/{px_['data_com'][5:7]}</b> "
                        f"(R$ {_br(px_['valor'], 2)}, {esc(px_['tipo'])}).")
        secs.append('<div class="sc"><div class="t">💵 Proventos anunciados <em>B3</em></div>'
                    + lin + "".join(f'<div class="s">{x}</div>' for x in res_) + '</div>')
    if not secs:
        return ""
    # ---- conclusão ----
    lr = o["lucro"]
    t, t0 = lr.get("ttm"), lr.get("ttm_ant")
    vp = e["acao"]
    cc, cor_cc = "", "#6b7280"
    if t is not None and t0 and t0 > 0 and t > 0 and pd.notna(vp):
        vl = (t / t0 - 1) * 100
        if vl >= vp + 10:
            cc, cor_cc = (f"Enquanto o preço variou <b>{_pct(vp, 0)}</b>, o lucro de 12 meses informado à CVM variou "
                          f"<b>{_pct(vl, 0)}</b>: <b>o preço caiu mais que o valor da empresa</b>."), "#1f8a4c"
        elif vl <= vp - 10:
            cc, cor_cc = (f"O lucro de 12 meses informado à CVM caiu <b>{_pct(vl, 0)}</b>, mais que o preço "
                          f"({_pct(vp, 0)}): <b>a queda acompanha uma piora real dos números</b>."), "#c23b3b"
        else:
            cc, cor_cc = (f"Preço ({_pct(vp, 0)}) e lucro de 12 meses informado à CVM ({_pct(vl, 0)}) andaram "
                          "parecido: o mercado está cobrando a mesma coisa pelo lucro de antes."), "#b7791f"
    elif t is not None and t <= 0:
        cc, cor_cc = ("Os balanços na CVM mostram <b>prejuízo nos últimos 12 meses</b>: sem lucro, Graham não vê valor a "
                      "proteger, por mais que o preço caia."), "#c23b3b"
    if cc and o["anuncios_queda"] and cor_cc != "#c23b3b":
        cc += " E a B3 registra proventos anunciados durante a queda."
    h = ('<div class="qof"><div class="hd"><span class="ic">🏛️</span><div><b>O que dizem os dados oficiais</b>'
         '<small>Balanços entregues à CVM e proventos registrados na B3, para separar o preço do valor.</small></div></div>'
         + (f'<div class="cc" style="background:{_rgba_hex(cor_cc, .1)}">⚖️ {cc}</div>' if cc else "")
         + "".join(secs) + '</div>')
    return h


def _qd_quando(tk, e):
    """Mês a mês (ou semana a semana): quando a queda aconteceu, contra o Ibovespa."""
    pr = e.get("periodos") or []
    if len(pr) < 2:
        return ""
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    rot = (lambda d: f"{meses[d.month - 1]}/{d:%y}") if e.get("por_mes") else (lambda d: f"sem. {d:%d/%m}")
    mx = max([abs(v) for _, v, _ in pr] + [abs(i) for _, _, i in pr if pd.notna(i)] + [1])
    h = (f'<div style="margin-top:10px;font-weight:700">📅 Quando caiu: {"mês a mês" if e.get("por_mes") else "semana a semana"}</div>'
         '<div class="qdp" style="grid-template-columns:4.2rem 1fr 6.6rem">')
    for d, v, i in pr:
        w = abs(v) / mx * 50
        cor = "#c23b3b" if v < 0 else "#1f8a4c"
        pos = f"right:50%;width:{w:.1f}%" if v < 0 else f"left:50%;width:{w:.1f}%"
        h += (f'<span>{rot(d)}</span><div class="bx"><i style="{pos};background:{cor}"></i>'
              f'<i style="left:50%;width:1px;background:rgba(128,128,128,.6)"></i></div>'
              f'<b style="color:{cor}">{_pct(v, 1)}<span class="cr" style="font-weight:400;display:block;font-size:.7rem;color:#8a8f98">'
              + (f'Ibov {_pct(i, 1)}' if pd.notna(i) else "") + '</span></b>')
    h += '</div>'
    pior = min(pr, key=lambda x: x[1])
    if pior[1] < 0:
        h += (f'<div class="cr">O pior {"mês" if e.get("por_mes") else "período"} foi {rot(pior[0])} ({_pct(pior[1], 1)})'
              + (f", com o Ibovespa em {_pct(pior[2], 1)}" if pd.notna(pior[2]) else "")
              + ('. Veja os piores pregões e os documentos dessa época logo abaixo.' if e["piores"] else '.') + '</div>')
    return h


def _qd_valor(tk, e, l_):
    """O que sobrou de valor: preço, P/L e dividendos antes e depois da queda, e os preços dos livros."""
    if l_ is None:
        return ""
    px = l_["Preço (R$)"]
    p0 = e.get("p_ini")
    if not p0 or pd.isna(px):
        return ""
    fat = p0 / px
    lin = [("Preço", f"R$ {_br(p0, 2)}", f"R$ {_br(px, 2)}")]
    pl_ = l_.get("P/L")
    if pd.notna(pl_) and pl_ > 0:
        lin.append(("P/L (anos de lucro para pagar o preço)", _br(pl_ * fat, 1), _br(pl_, 1)))
    dy_ = l_.get("DY 12m %")
    if pd.notna(dy_) and dy_ > 0:
        lin.append(("Dividendos de 12 meses sobre o preço", f"{_br(dy_ / fat, 1)}%", f"{_br(dy_, 1)}%"))
    pvp = l_.get("P/VPA")
    if pd.notna(pvp) and pvp > 0:
        lin.append(("P/VPA", _br(pvp * fat, 2), _br(pvp, 2)))
    h = ('<div style="margin-top:12px;font-weight:700">💰 O que sobrou de valor</div>'
         '<table class="qdv"><tr><th></th><th>Antes da queda</th><th>Hoje</th></tr>'
         + "".join(f'<tr><td>{a_}</td><td>{b_}</td><td><b>{c_}</b></td></tr>' for a_, b_, c_ in lin) + '</table>')
    tx = []
    lr = e.get("lucro") or {}
    t, t0 = lr.get("ttm"), lr.get("ttm_ant")
    vp = e["acao"]
    if t is not None and t0 and t0 > 0 and t > 0:
        vl = (t / t0 - 1) * 100
        if vl >= vp + 10:
            tx.append(f"O preço caiu {_br(abs(vp), 0)}%, mas o lucro de 12 meses {'subiu' if vl >= 0 else 'caiu só'} "
                      f"{_br(abs(vl), 0)}%: <b>o preço caiu mais que o lucro</b>. A ação ficou mais barata em relação ao "
                      "que a empresa ganha, o que Graham veria como oportunidade se o lucro se sustentar.")
        elif vl <= vp - 10:
            tx.append(f"O lucro de 12 meses caiu {_br(abs(vl), 0)}%, mais que o preço ({_br(abs(vp), 0)}%): "
                      "<b>apesar da queda, a ação não ficou mais barata</b> em relação ao que a empresa ganha.")
        else:
            tx.append(f"Preço ({_pct(vp, 0)}) e lucro de 12 meses ({_pct(vl, 0)}) andaram parecido: a ação está "
                      "tão barata ou cara quanto antes, em relação ao lucro.")
    elif t is not None and t <= 0:
        tx.append("A empresa teve prejuízo nos últimos 12 meses: sem lucro, o preço menor não traz margem de segurança.")
    ng, tb = l_.get("Nº de Graham (R$)"), l_.get("Preço teto Bazin (R$)")
    liv = []
    if pd.notna(ng) and ng > 0:
        liv.append(f"nº de Graham R$ {_br(ng, 2)} ({'preço abaixo' if px <= ng else 'preço ' + _br((px / ng - 1) * 100, 0) + '% acima'})")
    if pd.notna(tb) and tb > 0:
        liv.append(f"preço teto de Bazin R$ {_br(tb, 2)} ({'preço abaixo' if px <= tb else 'preço ' + _br((px / tb - 1) * 100, 0) + '% acima'})")
    if liv:
        tx.append("Pelos livros: " + "; ".join(liv) + ".")
    tx.append(f"Para voltar ao preço de antes da queda, a ação precisa subir {_pct(rk.recuperacao(vp), 0)}.")
    return h + "".join(f'<div class="qdx">{x}</div>' for x in tx) + (
        '<div class="cr">“Antes da queda” usa o preço do início do período com o lucro, o patrimônio e os dividendos '
        'de hoje: mostra só o efeito do preço.</div>')


def _qd_historia(tk, e):
    """A ação já caiu assim antes? O que aconteceu nos 3 meses seguintes."""
    if tk not in dados:
        return ""
    c = dados[tk]["Close"]
    n = None if e.get("desde_max") else 21
    rar = rk.raridade(c, n)
    dp = rk.depois(c, n)
    if not rar and not dp:
        return ""
    h = '<div style="margin-top:12px;font-weight:700">🔁 Já caiu assim antes?</div>'
    o_que = "longe da máxima de 52 semanas" if n is None else "em queda num mês"
    if rar:
        if rar["pior_que"] >= 99.5:
            h += (f'<div class="qdx">É a situação mais fraca desde {rar["desde"]:%m/%Y}: nunca esteve tão {o_que} no '
                  'histórico do app.</div>')
        elif rar["pior_que"] >= 80:
            h += (f'<div class="qdx">Situação rara: em {rar["pior_que"]:.0f}% dos dias desde {rar["desde"]:%m/%Y} a ação '
                  f'estava melhor que hoje. O pior momento foi {_pct(rar["pior"], 0)} em {rar["data_pior"]:%d/%m/%Y}.</div>')
        else:
            h += (f'<div class="qdx">Não é rara: em {100 - rar["pior_que"]:.0f}% dos dias desde {rar["desde"]:%m/%Y} a '
                  f'ação já esteve assim ou pior ({o_que}). O pior momento foi {_pct(rar["pior"], 0)} em '
                  f'{rar["data_pior"]:%d/%m/%Y}.</div>')
    if dp and dp.get("n", 0) >= 3:
        h += (f'<div class="qdx">Das <b>{dp["n"]} vezes</b> em que esteve assim, <b>{dp["positivos"]}</b> terminaram os '
              f'3 meses seguintes em alta. Mediana: {_pct(dp["mediana"], 0)} (melhor {_pct(dp["melhor"], 0)}, pior '
              f'{_pct(dp["pior"], 0)}).</div>')
    elif dp and dp.get("n"):
        h += f'<div class="qdx">Só aconteceu {dp["n"]} vez{"es" if dp["n"] > 1 else ""} antes: pouco para tirar conclusão.</div>'
    elif dp is not None and "n" in dp:
        h += '<div class="qdx">Não há casos parecidos no histórico para comparar o que veio depois.</div>'
    return h + ('<div class="cr">O passado não garante o futuro: Graham lembra que só o valor da empresa sustenta a '
                'recuperação do preço.</div>')


def _qd_confianca(tk, e):
    """Quanto dá para confiar no diagnóstico: quais fontes de dados estavam disponíveis."""
    itens = [("Ibovespa no período", pd.notna(e["ibov"])),
             ("3 ou mais ações do setor para comparar", e["n_pares"] >= 3),
             ("Balanço trimestral na CVM", (e.get("lucro") or {}).get("3m") is not None),
             ("Documentos da CVM do período", bool(do.documentos(tk)[1])),
             ("Histórico de dividendos", bool(e["numeros"]) and any("ividend" in t_ for _, t_ in e["numeros"]))]
    ok = sum(1 for _, v in itens if v)
    nivel, cor = (("alta", "#1f8a4c") if ok >= 5 else ("média", "#d07a00") if ok >= 3 else ("baixa", "#c23b3b"))
    falta = [n_ for n_, v in itens if not v]
    return (f'<div class="qdx" style="margin-top:10px">🎯 <b>Confiança do diagnóstico: <span style="color:{cor}">'
            f'{nivel}</span></b> ({ok} de {len(itens)} fontes)'
            + (f'. Faltou: {", ".join(falta).lower()}.' if falta else '.') + '</div>')


def por_que_caiu(tk):
    from html import escape as esc
    e = _queda(tk)
    st.markdown("#### 🔍 Por que caiu?")
    if not e:
        st.info("Sem histórico suficiente para explicar a queda.")
        return
    l_ = tab.set_index("Ticker").loc[tk] if tk in set(tab["Ticker"]) else None
    ofi_ = _qd_dados_oficiais(tk, e, l_)
    st.markdown(QO_CSS + _qd_veredito(tk, e, ofi_), unsafe_allow_html=True)
    st.markdown(QD_CSS + _qd_diagnostico(tk, e), unsafe_allow_html=True)
    h_ofi = _qd_oficiais(tk, e, ofi_)
    if h_ofi:
        st.markdown(h_ofi, unsafe_allow_html=True)
    _grafico_queda(tk, e)
    st.markdown(_qd_quando(tk, e), unsafe_allow_html=True)

    # o setor, ação por ação
    if len(e["pares_lista"]) >= 3:
        with st.expander(f"🏢 Como foram as outras de {e['setor_nome']} no mesmo período"):
            mx2 = max(abs(r_) for _, r_ in e["pares_lista"]) or 1
            h = '<div class="qdp" style="grid-template-columns:4.6rem 1fr 3.4rem">'
            for t_, r_ in e["pares_lista"]:
                cor = "#c23b3b" if r_ < 0 else "#1f8a4c"
                w = abs(r_) / mx2 * 50
                pos = f"right:50%;width:{w:.1f}%" if r_ < 0 else f"left:50%;width:{w:.1f}%"
                nome_t = (f"<b>{t_}</b>" if t_ == tk else
                          f'<a class="tk" href="{link_acao(t_)}" target="_self">{t_}</a>')
                h += (f'<span>{nome_t}</span><div class="bx" style="{"outline:2px solid #3b6fd6" if t_ == tk else ""}">'
                      f'<i style="{pos};background:{cor}"></i><i style="left:50%;width:1px;background:rgba(128,128,128,.6)">'
                      f'</i></div><b style="color:{cor}">{_pct(r_, 0)}</b>')
            st.markdown(h + '</div>', unsafe_allow_html=True)
            st.caption(f"Mediana do setor: {_pct(e['setor'], 0)}. Se quase todas caíram parecido, o motivo é do setor "
                       "(juros, preço de commodity, regulação), não da empresa.")

    # piores pregões
    if e["piores"]:
        h = '<div style="margin-top:10px;font-weight:700">Os piores pregões</div>'
        for p in e["piores"]:
            h += (f'<div class="qdd"><div class="h">{p["dia"]:%d/%m/%Y}: '
                  f'<span style="color:#c23b3b">{_pct(p["queda"], 1)}</span>'
                  + (f' <span class="cr">(Ibovespa {_pct(p["ibov"], 1)})</span>' if pd.notna(p["ibov"]) else "")
                  + '</div>')
            if p.get("suspeito"):
                h += ('<div class="cr">⚠️ Variação do Ibovespa fora do normal neste dia: pode ser falha nos dados '
                      '(um pregão faltando na série).</div>')
            if p["dividendo"]:
                h += f'<div>💵 Data com/ex de dividendo: {_br(p["dividendo"], 1)}% do preço saiu da cotação</div>'
            for d in p["docs"]:
                h += (f'<div>{_chip_tema(d)}{_link_doc(d)} <span class="cr">({d["data"][8:10]}/{d["data"][5:7]})</span>'
                      f'{_resumo_doc(d)}</div>')
            if not p["docs"] and not p["dividendo"]:
                h += ('<div class="cr">Nenhum documento na CVM perto deste dia' +
                      (": o mercado todo caiu junto." if pd.notna(p["ibov"]) and p["ibov"] <= -1.5 else
                       ": procure notícias da imprensa.") + '</div>')
            h += '</div>'
        st.markdown(h, unsafe_allow_html=True)

    st.markdown(_qd_valor(tk, e, l_) + _qd_historia(tk, e), unsafe_allow_html=True)

    # o que conferir
    if e["conferir"]:
        h = '<div style="margin-top:10px;font-weight:700">✔️ O que conferir antes de decidir</div><ol class="qdl" style="padding-left:1.2rem;list-style:decimal">'
        for tipo_, x in e["conferir"]:
            if tipo_ == "doc":
                h += (f'<li>Leia {_link_doc(x)} <span class="cr">({x["data"][8:10]}/{x["data"][5:7]}, '
                      f'{esc(x["tema"].lower())})</span>{_resumo_doc(x)}</li>')
            else:
                h += f'<li>{esc(x)}</li>'
        st.markdown(h + '</ol>', unsafe_allow_html=True)

    # documentos do período
    with st.expander(f"📑 O que a empresa publicou na CVM no período ({len(e['todos_docs'])})"):
        if e["temas"]:
            st.markdown("".join(
                f'<span style="display:inline-block;border-radius:10px;padding:1px 9px;margin:2px 4px 2px 0;'
                f'font-size:.78rem;background:rgba(128,128,128,.14)">{esc(k)} · {n}</span>'
                for k, n in sorted(e["temas"].items(), key=lambda x: -x[1])), unsafe_allow_html=True)
        if e["docs"]:
            st.markdown('<ul class="qdl">' + "".join(
                f'<li><span class="dt">{d["data"][8:10]}/{d["data"][5:7]}/{d["data"][:4]}</span>{_chip_tema(d)}<br>'
                f'{_link_doc(d)}<br><span class="cr">{esc(d["categoria"])}'
                + (f' · {esc(d["tipo"])}' if d["tipo"] and d["tipo"] != d["assunto"] else "") + '</span>'
                + _resumo_doc(d) + '</li>'
                for d in e["docs"]) + '</ul>', unsafe_allow_html=True)
            if len(e["todos_docs"]) > len(e["docs"]):
                st.caption(f"Mostrando os {len(e['docs'])} mais importantes de {len(e['todos_docs'])}.")
        else:
            st.markdown("Nenhum fato relevante, comunicado ou aviso no período.")
        _, ult_ = do.documentos(tk)
        st.caption("Fatos relevantes, comunicados, avisos aos acionistas e resultados entregues à CVM (dados abertos, "
                   "atualizados todo dia de madrugada" + (f"; documentos até {ult_[8:10]}/{ult_[5:7]}" if ult_ else "")
                   + "). O assunto é identificado pelas palavras do título. Toque para abrir o documento na CVM; o "
                   "resumo é tirado do próprio texto do documento.")
    st.markdown(_qd_confianca(tk, e), unsafe_allow_html=True)
    st.caption("A conta separa a queda em partes somadas: o Ibovespa, o quanto o setor caiu além dele e o quanto a "
               "empresa caiu além do setor. Lucros trimestrais dos balanços (ITR) entregues à CVM; dividendos da B3 e "
               "dos balanços. Notícias da imprensa não entram: só o que a empresa informou oficialmente.")


def panorama_quedas():
    """Por que as ações do universo estão caindo: agrupa pelo veredito."""
    from html import escape as esc
    st.subheader("🔍 Por que estão caindo")
    caiu = tab[tab["Da máx. 52s %"] <= -10]["Ticker"].tolist()
    if not caiu:
        st.info("Nenhuma ação está 10% ou mais abaixo da máxima de 52 semanas.")
        return
    grupos_: dict[str, list] = {}
    for t_ in caiu:
        e = _queda(t_)
        if e and e["curto"] != "sem queda relevante":
            grupos_.setdefault(e["curto"], []).append((t_, e))
    ordem = ["parece o Sr. Mercado", "queda do mercado", "mercado, mas números piores", "queda própria, investigue",
             "notícia negativa", "motivo nos números"]
    expl = {"parece o Sr. Mercado": ("🟢", "Caíram com o mercado ou o setor e seguem aprovadas pelos livros"),
            "queda do mercado": ("⚪", "Caíram com o mercado ou o setor, mas não passam nos livros"),
            "mercado, mas números piores": ("🟡", "Caíram com o mercado, mas o lucro piorou"),
            "queda própria, investigue": ("🟡", "Caíram mais que o setor: leia os comunicados"),
            "notícia negativa": ("🔴", "Caíram mais que o setor, com notícia negativa na CVM"),
            "motivo nos números": ("🔴", "Caíram mais que o setor, e o lucro ou os dividendos caíram")}
    h = QD_CSS
    for k in ordem + [k for k in grupos_ if k not in ordem]:
        if k not in grupos_:
            continue
        ic, tx = expl.get(k, ("⚪", k))
        itens = sorted(grupos_[k], key=lambda x: x[1]["acao"])
        h += (f'<div class="qdd"><div class="h">{ic} {esc(tx)} ({len(itens)})</div><div class="cl" style="display:flex;'
              f'flex-wrap:wrap;gap:6px;margin-top:4px">' + "".join(
                  f'<a class="ck" href="{link_acao(t_)}" target="_self">{t_} {_pct(e_["acao"], 0)}</a>'
                  for t_, e_ in itens) + '</div></div>')
    st.markdown(h, unsafe_allow_html=True)
    st.caption(f"Ações 10% ou mais abaixo da máxima de 52 semanas ({len(caiu)}). Toque numa ação para ver o "
               "“Por que caiu?” completo.")


# ---------------- Minha carteira ----------------
CT_CSS = """<style>
.vd{display:inline-block;border-radius:10px;padding:2px 10px;color:#fff;font-size:.74rem;font-weight:700;
margin-left:auto;white-space:nowrap}
.ctl{margin:6px 0 0;padding-left:1.1rem;font-size:.85rem}.ctl li{margin:2px 0}
.ctl.ok li::marker{content:"✓  ";color:#1f8a4c}.ctl.no li::marker{content:"!  ";color:#c23b3b;font-weight:700}
.ctres{font-size:.95rem;font-weight:700}
.ctv{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 10px}
.ctv span{border-radius:12px;padding:3px 10px;font-size:.8rem;font-weight:600;color:#fff}
</style>"""


def _salvar_carteira(cart):
    """Muda a carteira da sessão; o script de sincronizar_carteira a grava no aparelho na mesma execução.
    Se a guardada ainda não chegou ao Python, o script junta as duas em vez de apagar a antiga."""
    st.session_state["cart"] = cart
    st.session_state["ct_mudou"] = st.session_state.get("ct_mudou", 0) + 1


CX_CSS = """<style>
.cxs{display:flex;gap:12px;align-items:center;border:1px solid rgba(128,128,128,.25);border-radius:14px;padding:12px 14px;margin:4px 0 8px}
.cxs .cx-n{flex:0 0 auto;width:62px;height:62px;border-radius:50%;color:#fff;display:flex;flex-direction:column;
align-items:center;justify-content:center;font-weight:800;font-size:1.4rem;line-height:1}
.cxs .cx-n small{font-size:.55rem;font-weight:600;opacity:.9}.cxs .cx-t{font-size:.9rem;line-height:1.4}
.cxi{display:flex;gap:9px;padding:7px 2px;border-top:1px solid rgba(128,128,128,.15);align-items:flex-start}
.cxi b{display:block;font-size:.92rem}.cxi small{display:block;font-size:.82rem;opacity:.8;line-height:1.38}
.cxr{position:relative;height:8px;border-radius:4px;background:rgba(128,128,128,.18);margin:40px 6px 40px}
.cxr .cx-z{position:absolute;top:0;height:8px;border-radius:4px 0 0 4px;background:rgba(31,138,76,.55)}
.cxr .cx-m{position:absolute;top:-4px;width:4px;height:16px;border-radius:2px;transform:translateX(-50%)}
.cxr .cx-l{position:absolute;transform:translateX(-50%);font-size:.68rem;white-space:nowrap;line-height:1.1;text-align:center}
.cxr .cx-up{bottom:13px}.cxr .cx-dn{top:13px}.cxr .cx-dn2{top:40px}.cxr .cx-up2{bottom:40px}
.cxr .cx-c{position:absolute;top:0;height:8px;border-radius:0 4px 4px 0;background:rgba(194,59,59,.6)}
.cxr .cx-m.cx-hj{width:6px;height:20px;top:-6px;box-shadow:0 0 0 2px rgba(255,255,255,.85)}
.cpg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px 10px;margin:10px 0 2px;padding:9px 11px;
border-radius:12px;background:rgba(128,128,128,.07)}
.cpg div{line-height:1.25}.cpg .cr{font-size:.72rem}.cpg b{font-size:1.08rem;display:block;margin:1px 0}
.cpg small{font-size:.72rem;opacity:.7;display:block}
.cxt{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:2px 10px;margin:14px 0 0;
font-size:.78rem}.cxt b{font-size:.84rem}
.cxt i{display:inline-block;width:10px;height:6px;border-radius:2px;margin:0 3px 1px 6px;vertical-align:middle}
.cxe{font-size:.84rem;line-height:1.45;margin:0 0 6px;text-align:left}
.cxa{display:flex;gap:10px;padding:8px 0;border-top:1px solid rgba(128,128,128,.15);font-size:.86rem;align-items:center}
.cxa .cx-d{flex:0 0 52px;text-align:center;border-radius:8px;padding:3px 0;font-weight:700;line-height:1.1}
.cxa .cx-d small{display:block;font-size:.62rem;font-weight:600;opacity:.8}
.cxa .cx-v{margin-left:auto;font-weight:700;white-space:nowrap}
</style>"""


def _regua_carteira(r) -> str:
    """Régua com o preço médio pago, o preço de hoje e o preço máximo de compra dos livros."""
    pm_, hj, lim = r["Preço médio (R$)"], r["Preço (R$)"], r.get("Comprar até (R$)")
    tem_lim = pd.notna(lim) and lim > 0
    vs = [pm_, hj] + ([lim] if tem_lim else [])
    lo, hi = min(vs) * 0.9, max(vs) * 1.1
    if tem_lim:                       # a faixa "caro" (acima do limite) ocupa pelo menos ~1/4 da régua
        hi = max(hi, lim + (lim - lo) / 3)
    pos = lambda v: (v - lo) / (hi - lo) * 100 if hi > lo else 50
    # hoje em cima; pago embaixo; o máximo de compra embaixo, ou em cima, ou numa segunda linha se não couber
    lados = {"hoje": "cx-up", "pago": "cx-dn"}
    if tem_lim:
        if abs(pos(lim) - pos(pm_)) >= 24:
            lados["comprar até"] = "cx-dn"
        elif abs(pos(lim) - pos(hj)) >= 24:
            lados["comprar até"] = "cx-up"
        else:
            lados["comprar até"] = "cx-dn2"
    lados["você pagou"] = lados.pop("pago")
    pts = [("você pagou", pm_, "#6b7280"), ("hoje", hj, "currentColor")] + (
        [("comprar até", lim, "#1f8a4c")] if tem_lim else [])
    sem_pm = not (pd.notna(pm_) and pm_ > 0)
    h = ('<div class="cxt"><b>Preço de 1 ação</b><span>'
         + ('<i style="background:rgba(31,138,76,.55)"></i>promoção<i style="background:rgba(194,59,59,.6)"></i>caro'
            if tem_lim else '' if sem_pm else
            '<i style="background:rgba(194,59,59,.6)"></i>prejuízo<i style="background:rgba(31,138,76,.55)"></i>lucro')
         + '</span></div>')
    h += f'<div class="cxr" style="{"margin-bottom:68px" if lados.get("comprar até") == "cx-dn2" else ""}">'
    if tem_lim:
        h += (f'<div class="cx-z" style="left:0;width:{pos(lim):.1f}%"></div>'
              f'<div class="cx-c" style="left:{pos(lim):.1f}%;right:0"></div>')
    elif not sem_pm:
        # sem preço dos livros: vermelho abaixo do que você pagou (prejuízo), verde acima (lucro)
        h += (f'<div class="cx-c" style="left:0;width:{pos(pm_):.1f}%;border-radius:4px 0 0 4px"></div>'
              f'<div class="cx-z" style="left:{pos(pm_):.1f}%;right:0;border-radius:0 4px 4px 0"></div>')
    for nome_, v, cor_ in pts:
        x = pos(v)
        h += (f'<div class="cx-m{" cx-hj" if nome_ == "hoje" else ""}" style="left:{x:.1f}%;background:{cor_}"></div>'
              f'<div class="cx-l {lados[nome_]}" style="left:{min(max(x, 10), 90):.1f}%;color:{cor_}">{nome_}<br><b>'
              f'R$&nbsp;{_br(v)}</b></div>')
    return h + '</div>'


def _regua_precos(pontos, lim=None) -> str:
    """Régua "Preço de 1 ação": faixa verde até o limite de compra dos livros, vermelha acima dele, e marcas
    (nome, valor, cor). Os rótulos se distribuem em cima e embaixo sem se sobrepor."""
    pontos = [(n_, float(v), c_) for n_, v, c_ in pontos if pd.notna(v) and v > 0]
    tem_lim = lim is not None and pd.notna(lim) and lim > 0
    vs = [v for _, v, _ in pontos] + ([lim] if tem_lim else [])
    if not vs:
        return ""
    lo, hi = min(vs) * 0.9, max(vs) * 1.1
    if tem_lim:
        hi = max(hi, lim + (lim - lo) / 3)
    pos = lambda v: (v - lo) / (hi - lo) * 100 if hi > lo else 50
    filas = {"cx-up": [], "cx-dn": [], "cx-up2": [], "cx-dn2": []}
    lado = {}
    for nome_, v, _ in pontos:                       # na ordem dada: os primeiros ficam mais perto da barra
        x = pos(v)
        for f_ in filas:
            if all(abs(x - x2) >= 24 for x2 in filas[f_]):
                filas[f_].append(x); lado[nome_] = f_; break
        else:
            lado[nome_] = "cx-dn2"
    estilo = (f'margin-top:{66 if filas["cx-up2"] else 40 if filas["cx-up"] else 16}px;'
              f'margin-bottom:{68 if filas["cx-dn2"] else 40 if filas["cx-dn"] else 16}px')
    h = ('<div class="cxt"><b>Preço de 1 ação</b><span>'
         + ('<i style="background:rgba(31,138,76,.55)"></i>promoção<i style="background:rgba(194,59,59,.6)"></i>caro'
            if tem_lim else '') + '</span></div>')
    h += f'<div class="cxr" style="{estilo}">'
    if tem_lim:
        h += (f'<div class="cx-z" style="left:0;width:{pos(lim):.1f}%"></div>'
              f'<div class="cx-c" style="left:{pos(lim):.1f}%;right:0"></div>')
    for nome_, v, cor_ in pontos:
        x = pos(v)
        h += (f'<div class="cx-m{" cx-hj" if nome_ == "hoje" else ""}" style="left:{x:.1f}%;background:{cor_}"></div>'
              f'<div class="cx-l {lado[nome_]}" style="left:{min(max(x, 10), 90):.1f}%;color:{cor_}">{nome_}<br><b>'
              f'R$&nbsp;{_br(v)}</b></div>')
    return h + '</div>'


def _cartao_carteira(r, ofi=None) -> str:
    from html import escape as esc
    tk = r["Ticker"]
    nome_ = nome_empresa(tk)
    # ações fora do universo do menu também abrem a análise (são carregadas só para a janela)
    lk = f'<a class="tk" href="{link_acao(tk)}" target="_self"><b>{esc(tk)} ›</b></a>'
    h = (f'<div class="sm"><div class="smh">{lk}'
         f'<span class="vd" style="background:{ct.COR[r["Veredito"]]}">{esc(r["Veredito"])}</span></div>'
         f'<div class="cr">{esc(nome_ + " · " if nome_ else "")}{esc(str(r["Setor"]))}'
         + (" · ✅ Graham" if r.get("Graham ok") else "") + (" · ✅ Bazin" if r.get("Bazin ok") else "") + '</div>')
    if r["Veredito"] != "Sem dados":
        cor = "#1f8a4c" if r["Resultado (R$)"] >= 0 else "#c23b3b"
        q_, px_, pm_ = r["Quantidade"], r["Preço (R$)"], r["Preço médio (R$)"]
        un_ = "ação" if round(q_, 4) == 1 else "ações"
        sin_ = "+" if r["Resultado (R$)"] >= 0 else "−"
        h += ('<div class="cpg">'
              f'<div><span class="cr">Você tem</span><b>{_br(q_, 0)} {un_}</b>'
              f'<small>{_br(r["Peso %"], 0)}% da carteira</small></div>'
              f'<div><span class="cr">Valem hoje</span><b>R$&nbsp;{_br(r["Valor (R$)"])}</b>'
              f'<small>{_br(q_, 0)} × R$&nbsp;{_br(px_)}</small></div>'
              f'<div><span class="cr">{"Ganho" if sin_ == "+" else "Perda"}</span>'
              f'<b style="color:{cor}">{sin_}R$&nbsp;{_br(abs(r["Resultado (R$)"]))}</b>'
              f'<small style="color:{cor};opacity:1">{_pct(r["Resultado %"], 1)}</small>'
              f'<small>custou R$&nbsp;{_br(r["Custo (R$)"])}</small></div></div>')
        h += _regua_carteira(r)
        lim = r.get("Comprar até (R$)")
        livros_ = " e ".join(n_ for n_, ok_ in (("Graham", r.get("Graham ok")), ("Bazin", r.get("Bazin ok"))) if ok_)
        dpm = (px_ / pm_ - 1) * 100 if pm_ else 0
        pago_ = (f" Você pagou em média R$&nbsp;{_br(pm_)} por ação"
                 + ("; hoje ela vale praticamente o mesmo." if abs(dpm) < 0.5 else
                    f"; hoje ela vale {_br(abs(dpm), 1)}% {'mais' if dpm > 0 else 'menos'}."))
        if pd.notna(lim) and lim > 0:
            dif = (px_ / lim - 1) * 100
            quem_ = f"o maior preço que {livros_} aceita{'m' if ' e ' in livros_ else ''} pagar" if livros_ \
                else "o preço máximo de compra pelos livros"
            if dif <= 0:
                txt_ = (f"A parte <b style='color:#1f8a4c'>verde</b> vai até R$&nbsp;{_br(lim)}, {quem_}. "
                        f"Hoje 1 ação custa R$&nbsp;{_br(px_)}, <b>{abs(dif):.0f}% abaixo</b> desse limite: "
                        "ainda está em promoção, dá para comprar mais.")
            else:
                txt_ = (f"A parte <b style='color:#1f8a4c'>verde</b> vai até R$&nbsp;{_br(lim)}, {quem_}. "
                        f"Hoje 1 ação custa R$&nbsp;{_br(px_)}, <b style='color:#c23b3b'>{dif:.0f}% acima</b>, na "
                        "parte vermelha: está cara, não aumente a posição agora.")
            h += f'<div class="cxe">{txt_}{pago_}</div>'
        else:
            zona_ = ("" if not pm_ else
                     " A parte <b style='color:#c23b3b'>vermelha</b> fica abaixo do que você pagou (prejuízo) e a "
                     "<b style='color:#1f8a4c'>verde</b>, acima (lucro).")
            h += (f'<div class="cxe">Hoje 1 ação custa R$&nbsp;{_br(px_)}.{pago_}{zona_} Os livros não dão um preço '
                  'máximo de compra para esta ação (ela não passa nos critérios de Graham nem de Bazin).</div>')
        dv_ = r["Dividendos/ano (R$)"] or 0
        cel = [("Por ano", f'R$ {_br(dv_, 2 if dv_ < 100 else 0)}'),
               ("Por mês", f'R$ {_br(dv_ / 12, 2 if dv_ / 12 < 100 else 0)}'),
               ("Yield s/ custo", f'{_br(r["Yield s/ custo %"], 1)}%'),
               ("Nota", f'{r["Nota"]:.0f}' if pd.notna(r["Nota"]) else "—")]
        h += ('<div class="cxt" style="margin:10px 0 -2px"><b>Proventos que você recebe</b>'
              '<span class="cr">com a quantidade de hoje</span></div>')
        h += '<div class="smd">' + "".join(f'<div><span class="cr">{a_}</span><br><b>{b_}</b></div>'
                                          for a_, b_ in cel) + '</div>'
    if r["Sinais"]:
        h += '<ul class="ctl no">' + "".join(f"<li>{esc(x)}</li>" for x in r["Sinais"]) + '</ul>'
    if r["A favor"]:
        h += '<ul class="ctl ok">' + "".join(f"<li>{esc(x)}</li>" for x in r["A favor"]) + '</ul>'
    if ofi and r["Veredito"] != "Sem dados":
        h += _quadro_oficial(ofi.get(tk), r["Preço (R$)"], r["Quantidade"])
    return h + '</div>'


def _ct_resumo(pos, ofi_c):
    """Resumo da carteira: destaques (maior ganho, maior perda, maior posição, mais renda), o que fazer agora com
    cada grupo e o que os dados oficiais pedem."""
    from html import escape as esc
    ok = pos[pos["Veredito"] != "Sem dados"]
    if ok.empty:
        return
    lk = lambda t_: f'<a href="{link_acao(t_)}" target="_self">{esc(t_)} ›</a>'
    pod = []
    r = ok.loc[ok["Resultado (R$)"].idxmax()]
    if r["Resultado (R$)"] > 0:
        pod.append(("📈 Maior ganho", r["Ticker"], f'+R$ {_br(r["Resultado (R$)"])} ({_pct(r["Resultado %"], 0)})'))
    r = ok.loc[ok["Resultado (R$)"].idxmin()]
    if r["Resultado (R$)"] < 0:
        pod.append(("📉 Maior perda", r["Ticker"], f'−R$ {_br(abs(r["Resultado (R$)"]))} ({_pct(r["Resultado %"], 0)})'))
    r = ok.loc[ok["Peso %"].idxmax()]
    pod.append(("⚖️ Maior posição", r["Ticker"], f'{_br(r["Peso %"], 0)}% da carteira'))
    if ok["Dividendos/ano (R$)"].fillna(0).max() > 0:
        r = ok.loc[ok["Dividendos/ano (R$)"].fillna(0).idxmax()]
        tot_ = ok["Dividendos/ano (R$)"].fillna(0).sum()
        pod.append(("💵 Mais renda", r["Ticker"], f'R$ {_br(r["Dividendos/ano (R$)"])}/ano '
                                                  f'({_br(r["Dividendos/ano (R$)"] / tot_ * 100, 0)}% da renda)'))
    h = (LL_CSS + '<div class="llx"><div class="hd">📌 Resumo da carteira</div><div class="pd">'
         + "".join(f'<div>{a_}<b>{lk(t_)}</b>{esc(c_)}</div>' for a_, t_, c_ in pod) + '</div>')
    acao = {"Avaliar venda": ("🔴", "Avaliar venda", "confira o motivo no cartão antes de decidir"),
            "Atenção": ("🟠", "Pedem atenção", "nada urgente: acompanhe o próximo balanço"),
            "Pode comprar mais": ("🟢", "Podem receber aporte", "ainda abaixo do preço máximo dos livros"),
            "Manter": ("⚪", "Manter", "sem sinal de compra nem de venda")}
    for v_, (ic_, tit_, dica_) in acao.items():
        tks = list(ok.loc[ok["Veredito"] == v_, "Ticker"])
        if tks:
            h += (f'<div class="r"><span>{ic_}</span><div><b>{tit_} ({len(tks)})</b>: '
                  + ", ".join(lk(t_) for t_ in tks) + f'<br><span style="opacity:.7;font-size:.8rem">{dica_}</span>'
                  '</div></div>')
    luc = [t_ for t_ in ok["Ticker"] if pd.notna(((ofi_c.get(t_) or {}).get("balanco") or {}).get("var_3m", np.nan))
           and ((ofi_c.get(t_) or {}).get("balanco") or {})["var_3m"] <= -20]
    neg = [t_ for t_ in ok["Ticker"] if ((ofi_c.get(t_) or {}).get("docs") or {}).get("alerta")]
    pxd = [t_ for t_ in ok["Ticker"] if ((ofi_c.get(t_) or {}).get("b3") or {}).get("proxima")]
    if luc or neg or pxd:
        h += ('<div class="r"><span>🏛️</span><div><b>Dados oficiais</b><br>'
              + (f'Lucro do trimestre caiu mais de 20%: {", ".join(lk(t_) for t_ in luc)}. ' if luc else '')
              + (f'Comunicado na CVM que pede leitura: {", ".join(lk(t_) for t_ in neg)}. ' if neg else '')
              + (f'Provento anunciado na B3: {", ".join(lk(t_) for t_ in pxd)}.' if pxd else '') + '</div></div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)


RT_CSS = """<style>
.rtb{width:100%;border-collapse:collapse;font-size:.84rem}
.rtb th{font-size:.66rem;font-weight:600;opacity:.65;text-align:right;padding:2px 3px;border:none;
border-bottom:1px solid rgba(128,128,128,.25)}
.rtb th:first-child,.rtb td:first-child{text-align:left}
.rtb td{border:none;border-bottom:1px solid rgba(128,128,128,.15);padding:7px 3px;text-align:right;white-space:nowrap}
.rtb td small{display:block;font-size:.68rem;opacity:.65;color:#6b7280;font-weight:400}
.rtb td.v{font-weight:800}
.rtv{border-radius:12px;padding:10px 13px;margin:4px 0 10px;font-size:.9rem;line-height:1.45;text-align:left}
</style>"""


def _ct_oficial(pos, fund_c, ofi_c, hoje_d):
    """Balanços (CVM), comunicados (CVM) e proventos anunciados (B3) das ações da carteira, pela ótica de dono."""
    from html import escape as esc
    ok = pos[pos["Veredito"] != "Sem dados"]
    if ok.empty or not ofi_c:
        return
    def _lpa(r_):
        v_ = (fund_c.get(r_["Ticker"]) or {}).get("lpa")
        try:
            v_ = float(v_)
        except (TypeError, ValueError):
            return np.nan
        # mesma checagem de Graham: P/L abaixo de 1 é quase sempre erro de unidade do Yahoo
        return v_ if np.isfinite(v_) and not (v_ > 0 and r_["Preço (R$)"] / v_ < 1) else np.nan
    lpa = pd.Series({r_["Ticker"]: _lpa(r_) for _, r_ in ok.iterrows()}, dtype=float)
    itens = [{"t": r["Ticker"], "q": float(r["Quantidade"]), "custo": float(r["Custo (R$)"]),
              "divs": float(r["Dividendos/ano (R$)"] or 0),
              "lpa": float(lpa.get(r["Ticker"])) if pd.notna(lpa.get(r["Ticker"])) else None}
             for _, r in ok.iterrows()]
    cv = of.da_carteira(itens, ofi_c)
    st.subheader("🏛️ Balanços e comunicados (CVM e B3)")
    st.caption("Graham lembra que você é **sócio** das empresas: o que importa é o lucro delas, não o vaivém da "
               "cotação. Aqui estão o último balanço entregue à CVM, os comunicados oficiais e os proventos já "
               "anunciados na B3 de cada ação sua.")
    # veredito da temporada
    if cv["com_balanco"]:
        n = cv["com_balanco"]
        bom_ = cv["subiu"] >= n / 2 and not cv["prejuizo"]
        cor = "#1f8a4c" if bom_ else "#d07a00"
        txt = (f'<b>Balanços {esc(cv["trimestre"] or "")}:</b> {cv["subiu"]} de {n} '
               f'empresa{"s" if n > 1 else ""} lucraram mais que no mesmo trimestre do ano anterior'
               + (f', {cv["caiu"]} lucraram menos' if cv["caiu"] else "")
               + (f' e <b style="color:#c23b3b">{cv["prejuizo"]} teve{"" if cv["prejuizo"] == 1 else "ram"} '
                  'prejuízo</b>' if cv["prejuizo"] else "") + '. ')
        if cv["alertas"]:
            txt += (f'<b style="color:#c23b3b">Documento negativo na CVM</b> nos últimos 30 dias em '
                    f'{esc(", ".join(cv["alertas"]))}: leia antes de decidir.')
        else:
            txt += 'Nenhum documento negativo na CVM nos últimos 30 dias.'
        st.markdown(RT_CSS + f'<div class="rtv" style="background:{cor}14;border-left:4px solid {cor}">{txt}</div>',
                    unsafe_allow_html=True)
    # o lucro que é seu
    if cv["lucro_seu"]:
        ls, rv = cv["lucro_seu"], cv["reinvestido"]
        cartoes([("Lucro que é seu", f"{'−' if ls < 0 else ''}R$ {_br(abs(ls), 0)}", "por ano, pelo LPA de 12 meses",
                  "verde" if ls > 0 else "vermelho"),
                 ("Vira dividendo", f"R$ {_br(cv['dividendos'], 0)}",
                  f"{_br(cv['dividendos'] / ls * 100, 0)}% do lucro" if ls > 0 else "do lucro", None),
                 ("Fica na empresa", f"{'−' if rv < 0 else ''}R$ {_br(abs(rv), 0)}", "reinvestido para crescer",
                  None),
                 ("Lucro sobre o custo", f"{_br(cv['lucro_custo'], 1)}%",
                  "Graham: acima de 6,7% (P/L 15)", "verde" if cv["lucro_custo"] >= 100 / 15 else None)])
    # tabela por ação
    lin = sorted(cv["linhas"], key=lambda l: -(l["lucro_seu"] if pd.notna(l["lucro_seu"]) else -1e18))
    h = ('<table class="rtb"><tr><th>Ação</th><th>Balanço<br>(tri × ano ant.)</th><th>Lucro seu<br>/ano</th>'
         '<th>CVM<br>30 dias</th><th>B3: próx.<br>data com</th></tr>')
    for l_ in lin:
        b, d, px = l_["balanco"], l_["docs"] or {}, l_["proxima"]
        if b and b["prejuizo"]:
            bal = f'<b style="color:#c23b3b">prejuízo</b><small>{esc(b["trimestre"])}</small>'
        elif b and pd.notna(b["var_3m"]):
            bal = (f'<b style="color:{qd.COR_TOM[b["tom"]]}">{_pct(b["var_3m"], 0)}</b>'
                   f'<small>{esc(b["trimestre"])}</small>')
        else:
            bal = "—"
        ls_ = l_["lucro_seu"]
        lucro_ = (f'R$&nbsp;{_br(ls_, 0)}<small>{_br(l_["lucro_custo"], 1)}% do custo</small>' if pd.notna(ls_)
                  else "—")
        if d.get("n"):
            cor = qd.COR_TOM["ruim"] if d["ruins"] else qd.COR_TOM["atencao"] if d["atencao"] else qd.COR_TOM["neutro"]
            doc_ = (f'<b style="color:{cor}">{d["n"]}</b><small>'
                    + (f'{d["ruins"]} negativo{"s" if d["ruins"] > 1 else ""}' if d["ruins"] else
                       f'{d["atencao"]} p/ ler' if d["atencao"] else "rotina") + '</small>')
        else:
            doc_ = '<span style="opacity:.5">0</span>'
        b3_ = (f'{_DM(px["data_com"])}<small>R$&nbsp;{_br(l_["voce_recebe"])}</small>' if px
               else '<span style="opacity:.5">—</span>')
        h += (f'<tr><td><a class="tk" href="{link_acao(l_["t"])}" target="_self"><b>{esc(l_["t"])} ›</b></a></td>'
              f'<td>{bal}</td><td>{lucro_}</td><td>{doc_}</td><td>{b3_}</td></tr>')
    st.markdown(h + '</table>', unsafe_allow_html=True)
    st.caption("**Balanço:** lucro do último trimestre entregue à CVM contra o mesmo trimestre do ano anterior. "
               "**Lucro seu:** sua quantidade × lucro por ação dos últimos 12 meses, ou seja, a parte do lucro da "
               "empresa que pertence a você como sócio, e quanto isso rende sobre o que você "
               "pagou. **CVM 30 dias:** fatos relevantes, comunicados e avisos, sem os rotineiros. **B3:** próxima "
               "data com anunciada e quanto você recebe com a quantidade de hoje.")
    _novidades_oficiais(ofi_c, hoje_d, titulo="📰 Novidades oficiais das suas ações", de_quem="da sua carteira",
                        dias=30, key="ct_of_so_imp")


def _ct_datas(cart, aberto):
    """Editor só das datas de compra."""
    with st.expander("📆 Datas das compras", expanded=aberto):
        st.caption("Para quem comprou em várias vezes, use uma data no meio do caminho (o app guarda a data média, "
                   "pesada pelo valor de cada compra). Quem importa da B3 com o extrato de Negociação já recebe as "
                   "datas certas.")
        df_ = pd.DataFrame({"Ticker": [c["t"] for c in cart],
                            "Comprou em": [pd.Timestamp(c["d"]).date() if c.get("d") else None for c in cart]})
        ed = st.data_editor(df_, hide_index=True, width="stretch", key="ct_datas_ed", disabled=["Ticker"],
                            column_config={"Comprou em": st.column_config.DateColumn(
                                "Comprou em", format="DD/MM/YYYY", max_value=pd.Timestamp.today().date())})
        if st.button("Salvar datas", type="primary", key="ct_datas_ok"):
            dd = {r["Ticker"]: ct.data_iso(r["Comprou em"]) for _, r in ed.iterrows()}
            _salvar_carteira([{**c, "d": dd.get(c["t"], c.get("d"))} for c in cart])
            st.toast("Datas salvas.")
            st.rerun()


CDX_CSS = """<style>
.cdx{border-radius:20px;padding:14px 14px 12px;margin:6px 0 10px;text-align:left;box-shadow:0 3px 14px rgba(0,0,0,.05)}
.cdx .hd{display:flex;align-items:center;gap:12px}
.cdx .hd .ic{width:46px;height:46px;flex:none;border-radius:14px;display:flex;align-items:center;justify-content:center;
font-size:1.45rem}
.cdx .hd small{display:block;font-size:.68rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.6}
.cdx .hd b{display:block;font-size:1.15rem;line-height:1.25}
.cdx .tx{font-size:.86rem;line-height:1.5;opacity:.85;margin-top:9px}
.cdx .ini{font-size:.74rem;font-weight:700;opacity:.65;margin-top:11px}
.cdx .k2{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;margin-top:6px}
.cdx .k2>div{border-radius:15px;padding:10px 10px;background:rgba(255,255,255,.78);border:1px solid rgba(128,128,128,.12);
min-width:0}
.cdx .k2 small{display:flex;align-items:center;gap:5px;font-size:.72rem;font-weight:700;opacity:.7}
.cdx .k2 small i{width:9px;height:9px;border-radius:3px;flex:none}
.cdx .k2 b{display:block;font-size:1.32rem;line-height:1.2;margin-top:3px;white-space:nowrap}
.cdx .k2 span{display:block;font-size:.72rem;opacity:.72;margin-top:2px;line-height:1.35}
.cdx .st{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:.68rem;font-weight:800;
letter-spacing:.07em;text-transform:uppercase;opacity:.65;margin:15px 0 6px}
.cdx .st em{font-style:normal;letter-spacing:0;text-transform:none;font-weight:700}
.cdx .pr{border-radius:15px;background:rgba(255,255,255,.78);border:1px solid rgba(128,128,128,.12);padding:2px 12px}
.cdx .rw{display:grid;grid-template-columns:4.1rem minmax(0,1fr) 5.4rem;gap:4px 9px;align-items:center;padding:9px 0;
border-bottom:1px solid rgba(128,128,128,.1)}
.cdx .rw:last-child{border-bottom:none}
.cdx .rw .lb{font-size:.8rem;font-weight:800;line-height:1.2}
.cdx .rw .lb small{display:block;font-size:.64rem;font-weight:600;opacity:.6}
.cdx .rw .bs{display:grid;gap:5px;min-width:0}
.cdx .rw .b{display:grid;grid-template-columns:minmax(0,1fr) 3.3rem;gap:6px;align-items:center;font-size:.74rem}
.cdx .rw .b .tr{position:relative;height:9px;border-radius:99px;background:rgba(128,128,128,.1)}
.cdx .rw .b .tr i{position:absolute;top:0;bottom:0;border-radius:99px}
.cdx .rw .b .tr u{position:absolute;top:-3px;bottom:-3px;width:1.5px;background:rgba(0,0,0,.3)}
.cdx .rw .b span{text-align:right;font-weight:800}
.cdx .rw .vds{display:grid;gap:4px;justify-items:end}
.cdx .rw .vd{font-size:.66rem;font-weight:800;border-radius:999px;padding:2px 7px;white-space:nowrap}
.cdx .lg{display:flex;flex-wrap:wrap;gap:12px;font-size:.7rem;opacity:.75;margin-top:7px}
.cdx .lg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:4px;vertical-align:-1px}
</style>"""


def _ct_vs_cdi(cart, tab_c, dados_c, fund_c):
    """Valorização das ações de hoje (mesmas quantidades, com proventos pela data com) contra o CDI e o Ibovespa em
    1, 3, 6 e 12 meses e no ano, com o gráfico do período escolhido."""
    qtd: dict[str, float] = {}
    for c in cart:
        qtd[c["t"]] = qtd.get(c["t"], 0.0) + float(c.get("q") or 0)
    preco_hoje = tab_c.set_index("Ticker")["Preço (R$)"].to_dict()
    px, fora = {}, []
    for t, q in qtd.items():
        df_ = dados_c.get(t)
        p_ = preco_hoje.get(t)
        if q <= 0 or df_ is None or "Close" not in df_ or p_ is None or not np.isfinite(p_) or p_ <= 0:
            fora.append(t)
            continue
        s_ = df_["Close"].dropna()
        if getattr(s_.index, "tz", None) is not None:
            s_.index = s_.index.tz_localize(None)
        s_.index = pd.DatetimeIndex(s_.index).normalize()
        s_ = s_[~s_.index.duplicated(keep="last")]
        if len(s_) < 20:
            fora.append(t)
            continue
        px[t] = s_
    if not px:
        return
    hoje_ = pd.Timestamp.now(tz="America/Sao_Paulo").tz_localize(None).normalize()
    P = pd.DataFrame(px).sort_index()
    P = P[P.index <= hoje_].ffill()
    if len(P) < 20:
        return
    for t in P.columns:                                  # último ponto = preço de hoje do app (igual ao resto da aba)
        P.loc[P.index[-1], t] = preco_hoje[t]
    Q = pd.Series({t: qtd[t] for t in P.columns})
    D = pd.DataFrame(0.0, index=P.index, columns=P.columns)   # proventos por ação na data com
    for t in P.columns:
        for dc, v in (fund_c.get(t, {}) or {}).get("div_datas") or []:
            try:
                ts = pd.Timestamp(str(dc)[:10]).normalize()
                k = P.index.searchsorted(ts)
                if k < len(P.index) and ts >= P.index[0]:
                    D.iloc[k, D.columns.get_loc(t)] += float(v)
            except (ValueError, TypeError):
                continue
    cdi_, fonte = cdi_diario((P.index[0] - pd.Timedelta(days=10)).date().isoformat())
    if cdi_ is None:
        cdi_, fonte = (rb.cdi_fixo(taxa_rf, (P.index[0] - pd.Timedelta(days=10)).date(), hoje_.date()),
                       f"taxa fixa de {_br(taxa_rf, 2)}% ao ano (o Banco Central não respondeu)")
    idx_ = rb.indice(cdi_)
    C = idx_.reindex(idx_.index.union(P.index)).ffill().reindex(P.index)
    try:                                 # Ibovespa: índice de retorno total (já reinveste os dividendos)
        ib_ = ibov_longo()
        I = ib_.reindex(ib_.index.union(P.index)).ffill().reindex(P.index) if ib_ is not None and len(ib_) else None
    except Exception:
        I = None
    fim = P.index[-1]

    def janela(ini):
        """Curvas (carteira e CDI, em %) desde o fechamento de ini, só com as ações que já tinham preço."""
        ok_ = [t for t in P.columns if pd.notna(P.loc[ini, t])]
        if not ok_ or pd.isna(C.loc[ini]):
            return None
        v0 = float((P.loc[ini, ok_] * Q[ok_]).sum())
        pp = P.loc[ini:, ok_]
        prov = (D.loc[ini:, ok_].cumsum() * Q[ok_]).sum(axis=1)
        cart_ = ((pp * Q[ok_]).sum(axis=1) + prov) / v0 * 100 - 100
        cdi_c = C.loc[ini:] / C.loc[ini] * 100 - 100
        ib_c = (I.loc[ini:] / I.loc[ini] * 100 - 100) if I is not None and pd.notna(I.loc[ini]) else None
        return {"ini": ini, "v0": v0, "cart": cart_, "cdi": cdi_c, "ib": ib_c, "prov": float(prov.iloc[-1]),
                "n": len(ok_), "fora": [t for t in P.columns if t not in ok_]}

    alvos = [("1 mês", fim - pd.DateOffset(months=1)), ("3 meses", fim - pd.DateOffset(months=3)),
             ("6 meses", fim - pd.DateOffset(months=6)), ("12 meses", fim - pd.DateOffset(months=12)),
             (f"No ano", pd.Timestamp(fim.year - 1, 12, 31))]
    jan = {}
    for nome_, alvo in alvos:
        antes = P.index[P.index <= alvo]
        if len(antes) and (alvo - antes[-1]).days <= 7:
            j_ = janela(antes[-1])
            if j_ is not None and len(j_["cart"]) > 1:
                jan[nome_] = j_
    if not jan:
        return
    ref = "12 meses" if "12 meses" in jan else list(jan)[-1]
    J = jan[ref]
    r_c, r_i = float(J["cart"].iloc[-1]), float(J["cdi"].iloc[-1])
    r_b = float(J["ib"].iloc[-1]) if J["ib"] is not None and pd.notna(J["ib"].iloc[-1]) else np.nan
    venceu = r_c >= r_i
    v_ib = pd.notna(r_b) and r_c >= r_b
    if pd.isna(r_b):
        cor = "#1f8a4c" if venceu else "#c23b3b"
        titulo = f"Venceu o CDI em {ref}" if venceu else f"Perdeu para o CDI em {ref}"
    else:
        cor = "#1f8a4c" if venceu and v_ib else "#c23b3b" if not venceu and not v_ib else "#b7791f"
        titulo = {(True, True): f"Venceu o CDI e o Ibovespa em {ref}",
                  (True, False): f"Venceu o CDI, mas não o Ibovespa, em {ref}",
                  (False, True): f"Venceu o Ibovespa, mas não o CDI, em {ref}",
                  (False, False): f"Perdeu para o CDI e o Ibovespa em {ref}"}[(venceu, v_ib)]
    pct_cdi = r_c / r_i * 100 if r_i > 0 else np.nan
    v0, v_c, v_i = J["v0"], J["v0"] * (1 + r_c / 100), J["v0"] * (1 + r_i / 100)
    v_b = J["v0"] * (1 + r_b / 100) if pd.notna(r_b) else np.nan
    rs = lambda x: f"R$&nbsp;{_br(x, 0)}"
    frase = (f"Com as ações e quantidades de hoje, a carteira {'valorizou' if r_c >= 0 else 'caiu'} "
             f"<b>{_pct(r_c, 1)}</b> em {ref}"
             + (f" (com {rs(J['prov'])} de proventos)" if J["prov"] > 0.5 else "")
             + f", contra <b>{_pct(r_i, 1)}</b> do CDI"
             + (f" e <b>{_pct(r_b, 1)}</b> do Ibovespa" if pd.notna(r_b) else "") + "."
             + (f" Rendeu <b>{_br(pct_cdi, 0)}% do CDI</b>." if pd.notna(pct_cdi) and r_c > 0 else ""))
    # barras por período (escala com o zero no lugar certo, para valores negativos)
    fim_ib = lambda j_: float(j_["ib"].iloc[-1]) if j_["ib"] is not None and pd.notna(j_["ib"].iloc[-1]) else np.nan
    vals = [v for j_ in jan.values() for v in (float(j_["cart"].iloc[-1]), float(j_["cdi"].iloc[-1]), fim_ib(j_))
            if pd.notna(v)]
    lo, hi = min(0.0, min(vals)), max(0.0, max(vals))
    esc_ = (hi - lo) or 1.0
    z = (0 - lo) / esc_ * 100

    def barra(v, c_):
        a_, b_ = sorted([z, (v - lo) / esc_ * 100])
        return (f'<div class="b"><div class="tr"><i style="left:{a_:.1f}%;width:{max(b_ - a_, 1.2):.1f}%;'
                f'background:{c_}"></i>' + (f'<u style="left:{z:.1f}%"></u>' if lo < 0 else "") + '</div>'
                f'<span style="color:{c_}">{_pct(v, 1)}</span></div>')
    def selo(nome_, d_):
        c_ = "#1f8a4c" if d_ >= 0 else "#c23b3b"
        return (f'<span class="vd" style="background:{_rgba_hex(c_, .12)};color:{c_}">{"✓" if d_ >= 0 else "✕"} '
                f'{nome_} {"+" if d_ >= 0 else "−"}{_br(abs(d_), 1)}</span>')
    linhas, ganhou, ganhou_ib, n_ib = "", 0, 0, 0
    for nome_, j_ in jan.items():
        c1, c2, c3 = float(j_["cart"].iloc[-1]), float(j_["cdi"].iloc[-1]), fim_ib(j_)
        ok_ = c1 >= c2
        ganhou += ok_
        if pd.notna(c3):
            n_ib += 1
            ganhou_ib += c1 >= c3
        cc = "#1f8a4c" if ok_ else "#c23b3b"
        linhas += (f'<div class="rw"><span class="lb">{nome_}<small>desde {j_["ini"]:%d/%m/%y}</small></span>'
                   f'<div class="bs">{barra(c1, cc)}{barra(c2, "#8a8f98")}'
                   + (barra(c3, "#3b6fd6") if pd.notna(c3) else "") + '</div>'
                   f'<div class="vds">{selo("CDI", c1 - c2)}' + (selo("Ibov.", c1 - c3) if pd.notna(c3) else "")
                   + '</div></div>')
    h = (CDX_CSS + f'<div class="cdx" style="background:linear-gradient(165deg,{_rgba_hex(cor, .12)} 0%,'
         f'{_rgba_hex(cor, .02)} 60%);border:1px solid {_rgba_hex(cor, .28)}">'
         f'<div class="hd"><span class="ic" style="background:{_rgba_hex(cor, .15)}">{"🏆" if cor == "#1f8a4c" else "⚖️" if cor == "#b7791f" else "📉"}</span>'
         f'<div><small>Sua carteira × CDI{" × Ibovespa" if pd.notna(r_b) else ""}</small><b style="color:{cor}">{titulo}</b></div></div>'
         f'<div class="tx">{frase}</div>'
         f'<div class="ini">{rs(v0)} aplicados em {J["ini"]:%d/%m/%y} viraram:</div><div class="k2">'
         f'<div><small><i style="background:{"#1f8a4c" if venceu else "#c23b3b"}"></i>Carteira</small>'
         f'<b style="color:{"#1f8a4c" if r_c >= 0 else "#c23b3b"}">{_pct(r_c, 1)}</b><span>{rs(v_c)}</span></div>'
         f'<div><small><i style="background:#8a8f98"></i>CDI</small><b style="color:#6b7280">{_pct(r_i, 1)}</b>'
         f'<span>{rs(v_i)}</span></div>'
         + (f'<div><small><i style="background:#3b6fd6"></i>Ibovespa</small><b style="color:#3b6fd6">{_pct(r_b, 1)}</b>'
            f'<span>{rs(v_b)}</span></div>' if pd.notna(r_b) else "") + '</div>'
         f'<div class="st"><span>Em cada período</span><em>venceu o CDI em '
         f'<b style="color:{"#1f8a4c" if ganhou * 2 >= len(jan) else "#c23b3b"}">{ganhou} de {len(jan)}</b>'
         + (f' · o Ibovespa em <b style="color:{"#1f8a4c" if ganhou_ib * 2 >= n_ib else "#c23b3b"}">'
            f'{ganhou_ib} de {n_ib}</b>' if n_ib else "") + f'</em></div><div class="pr">{linhas}</div>'
         f'<div class="lg"><span><i style="background:#1f8a4c"></i>carteira acima do CDI</span>'
         f'<span><i style="background:#c23b3b"></i>abaixo</span><span><i style="background:#8a8f98"></i>CDI</span>'
         + ('<span><i style="background:#3b6fd6"></i>Ibovespa</span>' if n_ib else "")
         + '<span>selos: diferença da carteira, em pontos</span></div>'
         '</div>')
    st.markdown(h, unsafe_allow_html=True)

    # gráfico do período escolhido
    ops_ = list(jan)
    curto_ = {"1 mês": "1M", "3 meses": "3M", "6 meses": "6M", "12 meses": "12M", "No ano": "No ano"}
    per_ = st.segmented_control("Período do gráfico", ops_, default=ref, key="ct_cdi_per", format_func=curto_.get,
                                label_visibility="collapsed") or ref
    G = jan[per_]
    c1, c2 = float(G["cart"].iloc[-1]), float(G["cdi"].iloc[-1])
    cc = "#1f8a4c" if c1 >= c2 else "#c23b3b"
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=G["cdi"].index, y=G["cdi"].values, name=f"CDI {_pct(c2, 1)}", mode="lines",
                             line=dict(color="#8a8f98", width=2, dash="dot"), legendrank=2,
                             hovertemplate="CDI: %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=G["cart"].index, y=G["cart"].values, name=f"Sua carteira {_pct(c1, 1)}", mode="lines",
                             line=dict(color=cc, width=3), fill="tonexty", fillcolor=_rgba_hex(cc, .12),
                             legendrank=1, hovertemplate="Carteira: %{y:.1f}%<extra></extra>"))
    if G["ib"] is not None and G["ib"].notna().any():
        fig.add_trace(go.Scatter(x=G["ib"].index, y=G["ib"].values, name=f"Ibovespa {_pct(float(G['ib'].iloc[-1]), 1)}",
                                 mode="lines", line=dict(color="#3b6fd6", width=2), legendrank=3,
                                 hovertemplate="Ibovespa: %{y:.1f}%<extra></extra>"))
    fig.add_hline(y=0, line_color="rgba(128,128,128,.35)", line_width=1)
    fig.update_layout(title=f"Valorização acumulada em {per_.lower()}", margin=dict(l=10, r=10, t=40, b=10),
                      yaxis_ticksuffix="%", hovermode="x unified",
                      legend=dict(orientation="h", y=-0.2, x=0, traceorder="normal"))
    fig.update_xaxes(tickformat="%d/%m" if per_ in ("1 mês", "3 meses") else "%m/%y", nticks=6)
    mostrar(fig, 360, 330, leg_y=-0.22)
    notas_ = ["Mostra como as ações que você tem hoje se saíram em cada período, como se já estivessem na carteira "
              "no começo dele: mesmas quantidades, preço mais proventos pela data com, sem reinvestir. Para o "
              "resultado desde as suas compras, veja **Rentabilidade × CDI × Ibovespa**, mais abaixo.",
              f"Fonte do CDI: {fonte}. Ibovespa: índice de retorno total da B3 (já reinveste os dividendos), "
              "pelo Yahoo. Valores brutos, sem imposto de renda."]
    fora_ = sorted(set(fora) | set(jan[ref]["fora"]))
    if fora_:
        notas_.append(f"Sem histórico de preço no período (fora da conta): {', '.join(fora_)}.")
    st.caption(" ".join(notas_))


def _ct_rentab(cart, tab_c, dados_c, fund_c):
    """Rentabilidade da carteira contra o CDI e o Ibovespa, com o mesmo dinheiro nas mesmas datas."""
    from html import escape as esc
    st.subheader("📈 Rentabilidade × CDI × Ibovespa")
    com_data = [c for c in cart if c.get("d")]
    if not com_data:
        st.info("Informe **quando comprou** cada ação para ver quanto a carteira rendeu contra o CDI e o Ibovespa, "
                "com o mesmo dinheiro aplicado nas mesmas datas.")
        _ct_datas(cart, True)
        return
    hoje_ = pd.Timestamp.today().normalize()
    inicio = min(pd.Timestamp(c["d"]) for c in com_data)
    cdi_, fonte = cdi_diario((inicio - pd.Timedelta(days=10)).date().isoformat())
    if cdi_ is None:
        cdi_, fonte = rb.cdi_fixo(taxa_rf, (inicio - pd.Timedelta(days=10)).date(), hoje_.date()), \
            f"taxa fixa de {_br(taxa_rf, 2)}% ao ano (o Banco Central não respondeu)"
    idx_ = rb.indice(cdi_)
    precos_ = tab_c.set_index("Ticker")["Preço (R$)"].to_dict()
    closes = {}
    for c in com_data:
        df_ = dados_c.get(c["t"])
        if df_ is not None and "Close" in df_:
            s_ = df_["Close"].dropna()
            if getattr(s_.index, "tz", None) is not None:
                s_.index = s_.index.tz_localize(None)
            s_.index = pd.DatetimeIndex(s_.index).normalize()
            closes[c["t"]] = s_
    divs_ = {c["t"]: (fund_c.get(c["t"], {}) or {}).get("div_datas") or [] for c in com_data}
    r = rb.calcular(cart, precos_, closes, divs_, idx_, ibov_longo(), hoje_)
    t_ = r["tot"]
    if r["pos"].empty:
        st.info("Sem cotação de hoje para as ações com data de compra.")
        _ct_datas(cart, True)
        return
    venceu = t_["ganho"] >= t_["cdi_r"] - t_["investido"]
    dif = t_["total"] - t_["cdi_r"]
    cor = "31,138,76" if venceu else "194,59,59"
    per = (f"desde {t_['inicio']:%d/%m/%Y}" if len(r["pos"]) == 1 else
           f"desde as datas de compra (a primeira em {t_['inicio']:%d/%m/%Y})")
    st.markdown(RT_CSS + f'<div class="rtv" style="background:rgba({cor},.08);border:1px solid rgba({cor},.35)">'
                + (f'✅ <b>Sua carteira está vencendo o CDI</b>: rendeu R$&nbsp;{_br(abs(dif), 0)} a mais do que o mesmo '
                   f'dinheiro teria rendido no CDI, {per}.' if venceu else
                   f'🔻 <b>Sua carteira está perdendo para o CDI</b>: rendeu R$&nbsp;{_br(abs(dif), 0)} a menos do que o '
                   f'mesmo dinheiro teria rendido no CDI, {per}.')
                + (" Em menos de um ano isso diz pouco: Graham julgava uma carteira em vários anos, nunca em meses."
                   if t_["idade_dias"] < 365 else "") + '</div>', unsafe_allow_html=True)
    pct_cdi = t_["pct_cdi"]
    cartoes([("Sua carteira", _pct(t_["pct"], 1), f"R$ {_br(t_['ganho'], 0)}, com R$ {_br(t_['proventos'], 0)} "
                                                 "de proventos", "verde" if t_["ganho"] >= 0 else "vermelho"),
             ("CDI no mesmo período", _pct(t_["cdi_pct"], 1), f"R$ {_br(t_['cdi_r'] - t_['investido'], 0)}", None),
             ("Ibovespa no mesmo período", _pct(t_["ib_pct"], 1) if pd.notna(t_["ib_pct"]) else "—",
              f"R$ {_br(t_['ib_r'] - t_['investido'], 0)}" if pd.notna(t_["ib_r"]) else "sem histórico", None),
             ("% do CDI", f"{_br(pct_cdi, 0)}%" if pd.notna(pct_cdi) else "—",
              "acima de 100% = venceu o CDI", "verde" if pd.notna(pct_cdi) and pct_cdi >= 100 else "vermelho"),
             ("Ao ano", _pct(t_["tir"], 1) if pd.notna(t_["tir"]) else "—",
              f"CDI {_pct(t_['tir_cdi'], 1)} ao ano" if pd.notna(t_["tir_cdi"]) else "aparece com 1 ano de carteira",
              None)])
    se = r["serie"]
    if len(se) > 5 and se["Sua carteira"].notna().any():
        fig = go.Figure()
        cores = {"Sua carteira": "#1f8a4c", "CDI": "#8a8f98", "Ibovespa": "#3b6fd6", "Investido": "#c9ced6"}
        for col in se.columns:
            fig.add_trace(go.Scatter(
                x=se.index, y=se[col], name=col, mode="lines",
                line=dict(color=cores[col], width=3 if col == "Sua carteira" else 1.8,
                          dash="dot" if col == "Investido" else None, shape="hv" if col == "Investido" else None),
                hovertemplate=f"{col}: R$ %{{y:,.0f}}<extra></extra>"))
        fig.update_layout(title="Quanto o seu dinheiro valeria em cada opção", margin=dict(l=10, r=10, t=40, b=10),
                          yaxis_tickprefix="R$ ", legend=dict(orientation="h", y=-0.15), hovermode="x unified",
                          separators=",.")
        fig.update_xaxes(tickformat="%m/%y")
        mostrar(fig, 380, 330)
        st.caption("Cada compra entra na sua data nas três opções. **Sua carteira** soma o preço e os proventos "
                   "(sem reinvestir); **CDI** e **Ibovespa** mostram o que o mesmo valor teria virado.")
    h = '<table class="rtb"><tr><th>Ação</th><th>Sua ação</th><th>CDI</th><th>Ibov.</th></tr>'
    for _, p_ in r["pos"].sort_values("Ação %", ascending=False).iterrows():
        cor_ = "#1f8a4c" if p_["Ação %"] >= p_["CDI %"] else "#c23b3b"
        h += (f'<tr><td><a class="tk" href="{link_acao(p_["Ticker"])}" target="_self"><b>{esc(p_["Ticker"])} ›</b></a>'
              f'<small>desde {p_["Desde"]:%m/%Y}</small></td>'
              f'<td class="v" style="color:{cor_}">{_pct(p_["Ação %"], 1)}<small>proventos R$ {_br(p_["Proventos"], 0)}'
              f'</small></td><td>{_pct(p_["CDI %"], 1)}</td>'
              f'<td>{_pct(p_["Ibovespa %"], 1) if pd.notna(p_["Ibovespa %"]) else "—"}</td></tr>')
    st.markdown(RT_CSS + h + '</table>', unsafe_allow_html=True)
    notas_ = [f"Fonte do CDI: {fonte}.", "Valores brutos: sem imposto de renda, taxas nem reinvestimento dos "
              "proventos (o JCP tem 15% retido na fonte).", "Considera só as ações que você tem hoje, com a data média "
              "das compras; vendas antigas não entram."]
    if r["sem_data"]:
        notas_.append(f"Sem data de compra (fora da conta): {', '.join(r['sem_data'])}.")
    if r.get("sem_hist"):
        notas_.append(f"Sem histórico de preço desde a compra (fora do gráfico): {', '.join(r['sem_hist'])}.")
    st.caption(" ".join(notas_))
    _ct_datas(cart, bool(r["sem_data"]))



def _ct_form(cart):
    opcoes = sorted({t for v in a.SETORES.values() for t in v} | {t for d in a.BESST.values() for t in d["tickers"]})
    with st.form("ct_add", clear_on_submit=True):
        c1, c2, c3 = st.columns([1.2, 1, 1])
        tk = c1.selectbox("Ação", opcoes, index=None, placeholder="Escolha ou digite", accept_new_options=True)
        q = c2.number_input("Quantidade", min_value=0, step=1, value=None, placeholder="ex.: 100")
        pm_ = c3.number_input("Preço pago (R$)", min_value=0.0, step=0.01, format="%.2f", value=None,
                              placeholder="ex.: 14,50")
        dt_ = st.date_input("Data da compra", value="today", max_value="today", format="DD/MM/YYYY",
                            help="Usada para comparar o seu resultado com o CDI e o Ibovespa no mesmo período.")
        enviar = st.form_submit_button("Adicionar à carteira", type="primary", width="stretch")
    st.caption("Comprou mais de uma vez? Adicione cada compra: o app soma as quantidades e calcula o preço médio.")
    if enviar:
        tk_ = ct.normalizar(tk or "")
        if not ct.ticker_valido(tk_):
            st.error("Escolha uma ação válida (ex.: BBAS3, TAEE11).")
        elif not q or not pm_:
            st.error("Informe a quantidade e o preço pago.")
        else:
            _salvar_carteira(ct.juntar(cart, tk_, float(q), float(pm_), ct.data_iso(dt_)))
            st.toast(f"{tk_} adicionada à carteira.")
            st.rerun()



def _ct_importar_b3(cart):
    """Importa os extratos (Excel) que a Área do Investidor da B3 exporta: posição, negociação ou movimentação."""
    st.markdown(
        "A B3 não oferece conexão direta para apps pessoais: a API da Área do Investidor só é liberada para "
        "instituições credenciadas. Mas ela deixa **baixar seus extratos em Excel**, e o app lê esses arquivos:\n"
        "1. Entre em **investidor.b3.com.br** (ou no app **B3 Investidor**) com sua conta gov.br.\n"
        "2. Vá em **Extratos** e baixe em Excel:\n"
        "   - **Posição**: as ações e quantidades que você tem hoje;\n"
        "   - **Negociação** (ou **Movimentação**), com o período mais longo possível: as compras e vendas, de "
        "onde sai o **preço médio**.\n"
        "3. Envie os dois arquivos aqui (no iPhone, ficam em Arquivos › Downloads).\n\n"
        "Você revisa tudo antes de gravar. O arquivo é lido só nesta sessão e não é guardado em lugar nenhum.")
    arqs = st.file_uploader("Extratos da B3 (Excel ou CSV)", type=["xlsx", "xls", "csv"], accept_multiple_files=True,
                            key="ct_b3")
    if not arqs:
        return
    imp = ct.importar_b3([(f.name, f.getvalue()) for f in arqs])
    for av in imp["avisos"]:
        st.warning(av)
    if not imp["posicao"] and not imp["ops"]:
        st.error("Não encontrei ações nesses arquivos. Confira se são os extratos de Posição, Negociação ou "
                 "Movimentação da Área do Investidor, baixados em Excel.")
        return
    st.caption("Lido: " + ", ".join(dict.fromkeys(imp["tipos"])) + ". "
               + ("A quantidade vem da posição e o preço médio das compras e vendas." if imp["posicao"] and imp["ops"]
                  else "Só a posição: sem compras e vendas não dá para calcular o preço médio; ele vem da sua "
                       "carteira atual quando a ação já está lá, e o resto você preenche." if imp["posicao"]
                  else "Quantidade e preço médio calculados pelas compras e vendas: se o extrato não cobre desde "
                       "a primeira compra, envie também a posição."))
    rev = ct.montar_importacao(imp, cart)
    ed = st.data_editor(rev, hide_index=True, width="stretch", key="ct_b3_ed", disabled=["Ticker", "De onde veio o preço"],
                        column_config={
                            "Importar": st.column_config.CheckboxColumn("✓", width=34),
                            "Ticker": st.column_config.TextColumn(width=70),
                            "Quantidade": st.column_config.NumberColumn("Qtd.", min_value=0, format="%g", width=60),
                            "Preço médio (R$)": st.column_config.NumberColumn("Preço médio (R$)", min_value=0.0,
                                                                              format="localized", width=95),
                            "Comprou em": st.column_config.DateColumn("Data média", format="DD/MM/YYYY", width=90),
                            "De onde veio o preço": st.column_config.TextColumn("Origem do preço")})
    st.caption("Confira as quantidades e preencha os preços médios que faltarem. O preço médio do app não desconta "
               "taxas; o da sua corretora ou do informe de rendimentos pode ser um pouco diferente. **Data média** é a "
               "data das compras pesada pelo valor de cada uma, usada para comparar com o CDI.")
    c1, c2 = st.columns(2)
    subst = c1.button("Substituir minha carteira", type="primary", width="stretch", key="ct_b3_sub")
    atual = c2.button("Atualizar só estas ações", width="stretch", key="ct_b3_at")
    if subst or atual:
        novo, faltam = ct.aplicar_importacao(ed, cart, substituir=subst)
        if faltam:
            st.error("Preencha o preço médio de " + ", ".join(faltam) + " (ou desmarque essas linhas).")
        elif not novo:
            st.error("Nenhuma linha marcada para importar.")
        else:
            _salvar_carteira(novo)
            st.session_state["cart_auth"] = True
            st.toast(f"Carteira {'substituída' if subst else 'atualizada'} com o extrato da B3: {len(novo)} ações.")
            st.rerun()


def _carteira_base(cart):
    """Tabela, avaliações e dados que cobrem a carteira: as ações fora do universo do menu são analisadas à
    parte, sem entrar nas outras abas. Devolve (tab_c, avb_c, notas_c, dados_c, fund_c)."""
    extra = tuple(sorted({c["t"] for c in cart} - set(tab["Ticker"])))
    tab_c, avb_c, notas_c = tab, avb, NOTAS
    dados_c, fund_c = dados, fund
    if extra:
        try:
            d2, t2 = carregar(extra)
            dados_c = {**dados, **d2}
            if not t2.empty:
                f2 = fundamentos(tuple(sorted(d2)), VERSAO_DADOS, do.versao())
                fund_c = {**fund, **f2}
                t2, _a2, b2 = pl.combinar(t2, d2, f2, taxa_rf, receita_min, dy_min)
                tab_c = pd.concat([tab, t2], ignore_index=True)
                avb_c = {**avb, **b2}
                notas_c = pd.concat([NOTAS, fi.tabela_notas(t2, taxa_rf, dy_min)])
        except Exception:
            pass
    st.session_state["_ct_fora"] = set(tab_c["Ticker"]) - set(tab["Ticker"])
    return tab_c, avb_c, notas_c, dados_c, fund_c


HJ_CSS = """<style>
.hjd{font-size:.8rem;opacity:.65;text-transform:capitalize;margin:2px 0 6px}
.hjg{font-weight:800;font-size:1.02rem;margin:16px 0 4px;scroll-margin-top:72px}
.hjc{border:1px solid rgba(128,128,128,.25);border-radius:14px;padding:10px 13px;margin:8px 0}
.hjc.atencao{border-left:4px solid #c23b3b}.hjc.agenda{border-left:4px solid #3b6fd6}
.hjc.oportunidade{border-left:4px solid #1f8a4c}
.hjc .t{font-weight:700;font-size:.95rem;margin-bottom:4px}
.hjc .l{display:flex;gap:10px;align-items:baseline;padding:5px 0;border-bottom:1px solid rgba(128,128,128,.12);
font-size:.86rem;text-align:left}
.hjc .l:last-of-type{border-bottom:none}
.hjc .l a.tk{flex:none;width:4.4rem;font-weight:700;text-decoration:none}
.hjc .d{font-size:.76rem;opacity:.7;margin-top:5px;text-align:left}
.hjc .mais{font-size:.8rem;margin-top:5px}.hjc .mais a{text-decoration:none}
.hjz{border-radius:14px;padding:14px;background:rgba(31,138,76,.07);border:1px solid rgba(31,138,76,.3);
font-size:.92rem;line-height:1.5;text-align:left}
.hjc.novidade{border-left:4px solid #d07a00}
.hjb{border-radius:16px;padding:12px 14px;margin:2px 0 10px;background:rgba(59,111,214,.06);
border:1px solid rgba(59,111,214,.25);text-align:left}
.hjb .f{font-size:.95rem;line-height:1.5}
.hjb .ch{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.hjb .ch span{font-size:.76rem;font-weight:700;border-radius:999px;padding:2px 9px;background:rgba(128,128,128,.12)}
.hjm{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:6px 0 4px}
.hjm>div{border-radius:10px;padding:7px 9px;background:rgba(128,128,128,.07);font-size:.8rem;line-height:1.45}
.hjm>div>div{padding:2px 0}
.hjm div b.h{display:block;font-size:.78rem;opacity:.75;margin-bottom:2px}
.hjm a{text-decoration:none;font-weight:700}
.hja{border:1px solid rgba(31,138,76,.35);border-radius:14px;padding:10px 13px;margin:8px 0;background:rgba(31,138,76,.05)}
.hja .t{font-weight:800;font-size:.98rem}
.hja .n{display:inline-flex;width:20px;height:20px;border-radius:50%;background:#1f8a4c;color:#fff;font-size:.72rem;
font-weight:800;align-items:center;justify-content:center;margin-right:8px;flex:none}
.hja .l{display:flex;align-items:baseline;padding:5px 0;font-size:.86rem;border-bottom:1px solid rgba(128,128,128,.12)}
.hja .l:last-of-type{border-bottom:none}.hja .l a{font-weight:700;text-decoration:none;margin-right:8px;white-space:nowrap}
.hjl{border-radius:14px;padding:11px 13px;margin:14px 0 6px;background:rgba(128,128,128,.07);text-align:left;
font-size:.86rem;line-height:1.5}.hjl .q{font-style:italic;font-size:.92rem;margin:4px 0}
.hjk{border:1px solid rgba(128,128,128,.22);border-radius:20px;padding:13px 14px 12px;margin:4px 0 10px;text-align:left;
background:linear-gradient(170deg,var(--t) 0%,rgba(128,128,128,0) 42%);box-shadow:0 2px 12px rgba(0,0,0,.05)}
.hjk .r1{display:flex;justify-content:space-between;align-items:center;gap:8px}
.hjk .lb{font-size:.72rem;font-weight:800;letter-spacing:.07em;text-transform:uppercase;opacity:.62}
.hjk .r1 a{font-size:.76rem;font-weight:700;text-decoration:none!important;color:#d64545!important;white-space:nowrap}
.hjk .r2{display:flex;align-items:center;flex-wrap:wrap;gap:4px 10px;margin:5px 0 12px}
.hjk .v{font-size:2.05rem;font-weight:800;letter-spacing:-.02em;line-height:1.1;font-variant-numeric:tabular-nums}
.hjk .pl{border-radius:999px;padding:3px 10px;color:#fff;font-weight:800;font-size:.86rem;font-variant-numeric:tabular-nums}
.hjk .dd{font-size:.8rem;font-weight:700;font-variant-numeric:tabular-nums}
.hjk .mvt{font-size:.72rem;font-weight:800;letter-spacing:.07em;text-transform:uppercase;opacity:.62;margin-top:2px}
.hjk .mvx{font-size:.74rem;opacity:.68;line-height:1.35;margin-top:1px}
.hjk .mvf{font-size:.86rem;line-height:1.45;margin:7px 0 6px}
.hjk .mvs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:9px}
.hjk .mvs span{border-radius:999px;padding:2px 9px;font-size:.74rem;font-weight:800;font-variant-numeric:tabular-nums;white-space:nowrap}
.hjk .mvc,.hjk .mr,.hjk .mvo{display:grid;grid-template-columns:64px minmax(0,1fr) 68px;align-items:center;gap:8px}
.hjk .mvc{font-size:.6rem;font-weight:800;text-transform:uppercase;letter-spacing:.04em;opacity:.55;padding-bottom:4px;
border-bottom:1px solid rgba(128,128,128,.16)}
.hjk .mvc .ax{display:grid;grid-template-columns:1fr 1fr}
.hjk .mvc .ax em{font-style:normal;white-space:nowrap}
.hjk .mvc .ax em:first-child{text-align:right;padding-right:6px}
.hjk .mvc .ax em:last-child{padding-left:6px}
.hjk .mvc>span:last-child{text-align:right}
.hjk .mr{padding:6px 0;text-decoration:none!important;color:inherit!important;border-bottom:1px solid rgba(128,128,128,.1)}
.hjk .mvl .mr:last-child{border-bottom:none}
.hjk .mr .tk{display:flex;flex-direction:column;line-height:1.15;min-width:0}
.hjk .mr .tk b{font-size:.8rem;font-weight:800}
.hjk .mr .tk small{font-size:.68rem;opacity:.62;font-variant-numeric:tabular-nums;margin-top:2px;white-space:nowrap}
.hjk .br{position:relative;height:12px;border-radius:3px;background:rgba(128,128,128,.08)}
.hjk .br:before{content:"";position:absolute;left:50%;top:-4px;bottom:-4px;border-left:1.5px solid rgba(128,128,128,.5)}
.hjk .br i{position:absolute;top:0;bottom:0;min-width:2px}
.hjk .br i.p{border-radius:0 4px 4px 0}
.hjk .br i.n{border-radius:4px 0 0 4px}
.hjk .vl{font-size:.84rem;font-weight:800;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.hjk .mvo{padding:8px 0 2px;border-top:1.5px solid rgba(128,128,128,.38)}
.hjk .mvo span{grid-column:1/3;font-size:.8rem;font-weight:800}
.hjk .mvo small{font-weight:600;opacity:.62;margin-left:4px}
.hjk .mvd{font-size:.78rem;line-height:1.5;border-radius:12px;padding:8px 11px;margin-top:9px;background:rgba(124,58,237,.07)}
.hjk .mvd+.mvd{margin-top:6px}
.hjk .t2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:12px}
.hjk .tl{display:block;border-radius:15px;padding:10px 11px;text-decoration:none!important;color:inherit!important;min-width:0;
border:1px solid rgba(128,128,128,.12)}
.hjk .tl .tp{display:flex;justify-content:space-between;align-items:center;gap:6px}
.hjk .tl .ic{width:32px;height:32px;border-radius:10px;display:flex;align-items:center;justify-content:center;
background:rgba(255,255,255,.75);font-size:1.05rem;flex:none}
.hjk .tl .n{font-size:1.3rem;font-weight:800;font-variant-numeric:tabular-nums;white-space:nowrap}
.hjk .tl .tt{font-weight:800;font-size:.8rem;margin-top:7px;line-height:1.2}
.hjk .tl .ts{font-size:.7rem;opacity:.7;margin-top:2px;line-height:1.3}
.hjk .tl .go{font-size:.7rem;font-weight:700;margin-top:5px;opacity:.9}
.hjr{border:1px solid rgba(128,128,128,.22);border-radius:20px;padding:13px 14px 12px;margin:4px 0 12px;text-align:left;
background:linear-gradient(170deg,rgba(59,111,214,.09) 0%,rgba(59,111,214,0) 45%);box-shadow:0 2px 12px rgba(0,0,0,.05)}
.hjr .hd{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}
.hjr .lb{font-size:.72rem;font-weight:800;letter-spacing:.07em;text-transform:uppercase;opacity:.62}
.hjr .dt{font-size:.74rem;opacity:.62}
.hjr .f{font-size:1.08rem;line-height:1.7;margin:6px 0 12px;font-weight:600}
.hjr .f a{font-weight:800;text-decoration:none!important;border-radius:8px;padding:1px 6px;white-space:nowrap}
.hjr .k3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
.hjr .k3>div{border-radius:13px;background:rgba(128,128,128,.08);padding:8px 9px;min-width:0}
.hjr .k3 small{display:block;font-size:.64rem;opacity:.62;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hjr .k3 b{display:block;font-size:.98rem;line-height:1.2;margin-top:2px;white-space:nowrap}
.hjr .k3 span{display:block;font-size:.64rem;opacity:.62;margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hjx{display:flex;gap:12px;align-items:flex-start;border-radius:18px;padding:13px 14px;margin:4px 0 12px;text-align:left;
background:linear-gradient(150deg,rgba(124,58,237,.10) 0%,rgba(214,69,69,.06) 100%);border:1px solid rgba(124,58,237,.2)}
.hjx .ic{width:42px;height:42px;flex:none;border-radius:13px;display:flex;align-items:center;justify-content:center;
font-size:1.35rem;background:rgba(255,255,255,.8)}
.hjx b{display:block;font-size:.98rem}.hjx span{display:block;font-size:.82rem;opacity:.75;line-height:1.45;margin:2px 0 8px}
.hjx a{display:inline-block;border-radius:999px;padding:5px 13px;font-size:.8rem;font-weight:800;color:#fff!important;
text-decoration:none!important;background:linear-gradient(135deg,#d64545 0%,#a8326e 100%)}
.hjp{border:1px solid rgba(31,138,76,.25);border-radius:20px;padding:13px 14px 8px;margin:4px 0 12px;text-align:left;
background:linear-gradient(170deg,rgba(31,138,76,.10) 0%,rgba(31,138,76,0) 50%)}
.hjp .hd{display:flex;align-items:center;gap:10px}
.hjp .hd .ic,.hjc2 .hd .ic{width:36px;height:36px;flex:none;border-radius:11px;display:flex;align-items:center;
justify-content:center;font-size:1.15rem}
.hjp .hd b{display:block;font-size:1rem}.hjp .hd small{display:block;font-size:.74rem;opacity:.68;line-height:1.35}
.hjp .r{display:grid;grid-template-columns:24px auto minmax(0,1fr);gap:4px 9px;align-items:center;padding:9px 0;
border-bottom:1px solid rgba(128,128,128,.12)}
.hjp .r:last-child{border-bottom:none}
.hjp .n{width:24px;height:24px;border-radius:50%;background:#1f8a4c;color:#fff;font-size:.74rem;font-weight:800;
display:flex;align-items:center;justify-content:center}
.hjtk{display:inline-block;border-radius:10px;padding:3px 9px;font-size:.84rem;font-weight:800;text-decoration:none!important;
white-space:nowrap;border:1px solid}
.hjtg{display:flex;flex-wrap:wrap;gap:4px}
.hjtg span{border-radius:8px;padding:2px 7px;font-size:.7rem;font-weight:700;background:rgba(128,128,128,.11);white-space:nowrap}
.hjg{display:flex;align-items:center;gap:8px}
.hjg i{font-style:normal;border-radius:999px;padding:1px 9px;font-size:.74rem;font-weight:800;color:#fff}
.hjc2{border:1px solid rgba(128,128,128,.2);border-radius:18px;padding:12px 14px 10px;margin:8px 0;text-align:left;
box-shadow:0 2px 8px rgba(0,0,0,.04)}
.hjc2 .hd{display:flex;align-items:center;gap:10px;margin-bottom:4px}
.hjc2 .hd b{flex:1;font-size:.95rem;line-height:1.25}
.hjc2 .hd em{font-style:normal;font-size:.74rem;font-weight:800;border-radius:999px;padding:1px 8px}
.hjc2 .r{display:grid;grid-template-columns:86px minmax(0,1fr);gap:9px;align-items:center;padding:8px 0;
border-bottom:1px solid rgba(128,128,128,.12)}
.hjc2 .r:last-of-type{border-bottom:none}
.hjc2 .r .tx{font-size:.84rem;line-height:1.4}
.hjc2 .r .hjtk{justify-self:start}
.hjc2 .d{font-size:.74rem;opacity:.75;margin-top:6px;line-height:1.45;border-radius:10px;padding:7px 9px;
background:rgba(128,128,128,.07)}
.hjc2 .mais{margin-top:8px}
.hjc2 .mais a{display:inline-block;border-radius:999px;padding:4px 12px;font-size:.76rem;font-weight:800;
text-decoration:none!important;border:1px solid}
</style>"""
_DIAS_SEM = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
_MESES_EXT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
              "novembro", "dezembro"]


def _quem_mexeu(mv, dia, tab_c, esc, link_acao, _rs) -> str:
    """Gráfico "Quem mexeu na carteira": a barra de cada ação é o quanto ela somou ou tirou do valor da carteira,
    em reais. A soma das linhas fecha com o saldo do dia, e uma dica explica a variação grande que pesou pouco
    (ou o contrário) e a queda de ação que ficou ex-dividendo."""
    VERDE, VERM, CINZA = "#1f8a4c", "#c23b3b", "#8a8f98"
    sinal = lambda x: "" if abs(x) < 0.005 else "+" if x > 0 else "−"
    rs = lambda x: _rs(x).replace(" ", "\u00a0")           # "R$ 1,64" nunca quebra entre o R$ e o número
    reais = lambda x: f"{sinal(x)}{rs(x)}"
    cor = lambda x: VERDE if x >= 0.005 else VERM if x <= -0.005 else CINZA
    peso = lambda p: "menos de 1%" if pd.notna(p) and p < 1 else f"{_br(p, 0)}%" if pd.notna(p) else "—"

    # ação que ficou ex-dividendo no dia: a data com foi o pregão anterior ao da cotação
    exdiv = {}
    try:
        datas = tab_c.set_index("Ticker")["Data"]
        for _, r in mv.iterrows():
            t_ = r["Ticker"]
            if t_ not in datas.index or float(r["Dia %"]) >= 0:
                continue
            ant = fer.pregao_anterior(pd.Timestamp(datas[t_]).date()).isoformat()
            v_ = sum(float(i[1]) for i in (do.proventos(t_) or {}).get("itens", []) if i[0] == ant)
            if v_ > 0:
                ontem = float(r["Preço (R$)"]) / (1 + float(r["Dia %"]) / 100)
                exdiv[t_] = (ant, v_, (float(r["Preço (R$)"]) + v_) / ontem * 100 - 100)
    except Exception:
        exdiv = {}

    sub = mv[mv["R$ dia"] >= 0.005]
    cai = mv[mv["R$ dia"] <= -0.005]
    linhas = [r for _, r in mv.iterrows()]
    outras = None
    if len(linhas) > 8:                                    # as 4 que mais somaram, as 4 que mais tiraram e o resto junto
        meio = mv.iloc[4:-4]
        outras = (len(meio), float(meio["R$ dia"].sum()))
        linhas = linhas[:4] + [None] + linhas[-4:]
    escala = max([abs(float(r["R$ dia"])) for r in linhas if r is not None] + ([abs(outras[1])] if outras else []) + [0.01])

    def barra(x):
        w = abs(x) / escala * 50
        lado = f"left:50%;width:{w:.1f}%" if x >= 0 else f"left:{50 - w:.1f}%;width:{w:.1f}%"
        return f'<span class="br"><i class="{"p" if x >= 0 else "n"}" style="{lado};background:{cor(x)}"></i></span>'

    # frase do dia: quem mais tirou e quem mais somou
    partes = []
    if len(cai):
        r = cai.iloc[-1]
        partes.append(f'<b>{esc(r["Ticker"])}</b> foi quem mais tirou (<b style="color:{VERM}">{reais(r["R$ dia"])}</b>)')
    if len(sub):
        r = sub.iloc[0]
        partes.append(f'<b>{esc(r["Ticker"])}</b> {"quem" if partes else "foi quem"} mais somou '
                      f'(<b style="color:{VERDE}">{reais(r["R$ dia"])}</b>)')
    frase = (" e ".join(partes) + ".") if partes else "Nenhuma ação mexeu na carteira."
    chips = ""
    if len(sub):
        chips += (f'<span style="background:{_rgba_hex(VERDE, .12)};color:{VERDE}">▲ {len(sub)} '
                  f'subi{"ram" if len(sub) > 1 else "u"} · {reais(sub["R$ dia"].sum())}</span>')
    if len(cai):
        chips += (f'<span style="background:{_rgba_hex(VERM, .12)};color:{VERM}">▼ {len(cai)} '
                  f'caí{"ram" if len(cai) > 1 else "u"} · {reais(cai["R$ dia"].sum())}</span>')
    paradas = len(mv) - len(sub) - len(cai)
    if paradas:
        chips += f'<span style="background:rgba(128,128,128,.12)">＝ {paradas} sem mudança</span>'

    h = (f'<div class="mv"><div class="mvt">Quem mexeu na carteira {ROT_DIA}</div>'
         '<div class="mvx">A barra mostra quanto cada ação somou ou tirou do valor da carteira, em reais.</div>'
         f'<div class="mvf">{frase}</div><div class="mvs">{chips}</div>'
         '<div class="mvc"><span>Ação</span><span class="ax"><em>◀ tirou</em><em>somou ▶</em></span><span>R$ no dia</span></div>'
         '<div class="mvl">')
    for r in linhas:
        if r is None:
            n_, x_ = outras
            h += (f'<div class="mr" style="opacity:.75"><span class="tk"><b>Outras {n_}</b><small>somadas</small></span>{barra(x_)}'
                  f'<span class="vl" style="color:{cor(x_)}">{reais(x_)}</span></div>')
            continue
        x_ = float(r["R$ dia"])
        h += (f'<a class="mr" href="{link_acao(r["Ticker"])}" target="_self"><span class="tk"><b>{esc(r["Ticker"])}</b>'
              f'<small>{_pct(float(r["Dia %"]), 1)}{" · ex" if r["Ticker"] in exdiv else ""}</small></span>{barra(x_)}'
              f'<span class="vl" style="color:{cor(x_)}">{reais(x_)}</span></a>')
    h += (f'</div><div class="mvo"><span>Saldo do dia<small>soma das linhas</small></span>'
          f'<b class="vl" style="color:{cor(dia)}">{reais(dia)}</b></div>')

    # dicas
    for t_, (dc_, v_, aj_) in list(exdiv.items())[:2]:
        h += (f'<div class="mvd">💡 <b>{esc(t_)}</b> ficou ex-dividendo: quem tinha a ação em '
              f'{pd.Timestamp(dc_):%d/%m} recebe R$\u00a0{_br(v_, 2 if v_ >= 0.1 else 4)} por ação, e o preço costuma cair '
              f'mais ou menos esse valor. Descontado o provento, a variação foi de {_pct(aj_, 1)}.</div>')
    if len(mv) > 1:
        rp = mv.loc[mv["Dia %"].abs().idxmax()]              # maior variação
        rr = mv.loc[mv["R$ dia"].abs().idxmax()]             # maior efeito em reais
        if rp["Ticker"] != rr["Ticker"] and abs(rp["Dia %"]) >= 1.5 * abs(rr["Dia %"]) and rp["Ticker"] not in exdiv:
            vp = "subiu" if rp["Dia %"] > 0 else "caiu"
            vr = "subiu" if rr["Dia %"] > 0 else "caiu"
            ep = "somou" if rp["R$ dia"] > 0 else "tirou"
            er = "somou" if rr["R$ dia"] > 0 else "tirou"
            h += (f'<div class="mvd">💡 <b>{esc(rp["Ticker"])}</b> {vp} mais ({_br(abs(rp["Dia %"]), 1)}%), mas é só '
                  f'{peso(rp.get("Peso %"))} da carteira: {ep} {rs(rp["R$ dia"])}. <b>{esc(rr["Ticker"])}</b> {vr} só '
                  f'{_br(abs(rr["Dia %"]), 1)}% e {er} mais ({rs(rr["R$ dia"])}), porque é {peso(rr.get("Peso %"))} '
                  'da carteira. O que mexe na carteira é a variação vezes o peso de cada ação.</div>')
    return h + '</div>'


def o_que_fazer_hoje():
    """Primeira aba: o que pede ação ou atenção hoje, da carteira e das listas do app."""
    from datetime import date
    import re
    from html import escape as esc
    from urllib.parse import quote
    hoje_ = pd.Timestamp.now(tz="America/Sao_Paulo").date()
    st.markdown(HJ_CSS, unsafe_allow_html=True)
    cart = st.session_state.get("cart", [])
    pos, prov = None, None
    if cart:
        tab_c, avb_c, notas_c, _d, _f = _carteira_base(cart)
        pos = ct.posicoes(cart, tab_c, avb_c, pm.limite, notas_c, dy_min)
        pos = pos[pos["Veredito"] != "Sem dados"]
        prov = ct.proventos(cart, do.proventos, hoje_)
    ind = pl.indicadas(tab)
    ind = ind.assign(Nota=ind["Ticker"].map(NOTAS["Nota"])) if len(ind) else ind
    _, hist_al = carregar_alertas()
    novas_ = pm.novas(hist_al)
    sai = pm.sairam(hist_al, tab, set(ind["Ticker"]) if len(ind) else set())
    if cart and pos is not None:
        try:
            sai_c = pm.sairam(hist_al, tab_c, set(ind["Ticker"]) if len(ind) else set())
            sai = sai_c if not sai_c.empty else sai
        except Exception:
            pass
    provs = {t_: do.proventos(t_) for t_ in tab.loc[tab["Bazin aprovada"], "Ticker"]}
    ag = dv.agenda(provs, hoje_)
    if len(ag):
        pr_ = tab.set_index("Ticker")["Preço (R$)"]
        ag = ag.assign(**{"Yield %": ag["Valor (R$)"] / ag["Ticker"].map(pr_) * 100})
    # comunicados novos (5 dias) e balanços previstos (30 dias) das suas ações
    docs_n, bals = [], []
    if pos is not None and not pos.empty:
        lim_doc = (pd.Timestamp(hoje_) - pd.Timedelta(days=5)).date().isoformat()
        for t_ in pos["Ticker"]:
            try:
                for d_ in do.documentos(t_)[0]:
                    if d_["data"][:10] < lim_doc:
                        break
                    if qd._rotina(d_):
                        continue
                    tm_, tom_ = qd.tema(d_)
                    docs_n.append((t_, d_["data"][:10], tm_, tom_, d_["assunto"] or d_["tipo"]))
            except Exception:
                pass
            try:
                pb_ = hj.proximo_balanco(qd.lucro_recente(_f.get(t_, {})).get("fim"), hoje_)
                if pb_ and 0 <= (pb_[1] - hoje_).days <= 30:
                    bals.append((t_, pb_[0], pb_[1]))
            except Exception:
                pass
        docs_n.sort(key=lambda x: x[1], reverse=True)
    itens = hj.montar(pos, prov, ind, novas_, pm.na_mira(tab), sai, ag, hoje_, docs_novos=docs_n, balancos=bals)

    # resumo do dia
    try:
        _ib, _hist, hm_ = _humor_dados()
        ibs = _ib.dropna() if _ib is not None else None
        ib_dia = float((ibs.iloc[-1] / ibs.iloc[-2] - 1) * 100) if ibs is not None and len(ibs) > 1 else np.nan
    except Exception:
        hm_, ib_dia = None, np.nan
    n_g = {g_: sum(len(i["linhas"]) for i in itens if i["grupo"] == g_) for g_ in hj.GRUPOS}
    COR_G = {"atencao": "#c23b3b", "novidade": "#d07a00", "agenda": "#3b6fd6", "oportunidade": "#1f8a4c"}
    def _pt(g_, txt):        # cada parte da frase leva direto ao seu grupo, mais abaixo
        return (f'<a href="#hj-{g_}" target="_self" style="color:{COR_G[g_]};background:{_rgba_hex(COR_G[g_], .1)}">'
                f'{txt}</a>')
    partes_ = []
    if n_g["atencao"]:
        partes_.append(_pt("atencao", f"{n_g['atencao']} das suas ações pede{'m' if n_g['atencao'] > 1 else ''} atenção"))
    if n_g["novidade"]:
        partes_.append(_pt("novidade", f"{n_g['novidade']} comunicado{'s' if n_g['novidade'] > 1 else ''} "
                                       f"novo{'s' if n_g['novidade'] > 1 else ''}"))
    if n_g["agenda"]:
        partes_.append(_pt("agenda", f"{n_g['agenda']} data{'s' if n_g['agenda'] > 1 else ''} na agenda"))
    if n_g["oportunidade"]:
        partes_.append(_pt("oportunidade", f"{n_g['oportunidade']} oportunidade{'s' if n_g['oportunidade'] > 1 else ''}"))
    frase_ = ("Hoje: " + ", ".join(partes_[:-1]) + (" e " if len(partes_) > 1 else "") + partes_[-1] + "."
              if partes_ else "Hoje: nada pede ação. Dia de deixar o Sr. Mercado falando sozinho.")
    k3_ = []
    if pd.notna(ib_dia):
        k3_.append(("📊 Ibovespa", _pct(ib_dia, 2), "#1f8a4c" if ib_dia >= 0 else "#c23b3b", "último pregão"))
    if hm_:
        k3_.append(("🎭 Sr. Mercado", hm_["faixa"], hm_["cor"], f'humor {hm_["valor"]:.0f} de 100'))
    if hm_ and pd.notna(hm_.get("rend_lucros", np.nan)):
        k3_.append(("💵 Ações rendem", f'{_br(hm_["rend_lucros"], 1)}%',
                    "#1f8a4c" if hm_["rend_lucros"] >= taxa_rf else "#b7791f", f"renda fixa {_br(taxa_rf, 1)}%"))
    st.markdown(f'<div class="hjr"><div class="hd"><span class="lb">🗓️ Resumo de hoje</span>'
                f'<span class="dt">{_DIAS_SEM[hoje_.weekday()]}, {hoje_.day} de {_MESES_EXT[hoje_.month - 1]}</span></div>'
                f'<div class="f">{frase_}</div>'
                + '<div class="k3">' + "".join(f'<div><small>{a_}</small><b style="color:{c_}">{esc(b_)}</b>'
                                               f'<span>{esc(d_)}</span></div>' for a_, b_, c_, d_ in k3_)
                + '</div></div>', unsafe_allow_html=True)

    # resumo
    if pos is not None and not pos.empty:
        valor = pos["Valor (R$)"].sum()
        dia = (pos["Valor (R$)"] * pos["Dia %"] / (100 + pos["Dia %"])).sum()
        lim30 = (pd.Timestamp(hoje_) + pd.Timedelta(days=30)).date().isoformat()
        rec = sum(x["total"] for x in prov["receber"] if x.get("pagamento") and x["pagamento"] <= lim30)
        n_at = sum(len(i["linhas"]) for i in itens if i["grupo"] == "atencao")
        prox = sorted((x for x in prov["receber"] if x.get("pagamento") and x["pagamento"] <= lim30),
                      key=lambda x: x["pagamento"])
        tks_at = list(dict.fromkeys(t for i in itens if i["grupo"] == "atencao" for t, _ in i["linhas"] if t))

        def _rs(x):
            return f"R$ {_br(abs(x), 2 if abs(x) < 100 else 0)}"
        pct_d = dia / (valor - dia) * 100 if valor - dia else 0
        sobe_ = dia >= 0
        cor_ = "#1f8a4c" if sobe_ else "#c23b3b"
        par_ = "" if so_besst else "&todos=1"
        h = (f'<div class="hjk" style="--t:{_rgba_hex(cor_, .09)}"><div class="r1"><span class="lb">💼 Sua carteira hoje</span>'
             f'<a href="?aba={quote("Minha carteira")}{par_}" target="_self">ver carteira ›</a></div>'
             f'<div class="r2"><span class="v">R$ {_br(valor, 0)}</span>'
             f'<span class="pl" style="background:{cor_}">{"▲" if sobe_ else "▼"} {_pct(pct_d, 2)}</span>'
             f'<span class="dd" style="color:{cor_}">{"+" if sobe_ else "−"}{_rs(dia)} {ROT_DIA}</span></div>')
        # quem mexeu na carteira: quanto cada ação somou ou tirou, em reais (variação × quanto você tem dela)
        mv = (pos.dropna(subset=["Dia %"])
              .assign(**{"R$ dia": lambda d: d["Valor (R$)"] * d["Dia %"] / (100 + d["Dia %"])})
              .sort_values("R$ dia", ascending=False).reset_index(drop=True))
        if len(mv):
            h += _quem_mexeu(mv, dia, tab_c, esc, link_acao, _rs)
        # proventos e atenção
        cv_, ca_ = "#1f8a4c", ("#c23b3b" if n_at else "#1f8a4c")
        h += (f'<div class="t2"><a class="tl" href="?aba={quote("Minha carteira")}{par_}" target="_self" '
              f'style="background:{_rgba_hex(cv_, .08)}"><div class="tp"><span class="ic">💰</span>'
              f'<b class="n" style="color:{cv_ if rec else "inherit"}">R$ {_br(rec, 2 if rec < 100 else 0)}</b></div>'
              f'<div class="tt">Cai na conta em 30 dias</div><div class="ts">'
              + (f'próximo: <b>{esc(prox[0]["t"])}</b> em {pd.Timestamp(prox[0]["pagamento"]):%d/%m}'
                 + (f' e mais {len(prox) - 1}' if len(prox) > 1 else "") if prox else "nenhum provento anunciado")
              + '</div></a>')
        if n_at:
            h += (f'<a class="tl" href="#hj-atencao" target="_self" style="background:{_rgba_hex(ca_, .08)}">'
                  f'<div class="tp"><span class="ic">⚠️</span><b class="n" style="color:{ca_}">{n_at}</b></div>'
                  f'<div class="tt">Pede{"m" if n_at > 1 else ""} atenção</div>'
                  f'<div class="ts">{" · ".join(esc(t) for t in tks_at[:3])}{" e mais" if len(tks_at) > 3 else ""}</div>'
                  f'<div class="go" style="color:{ca_}">ver o motivo ↓</div></a>')
        else:
            h += (f'<div class="tl" style="background:{_rgba_hex(ca_, .08)}"><div class="tp"><span class="ic">✅</span>'
                  f'<b class="n" style="color:{ca_}">0</b></div><div class="tt">Pedem atenção</div>'
                  '<div class="ts">nenhuma das suas ações</div></div>')
        st.markdown(h + '</div></div>', unsafe_allow_html=True)
    elif not cart:
        st.markdown(f'<div class="hjx"><div class="ic">💼</div><div><b>Cadastre a sua carteira</b>'
                    '<span>Com as suas ações cadastradas, esta tela mostra as datas com, os pagamentos e os alertas '
                    'de cada uma. Enquanto isso, veja as oportunidades do dia.</span>'
                    f'<a href="?aba={quote("Minha carteira")}{"" if so_besst else "&todos=1"}" target="_self">'
                    'Abrir Minha carteira ›</a></div></div>', unsafe_allow_html=True)

    # se for aportar hoje
    ap_ = hj.aporte(pos, ind)
    if ap_:
        def _tags_ap(x):
            partes = [p_.strip() for p_ in re.split(r" · |; ", x["txt"]) if p_.strip()]
            out = ""
            for k_, p_ in enumerate(partes):
                if k_ == 0:
                    c_ = "#3b6fd6" if x["tipo"] == "nova" else "#1f8a4c"
                    out += f'<span style="background:{_rgba_hex(c_, .12)};color:{c_}">{esc(p_)}</span>'
                elif p_.startswith("Graham") or p_.startswith("Bazin"):
                    out += f'<span style="background:rgba(124,58,237,.1);color:#7c3aed">📚 {esc(p_)}</span>'
                else:
                    out += f'<span>{esc(p_)}</span>'
            return out
        st.markdown('<div class="hjp"><div class="hd"><span class="ic" style="background:rgba(31,138,76,.14)">💡</span>'
                    '<div><b>Se for aportar hoje</b><small>Uma que você já tem e está barata, outra nova para '
                    'diversificar: partes iguais em várias boas empresas, como Bazin sugere.</small></div></div>'
                    + "".join(f'<div class="r"><span class="n">{i_ + 1}</span>'
                              f'<a class="hjtk" href="{link_acao(x["t"])}" target="_self" style="color:#1f8a4c;'
                              f'border-color:rgba(31,138,76,.35);background:rgba(31,138,76,.07)">{esc(x["t"])} ›</a>'
                              f'<div class="hjtg">{_tags_ap(x)}</div></div>'
                              for i_, x in enumerate(ap_)) + '</div>', unsafe_allow_html=True)

    def _licao_dia():
        lc_ = lv.LICOES[hoje_.toordinal() % len(lv.LICOES)]
        st.markdown(f'<div class="hjl"><b>{lc_[1]} Lição do dia · {esc(lc_[2])}</b> '
                    f'<span style="opacity:.6">({lc_[0]}, {esc(lc_[3])})</span><div class="q">“{esc(lc_[4])}”</div>'
                    f'<a href="?aba={quote("Lições")}{"" if so_besst else "&todos=1"}" target="_self" '
                    'style="text-decoration:none;font-size:.82rem">Ler a lição completa ›</a></div>',
                    unsafe_allow_html=True)

    if not itens:
        st.markdown('<div class="hjz">✅ <b>Nada pede ação hoje.</b> Nenhuma das suas ações acendeu sinal de venda, '
                    'não há data com nos próximos dias e nenhuma ação nova entrou na lista de promoções.<br>'
                    '<i>Graham: o investidor defensivo não precisa fazer nada na maior parte dos dias; a pressa é '
                    'do Sr. Mercado, não sua.</i></div>', unsafe_allow_html=True)
        _licao_dia()
        return
    def _texto_linha(txt):
        partes = [p_.strip() for p_ in txt.split(" · ")]
        if len(partes) >= 2 and all(len(p_) <= 26 for p_ in partes):
            return '<div class="hjtg">' + "".join(f'<span>{esc(p_)}</span>' for p_ in partes) + '</div>'
        return f'<div class="tx">{esc(txt)}</div>'
    h = ""
    for g_, nome in hj.GRUPOS.items():
        do_grupo = [i for i in itens if i["grupo"] == g_]
        if not do_grupo:
            continue
        cg_ = COR_G[g_]
        h += (f'<div class="hjg" id="hj-{g_}">{nome}<i style="background:{cg_}">{n_g[g_]}</i></div>')
        for it in do_grupo:
            h += (f'<div class="hjc2" style="background:linear-gradient(170deg,{_rgba_hex(cg_, .08)} 0%,'
                  f'{_rgba_hex(cg_, 0)} 45%)"><div class="hd"><span class="ic" style="background:{_rgba_hex(cg_, .13)}">'
                  f'{it["icone"]}</span><b>{esc(it["titulo"])}</b>'
                  f'<em style="background:{_rgba_hex(cg_, .12)};color:{cg_}">{len(it["linhas"])}</em></div>')
            for tk_, txt in it["linhas"][:6]:
                h += ('<div class="r">' + (f'<a class="hjtk" href="{link_acao(tk_)}" target="_self" style="color:{cg_};'
                                           f'border-color:{_rgba_hex(cg_, .35)};background:{_rgba_hex(cg_, .06)}">'
                                           f'{esc(tk_)} ›</a>' if tk_ else "<span></span>")
                      + _texto_linha(txt) + '</div>')
            if len(it["linhas"]) > 6:
                h += f'<div class="d">e mais {len(it["linhas"]) - 6}.</div>'
            if it.get("dica"):
                h += f'<div class="d">💡 {esc(it["dica"])}</div>'
            if it.get("aba") and it["aba"] in ABAS:
                h += (f'<div class="mais"><a href="?aba={quote(it["aba"])}{"" if so_besst else "&todos=1"}" '
                      f'target="_self" style="color:{cg_};border-color:{_rgba_hex(cg_, .4)}">Ver em {esc(it["aba"])} ›</a></div>')
            h += '</div>'
    st.markdown(h, unsafe_allow_html=True)
    _licao_dia()
    st.caption("Toque num ticker para abrir a análise. A lista junta sinais mecânicos dos livros, anúncios da B3 e "
               "documentos da CVM: não é recomendação de investimento.")



def minha_carteira():
    from html import escape as esc
    cart = st.session_state.get("cart", [])
    st.markdown("Cadastre as ações que você já tem e veja, para cada uma, o que **Graham** e **Bazin** fariam hoje: "
                "comprar mais, manter ou avaliar a venda. A carteira fica guardada **só neste aparelho**.")
    erro_ = st.session_state.get("ct_erro")
    if erro_:
        st.warning("⚠️ Este navegador não deixou guardar a carteira (modo privado do Safari ou armazenamento "
                   "bloqueado). Ela vale só enquanto o app estiver aberto: copie o **código da carteira** em "
                   "“💾 Backup e privacidade” para não perder.")
    elif cart:
        st.caption(f"💾 Salva automaticamente neste aparelho: {len(cart)} {'ação' if len(cart) == 1 else 'ações'}. "
                   "Para não depender do aparelho, guarde o código da carteira em “💾 Backup e privacidade”.")
    with st.expander("➕ Adicionar compra", expanded=not cart):
        _ct_form(cart)
    with st.expander("🏦 Importar da B3 (Área do Investidor)"):
        _ct_importar_b3(cart)
    _of_painel()

    if not cart:
        st.info("Sua carteira está vazia. Adicione a primeira compra acima ou carregue um backup abaixo.")
        _carteira_backup(cart)
        return

    tab_c, avb_c, notas_c, dados_c, fund_c = _carteira_base(cart)
    pos = ct.posicoes(cart, tab_c, avb_c, pm.limite, notas_c, dy_min)
    hoje_d = pd.Timestamp.now(tz="America/Sao_Paulo").date()
    pr_c = tab_c.set_index("Ticker")["Preço (R$)"]
    ofi_c = {}
    for t_ in pos["Ticker"]:
        try:
            ofi_c[t_] = of.resumo(t_, do.cvm(t_), do.documentos(t_)[0], do.proventos(t_),
                                  float(pr_c.get(t_, np.nan)), hoje_d)
        except Exception:
            pass
    ok = pos[pos["Veredito"] != "Sem dados"]
    custo, valor = ok["Custo (R$)"].sum(), ok["Valor (R$)"].sum()
    res = valor - custo
    divs = ok["Dividendos/ano (R$)"].sum()
    hoje = (ok["Valor (R$)"] * ok["Dia %"] / (100 + ok["Dia %"])).sum()
    st.markdown(SM_CSS, unsafe_allow_html=True)
    st.markdown(CX_CSS, unsafe_allow_html=True)
    def rs(x):
        return f"R$ {_br(abs(x), 2 if abs(x) < 100 else 0)}"

    def sn(x):
        return "+" if x >= 0 else "−"
    yoc = divs / custo * 100 if custo else 0
    c_res = "#1f8a4c" if res >= 0 else "#c23b3b"
    c_hj = "#1f8a4c" if hoje >= 0 else "#c23b3b"
    p_val = ok.sort_values("Valor (R$)", ascending=False)
    p_res = ok.dropna(subset=["Resultado %"]).sort_values("Resultado %", ascending=res < 0)
    p_dia = ok.dropna(subset=["Dia %"]).sort_values("Dia %", ascending=hoje < 0)
    p_div = ok[ok["Dividendos/ano (R$)"] > 0].sort_values("Dividendos/ano (R$)", ascending=False)
    p_yoc = ok.dropna(subset=["Yield s/ custo %"]).query("`Yield s/ custo %` > 0").sort_values("Yield s/ custo %",
                                                                                                  ascending=False)
    p_set = pos.sort_values(["Setor", "Ticker"])
    atalhos([("💼", "Patrimônio", f"R$ {_br(valor, 0)}", f"investido R$ {_br(custo, 0)}", "#3b6fd6",
              list(p_val["Ticker"]),
              {"vals": {r["Ticker"]: f'{rs(r["Valor (R$)"])} · {r["Peso %"]:.0f}%' for _, r in p_val.iterrows()}}),
             ("📈" if res >= 0 else "📉", "Resultado", f"{sn(res)}{rs(res)}",
              _pct(res / custo * 100 if custo else 0, 1) + " desde a compra", c_res, list(p_res["Ticker"]),
              {"vals": {r["Ticker"]: f'{_pct(r["Resultado %"], 0)} · {sn(r["Resultado (R$)"])}{rs(r["Resultado (R$)"])}'
                        for _, r in p_res.iterrows()}}),
             ("🗓️", "Hoje", f"{sn(hoje)}{rs(hoje)}",
              _pct(hoje / (valor - hoje) * 100 if valor - hoje else 0, 2) + " no dia", c_hj, list(p_dia["Ticker"]),
              {"vals": {r["Ticker"]: _pct(r["Dia %"], 1) for _, r in p_dia.iterrows()}}),
             ("💰", "Dividendos por ano", f"R$ {_br(divs, 0)}", f"≈ {rs(divs / 12)} por mês", "#0e7c86",
              list(p_div["Ticker"]),
              {"vals": {r["Ticker"]: f'{rs(r["Dividendos/ano (R$)"])}/ano' for _, r in p_div.iterrows()},
               "vazio": "nenhuma paga dividendos"}),
             ("🎯", "Yield sobre o custo", f"{_br(yoc, 1)}%", f"meta de Bazin: {_br(dy_min, 1)}%",
              "#1f8a4c" if yoc >= dy_min else "#b7791f", list(p_yoc["Ticker"]),
              {"vals": {r["Ticker"]: f'{_br(r["Yield s/ custo %"], 1)}%' for _, r in p_yoc.iterrows()},
               "vazio": "sem dividendos ainda"}),
             ("🧩", "Ações · setores", f"{len(pos)} · {ok['Setor'].nunique()}", "os livros pedem 10 a 30 ações",
              "#1f8a4c" if len(pos) >= 10 else "#7c3aed", list(p_set["Ticker"]),
              {"vals": {r["Ticker"]: str(r["Setor"]) for _, r in p_set.iterrows() if pd.notna(r["Setor"])}})])

    _ct_resumo(pos, ofi_c)

    st.subheader("💹 Valorização × CDI × Ibovespa")
    try:
        _ct_vs_cdi(cart, tab_c, dados_c, fund_c)
    except Exception:                     # o comparativo é complementar: nunca derruba a aba
        st.caption("Não foi possível montar o comparativo com o CDI agora.")

    # Posições
    st.subheader("📋 Suas ações")
    cont = pos["Veredito"].value_counts()
    st.markdown(CT_CSS + '<div class="ctv">' + "".join(
        f'<span style="background:{ct.COR[v]}">{cont[v]} {v.lower()}</span>' for v in ct.ORDEM if v in cont)
        + '</div>', unsafe_allow_html=True)
    if "Avaliar venda" in cont:
        st.warning("**Sinal de venda dos livros** em " + ", ".join(pos.loc[pos["Veredito"] == "Avaliar venda", "Ticker"])
                   + ". Leia os motivos no cartão e confira os fatos relevantes antes de decidir.")
    ordem_ = st.segmented_control("Ordenar por", ["O que fazer", "Peso", "Resultado", "Renda"], default="O que fazer",
                                  key="ct_ord")
    col_ = {"Peso": "Peso %", "Resultado": "Resultado %", "Renda": "Dividendos/ano (R$)"}.get(ordem_ or "")
    pos_v = pos.sort_values(col_, ascending=False, na_position="last") if col_ else pos
    vs_ = [v for v in ct.ORDEM if v in cont]
    if len(vs_) > 1:
        fil_ = st.pills("Mostrar", vs_, selection_mode="multi", key="ct_fil") or []
        if fil_:
            pos_v = pos_v[pos_v["Veredito"].isin(fil_)]
    st.markdown(PM_CSS + "".join(_cartao_carteira(r, ofi_c) for _, r in pos_v.iterrows()), unsafe_allow_html=True)
    st.caption("**Régua:** preço médio que você pagou (cinza), preço de hoje (preto) e o preço máximo de compra dos "
               "livros (verde; a faixa verde é a zona de promoção). **Pode comprar mais:** aprovada e abaixo do preço "
               "máximo. **Manter:** sem sinal de venda. **Atenção:** um alerta dos livros (dívida alta ou preço bem "
               "acima do valor). **Avaliar venda:** regra de venda de Bazin ou prejuízo. Renda estimada pela média "
               "de dividendos dos últimos 3 anos. **Dados oficiais:** último balanço entregue à CVM, documentos da "
               "CVM dos últimos 30 dias e proventos anunciados na B3, com o valor para a sua quantidade.")

    # Saúde da carteira
    sd = ct.saude(pos, dy_min)
    if sd["itens"]:
        st.subheader("🩺 Saúde da carteira")
        nota_ = sd["nota"]
        n_ok = sum(1 for x in sd["itens"] if x[0] == "ok")
        frase = ("Carteira em ordem pelos livros." if nota_ >= 80 else
                 "Carteira razoável, com pontos a ajustar." if nota_ >= 50 else "Carteira precisa de ajustes.")
        ic = {"ok": "✅", "alerta": "⚠️", "ruim": "❌"}
        h = (f'<div class="cxs"><div class="cx-n" style="background:{_cor_nota(nota_)}">{nota_:.0f}<small>de 100</small>'
             f'</div><div class="cx-t"><b>{frase}</b> {n_ok} de {len(sd["itens"])} itens em ordem. A nota mede '
             'diversificação, qualidade, renda e sinais de venda, como Graham e Bazin olhariam a carteira.</div></div>'
             + "".join(f'<div class="cxi"><span>{ic[k_]}</span><div><b>{esc(t_)}</b><small>{esc(x_)}</small></div></div>'
                       for k_, t_, x_ in sd["itens"]))
        st.markdown(h, unsafe_allow_html=True)

    # Proventos da carteira
    _ct_rentab(cart, tab_c, dados_c, fund_c)
    _ct_oficial(pos, fund_c, ofi_c, hoje_d)

    st.subheader("📅 Proventos da sua carteira")
    pv = ct.proventos(cart, do.proventos, pd.Timestamp.today().date())
    ano_ = str(pd.Timestamp.today().year)
    dt_ = lambda iso: (f"{iso[8:10]}/{iso[5:7]}" + ("" if iso[:4] == ano_ else f"/{iso[2:4]}")) if iso else "a definir"
    tot_r, tot_g = sum(x["total"] for x in pv["receber"]), sum(x["total"] for x in pv["garantir"])
    cartoes([("A receber", f"R$ {_br(tot_r)}", f"{len(pv['receber'])} pagamento{'s' if len(pv['receber']) != 1 else ''} "
              "já garantido" + ("s" if len(pv["receber"]) != 1 else ""), "verde" if tot_r else None),
             ("Data com à frente", f"R$ {_br(tot_g)}", "mantenha as ações até a data com", "verde" if tot_g else None),
             ("Últimos 12 meses", f"R$ {_br(sum(v for _, v in pv['meses']))}", "com a quantidade de hoje", None)])
    eventos = [("g", x) for x in pv["garantir"]] + [("r", x) for x in pv["receber"]]
    resto_ = eventos[8:]
    eventos = eventos[:8]
    if eventos:
        h = ""
        for k_, x in eventos:
            if k_ == "g":
                h += (f'<div class="cxa"><div class="cx-d" style="background:rgba(31,138,76,.14);color:#1f8a4c">'
                      f'{dt_(x["data_com"])}<small>data com</small></div><div><b>{x["t"]}</b> · {esc(x["tipo"])} de '
                      f'R$&nbsp;{_br(x["por_acao"], 4).rstrip("0").rstrip(",")} por ação<br><span class="cr">'
                      f'Mantenha até {dt_(x["data_com"])}; pago em {dt_(x["pagamento"])}</span></div>'
                      f'<span class="cx-v">R$&nbsp;{_br(x["total"])}</span></div>')
            else:
                h += (f'<div class="cxa"><div class="cx-d" style="background:rgba(128,128,128,.13)">{dt_(x["pagamento"])}'
                      f'<small>pagamento</small></div><div><b>{x["t"]}</b> · {esc(x["tipo"])}<br><span class="cr">'
                      f'Data com em {" e ".join(dt_(d) for d in x["datas_com"])}: recebe se já tinha as ações</span></div>'
                      f'<span class="cx-v">R$&nbsp;{_br(x["total"])}</span></div>')
        if resto_:
            h += (f'<div class="cxa"><span class="cr">E mais {len(resto_)} pagamentos, somando '
                  f'R$&nbsp;{_br(sum(x["total"] for _, x in resto_))}, até '
                  f'{dt_(max(x["pagamento"] or x["data_com"] for _, x in resto_))}.</span></div>')
        st.markdown(h, unsafe_allow_html=True)
    else:
        st.caption("Nenhum provento anunciado e ainda não pago para as suas ações.")
    if any(v for _, v in pv["meses"]):
        nm_ = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
        xs = [f"{nm_[int(m[5:]) - 1]}/{m[2:4]}" for m, _ in pv["meses"]]
        fig = go.Figure(go.Bar(x=xs, y=[v for _, v in pv["meses"]], marker_color="#1f8a4c",
                               hovertemplate="%{x}: R$ %{y:,.2f}<extra></extra>"))
        fig.update_layout(title="Proventos por mês (últimos 12 meses)", margin=dict(l=10, r=10, t=40, b=10),
                          yaxis_tickprefix="R$ ", xaxis_type="category")
        mostrar(fig, 280, 250)
        st.caption("Valores brutos da B3, como se você tivesse a quantidade de hoje durante todo o período. JCP têm "
                   "15% de IR retido na fonte.")

    # Diversificação
    st.subheader("🧩 Onde está seu dinheiro")
    if valor > 0:
        se_ = ok.groupby("Setor")["Valor (R$)"].sum().sort_values() / valor * 100
        fig = go.Figure(go.Bar(x=se_.values, y=se_.index, orientation="h",
                               marker_color=["#c23b3b" if v > 40 else "#3b6fd6" for v in se_.values],
                               text=[f"{v:.0f}%" for v in se_.values], textposition="auto", textangle=0,
                               hovertemplate="%{y}: %{x:.0f}%<extra></extra>"))
        fig.update_layout(title="Por setor", margin=dict(l=10, r=10, t=40, b=10), xaxis_ticksuffix="%",
                          xaxis_range=[0, 100])
        mostrar(fig, 60 + 38 * len(se_) + 40, 60 + 34 * len(se_) + 40)
        igual = 100 / len(ok) if len(ok) else 100
        pa_ = ok.set_index("Ticker")["Peso %"].sort_values()
        lim_a = max(2 * igual, 20)
        fig = go.Figure(go.Bar(x=pa_.values, y=pa_.index, orientation="h",
                               marker_color=["#c23b3b" if v > lim_a else "#3b6fd6" for v in pa_.values],
                               text=[f"{v:.0f}%" for v in pa_.values], textposition="outside", textangle=0,
                               cliponaxis=False,
                               hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
        fig.add_vline(x=igual, line_dash="dot", line_color="#1f8a4c",
                      annotation_text=f"cota igual {igual:.0f}%", annotation_position="top")
        fig.update_layout(title="Por ação", margin=dict(l=10, r=10, t=50, b=10), xaxis_ticksuffix="%",
                          xaxis_range=[0, max(pa_.max() * 1.15, igual * 1.5)])
        mostrar(fig, 70 + 34 * len(pa_) + 40, 70 + 30 * len(pa_) + 40)
        st.caption("A linha verde é a cota igual de Bazin (o mesmo valor em cada ação). Barras vermelhas: setor acima "
                   "de 40% ou ação com o dobro da cota igual (ou mais de 20%).")

    # Próximo aporte
    st.subheader("💰 Próximo aporte")
    st.caption("Divide o dinheiro em cotas iguais (Bazin) entre as suas ações que ainda estão em promoção e, se a "
               "carteira tiver menos de 10 ações, as melhores da lista de promoção que você ainda não tem.")
    v_ap = st.number_input("Quanto vai investir (R$)", 0.0, 10_000_000.0, 1000.0, 100.0, key="ct_aporte")
    ap = ct.aporte(pos, pl.indicadas(tab), v_ap, NOTAS)
    if v_ap > 0 and ap.empty:
        st.info("Nenhuma ação da carteira nem da lista de promoção está abaixo do preço máximo de compra agora. "
                "Graham e Bazin esperariam: deixe o dinheiro na renda fixa até o Sr. Mercado oferecer preço.")
    elif len(ap):
        sobra = v_ap - ap["Comprar (R$)"].sum()
        st.markdown("".join(
            f'<div class="mira"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self"><b>{r["Ticker"]} ›</b></a>'
            f'<span class="cr">{"nova" if r["Situação"] == "Nova" else "aumentar"} · {r["Setor"]}</span>'
            f'<span style="margin-left:auto"><b>{r["Ações"]}</b> × R$ {_br(r["Preço (R$)"])} = '
            f'<b>R$ {_br(r["Comprar (R$)"])}</b></span></div>' for _, r in ap.iterrows()), unsafe_allow_html=True)
        st.caption(f"Total R$ {_br(ap['Comprar (R$)'].sum())} · sobra R$ {_br(sobra)} para a renda fixa. "
                   "Sugestão mecânica dos critérios dos livros, não recomendação.")

    with st.expander("✏️ Editar ou remover ações"):
        st.caption("Mude quantidades e preços na tabela, apague linhas (selecione e use a lixeira) e toque em Salvar.")
        ed = st.data_editor(ct.tabela_edicao(cart), num_rows="dynamic", width="stretch", hide_index=True,
                            key="ct_ed", column_config={
                                "Ticker": st.column_config.TextColumn(required=True),
                                "Quantidade": st.column_config.NumberColumn(min_value=0, step=1, format="%d"),
                                "Preço médio (R$)": st.column_config.NumberColumn(min_value=0.0, format="%.2f"),
                                "Comprou em": st.column_config.DateColumn("Comprou em", format="DD/MM/YYYY")})
        if st.button("Salvar alterações", type="primary", key="ct_salvar"):
            try:
                _salvar_carteira(ct.de_tabela(ed))
                st.toast("Carteira atualizada.")
                st.rerun()
            except ValueError as e:
                st.error(str(e))
    _carteira_backup(cart)


def _carteira_backup(cart):
    with st.expander("💾 Backup e privacidade"):
        st.markdown(
            "Sua carteira é salva sozinha **neste aparelho** (no armazenamento do navegador), a cada mudança. Ela "
            "não vai para nenhum servidor nem para o GitHub, por isso:\n"
            "- **não aparece em outro aparelho**;\n"
            "- o **ícone na Tela de Início e o Safari guardam carteiras separadas** (use sempre o mesmo);\n"
            "- no **modo privado** do Safari ela some ao fechar a aba;\n"
            "- o Safari pode apagá-la se o app ficar **mais de 7 dias sem ser aberto**.\n\n"
            "Para não perder, **copie o código da carteira** abaixo (por exemplo, no app Notas) e cole-o de volta "
            "se ela sumir.")
        if cart:
            st.markdown("**📋 Código da carteira** (toque no ícone de copiar)")
            st.code(ct.escrever(cart), language=None, wrap_lines=True)
        with st.form("ct_cod", clear_on_submit=True):
            cod = st.text_input("Colar código da carteira", placeholder="ex.: BBAS3:100:14.53|ITSA4:200:9.8")
            if st.form_submit_button("Restaurar com este código", width="stretch"):
                novo = ct.ler(cod)
                if not novo:
                    st.error("Código inválido. Ele tem o formato TICKER:quantidade:preço, separados por |.")
                else:
                    _salvar_carteira(novo)
                    st.session_state["cart_auth"] = True
                    st.toast(f"Carteira restaurada: {len(novo)} ações.")
                    st.rerun()
        if cart:
            st.download_button("⬇️ Baixar backup (CSV)", ct.para_csv(cart), "minha_carteira.csv", "text/csv",
                               width="stretch")
        arq = st.file_uploader("Carregar backup (CSV com Ticker, Quantidade e Preço médio)", type=["csv"],
                               key="ct_up")
        if arq is not None and st.button("Usar este arquivo como carteira", key="ct_usar"):
            try:
                novo = ct.de_csv(arq.getvalue())
                if not novo:
                    st.error("Nenhuma linha válida no arquivo.")
                else:
                    _salvar_carteira(novo)
                    st.session_state["cart_auth"] = True
                    st.toast(f"Carteira carregada: {len(novo)} ações.")
                    st.rerun()
            except ValueError as e:
                st.error(str(e))
        if cart:
            if st.checkbox("Quero apagar a carteira deste aparelho", key="ct_conf"):
                if st.button("🗑️ Apagar carteira", key="ct_apagar"):
                    _salvar_carteira([])
                    st.session_state["cart_auth"] = True
                    st.rerun()


def sincronizar_carteira():
    """Grava a carteira no aparelho (localStorage + cookie) e, numa sessão nova, devolve a guardada ao Python.

    Chamada no fim do script, para gravar o estado final de cada execução. Regras do script:
    - Python já recebeu a carteira guardada (auth): o que está na sessão vale; grava (ou apaga, se vazia).
    - Ainda não recebeu: nunca apaga. Junta o que está guardado com as compras feitas nesta sessão, grava e
      entrega o resultado ao Python. Assim, uma compra feita antes de a carteira carregar não apaga as antigas.
    - Se o aparelho não deixa gravar (modo privado, armazenamento bloqueado), avisa o Python com "!motivo".
    """
    st.markdown("<style>.st-key-ctsync{display:none!important}</style>", unsafe_allow_html=True)
    with st.container(key="ctsync"):
        st.text_input("carteira", key="ct_sync", label_visibility="collapsed")
    auth = "true" if st.session_state.get("cart_auth") else "false"
    v = ct.escrever(st.session_state.get("cart", []))
    # enquanto não carregou, um contador muda o HTML a cada execução para o script rodar de novo
    nonce = "" if st.session_state.get("cart_auth") else st.session_state.setdefault("_ct_n", 0)
    if not st.session_state.get("cart_auth"):
        st.session_state["_ct_n"] += 1
    _script(f"""<script>
(function () {{
  const K = "{ct.COOKIE}", auth = {auth}, val = "{v}", n_ = "{nonce}";
  let W = window, D = document;
  try {{ W = window.parent; D = W.document; }} catch (e) {{}}
  const ck = (x) => {{ try {{
      D.cookie = K + "=" + (x ? encodeURIComponent(x) : "") + "; path=/; SameSite=Lax; Secure; max-age=" + (x ? 34560000 : 0);
    }} catch (e) {{}} }};
  const ckLer = () => {{ try {{
      const m = D.cookie.match(new RegExp("(?:^|; )" + K + "=([^;]*)")); return m ? decodeURIComponent(m[1]) : "";
    }} catch (e) {{ return ""; }} }};
  let LS = null; try {{ LS = W.localStorage; LS.setItem(K + "_t", "1"); LS.removeItem(K + "_t"); }} catch (e) {{ LS = null; }}
  const ler = () => (LS && LS.getItem(K)) || ckLer() || "";
  const gravar = (x) => {{ try {{ if (LS) {{ if (x) LS.setItem(K, x); else LS.removeItem(K); }} }} catch (e) {{}} ck(x); }};
  const dia = (x) => /^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}$/.test(x || "") ? Date.parse(x + "T12:00:00Z") : NaN;
  const parse = (t) => {{ const o = {{}}, ord = [];
    (t || "").split("|").forEach(p => {{ const a = p.split(":"); if (a.length !== 3 && a.length !== 4) return;
      const tk = a[0], q = parseFloat(a[1]), pm = parseFloat(a[2]), d = dia(a[3]);
      if (!tk || !(q > 0) || !(pm > 0)) return;
      if (o[tk]) {{ const v1 = o[tk].q * o[tk].pm, v2 = q * pm, tot = o[tk].q + q;
        o[tk].d = (isNaN(o[tk].d) || isNaN(d)) ? NaN : (o[tk].d * v1 + d * v2) / (v1 + v2);
        o[tk].pm = (v1 + v2) / tot; o[tk].q = tot; }}
      else {{ o[tk] = {{ q: q, pm: pm, d: d }}; ord.push(tk); }} }}); return [o, ord]; }};
  const juntar = (a, b) => {{ const [o, ord] = parse(a + "|" + b);
    return ord.map(tk => tk + ":" + (+o[tk].q.toFixed(4)) + ":" + (+o[tk].pm.toFixed(4))
      + (isNaN(o[tk].d) ? "" : ":" + new Date(o[tk].d).toISOString().slice(0, 10))).join("|"); }};
  let n = 0;
  const entregar = (s) => {{
    const el = D.querySelector('.st-key-ctsync input');
    if (!el) {{ if (n++ < 240) setTimeout(() => entregar(s), 250); return; }}
    if (el.value === s) return;
    const set = Object.getOwnPropertyDescriptor(W.HTMLInputElement.prototype, 'value').set;
    set.call(el, s);
    el.dispatchEvent(new Event('input', {{ bubbles: true }}));
    el.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }}));
    el.dispatchEvent(new FocusEvent('focusout', {{ bubbles: true }}));
    el.dispatchEvent(new FocusEvent('blur', {{ bubbles: true }}));
  }};
  if (auth) {{ gravar(val); if (LS && val && LS.getItem(K) !== val) entregar("!falhou"); return; }}
  const s = ler();
  if (!s) {{
    if (!LS) {{ if (val) ck(val); entregar("!bloqueado"); return; }}
    if (val) {{ gravar(val); entregar(val); }} else entregar("~");
    return;
  }}
  const fim = val ? juntar(s, val) : s;
  gravar(fim);
  entregar(fim);
}})();
</script>""")


# ---------------- Painel do topo ----------------
_MEMO_HUMOR: dict = {}


def _humor_dados():
    """Humor do Sr. Mercado calculado uma vez por execução (painel do topo e aba Sr. Mercado)."""
    if "v" not in _MEMO_HUMOR:
        ib_ = ibov_hist()
        hist_ = sm.humor_historico(dados, ib_)
        hm_ = sm.humor(hist_, tab, taxa_rf)
        _MEMO_HUMOR["v"] = (ib_, hist_, hm_)
    return _MEMO_HUMOR["v"]


PT_CSS = """<style>
.ibx{border:1px solid rgba(128,128,128,.22);border-radius:20px;padding:14px 14px 12px;margin:4px 0 12px;text-align:left;
background:linear-gradient(170deg,var(--t) 0%,rgba(128,128,128,0) 38%);box-shadow:0 2px 12px rgba(0,0,0,.05)}
.ibx .r1{display:flex;align-items:center;justify-content:space-between;gap:8px}
.ibx .lb{font-size:.72rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.62}
.ibx .pg{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:3px 10px 3px 9px;font-size:.7rem;
font-weight:700;background:rgba(128,128,128,.13);white-space:nowrap}
.ibx .pg i{width:7px;height:7px;border-radius:50%;background:#8a8f98;flex:none}
.ibx .pg.on{background:rgba(31,138,76,.13);color:#1f8a4c}
.ibx .pg.on i{background:#1f8a4c;animation:ibpl 1.6s ease-out infinite}
@keyframes ibpl{0%{box-shadow:0 0 0 0 rgba(31,138,76,.55)}100%{box-shadow:0 0 0 7px rgba(31,138,76,0)}}
.ibx .r2{display:flex;align-items:center;flex-wrap:wrap;gap:4px 10px;margin:6px 0 2px}
.ibx .ix{font-size:2.25rem;font-weight:800;line-height:1.05;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.ibx .dv{display:inline-flex;align-items:center;gap:4px;border-radius:999px;padding:4px 11px;color:#fff;font-weight:800;
font-size:.9rem;font-variant-numeric:tabular-nums}
.ibx .pts{font-size:.78rem;font-weight:700;opacity:.7;font-variant-numeric:tabular-nums}
.ibx .st3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:10px 0 14px}
.ibx .st3 div{border-radius:12px;background:rgba(128,128,128,.08);padding:6px 9px;min-width:0}
.ibx .st3 small{display:block;font-size:.64rem;opacity:.62;font-weight:600;white-space:nowrap}
.ibx .st3 b{font-size:.95rem;font-variant-numeric:tabular-nums}
.ibx .ibr{position:absolute;opacity:0;width:0;height:0;margin:0;pointer-events:none}
.ibx .ibt{display:flex;gap:2px;background:rgba(128,128,128,.12);border-radius:11px;padding:3px;margin:0 0 10px}
.ibx .ibt label{flex:1;text-align:center;font-size:.74rem;font-weight:700;padding:4px 0;border-radius:9px;cursor:pointer;
opacity:.72;margin:0;transition:background .15s}
.ibx .ibt label:has(input:checked),.ibx .gw:not(:has(.ibr:checked)) .ibt label.d{background:#fff;color:#d64545;opacity:1;
box-shadow:0 1px 4px rgba(0,0,0,.13)}
.ibx .igc{display:none}
.ibx .gw:has(.p0:checked) .g0,.ibx .gw:has(.p1:checked) .g1,.ibx .gw:has(.p2:checked) .g2,.ibx .gw:has(.p3:checked) .g3,
.ibx .gw:not(:has(.ibr:checked)) .g1{display:block}
.ibx .igh{display:flex;justify-content:space-between;align-items:center;font-size:.76rem}
.ibx .igh span{opacity:.65}.ibx .igh b{border-radius:999px;padding:1px 8px;font-size:.74rem}
.ibx .igp{position:relative;height:104px;margin:20px 2px 32px}
.ibx .igp svg{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible}
.ibx .igl{position:absolute;left:0;right:0;border-top:1px dashed rgba(128,128,128,.2)}
.ibx .mk{position:absolute;font-size:.63rem;font-weight:800;white-space:nowrap;line-height:1;opacity:.8}
.ibx .dt{position:absolute;width:7px;height:7px;margin:-3.5px 0 0 -3.5px;border-radius:50%;background:#8a8f98;
box-shadow:0 0 0 2px #fff}
.ibx .dt.f{width:10px;height:10px;margin:-5px 0 0 -5px}
.ibx .xl{position:absolute;bottom:-26px;font-size:.62rem;opacity:.55;white-space:nowrap}
.ibx .hv{position:absolute;top:-6px;bottom:0;cursor:pointer;z-index:2}
.ibx .hv i,.ibx .hv em,.ibx .hv b{display:none;position:absolute}
.ibx .hv i{top:6px;bottom:0;border-left:1px dashed rgba(128,128,128,.75)}
.ibx .hv em{width:9px;height:9px;margin:-4.5px 0 0 -4.5px;border-radius:50%;box-shadow:0 0 0 2px #fff}
.ibx .hv b{top:-24px;background:#1f2430;color:#fff;font-size:.66rem;font-weight:700;border-radius:8px;padding:3px 8px;
white-space:nowrap;box-shadow:0 2px 8px rgba(0,0,0,.25)}
.ibx .hv:hover i,.ibx .hv:hover em,.ibx .hv:hover b{display:block}
.ibx .nt{font-size:.68rem;opacity:.58;margin-top:2px}
.ibx .sec{border-top:1px solid rgba(128,128,128,.16);margin-top:12px;padding-top:12px}
.ibx .hu{display:flex;align-items:center;gap:12px}
.ibx .hu svg{width:118px;flex:none;overflow:visible}
.ibx .hu .hn{font-size:1.25rem;font-weight:800;line-height:1.1;margin:1px 0}
.ibx .hu .hv2{font-size:.76rem;font-weight:700;opacity:.8}
.ibx .hu .ihl{font-size:.74rem;opacity:.7;line-height:1.35;margin-top:3px}
.ibx .sh{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.ibx .sh span{font-size:.72rem;opacity:.65}
.ibx .am{display:flex;gap:3px;height:12px;margin:8px 0 6px}
.ibx .am span{display:block;height:12px;border-radius:6px;min-width:6px}
.ibx .aml{display:flex;justify-content:space-between;font-size:.78rem;font-weight:700}
.ibx .ch{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px;align-items:center;font-size:.74rem}
.ibx .ch>span{opacity:.62;min-width:68px}
.ibx .ch a{border-radius:10px;padding:2px 8px;text-decoration:none!important;font-weight:700;font-size:.74rem}
.ibx .ch .dn{background:rgba(194,59,59,.11);color:#c23b3b!important}
.ibx .ch .up{background:rgba(31,138,76,.11);color:#1f8a4c!important}
.ibx details.mp{margin-top:10px}
.ibx details.mp summary{list-style:none;cursor:pointer;font-size:.76rem;font-weight:700;color:#d64545;display:inline-flex;
align-items:center;gap:4px}
.ibx details.mp summary::-webkit-details-marker{display:none}
.ibx details.mp summary i{font-style:normal;transition:transform .2s;display:inline-block}
.ibx details.mp[open] summary i{transform:rotate(180deg)}
.ibx .mpg{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px;margin-top:8px}
@media (min-width:700px){.ibx .mpg{grid-template-columns:repeat(10,minmax(0,1fr))}}
.ibx .mpg a{border-radius:9px;padding:6px 2px 5px;text-align:center;text-decoration:none!important;line-height:1.15;min-width:0}
.ibx .mpg a b{display:block;font-size:.7rem;letter-spacing:-.01em}
.ibx .mpg a small{font-size:.64rem;font-weight:700;font-variant-numeric:tabular-nums}
.ibx .mpl{display:flex;justify-content:space-between;font-size:.62rem;opacity:.58;margin-top:5px}
.ibx .fr{display:flex;gap:10px;align-items:flex-start;border-radius:14px;padding:10px 12px;margin-top:12px;
background:rgba(128,128,128,.07);font-size:.86rem;line-height:1.5}
.ibx .fr .ifi{font-size:1.25rem;line-height:1.2}
.ibx .fr a{font-weight:800;text-decoration:none!important;color:#d64545!important}
</style>"""

_MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
_HUMOR_CURTO = {
    "Eufórico": "Quase tudo subiu. Para Graham, hora de cautela, não de pressa.",
    "Otimista": "Promoções são raras: compre só abaixo do preço máximo.",
    "Indeciso": "As oportunidades aparecem ação por ação.",
    "Pessimista": "Boas empresas começam a aparecer com desconto.",
    "Deprimido": "Para Graham, o melhor momento para quem tem caixa.",
}


def _rgba_hex(hx, a):
    hx = hx.lstrip("#")
    return f"rgba({int(hx[0:2], 16)},{int(hx[2:4], 16)},{int(hx[4:6], 16)},{a})"


def _tx(x):
    """Desloca rótulos perto das bordas para não saírem do gráfico."""
    return 4 if x < 10 else 96 if x > 90 else 50


def _ib_grafico(s, i, titulo, fdat, fx):
    """Gráfico de área do Ibovespa em HTML/SVG: máxima, mínima, eixo de datas e toque para ver o valor de cada dia."""
    s = s.dropna()
    v = s.values.astype(float)
    n = len(v)
    lo, hi = float(v.min()), float(v.max())
    rng = (hi - lo) or 1.0
    xs = np.linspace(0, 100, n)
    ys = 8 + (hi - v) / rng * 84
    chg = (v[-1] / v[0] - 1) * 100
    cor = "#1f8a4c" if chg >= 0 else "#c23b3b"
    pts = " ".join(f"{x * 10:.1f},{y:.2f}" for x, y in zip(xs, ys))
    h = (f'<div class="igc g{i}"><div class="igh"><span>{titulo}</span>'
         f'<b style="background:{_rgba_hex(cor, .12)};color:{cor}">{_pct(chg, 1)}</b></div><div class="igp">'
         f'<div class="igl" style="top:8%"></div><div class="igl" style="top:50%"></div><div class="igl" style="top:92%"></div>'
         f'<svg viewBox="0 0 1000 100" preserveAspectRatio="none"><defs><linearGradient id="ibg{i}" x1="0" x2="0" y1="0" y2="1">'
         f'<stop offset="0" stop-color="{cor}" stop-opacity=".30"/><stop offset="1" stop-color="{cor}" stop-opacity="0"/>'
         f'</linearGradient></defs><polygon points="0,100 {pts} 1000,100" fill="url(#ibg{i})"/>'
         f'<polyline points="{pts}" fill="none" stroke="{cor}" stroke-width="2.2" stroke-linejoin="round" '
         f'vector-effect="non-scaling-stroke"/></svg>')
    imx, imn = int(v.argmax()), int(v.argmin())
    for j, rot, cima in ((imx, "máx", True), (imn, "mín", False)):
        x, y = xs[j], ys[j]
        h += (f'<div class="dt" style="left:{x:.2f}%;top:{y:.2f}%"></div><div class="mk" style="left:{x:.2f}%;top:{y:.2f}%;'
              f'transform:translate(-{_tx(x)}%,{"calc(-100% - 7px)" if cima else "7px"})">{rot} {_br(v[j], 0)}</div>')
    h += (f'<div class="dt f" style="left:100%;top:{ys[-1]:.2f}%;background:{cor}"></div>')
    for f_ in (.1, .37, .63, .9):
        j = int(round(f_ * (n - 1)))
        h += f'<div class="xl" style="left:{xs[j]:.2f}%;transform:translateX(-{_tx(xs[j])}%)">{fx(s.index[j])}</div>'
    idx = sorted(set(np.linspace(0, n - 1, min(n, 56)).round().astype(int)))
    for k, j in enumerate(idx):
        a = 0 if k == 0 else (xs[idx[k - 1]] + xs[j]) / 2
        b = 100 if k == len(idx) - 1 else (xs[j] + xs[idx[k + 1]]) / 2
        w = max(b - a, .01)
        off = (xs[j] - a) / w * 100
        h += (f'<div class="hv" style="left:{a:.2f}%;width:{w:.2f}%"><i style="left:{off:.1f}%"></i>'
              f'<em style="left:{off:.1f}%;top:calc(6px + {ys[j]:.2f}% * .94);background:{cor}"></em>'
              f'<b style="left:{off:.1f}%;transform:translateX(-{_tx(xs[j])}%)">{fdat(s.index[j])} · {_br(v[j], 0)}</b></div>')
    return h + '</div></div>'


def _ib_medidor(valor):
    """Medidor em semicírculo do humor do Sr. Mercado (0 = eufórico à esquerda, 100 = deprimido à direita)."""
    import math
    cx, cy, r = 60, 60, 48

    def pt(ang, rr=r):
        a = math.radians(ang)
        return cx + rr * math.cos(a), cy - rr * math.sin(a)
    h = '<svg viewBox="0 0 120 72">'
    for k, (_, nome, cor) in enumerate(sm.FAIXAS):
        a1, a2 = 180 - k * 36 - 1.6, 180 - (k + 1) * 36 + 1.6
        x1, y1 = pt(a1)
        x2, y2 = pt(a2)
        h += (f'<path d="M{x1:.2f} {y1:.2f} A{r} {r} 0 0 1 {x2:.2f} {y2:.2f}" fill="none" stroke="{cor}" '
              f'stroke-width="11" opacity=".9"/>')
    ang = 180 - min(max(valor, 0), 100) * 1.8
    xn, yn = pt(ang, r - 15)
    h += (f'<line x1="{cx}" y1="{cy}" x2="{xn:.2f}" y2="{yn:.2f}" stroke="currentColor" stroke-width="3.2" '
          f'stroke-linecap="round"/><circle cx="{cx}" cy="{cy}" r="5.5" fill="currentColor"/>'
          f'<text x="4" y="71" font-size="7.5" fill="currentColor" opacity=".6">eufórico</text>'
          f'<text x="116" y="71" font-size="7.5" fill="currentColor" opacity=".6" text-anchor="end">deprimido</text></svg>')
    return h


def painel_topo():
    from html import escape as esc
    import re
    ib_, hist_, hm = _humor_dados()
    ok = ib_ is not None and len(ib_) > 22
    ib_dia = (ib_.iloc[-1] / ib_.iloc[-2] - 1) * 100 if ok else np.nan
    ib_pts = ib_.iloc[-1] - ib_.iloc[-2] if ok else np.nan
    ib_mes = (ib_.iloc[-1] / ib_.iloc[-22] - 1) * 100 if ok else np.nan
    ib_ano = (ib_.iloc[-1] / ib_.iloc[-253] - 1) * 100 if ok and len(ib_) > 253 else np.nan
    ib_max = (ib_.iloc[-1] / ib_.iloc[-252:].max() - 1) * 100 if ok else np.nan
    estado, txt_pregao = ptl.pregao()
    try:                             # data do último ponto do Ibovespa: "hoje" só se for de hoje
        d_ib = pd.Timestamp(ib_.index[-1]).date() if ok else None
    except (TypeError, ValueError):
        d_ib = None
    hoje_ib = pd.Timestamp.now(tz="America/Sao_Paulo").date()
    rot_ib = "hoje" if d_ib is None or d_ib >= hoje_ib else f"em {d_ib:%d/%m}"
    amp = ptl.amplitude(tab)
    quedas, altas = ptl.extremos(tab)
    ind = pl.indicadas(tab)
    dest = None
    if len(ind):
        dest = ind.assign(N=ind["Ticker"].map(NOTAS["Nota"])).sort_values("N", ascending=False).iloc[0]["Ticker"]
    ult = pd.to_datetime(tab["Data"]).max() if "Data" in tab else None
    sobe = pd.notna(ib_dia) and ib_dia >= 0
    cor_d = "#1f8a4c" if sobe else "#c23b3b"
    chip_txt, _, nota_pregao = txt_pregao.partition(":")
    h = (PT_CSS + f'<div class="ibx" style="--t:{_rgba_hex(cor_d, .10) if ok else "rgba(128,128,128,.06)"}">'
         f'<div class="r1"><span class="lb">Ibovespa</span><span class="pg{" on" if estado == "aberto" else ""}"><i></i>'
         f'{esc(chip_txt.strip())}</span></div>')
    if ok:
        def cv(x):
            return "#1f8a4c" if x >= 0 else "#c23b3b"
        h += (f'<div class="r2"><span class="ix">{_br(ib_.iloc[-1], 0)}</span>'
              f'<span class="dv" style="background:{cor_d}">{"▲" if sobe else "▼"} {_pct(ib_dia, 2)}</span>'
              f'<span class="pts" style="color:{cor_d}">{"+" if ib_pts >= 0 else "−"}{_br(abs(ib_pts), 0)} pts {rot_ib}</span></div>'
              '<div class="st3">'
              f'<div><small>1 mês</small><b style="color:{cv(ib_mes)}">{_pct(ib_mes, 1)}</b></div>'
              + (f'<div><small>12 meses</small><b style="color:{cv(ib_ano)}">{_pct(ib_ano, 1)}</b></div>'
                 if pd.notna(ib_ano) else '<div><small>12 meses</small><b>—</b></div>')
              + f'<div><small>Da máxima (1 ano)</small><b style="color:{cv(ib_max) if ib_max < -0.05 else "inherit"}">'
              f'{_pct(ib_max, 1) if ib_max < -0.05 else "na máxima"}</b></div></div>')
        per = [("1M", ib_.iloc[-22:], "Último mês", lambda d: f"{d:%d/%m}", lambda d: f"{d:%d/%m}"),
               ("3M", ib_.iloc[-63:], "Últimos 3 meses", lambda d: f"{d:%d/%m}", lambda d: f"{d:%d/%m}"),
               ("1A", ib_.iloc[-253:], "Últimos 12 meses", lambda d: f"{d:%d/%m/%y}",
                lambda d: f"{_MESES[d.month - 1]}/{d:%y}"),
               ("5A", ib_, "Últimos 5 anos", lambda d: f"{d:%d/%m/%y}", lambda d: f"{d:%Y}")]
        h += '<div class="gw"><div class="ibt">' + "".join(
            f'<label class="{"d" if k == 1 else ""}"><input type="radio" name="ibper" class="ibr p{k}">{rot}</label>'
            for k, (rot, *_r) in enumerate(per)) + '</div>'
        h += "".join(_ib_grafico(s_, k, tit, fd, fx) for k, (_, s_, tit, fd, fx) in enumerate(per)) + '</div>'
    else:
        h += '<div class="r2"><span class="ix">—</span></div><div class="nt">Sem dados do índice agora.</div>'
    nota_pregao = nota_pregao.strip()
    h += (f'<div class="nt">{esc(nota_pregao[:1].upper() + nota_pregao[1:] if nota_pregao else txt_pregao)}'
          + (f' · última cotação {ult:%d/%m/%Y}' if ult is not None and pd.notna(ult) else "") + '</div>')
    # humor
    if hm:
        dif = hm["valor"] - hm["um_mes"] if pd.notna(hm.get("um_mes", np.nan)) else np.nan
        comp = ""
        if pd.notna(dif):
            comp = (" · igual a 1 mês atrás" if abs(dif) < 1 else
                    f' · {"▲" if dif > 0 else "▼"} {abs(dif):.0f} em 1 mês')
        h += (f'<div class="sec hu"><div style="color:inherit">{_ib_medidor(hm["valor"])}</div><div>'
              f'<div class="lb">Humor do Sr. Mercado</div><div class="hn" style="color:{hm["cor"]}">{esc(hm["faixa"])}</div>'
              f'<div class="hv2">{hm["valor"]:.0f} de 100{comp}</div>'
              f'<div class="ihl">{esc(_HUMOR_CURTO.get(hm["faixa"], ""))}</div></div></div>')
    # ações do app hoje
    if amp["n"]:
        h += (f'<div class="sec"><div class="sh"><b style="font-size:.9rem">Ações do app {ROT_DIA if rot_ib == "hoje" else rot_ib}</b>'
              f'<span>mediana {_pct(amp["mediana"], 2)}</span></div><div class="am">')
        for qt, pc_, cor in ((amp["sobem"], amp["pct_sobem"], "#1f8a4c"),
                             (amp["estaveis"], 100 - amp["pct_sobem"] - amp["pct_caem"], "rgba(128,128,128,.4)"),
                             (amp["caem"], amp["pct_caem"], "#c23b3b")):
            if qt:
                h += f'<span style="flex:{pc_:.2f} 1 0;background:{cor}"></span>'
        h += (f'</div><div class="aml"><span style="color:#1f8a4c">▲ {amp["sobem"]} sobem</span>'
              f'<span style="opacity:.6;font-weight:600">{amp["estaveis"]} estáve{"l" if amp["estaveis"] == 1 else "is"}</span>'
              f'<span style="color:#c23b3b">▼ {amp["caem"]} caem</span></div>')
        if quedas:
            h += '<div class="ch"><span>Mais caem</span>' + "".join(
                f'<a class="dn" href="{link_acao(t)}" target="_self">{esc(t)} {_pct(v, 1)}</a>' for t, v in quedas) + '</div>'
        if altas:
            h += '<div class="ch"><span>Mais sobem</span>' + "".join(
                f'<a class="up" href="{link_acao(t)}" target="_self">{esc(t)} {_pct(v, 1)}</a>' for t, v in altas) + '</div>'
        d_ = tab[["Ticker", "Dia %"]].dropna().sort_values("Dia %")
        cel = ""
        for r in d_.itertuples():
            vv = r._2
            if abs(vv) < 0.05:
                bg, fg = "rgba(128,128,128,.14)", "inherit"
            else:
                base = "#1f8a4c" if vv > 0 else "#c23b3b"
                a_ = 0.13 + 0.72 * min(abs(vv) / 3, 1)
                escuro = "#11532e" if vv > 0 else "#8a1f1f"
                bg, fg = _rgba_hex(base, round(a_, 2)), ("#fff" if a_ >= 0.62 else escuro)
            cel += (f'<a href="{link_acao(r.Ticker)}" target="_self" style="background:{bg};color:{fg}">'
                    f'<b>{esc(r.Ticker)}</b><small>{_pct(vv, 1)}</small></a>')
        h += (f'<details class="mp"><summary>Ver o mapa das {len(d_)} ações <i>▾</i></summary><div class="mpg">{cel}</div>'
              '<div class="mpl"><span>◀ caíram mais</span><span>cor mais forte = variação maior</span>'
              '<span>subiram mais ▶</span></div></details></div>')
    # resumo
    fr = ptl.frase(ib_dia, amp, hm, len(ind), dest, ref=None if rot_ib == "hoje" else rot_ib.removeprefix("em "))
    fr = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(fr))
    if dest:
        fr = fr.replace(f"<b>{esc(dest)}</b>", f'<a href="{link_acao(dest)}" target="_self">{esc(dest)}</a>')
    ic = "📈" if pd.notna(ib_dia) and ib_dia >= 0.3 else "📉" if pd.notna(ib_dia) and ib_dia <= -0.3 else "⚖️"
    h += f'<div class="fr"><span class="ifi">{ic}</span><div>{fr}</div></div></div>'
    st.markdown(h, unsafe_allow_html=True)

    dois = ind[ind["Selo"] == "Graham + Bazin"] if len(ind) else ind
    dep = tab[tab["Sr. Mercado"].str.startswith("Sr. Mercado deprimido")]
    caiu20 = acoes_onde(tab["Da máx. 52s %"] <= -20)
    atalhos([("🏷️", "Em promoção", len(ind), "indicadas pelos livros", "#1f8a4c",
              list(ind["Ticker"]) if len(ind) else []),
             ("📚", "Os dois livros", len(dois), "aprovadas por Graham e Bazin", "#3b6fd6",
              list(dois["Ticker"]) if len(dois) else []),
             ("🎭", "Sr. Mercado deprimido", len(dep), "caíram e têm valor", "#7c3aed", list(dep["Ticker"])),
             ("📉", "Caíram 20% ou mais", len(caiu20), "desde a máxima de 52 semanas", "#c23b3b", caiu20)])
    with st.expander("📊 Mais indicadores do dia"):
        vol = tab["Volume x média"] >= 2 if "Volume x média" in tab else pd.Series(False, index=tab.index)
        perto_min = tab["Preço (R$)"] <= tab["Mín. 52s (R$)"] * 1.03
        atalhos([("🔻", "Em queda hoje", f"{(tab['Dia %'] < 0).sum()}", f"de {len(tab)} ações", "#c23b3b",
                  acoes_onde(tab["Dia %"] < 0)),
                 ("〰️", "Abaixo da MM200", f"{(tab['vs MM200 %'] < 0).sum()}", "tendência de baixa", "#b7791f",
                  acoes_onde(tab["vs MM200 %"] < 0)),
                 ("🌡️", "Sobrevendidas", f"{(tab['RSI 14'] < 30).sum()}", "RSI abaixo de 30", "#7c3aed",
                  acoes_onde(tab["RSI 14"] < 30)),
                 ("🔊", "Volume 2× a média", f"{int(vol.sum())}", "pode haver notícia", "#3b6fd6", acoes_onde(vol)),
                 ("⬇️", "Perto da mínima", f"{int(perto_min.sum())}", "até 3% da mínima de 52 semanas", "#6b7280",
                  acoes_onde(perto_min))], col="Dia %", rot_col="hoje")
        st.caption("Indicadores técnicos servem só de contexto: Bazin chama a decisão por gráficos de “tecnomania”.")


AT_CSS = """<style>
.atg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin:4px 0 12px}
@media (min-width:900px){.atg{grid-template-columns:repeat(4,minmax(0,1fr))}.atg.c5{grid-template-columns:repeat(5,minmax(0,1fr))}
.atg.c6,.atg.c3{grid-template-columns:repeat(3,minmax(0,1fr))}}
.at{border:1px solid rgba(128,128,128,.2);border-radius:16px;padding:11px 12px 10px;text-align:left;
box-shadow:0 2px 8px rgba(0,0,0,.04);min-width:0}
.at[open]{grid-column:1/-1}
.at summary{list-style:none;cursor:pointer}.at summary::-webkit-details-marker{display:none}
.at .tp{display:flex;align-items:center;justify-content:space-between;gap:6px}
.at .ic{width:34px;height:34px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:1.15rem}
.at .n{font-size:1.75rem;font-weight:800;line-height:1;font-variant-numeric:tabular-nums;white-space:nowrap;
letter-spacing:-.01em}
.at .t{font-weight:800;font-size:.86rem;margin-top:8px;line-height:1.2}
.at .s{font-size:.72rem;opacity:.68;margin-top:1px;line-height:1.25}
.at .pv{display:flex;align-items:center;gap:4px;margin-top:8px;min-height:20px;flex-wrap:nowrap;overflow:hidden}
.at .pv span{font-size:.66rem;font-weight:700;border-radius:8px;padding:2px 6px;white-space:nowrap}
.at .pv em{font-style:normal;font-size:.66rem;opacity:.6;white-space:nowrap}
.at .pv i{margin-left:auto;font-style:normal;font-size:.8rem;opacity:.55;transition:transform .2s}
.at[open] .pv span,.at[open] .pv em{display:none}.at[open] .pv i{transform:rotate(180deg)}
.at[open] .pv{min-height:0;margin-top:0;position:relative;top:-14px;height:0;overflow:visible}
.at .ls{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px;padding-top:9px;border-top:1px solid rgba(128,128,128,.15)}
.at .ls a{display:inline-flex;align-items:baseline;gap:4px;border-radius:10px;padding:3px 9px;font-size:.8rem;font-weight:800;
text-decoration:none!important;border:1px solid}
.at .ls a small{font-size:.68rem;font-weight:600;opacity:.75}
.at .vz{font-size:.72rem;opacity:.68;margin-top:8px;line-height:1.3}
</style>"""


def _rgba(hx, a):
    hx = hx.lstrip("#")
    return f"rgba({int(hx[0:2], 16)},{int(hx[2:4], 16)},{int(hx[4:6], 16)},{a})"


def _tam_num(txt):
    """Número grande dos cartões: diminui com o tamanho do texto para caber numa linha."""
    n = len(txt)
    return 1.75 if n <= 5 else 1.5 if n <= 7 else 1.3 if n <= 8 else 1.15


def atalhos(itens, col="Da máx. 52s %", rot_col="da máx."):
    """Cartões de atalho: ícone, número grande, os primeiros tickers e, ao tocar, a lista completa.
    itens: (ícone, título, número, legenda, cor, tickers[, opções]); opções: vals = {ticker: texto ao lado}
    e vazio = texto quando não há lista."""
    from html import escape as esc
    t_ = tab.set_index("Ticker")
    h = AT_CSS + f'<div class="atg{ {3: " c3", 5: " c5", 6: " c6"}.get(len(itens), "")}">'
    for it in itens:
        ic, tit, num, sub, cor, tks = it[:6]
        op = it[6] if len(it) > 6 else {}
        topo = (f'<div class="tp"><span class="ic" style="background:{_rgba(cor, .13)}">{ic}</span>'
                f'<b class="n" style="color:{cor};font-size:{_tam_num(str(num))}rem">{esc(str(num))}</b></div>'
                f'<div class="t">{esc(tit)}</div><div class="s">{esc(sub)}</div>')
        fundo = f'background:linear-gradient(160deg,{_rgba(cor, .09)} 0%,{_rgba(cor, 0)} 55%)'
        if not tks:
            vz_ = op.get("vazio", "nenhuma hoje")
            h += f'<div class="at" style="{fundo}">{topo}' + (f'<div class="vz">{esc(vz_)}</div>' if vz_ else "") + '</div>'
            continue
        pv = "".join(f'<span style="background:{_rgba(cor, .12)};color:{cor}">{esc(t)}</span>' for t in tks[:2])
        if len(tks) > 2:
            pv += f'<em>+{len(tks) - 2}</em>'
        ls = ""
        for t in tks:
            if "vals" in op:
                txt = op["vals"].get(t, "")
            else:
                v_ = t_.loc[t, col] if t in t_.index and col in t_.columns else np.nan
                txt = f"{_pct(v_, 0)} {rot_col}" if pd.notna(v_) else ""
            ls += (f'<a class="tk" href="{link_acao(t)}" target="_self" style="border-color:{_rgba(cor, .35)};'
                   f'background:{_rgba(cor, .06)};color:{cor}">{esc(t)}'
                   + (f'<small>{esc(txt)}</small>' if txt else "") + '</a>')
        h += (f'<details class="at" style="{fundo}"><summary>{topo}<div class="pv">{pv}<i>▾</i></div></summary>'
              f'<div class="ls">{ls}</div></details>')
    st.markdown(h + '</div>', unsafe_allow_html=True)


LB_CSS = """<style>
.lvb{text-align:left}
.lvb .vd{border-radius:12px;padding:10px 12px;margin:2px 0 10px}
.lvb .vd b{display:block;font-size:1rem}
.lvb .sec{margin:12px 0 4px;font-weight:700;font-size:.95rem}
.lvb .sub{font-size:.8rem;opacity:.7;margin:-2px 0 6px}
.lvb .it{display:flex;gap:8px;align-items:flex-start;padding:4px 0;border-bottom:1px solid rgba(128,128,128,.12);
font-size:.9rem;text-align:left}
.lvb .it:last-child{border-bottom:none}.lvb .it .ic{flex:none;width:1.2rem;text-align:center}
.lvb .it .dt{display:block;font-size:.78rem;opacity:.7}
.lvb .ct{background:rgba(128,128,128,.1);border-radius:8px;padding:6px 10px;font-size:.84rem;margin:4px 0;text-align:left}
.lvb .sc{display:flex;gap:3px;margin:4px 0 2px}.lvb .sc i{flex:1;height:7px;border-radius:3px}
.lvb .yr{display:grid;grid-template-columns:3rem 1fr 3.2rem;gap:4px 8px;align-items:center;font-size:.85rem}
.lvb .yr .bx{position:relative;height:12px;border-radius:6px;background:rgba(128,128,128,.13)}
.lvb .yr .bx i{position:absolute;left:0;top:0;height:12px;border-radius:6px}
.lvb .yr .bx u{position:absolute;top:-3px;width:2px;height:18px;background:#333;text-decoration:none}
.lvb .lc{border-left:3px solid;padding:6px 10px;margin:12px 0 2px;font-size:.88rem;font-style:italic;text-align:left}
</style>"""
_LV_COR = {"bom": "#1f8a4c", "atencao": "#d07a00", "ruim": "#c23b3b", "neutro": "#6b7280"}
_LV_IC = {"bom": "🟢", "atencao": "🟡", "ruim": "🔴", "neutro": "⚪"}


def _lv_veredito(v):
    tom, tit, txt = v
    c = _LV_COR[tom]
    return (f'<div class="vd" style="background:{c}14;border:1px solid {c}55"><b style="color:{c}">'
            f'{_LV_IC[tom]} {tit}</b>{txt[:1].upper() + txt[1:]}</div>')


def _lv_item(tom, txt, det=""):
    import re as _re
    det = _re.sub(r"(\d)\.(\d)", r"\1,\2", det or "")
    ic = {"bom": "✅", "ruim": "❌", "neutro": "➖", "atencao": "⚠️", None: "➖", True: "✅", False: "❌"}.get(tom, "➖")
    return (f'<div class="it"><span class="ic">{ic}</span><span>{txt}'
            + (f'<span class="dt">{det}</span>' if det else "") + '</span></div>')


def _lv_placar(n, tot):
    return '<div class="sc">' + "".join(
        f'<i style="background:{"#1f8a4c" if k < n else "rgba(128,128,128,.2)"}"></i>' for k in range(tot)) + '</div>'


def bloco_graham(g):
    h = LB_CSS + '<div class="lvb">' + _lv_veredito(g["veredito"])
    h += (f'<div class="sec">🛡️ A empresa é sólida? <span style="font-weight:400">· {g["n_def"]} de 7</span></div>'
          '<div class="sub">Os 7 critérios do investidor defensivo (cap. 14)</div>' + _lv_placar(g["n_def"], 7))
    for nome_, v_, t_ in g["solidez"]:
        h += _lv_item(v_, nome_, t_)
    h += (f'<div class="it"><span class="ic">🧭</span><span>No perfil <b>empreendedor</b> (cap. 15), mais flexível: '
          f'{g["n_emp"]} de {g["tot_emp"]}' + (f'<span class="dt">falha em {", ".join(g["falha_emp"]).lower()}</span>'
                                               if g["falha_emp"] else '<span class="dt">passa em todos</span>')
          + '</span></div>')
    h += ('<div class="sec">🧮 O preço é bom?</div><div class="sub">Margem de segurança (cap. 20)</div>')
    for tom_, t_ in g["preco"]:
        h += f'<div class="ct">{t_}</div>' if tom_ == "conta" else _lv_item(tom_, t_)
    h += '<div class="sec">🎭 E o Sr. Mercado?</div><div class="sub">O sócio de humor instável (cap. 8)</div>'
    h += _lv_item(g["sr"][0], g["sr"][1])
    h += f'<div class="lc" style="border-color:#3b6fd6">📘 {g["licao"]}</div></div>'
    st.markdown(h, unsafe_allow_html=True)


def bloco_bazin(b):
    h = LB_CSS + '<div class="lvb">' + _lv_veredito(b["veredito"])
    if b["rend"]:
        mx = max([y for _, y, _ in b["rend"] if pd.notna(y)] + [b["dy_min"] * 1.6])
        h += ('<div class="sec">💰 Quanto a empresa paga?</div>'
              f'<div class="sub">Dividend yield de cada ano; a marca preta é o mínimo de {b["dy_min"]:g}%</div>'
              '<div class="yr">')
        for a_, y_, d_ in b["rend"]:
            w = (y_ / mx * 100) if pd.notna(y_) else 0
            cor = "#1f8a4c" if pd.notna(y_) and y_ >= b["dy_min"] else "#d07a00"
            h += (f'<span>{a_}</span><div class="bx"><i style="width:{w:.0f}%;background:{cor}"></i>'
                  f'<u style="left:{b["dy_min"] / mx * 100:.0f}%"></u></div>'
                  f'<b style="color:{cor}">{_pct(y_, 1).lstrip("+") if pd.notna(y_) else "—"}</b>'
                  f'<span></span><span class="cr" style="margin-top:-4px">R$ {_br(d_)} por ação</span><span></span>')
        h += '</div>'
        if pd.notna(b["dy12"]):
            h += _lv_item("bom" if b["dy12"] >= b["dy_min"] else "ruim",
                          f"Nos últimos 12 meses: {_br(b['dy12'], 1)}% sobre o preço de hoje")
    if b["teto"]:
        h += '<div class="sec">🎯 Até quanto pagar?</div><div class="sub">O preço teto de Bazin</div>'
        for tom_, t_ in b["teto"]:
            h += f'<div class="ct">{t_}</div>' if tom_ == "conta" else _lv_item(tom_, t_)
    ok_ = sum(v is True for _, v, _ in b["criterios"])
    h += (f'<div class="sec">📋 Os critérios do livro <span style="font-weight:400">· {ok_} de '
          f'{len(b["criterios"])}</span></div>' + _lv_placar(ok_, len(b["criterios"])))
    for n_, v_, t_ in b["criterios"]:
        h += _lv_item(v_, n_, t_)
    if b["renda"]:
        h += f'<div class="sec">💵 Quanto renderia</div><div class="ct">{b["renda"]}</div>'
    h += '<div class="sec">🚪 Quando Bazin venderia</div>'
    for t_ in b["venda"]:
        h += _lv_item("neutro", t_)
    h += f'<div class="lc" style="border-color:#1f8a4c">📗 {b["licao"]}</div></div>'
    st.markdown(h, unsafe_allow_html=True)


PF_CSS = """<style>
.pfx{text-align:left}
.pfx .sd{border-radius:12px;padding:10px 12px;margin:2px 0 10px}
.pfx .sd b{display:block}
.pfx .br{display:flex;height:10px;border-radius:5px;overflow:hidden;margin:8px 0 4px}
.pfx .bl{display:flex;justify-content:space-between;font-size:.8rem}
.pfx .mi{display:grid;grid-template-columns:auto 1fr;gap:4px 8px;font-size:.86rem;margin-top:8px}
.pfx .hd{font-weight:700;margin:14px 0 4px;font-size:.95rem}
.pfx .pp{padding:7px 0 7px 10px;border-left:3px solid;margin:6px 0;text-align:left}
.pfx .pp .tt{font-weight:600;font-size:.92rem}
.pfx .pp .wh{font-size:.82rem;opacity:.75;margin-top:2px}
.pfx .pp .tg{display:inline-block;font-size:.68rem;font-weight:700;border-radius:8px;padding:0 6px;margin-right:6px;
background:rgba(128,128,128,.15);vertical-align:middle}
.pfx .pp .ps{float:right;font-size:.7rem;letter-spacing:1px;margin-left:6px}
.pfx .pp .ac{font-size:.8rem;margin-top:4px;padding:4px 8px;border-radius:8px;background:rgba(208,122,0,.08)}
.pfx .pp .fo{font-size:.68rem;opacity:.55;margin-top:3px}
.pfx .tm{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;margin:8px 0 2px}
.pfx .tm div{border:1px solid rgba(128,128,128,.2);border-radius:10px;padding:6px 8px;font-size:.78rem;line-height:1.3}
.pfx .tm div b{display:block;font-size:.84rem;margin-bottom:2px}
.pfx .tm div .n{float:right;font-size:.74rem;font-weight:700}
.pfx .lv{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px}
.pfx .lv div{border-radius:10px;padding:7px 9px;font-size:.8rem;line-height:1.35;background:rgba(128,128,128,.07)}
.pfx .lv div b{display:block;margin-bottom:2px}
</style>"""
_PF_ICONE = {"Lucro": "💼", "Solidez": "🏦", "Dividendos": "💵", "Preço": "🏷️", "Mercado": "🎭", "Notícias": "📰"}


def _pf_item(p, cor):
    import re as _re
    from html import escape as esc
    peso = "●" * p["peso"] + "○" * (3 - p["peso"])
    return (f'<div class="pp" style="border-color:{cor}"><span class="ps" style="color:{cor}" '
            f'title="peso para os livros">{peso}</span><div class="tt"><span class="tg">{_PF_ICONE.get(p["tema"], "")} '
            f'{p["tema"]}</span>{esc(p["titulo"])}</div><div class="wh">'
            f'{esc(_re.sub(r"(\d)\.(\d)", r"\1,\2", p["porque"]))}</div>'
            + (f'<div class="ac">👀 <b>Acompanhe:</b> {esc(p["acomp"])}</div>' if p.get("acomp") else "")
            + (f'<div class="fo">Fonte: {esc(p["fonte"])}</div>' if p.get("fonte") else "") + '</div>')


def pontos_fortes_atencao(tk):
    from html import escape as esc
    l_ = tab.set_index("Ticker").loc[tk]
    e_ = _queda(tk)
    idx_ = tab.index[tab["Ticker"] == tk][0]
    par_ = tab[GRUPO == GRUPO.get(idx_)] if GRUPO.get(idx_) is not None else tab.iloc[0:0]
    plp = par_["P/L"][par_["P/L"] > 0] if "P/L" in par_ else pd.Series(dtype=float)
    setor_ = {"P/L": float(plp.median()) if len(plp) else np.nan, "n": len(plp)}
    try:
        prox_ = of.proventos_b3(do.proventos(tk), float(l_["Preço (R$)"]), pd.Timestamp.today().date()).get("proxima")
    except Exception:
        prox_ = None
    bons_ = [d_ for d_ in (e_ or {}).get("todos_docs", []) if d_.get("tom") == "bom" and d_.get("tema") != "Dividendos e JCP"]
    pf = pc.pontos(l_, aval[tk], avb[tk], fund.get(tk, {}), qd.lucro_recente(fund.get(tk, {})), setor_,
                   (e_ or {}).get("negativos", []), (e_ or {}).get("partes", {}).get("Própria empresa", np.nan),
                   taxa_rf, dy_min, {"prox": prox_, "bons": bons_})
    nf, na = len(pf["fortes"]), len(pf["atencao"])
    tot = (pf["peso_f"] + pf["peso_a"]) or 1
    c = {"bom": "#1f8a4c", "atencao": "#d07a00", "ruim": "#c23b3b"}[pf["saldo"][0]]
    h = PF_CSS + '<div class="pfx">'
    h += (f'<div class="sd" style="background:{c}14;border:1px solid {c}55"><b style="color:{c}">⚖️ {pf["saldo"][1]}</b>'
          f'<div class="br"><span style="width:{pf["peso_f"] / tot * 100:.0f}%;background:#1f8a4c"></span>'
          f'<span style="width:{pf["peso_a"] / tot * 100:.0f}%;background:#d07a00"></span></div>'
          f'<div class="bl"><span style="color:#1f8a4c">✅ {nf} ponto{"s" if nf != 1 else ""} forte{"s" if nf != 1 else ""}</span>'
          f'<span style="color:#d07a00">⚠️ {na} de atenção</span></div>')
    mi = []
    if pf["fortes"]:
        mi.append(("💪 Maior força:", pf["fortes"][0]["titulo"]))
    if pf["atencao"]:
        mi.append(("🚩 Maior risco:", pf["atencao"][0]["titulo"]))
    if mi:
        h += '<div class="mi">' + "".join(f'<b>{a}</b><span>{esc(b)}</span>' for a, b in mi) + '</div>'
    h += '</div>'
    # placar por tema
    if pf.get("temas"):
        cor_t = {"bom": "#1f8a4c", "atencao": "#d07a00", "ruim": "#c23b3b"}
        rot_t = {"bom": "a favor", "atencao": "dividido", "ruim": "contra"}
        h += ('<div class="hd" style="margin-top:4px">🗂️ Por tema</div><div class="tm">'
              + "".join(f'<div style="border-left:4px solid {cor_t[t_["tom"]]}"><span class="n" style="color:{cor_t[t_["tom"]]}">'
                        f'{rot_t[t_["tom"]]}</span><b>{_PF_ICONE.get(t_["tema"], "")} {t_["tema"]}</b>'
                        f'<span style="color:#1f8a4c">✅ {t_["fortes"]}</span> · <span style="color:#d07a00">⚠️ {t_["atencao"]}</span>'
                        f'<span style="display:block;opacity:.75;margin-top:3px">{esc(t_["resumo"])}</span></div>' for t_ in pf["temas"])
              + '</div>')
    # o que cada livro olharia primeiro
    def _livro(pal):
        f_ = [p for p in pf["fortes"] if any(k in p["porque"] + p["titulo"] for k in pal)]
        a_ = [p for p in pf["atencao"] if any(k in p["porque"] + p["titulo"] for k in pal)]
        return len(f_), len(a_), (a_[0]["titulo"] if a_ else f_[0]["titulo"] if f_ else "")
    gf, ga, gt = _livro(("Graham",))
    bf, ba, bt = _livro(("Bazin", "ividend"))
    h += ('<div class="lv">'
          f'<div><b>📘 Graham</b><span style="color:#1f8a4c">✅ {gf}</span> · <span style="color:#d07a00">⚠️ {ga}</span>'
          f'<br>{"Olharia primeiro: " + esc(gt) if gt else "Nada específico."}</div>'
          f'<div><b>📗 Bazin</b><span style="color:#1f8a4c">✅ {bf}</span> · <span style="color:#d07a00">⚠️ {ba}</span>'
          f'<br>{"Olharia primeiro: " + esc(bt) if bt else "Nada específico."}</div></div>')
    if pf["fortes"]:
        h += '<div class="hd">✅ Pontos fortes</div>' + "".join(_pf_item(p, "#1f8a4c") for p in pf["fortes"])
    if pf["atencao"]:
        h += '<div class="hd">⚠️ Pontos de atenção</div>' + "".join(_pf_item(p, "#d07a00") for p in pf["atencao"])
    h += '</div>'
    st.markdown(h, unsafe_allow_html=True)
    st.caption("●●● = pesa muito para Graham ou Bazin · ●○○ = pesa pouco. O saldo soma os pesos. 👀 Acompanhe = o que "
               "precisa mudar para o ponto de atenção sair da lista. Comparação com o setor pela mediana das ações do "
               "mesmo grupo no app.")


RV_CSS = """<style>
.rvx{text-align:left}
.rvx .rv-hd{font-weight:700;margin:14px 0 2px;font-size:.95rem}.rvx .rv-hd:first-child{margin-top:0}
.rvx .rv-sb{font-size:.8rem;opacity:.7;margin-bottom:6px}
.rvx .rv-lad{position:relative;padding-left:16px;border-left:3px solid rgba(128,128,128,.25);margin-left:6px}
.rvx .rv-lv{position:relative;padding:5px 0 5px 4px;font-size:.86rem}
.rvx .rv-lv:before{content:"";position:absolute;left:-23px;top:10px;width:11px;height:11px;border-radius:50%;
background:var(--c);border:2px solid #fff;box-shadow:0 0 0 1px var(--c)}
.rvx .rv-lv .rv-pr{font-weight:700}.rvx .rv-lv .rv-ds{float:right;font-size:.78rem;opacity:.75;margin-left:8px}
.rvx .rv-lv .rv-sn{display:block;font-size:.78rem;opacity:.72}
.rvx .rv-lv.rv-hj{background:rgba(59,111,214,.1);border-radius:8px;padding:6px 8px;margin:3px 0}
.rvx .rv-lv.rv-hj:before{left:-27px;width:15px;height:15px;top:9px}
.rvx .rv-kp{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:4px 0}
.rvx .rv-kp div{background:rgba(128,128,128,.09);border-radius:10px;padding:6px 8px;font-size:.74rem}
.rvx .rv-kp b{display:block;font-size:1rem}
.rvx .rv-sg{display:flex;gap:8px;padding:6px 0;border-bottom:1px solid rgba(128,128,128,.12);font-size:.86rem}
.rvx .rv-sg:last-child{border-bottom:none}.rvx .rv-sg .rv-st{font-size:.76rem;opacity:.75;display:block}
.rvx table{width:100%;border-collapse:collapse;font-size:.84rem}
.rvx td,.rvx th{padding:5px 4px;border:none;border-bottom:1px solid rgba(128,128,128,.15);text-align:right;
white-space:nowrap}.rvx td:first-child{white-space:normal}
.rvx td:first-child,.rvx th:first-child{text-align:left}.rvx th{font-size:.72rem;opacity:.7;font-weight:600}
.rvx .rv-top{border-radius:12px;padding:10px 12px;margin:0 0 6px;font-size:.88rem;line-height:1.45}
.rvx .rv-top b.t{display:block;font-size:.95rem;margin-bottom:6px}
.rvx .rv-kp.rv-k3 div{background:rgba(255,255,255,.55)}.rvx .rv-kp.rv-k3 b{font-size:.9rem;line-height:1.2;margin:2px 0}
.rvx .rv-kp small{display:block;font-size:.7rem;opacity:.8;line-height:1.25}
.rvx .rv-dd{flex:0 0 46px;text-align:center;border-radius:8px;padding:2px 0;font-weight:800;line-height:1.05;
background:rgba(59,111,214,.12);color:#3b6fd6;font-size:.95rem}.rvx .rv-dd small{display:block;font-size:.6rem;font-weight:600}
.rvx .rv-gb{height:10px;border-radius:5px;background:rgba(128,128,128,.18);position:relative;margin:8px 0 4px;overflow:hidden}
.rvx .rv-gb i{position:absolute;top:0;bottom:0;left:0}
</style>"""


def quando_reavaliar(tk, pr):
    from html import escape as esc
    l_ = tab.set_index("Ticker").loc[tk]
    e_ = _queda(tk) or {}
    try:
        prox_ = of.proventos_b3(do.proventos(tk), float(l_["Preço (R$)"]), pd.Timestamp.today().date()).get("proxima")
    except Exception:
        prox_ = None
    pos_ = next((c_ for c_ in st.session_state.get("cart", []) if c_.get("t") == tk), {})
    rv = pc.reavaliar(l_, aval[tk], avb[tk], qd.lucro_recente(fund.get(tk, {})), e_.get("negativos", []), dy_min,
                      extra={"pm": pos_.get("pm"), "qtd": pos_.get("q"), "prox": prox_})
    cor = {"bom": "#1f8a4c", "atencao": "#d07a00", "ruim": "#c23b3b", "neutro": "#8a8f98", "voce": "#6b7280"}
    h = RV_CSS + '<div class="rvx">'

    # situação agora
    tz, nz, dz = rv["zona"]
    tr, txr = rv["resumo"]
    pe = rv["prox_ev"]
    na = rv["n_alertas"]
    h += (f'<div class="rv-top" style="background:{cor[tr]}14;border:1px solid {cor[tr]}55">'
          f'<b class="t" style="color:{cor[tr]}">🧭 {esc(txr)}</b><div class="rv-kp rv-k3">'
          f'<div>Preço<b style="color:{cor[tz]}">{esc(nz)}</b><small>{esc(dz)}</small></div>'
          f'<div>Sinais de alerta<b style="color:{"#c23b3b" if na >= 2 else "#d07a00" if na else "#1f8a4c"}">'
          f'{na} aceso{"s" if na != 1 else ""}</b><small>de {len(rv["sinais"])} acompanhados</small></div>'
          + (f'<div>Próxima data<b>{"hoje" if pe["dias"] == 0 else str(pe["dias"]) + " dia" + ("s" if pe["dias"] != 1 else "")}</b>'
             f'<small>{esc(pe["o_que"])}</small></div>' if pe else
             '<div>Próxima data<b>—</b><small>sem data prevista</small></div>')
          + '</div></div>')

    # escada de preços
    if rv["escada"]:
        h += ('<div class="rv-hd">🎯 Os preços que mudam a decisão</div>'
              '<div class="rv-sb">Do mais alto para o mais baixo; a faixa azul é o preço de hoje.</div><div class="rv-lad">')
        hoje_ok = False
        for n_ in rv["escada"] + [None]:
            if not hoje_ok and (n_ is None or n_["preco"] < rv["preco"]):
                h += (f'<div class="rv-lv rv-hj" style="--c:#3b6fd6"><span class="rv-pr">R$ {_br(rv["preco"])}</span> · '
                      f'<b>Hoje</b></div>')
                hoje_ok = True
            if n_ is None:
                break
            d_ = n_["dist"]
            h += (f'<div class="rv-lv" style="--c:{cor[n_["tom"]]}"><span class="rv-pr">R$ {_br(n_["preco"])}</span> · '
                  f'{esc(n_["nome"])}<span class="rv-ds">{_br(abs(d_), 0)}% {"acima" if d_ >= 0 else "abaixo"}</span>'
                  f'<span class="rv-sn">{esc(n_["sentido"])}</span></div>')
        h += '</div>'

    # dividendos
    dv = rv["div"]
    if dv:
        h += ('<div class="rv-hd">💵 O dividendo que mantém a ação na carteira</div>'
              f'<div class="rv-sb">Bazin vende se o yield ficar abaixo de {rv["dy_min"]:g}% por dois anos seguidos.</div>'
              '<div class="rv-kp">'
              f'<div>Mínimo por ano<b>R$ {_br(dv["piso"])}</b>{_br(rv["dy_min"], 0)}% do preço de hoje</div>'
              f'<div>Média de 3 anos<b style="color:{"#1f8a4c" if dv["folga"] >= 0 else "#c23b3b"}">R$ {_br(dv["medio"])}'
              f'</b>{"folga de" if dv["folga"] >= 0 else "falta"} {_br(abs(dv["folga"]), 0)}%</div>'
              f'<div>Anos seguidos abaixo<b style="color:{"#c23b3b" if dv["abaixo"] >= 2 else "#d07a00" if dv["abaixo"] else "#1f8a4c"}">'
              f'{dv["abaixo"]} de 2</b>{"vender" if dv["abaixo"] >= 2 else "atenção" if dv["abaixo"] else "tranquilo"}</div>'
              '</div>')

    # o lucro que sustenta o preço
    ln = rv["lucro_nec"]
    if ln and ln["lpa"] > 0:
        fol = ln["folga"]
        cor_f = "#1f8a4c" if fol is not None and fol >= 20 else "#d07a00" if fol is not None and fol >= 0 else "#c23b3b"
        larg = max(0, min(100, ln["lpa"] / max(ln["nec"], ln["lpa"]) * 100))
        h += ('<div class="rv-hd">📊 O lucro que sustenta o preço</div>'
              '<div class="rv-sb">Lucro por ação de 12 meses que faz o preço de hoje caber no número de Graham.</div>'
              '<div class="rv-kp" style="grid-template-columns:1fr 1fr">'
              f'<div>Precisa ser pelo menos<b>R$ {_br(ln["nec"])}</b>por ação no ano</div>'
              f'<div>É hoje<b style="color:{cor_f}">R$ {_br(ln["lpa"])}</b>'
              + (f'pode cair {_br(fol, 0)}%' if fol >= 0 else f'falta {_br(ln["nec"] / ln["lpa"] * 100 - 100, 0)}%')
              + '</div></div>'
              f'<div class="rv-gb"><i style="width:{larg:.0f}%;background:{cor_f}"></i>'
              f'<i style="left:{min(ln["nec"] / max(ln["nec"], ln["lpa"]) * 100, 99.5):.1f}%;width:2px;background:#333"></i></div>'
              + (f'<div class="rv-sb" style="opacity:.85">O lucro pode cair até {_br(fol, 0)}% no próximo balanço antes de '
                 'a margem de segurança de Graham sumir, se o preço não mudar.</div>' if fol >= 0 else
                 f'<div class="rv-sb" style="opacity:.85">Hoje o lucro não sustenta o preço: precisaria crescer '
                 f'{_br(ln["nec"] / ln["lpa"] * 100 - 100, 0)}% (ou o preço cair) para haver margem de segurança.</div>'))
    elif ln:
        h += ('<div class="rv-hd">📊 O lucro que sustenta o preço</div><div class="rv-sb" style="opacity:.85">A empresa '
              'está com prejuízo nos últimos 12 meses: sem lucro, nenhum preço tem margem de segurança. Reavalie '
              'quando o lucro voltar.</div>')

    # seu plano
    pl_ = rv["plano"]
    if pl_:
        h += (f'<div class="rv-hd">📂 Seu plano · você tem {_br(pl_["qtd"], 0)} ações</div>'
              f'<div class="rv-sb">Preço médio R$ {_br(pl_["pm"])} · '
              f'<b style="color:{"#1f8a4c" if pl_["res"] >= 0 else "#c23b3b"}">{_pct(pl_["res"], 1)}</b> até hoje</div>')
        for t_, x_ in pl_["itens"]:
            h += (f'<div class="rv-sg"><span>{ {"bom": "🟢", "ruim": "🔴", "atencao": "🟠"}.get(t_, "▫️") }</span>'
                  f'<span>{esc(x_)}</span></div>')

    # sinais de alerta
    if rv["sinais"]:
        n_at = sum(1 for _, v_, _ in rv["sinais"] if v_)
        h += (f'<div class="rv-hd">🚨 Sinais de alerta <span style="font-weight:400">· {n_at} de {len(rv["sinais"])} '
              f'acontecendo</span></div><div class="rv-sb">O que faria os livros mudarem de ideia, e como está hoje.</div>')
        for t_, v_, s_ in rv["sinais"]:
            h += (f'<div class="rv-sg"><span>{"🔴" if v_ else "🟢"}</span><span>{esc(t_)}'
                  f'<span class="rv-st">Hoje: {esc(s_)}</span></span></div>')

    # datas
    h += '<div class="rv-hd">📅 Quando olhar de novo</div>'
    for d_ in rv["datas"]:
        dd_ = d_.get("dias")
        tag_ = (f'<span class="rv-dd">{dd_}<small>dia{"s" if dd_ != 1 else ""}</small></span>' if dd_ is not None
                else '<span class="rv-dd" style="background:rgba(128,128,128,.12);color:inherit">1×<small>ano</small></span>')
        h += (f'<div class="rv-sg" style="align-items:center">{tag_}<span><b>{esc(d_["o_que"])}</b>: {esc(d_["txt"])}'
              f'<span class="rv-st">{esc(d_["por_que"])}</span></span></div>')

    # e se cair mais?
    if any(s_["yield"] is not None or s_["desconto"] is not None for s_ in rv["sim"]):
        h += ('<div class="rv-hd">📉 E se cair mais?</div><div class="rv-sb">O que uma queda maior faria com a renda e o '
              'desconto. Para os livros, queda com a empresa sólida é chance de comprar mais barato.</div>'
              '<table><tr><th>Cenário</th><th>Preço</th><th>Yield</th><th>Desconto Graham</th></tr>')
        for s_ in rv["sim"]:
            cen = "Hoje" if s_["queda"] == 0 else f"−{abs(s_['queda'])}%"
            yv = f'{_br(s_["yield"], 1)}%' if s_["yield"] is not None else "—"
            dc = s_["desconto"]
            dtx = "—" if dc is None else (f'{_br(dc, 0)}%' if dc >= 0 else f'sem ({_br(-dc, 0)}% acima)')
            h += (f'<tr style="{"font-weight:700" if s_["queda"] == 0 else ""}"><td>{cen}'
                  f'{" ✅" if s_["compra"] else ""}</td><td>R$ {_br(s_["preco"])}</td>'
                  f'<td style="color:{"#1f8a4c" if s_["yield"] and s_["yield"] >= dy_min else "inherit"}">{yv}</td>'
                  f'<td>{dtx}</td></tr>')
        h += '</table>'
    h += '</div>'
    st.markdown(h, unsafe_allow_html=True)
    st.caption("✅ na tabela = dentro do preço de compra dos livros. Prazos de entrega à CVM: resultados trimestrais "
               "até 45 dias após o fim do trimestre e o balanço anual até 3 meses após o fim do ano. Yield = "
               "dividendo médio dos 3 últimos anos sobre o preço.")


SC_CSS = """<style>
.scx{text-align:left}
.scx .sc-hd{font-weight:700;margin:14px 0 4px;font-size:.95rem}
.scx .sc-sb{font-size:.8rem;opacity:.7;margin-bottom:6px}
.scx .sc-kp{display:grid;grid-template-columns:repeat(2,1fr);gap:6px;margin:4px 0}
.scx .sc-kp div{background:rgba(128,128,128,.09);border-radius:10px;padding:7px 9px;font-size:.76rem}
.scx .sc-kp b{display:block;font-size:1.05rem}
.scx .sc-vd{border-radius:12px;padding:9px 12px;margin:4px 0 8px;font-size:.88rem}
.scx .sc-it{display:flex;gap:8px;padding:5px 0;border-bottom:1px solid rgba(128,128,128,.12);font-size:.86rem}
.scx .sc-it:last-child{border-bottom:none}
.scx table{width:100%;border-collapse:collapse;font-size:.83rem}
.scx td,.scx th{padding:5px 4px;border:none;border-bottom:1px solid rgba(128,128,128,.15);text-align:right;
white-space:nowrap}.scx td:first-child{white-space:normal}
.scx td:first-child,.scx th:first-child{text-align:left}.scx th{font-size:.72rem;opacity:.7;font-weight:600}
.scx .sc-bar{display:grid;grid-template-columns:5.6rem 1fr 5.4rem;gap:4px 8px;align-items:center;font-size:.8rem;margin:3px 0}
.scx .sc-bar .bx{height:12px;border-radius:6px;background:rgba(128,128,128,.12);overflow:hidden}
.scx .sc-bar .bx i{display:block;height:100%;border-radius:6px}
.scx .sc-bar b{text-align:right}
.scx .sc-kp div small{display:block;font-size:.7rem;opacity:.8}
</style>"""


def simular_compra(tk, k=""):
    from html import escape as esc
    l_ = tab.set_index("Ticker").loc[tk]
    px0 = float(l_["Preço (R$)"])
    modo_ = st.radio("Simular por", ["Valor em R$", "Quantidade de ações"], horizontal=True, key=f"simm_{k}{tk}")
    if modo_ == "Valor em R$":
        valor = st.number_input("Quanto você investiria nesta ação (R$)", 0.0, 1e9, 1000.0, 500.0, key=f"simc_{k}{tk}")
    else:
        q_in = st.number_input("Quantas ações você compraria", 1, 10_000_000, 100, 10, key=f"simq_{k}{tk}")
        valor = q_in * px0 + 1e-6
    cart_ = st.session_state.get("cart", [])
    precos_ = dict(zip(tab["Ticker"], tab["Preço (R$)"]))
    s_ = pc.simular_compra(valor, l_, avb[tk], "partes", cart_, precos_, dy_min, taxa_rf,
                           dados[tk]["Close"] if tk in dados else None)
    if not s_.get("acoes"):
        st.info(f"Com R$ {_br(valor)} não dá para comprar nem uma ação (cada uma custa R$ {_br(s_['preco'])}).")
        return
    h = SC_CSS + '<div class="scx">'
    # veredito da compra
    if s_.get("ate") is not None:
        ok_ = s_["dentro"]
        c = "#1f8a4c" if ok_ else "#d07a00"
        h += (f'<div class="sc-vd" style="background:{c}14;border:1px solid {c}55">'
              + (f'✅ <b>Compra dentro do limite dos livros</b>: R$ {_br(s_["preco"])} por ação, abaixo do “comprar até” '
                 f'de R$ {_br(s_["ate"])}.' if ok_ else
                 f'⏳ <b>Acima do limite dos livros</b>: o “comprar até” é R$ {_br(s_["ate"])}. Os livros '
                 f'esperariam uma queda de {_br((1 - s_["ate"] / s_["preco"]) * 100, 0)}%.') + '</div>')
    else:
        h += ('<div class="sc-vd" style="background:#c23b3b14;border:1px solid #c23b3b55">🚫 <b>Nenhum dos livros '
              'aprova esta ação hoje.</b> A simulação mostra os números, mas Graham e Bazin não comprariam.</div>')
    # a compra
    h += ('<div class="sc-hd">🛒 Comprando tudo hoje</div><div class="sc-kp">'
          f'<div>Ações<b>{s_["acoes"]}</b>a R$ {_br(s_["preco"])}</div>'
          f'<div>Investido<b>R$ {_br(s_["custo"])}</b>sobra R$ {_br(max(s_["sobra"], 0))}</div>')
    if s_.get("renda_ano"):
        h += (f'<div>Dividendos por ano<b style="color:#1f8a4c">R$ {_br(s_["renda_ano"])}</b>'
              f'{_br(s_["yield"], 1)}% sobre o que pagou</div>'
              f'<div>Por mês, em média<b>R$ {_br(s_["renda_mes"])}</b>'
              f'{_br(s_["anos_volta"], 0)} anos de dividendos pagam a compra</div>')
    h += '</div>'
    lo_, fr_ = s_.get("lotes", 0), s_.get("frac", 0)
    h += (f'<div class="sc-sb" style="margin-top:4px">🧾 Na corretora: '
          + (f'{lo_} lote{"s" if lo_ > 1 else ""} de 100 com o código {tk}' if lo_ else "")
          + (" e " if lo_ and fr_ else "")
          + (f'{fr_} {"ações" if fr_ > 1 else "ação"} no fracionário, com o código {tk}F' if fr_ else "") + '.</div>')

    # renda fixa
    rf_ = s_.get("rf")
    if rf_:
        mx_ = max(rf_["rf_ano"], rf_["div_ano"], 1e-9)
        h += ('<div class="sc-hd">🏦 Contra a renda fixa, em 1 ano</div>'
              f'<div class="sc-sb">O mesmo dinheiro rendendo {_br(rf_["taxa"], 1)}% ao ano na renda fixa, contra só os '
              'dividendos (preço parado).</div>'
              f'<div class="sc-bar"><span>Renda fixa</span><div class="bx"><i style="width:{rf_["rf_ano"] / mx_ * 100:.0f}%;'
              f'background:#3b6fd6"></i></div><b>R$ {_br(rf_["rf_ano"])}</b></div>'
              f'<div class="sc-bar"><span>Dividendos</span><div class="bx"><i style="width:{rf_["div_ano"] / mx_ * 100:.0f}%;'
              f'background:#1f8a4c"></i></div><b>R$ {_br(rf_["div_ano"])}</b></div>')
        if rf_["alta_nec"] > 0:
            h += (f'<div class="sc-it"><span>⚖️</span><span>Os dividendos rendem {_br(rf_["y"], 1)}%: para empatar com '
                  f'a renda fixa, o preço precisa subir pelo menos <b>{_br(rf_["alta_nec"], 1)}% em 1 ano</b>. O resto '
                  'do retorno depende do Sr. Mercado.</span></div>')
        else:
            h += (f'<div class="sc-it"><span>✅</span><span>Só os dividendos ({_br(rf_["y"], 1)}%) já rendem mais que a '
                  'renda fixa, mesmo que o preço não suba. É o que Bazin procura.</span></div>')
        pj = s_.get("proj") or []
        if pj:
            h += ('<table style="margin-top:4px"><tr><th>Em</th><th>Ação (dividendos reinvestidos)</th><th>Renda fixa</th></tr>'
                  + "".join(f'<tr><td>{p_["ano"]} ano{"s" if p_["ano"] > 1 else ""}</td>'
                            f'<td style="color:{"#1f8a4c" if p_["acao"] >= p_["rf"] else "inherit"}">R$ {_br(p_["acao"], 0)}</td>'
                            f'<td style="color:{"#3b6fd6" if p_["rf"] > p_["acao"] else "inherit"}">R$ {_br(p_["rf"], 0)}</td></tr>'
                            for p_ in pj if p_["ano"] in (1, 3, 5)) + '</table>'
                  '<div class="sc-sb">Ação com o preço parado e os dividendos recomprando ações; sem impostos nem '
                  'custos. Se o preço subir ou cair, o resultado muda.</div>')
    # pelos livros
    itens = []
    if s_.get("valor_graham"):
        d_ = s_["desc_graham"]
        itens.append(("📘", f'Pelo número de Graham, essas ações valem <b>R$ {_br(s_["valor_graham"])}</b>: '
                            + (f'você pagaria {_br(d_, 0)}% a menos (margem de segurança).' if d_ > 0 else
                               f'você pagaria {_br(-d_, 0)}% a mais, sem margem de segurança.')))
    if s_.get("desc_teto") is not None:
        d_ = s_["desc_teto"]
        itens.append(("📗", (f'Preço {_br(d_, 0)}% abaixo do teto de Bazin: o dividendo médio rende mais de '
                             f'{dy_min:g}% sobre a compra.' if d_ >= 0 else
                             f'Preço {_br(-d_, 0)}% acima do teto de Bazin: o dividendo médio rende menos de '
                             f'{dy_min:g}% sobre a compra.')))
    if s_.get("renda_12m") and s_.get("renda_ano") and s_["renda_12m"] < s_["renda_ano"] * 0.8:
        itens.append(("⚠️", f'Nos últimos 12 meses a empresa pagou menos: R$ {_br(s_["renda_12m"])} por esse valor. '
                            'A média de 3 anos pode não se repetir.'))
    if itens:
        h += '<div class="sc-hd">📚 O que os livros diriam desta compra</div>' + "".join(
            f'<div class="sc-it"><span>{i_}</span><span>{t_}</span></div>' for i_, t_ in itens)
    # cenários
    if s_.get("cenarios"):
        h += ('<div class="sc-hd">🔮 E se o preço mudar?</div><div class="sc-sb">Quanto valeria a compra se o preço '
              'chegasse a cada nível, somando um ano de dividendos' + (f' (R$ {_br(s_["div_ano"])})' if s_["div_ano"] else "")
              + '. Graham lembra que o Sr. Mercado pode levar anos para reconhecer o valor.</div><table><tr><th>Se o preço…</th><th>Preço</th><th>Você teria</th><th>Resultado</th></tr>')
        for c_ in s_["cenarios"]:
            cor = "#1f8a4c" if c_["ganho"] >= 0 else "#c23b3b"
            h += (f'<tr><td>{esc(c_["cenario"])}</td><td>R$ {_br(c_["preco"])}</td><td>R$ {_br(c_["final"])}</td>'
                  f'<td style="color:{cor};font-weight:700">{"+" if c_["ganho"] >= 0 else "−"}{_br(abs(c_["pct"]), 0)}%'
                  '</td></tr>')
        h += '</table>'
    # o maior tombo
    tb_ = s_.get("tombo")
    if tb_ and tb_["pct"] <= -10:
        h += ('<div class="sc-hd">🎢 O pior que já aconteceu</div>'
              f'<div class="sc-it"><span>📉</span><span>Nos últimos {_br(min(tb_["anos"], 5), 0)} anos, a maior queda foi de '
              f'<b style="color:#c23b3b">{_br(tb_["pct"], 0)}%</b> ({tb_["de"]:%m/%Y} a {tb_["ate"]:%m/%Y}). Com esta '
              f'compra, seria uma perda de <b>R$ {_br(abs(tb_["perda"]))}</b> no papel'
              + (f', recuperada em {tb_["voltou"]:%m/%Y}.' if tb_["voltou"] is not None else ', ainda não recuperada.')
              + ' Só compre se aguentar ver isso sem vender: Graham diz que o investidor não deve se deixar levar '
                'pelo humor do Sr. Mercado.</span></div>')
    # no preço dos livros
    nl_ = s_.get("no_limite")
    if nl_ and nl_["acoes"] > 0:
        h += ('<div class="sc-hd">⏳ Se esperar o preço dos livros</div>'
              f'<div class="sc-it"><span>🎯</span><span>A R$ {_br(nl_["preco"])} (“comprar até”), o mesmo dinheiro compra '
              f'<b>{nl_["acoes"]} ações</b> ({nl_["a_mais"]} a mais)'
              + (f', e o dividendo médio renderia <b>{_br(nl_["yield"], 1)}%</b> ao ano' if nl_["yield"] else "")
              + '. Graham prefere esperar o preço certo a pagar caro por uma boa empresa.</span></div>')
    # metas de renda
    if s_.get("metas"):
        h += ('<div class="sc-hd">🎯 Quanto precisa para viver de renda</div><div class="sc-sb">Ações necessárias para '
              'receber cada valor por mês, em média, pelos dividendos dos 3 últimos anos.</div>'
              '<table><tr><th>Renda por mês</th><th>Ações</th><th>Investimento hoje</th></tr>'
              + "".join(f'<tr><td>R$ {_br(m_["mes"], 0)}</td><td>{_br(m_["acoes"], 0)}</td><td>R$ {_br(m_["custo"], 0)}</td></tr>'
                        for m_ in s_["metas"]) + '</table>'
              '<div class="sc-sb">Bazin recomenda espalhar a renda por várias empresas: nenhuma deve carregar a carteira '
              'sozinha.</div>')
    # em 3 partes
    if s_.get("partes"):
        h += ('<div class="sc-hd">🪜 Ou em 3 partes, como Graham sugere</div><div class="sc-sb">Um terço hoje e o '
              'resto só se o preço cair. Se não cair, você compra o restante depois, sem pressa.</div>'
              '<table><tr><th>Quando</th><th>Preço</th><th>Ações</th><th>Custo</th></tr>')
        for p_ in s_["partes"]:
            h += (f'<tr><td>{p_["quando"]}</td><td>R$ {_br(p_["preco"])}</td><td>{p_["acoes"]}</td>'
                  f'<td>R$ {_br(p_["custo"])}</td></tr>')
        if s_.get("pm_partes"):
            h += (f'<tr style="font-weight:700"><td>Preço médio</td><td colspan="3">R$ {_br(s_["pm_partes"])} '
                  f'({_br((1 - s_["pm_partes"] / s_["preco"]) * 100, 0)}% menos que comprar tudo hoje)</td></tr>')
        h += '</table>'
    # na carteira
    ca = s_.get("carteira")
    if ca:
        h += '<div class="sc-hd">🧺 Na sua carteira</div>'
        if ca.get("tem"):
            h += (f'<div class="sc-it"><span>📊</span><span>Você já tem {_br(ca["tem"], 0)} ações a R$ '
                  f'{_br(ca["pm_antes"])}. Com esta compra, o preço médio iria para <b>R$ {_br(ca["pm_depois"])}</b>.'
                  '</span></div>')
        alto = ca["peso"] > ca["igual"] * 1.5
        h += (f'<div class="sc-it"><span>{"⚠️" if alto else "✅"}</span><span>{tk} passaria a ser <b>'
              f'{_br(ca["peso"], 0)}%</b> da carteira (cotas iguais seriam {_br(ca["igual"], 0)}% para '
              f'{ca["n_acoes"]} ações).' + (" Bazin dividiria o dinheiro em partes iguais: considere investir menos "
                                             "nesta e distribuir o resto." if alto else "") + '</span></div>')
    h += '</div>'
    st.markdown(h, unsafe_allow_html=True)
    st.caption("Dividendos pela média dos 3 últimos anos, valores brutos (os JCP têm imposto retido na fonte). Não "
               "considera custos de corretagem nem variações futuras do lucro. Menos de 100 ações se compram no mercado "
               f"fracionário, com o código {tk}F.")


PV_CSS = """<style>
.pvx{border-radius:20px;padding:14px 15px 13px;margin:6px 0 14px;text-align:left;box-shadow:0 3px 14px rgba(0,0,0,.05)}
.pvx .hd{display:flex;align-items:center;gap:12px}
.pvx .hd .ic{width:46px;height:46px;flex:none;border-radius:14px;display:flex;align-items:center;justify-content:center;
font-size:1.45rem}
.pvx .hd small{display:block;font-size:.68rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;opacity:.6}
.pvx .hd b{display:block;font-size:1.16rem;line-height:1.25;margin-top:1px}
.pvx .tx{font-size:.9rem;line-height:1.55;margin:11px 0 0;opacity:.88;text-align:left}
.pvx .k3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:12px}
.pvx .k3>div{border-radius:13px;background:rgba(255,255,255,.72);padding:8px 10px;min-width:0;
border:1px solid rgba(128,128,128,.12)}
.pvx .k3 small{display:block;font-size:.66rem;font-weight:700;opacity:.62;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pvx .k3 b{display:block;font-size:1.02rem;line-height:1.2;margin-top:2px;white-space:nowrap}
.pvx .k3 span{display:block;font-size:.64rem;opacity:.6;margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pvx .br{position:relative;height:10px;border-radius:99px;background:rgba(128,128,128,.16);margin:16px 2px 4px}
.pvx .br .fl{position:absolute;left:0;top:0;bottom:0;border-radius:99px}
.pvx .br .lm{position:absolute;top:-5px;bottom:-5px;width:3px;border-radius:2px;background:#374151}
.pvx .br .pt{position:absolute;top:50%;width:16px;height:16px;border-radius:50%;transform:translate(-50%,-50%);
border:3px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.25)}
.pvx .bl{position:relative;height:16px;font-size:.66rem;font-weight:700;opacity:.7;margin:0 2px}
.pvx .bl span{position:absolute;top:0;white-space:nowrap}
.pvx .sr{display:flex;gap:10px;align-items:flex-start;border-radius:14px;padding:9px 11px;margin-top:11px;font-size:.84rem;
line-height:1.45}
.pvx .sr .i{font-size:1.25rem;line-height:1.1}
.pvx .sr b{display:block;font-size:.88rem}
.pvx .lk{display:flex;flex-wrap:wrap;gap:6px;margin-top:11px}
.pvx .lk a{display:inline-block;border-radius:999px;padding:4px 12px;font-size:.76rem;font-weight:800;
text-decoration:none!important;border:1px solid;background:rgba(255,255,255,.6)}
</style>"""


def quadro_parecer(tk, pr, k=""):
    """Veredito dos livros no topo da análise: título, resumo, preço contra o limite de compra e o Sr. Mercado."""
    import re
    from html import escape as esc
    l = tab.set_index("Ticker").loc[tk]
    cor = {"otimo": "#1f8a4c", "bom": "#1f8a4c", "atencao": "#b7791f", "ruim": "#c23b3b", "neutro": "#6b7280"}[pr["tom"]]
    ico = {"otimo": "🏆", "bom": "✅", "atencao": "⏳", "ruim": "⛔", "neutro": "⚖️"}[pr["tom"]]
    md = lambda t: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(t))
    rs = lambda v: "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    preco = float(l["Preço (R$)"])
    h = (f'<div class="pvx" style="background:linear-gradient(165deg,{_rgba_hex(cor, .13)} 0%,{_rgba_hex(cor, .03)} 62%);'
         f'border:1px solid {_rgba_hex(cor, .3)}"><div class="hd"><span class="ic" style="background:{_rgba_hex(cor, .16)}">'
         f'{ico}</span><div><small>Parecer dos livros</small><b style="color:{cor}">{esc(pr["titulo"])}</b></div></div>'
         f'<div class="tx">{md(pr.get("base") or pr["resumo"])}</div>')
    ca = pr.get("comprar_ate")
    if ca:
        lim = float(ca[1])
        folga = (lim / preco - 1) * 100
        dentro = preco <= lim
        c3 = "#1f8a4c" if dentro else "#b7791f"
        h += ('<div class="k3">'
              f'<div><small>Preço hoje</small><b>{rs(preco)}</b><span>{_pct(l["Dia %"], 2)} hoje</span></div>'
              f'<div><small>Comprar até</small><b>{rs(lim)}</b><span>{esc(ca[0])}</span></div>'
              + (f'<div><small>Folga</small><b style="color:{c3}">+{_br(folga, 1)}%</b><span>até o limite</span></div>'
                 if dentro else
                 f'<div><small>Precisa cair</small><b style="color:{c3}">{_br((1 - lim / preco) * 100, 1)}%</b>'
                 '<span>para ter margem</span></div>') + '</div>')
        esc_ = max(preco, lim) * 1.12
        xp, xl = preco / esc_ * 100, lim / esc_ * 100
        h += (f'<div class="br"><div class="fl" style="width:{xp:.1f}%;background:linear-gradient(90deg,'
              f'{_rgba_hex(c3, .35)} 0%,{c3} 100%)"></div><i class="lm" style="left:calc({xl:.1f}% - 1.5px)"></i>'
              f'<i class="pt" style="left:{xp:.1f}%;background:{c3}"></i></div>'
              f'<div class="bl"><span style="left:{min(xp, 70):.0f}%;transform:translateX(-50%)">hoje</span>'
              f'<span style="left:{xl:.1f}%;transform:translateX(-{"0" if xl > 80 and not dentro else "50"}%)">limite</span></div>')
    else:
        ng, teto = l["Nº de Graham (R$)"], l["Preço teto Bazin (R$)"]
        k3 = [("Preço hoje", rs(preco), f'{_pct(l["Dia %"], 2)} hoje', "")]
        for nm_, v_ in (("Nº de Graham", ng), ("Teto de Bazin", teto)):
            if pd.notna(v_) and v_ > 0:
                d_ = (preco / v_ - 1) * 100
                k3.append((nm_, rs(v_), f"{_br(abs(d_), 0)}% {'abaixo' if d_ < 0 else 'acima'} dele",
                           "#1f8a4c" if d_ < 0 else "#c23b3b"))
        if len(k3) > 1:
            h += '<div class="k3">' + "".join(f'<div><small>{a_}</small><b>{b_}</b><span style="color:{c_ or "inherit"};'
                                              f'opacity:{1 if c_ else .6}">{d_}</span></div>' for a_, b_, d_, c_ in k3) + '</div>'
    ex = pr.get("extra")
    if ex:
        ce = "#7c3aed" if ex[0] == "bom" else "#b7791f"
        h += (f'<div class="sr" style="background:{_rgba_hex(ce, .1)}"><span class="i">{"🎭" if ex[0] == "bom" else "📉"}</span>'
              f'<div><b style="color:{ce}">{esc(ex[1])}</b>{esc(ex[2])}</div></div>')
    lk = []
    if pr.get("ap_g") is False and pr["tom"] in ("otimo", "bom", "atencao"):
        lk.append(("graham", "📘 O que falta para Graham"))
    if pr.get("ap_b") is False and pr["tom"] in ("otimo", "bom", "atencao"):
        lk.append(("bazin", "📗 O que falta para Bazin"))
    lk.append(("livros", "📚 O que cada livro diria"))
    h += ('<div class="lk">' + "".join(f'<a href="#ai-{n_}{k}" target="_self" style="color:{cor};'
                                       f'border-color:{_rgba_hex(cor, .4)}">{t_} ›</a>' for n_, t_ in lk) + '</div></div>')
    st.markdown(PV_CSS + h, unsafe_allow_html=True)


def analise_individual(tk: str, k: str = ""):
    """Análise completa de uma ação: técnica, Graham, Bazin e gráficos. k diferencia as chaves dos widgets."""
    nome = nome_empresa(tk)
    setor = tab.set_index("Ticker").loc[tk, "Setor"]
    st.markdown(f"### {tk}" + (f" · {nome}" if nome else ""))
    st.caption(setor)
    ficha_topo(tk)
    _indice_analise(k)
    _ancora("parecer", k)

    # ---- Parecer escrito: Graham + Bazin ----
    pr = pc.parecer(tab.set_index("Ticker").loc[tk], aval[tk], avb[tk], taxa_rf, dy_min)
    quadro_parecer(tk, pr, k)
    quadro_recomendacao(tk, pr, aval[tk], avb[tk])
    _ancora("queda", k)
    por_que_caiu(tk)
    _ancora("livros", k)
    lv_ = pc.livros(tab.set_index("Ticker").loc[tk], aval[tk], avb[tk], taxa_rf, dy_min)
    with st.expander("📘 O que Graham diria", expanded=True):
        bloco_graham(lv_["graham"])
    with st.expander("📗 O que Bazin diria", expanded=True):
        bloco_bazin(lv_["bazin"])
    _ancora("pontos", k)
    with st.expander("✅ Pontos fortes e ⚠️ pontos de atenção", expanded=True):
        pontos_fortes_atencao(tk)
    _ancora("simular", k)
    with st.expander("🔔 Quando reavaliar"):
        quando_reavaliar(tk, pr)
    with st.expander("🛒 Simular compra"):
        simular_compra(tk, k)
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
    _ancora("graham", k)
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
    _ancora("bazin", k)
    st.subheader(f"Bazin: {bv['Classificação Bazin'].removeprefix('Bazin: ')}")
    bazin_detalhado(tk, bv, setor, float(l["Preço (R$)"]), df["Close"], av.get("LPA (R$)"))

    _ancora("grafico", k)
    grafico_precos(tk, df, av, bv, pr, k)
    st.divider()
    _ancora("raiox", k)
    raio_x(tk)
    _ancora("pares", k)
    comparar_setor(tk)
    _ancora("alertas", k)
    historico_acao(tk)
    links_acao(tk)


def _fechou_analise():
    """O usuário fechou a análise (X, fora da janela ou Esc): não reabrir nas próximas execuções."""
    st.session_state.pop("dlg_tk", None)


def _dados_fora(tk: str):
    """Dados de uma ação fora do universo do menu (ex.: uma ação da carteira fora dos setores do BESST).
    Devolve (dados, tabela, fundamentos, graham, bazin) ou None se não houver cotação."""
    try:
        d2, t2 = carregar((tk,))
        if t2.empty or tk not in d2:
            return None
        f2 = fundamentos((tk,), VERSAO_DADOS, do.versao())
        t2, a2, b2 = pl.combinar(t2, d2, f2, taxa_rf, receita_min, dy_min)
        return d2, t2, f2, a2, b2
    except Exception:
        return None


def _analisavel(tk: str) -> bool:
    return bool(tk) and (tk in set(tab["Ticker"]) and tk in dados or _dados_fora(tk) is not None)


@contextlib.contextmanager
def _universo_com(tk: str):
    """Durante a análise individual, inclui a ação no universo se ela estiver fora dele (as outras abas não
    mudam: tudo volta ao normal no fim)."""
    global dados, tab, fund, aval, avb, NOTAS, GRUPO
    if tk in set(tab["Ticker"]) and tk in dados:
        yield
        return
    x = _dados_fora(tk)
    if x is None:
        yield
        return
    antes = (dados, tab, fund, aval, avb, NOTAS, GRUPO)
    d2, t2, f2, a2, b2 = x
    try:
        dados, fund = {**dados, **d2}, {**fund, **f2}
        tab = pd.concat([tab, t2], ignore_index=True)
        aval, avb = {**aval, **a2}, {**avb, **b2}
        NOTAS = pd.concat([NOTAS, fi.tabela_notas(t2, taxa_rf, dy_min)])
        GRUPO = se.grupos(tab, a.BESST if so_besst else None)
        yield
    finally:
        dados, tab, fund, aval, avb, NOTAS, GRUPO = antes


@st.dialog("Análise individual", width="large", on_dismiss=_fechou_analise)
def _janela_analise(tk: str):
    with _universo_com(tk):
        analise_individual(tk, "_dlg")


_DLG_NESTA_EXECUCAO = []


def abrir_analise(tk: str):
    """Abre a análise individual e a mantém aberta enquanto o usuário não fechar.

    Sem isso a janela some sozinha: depois do toque num ticker a página recarrega, o app recebe a carteira guardada
    no aparelho e roda de novo, e uma janela que não é chamada de novo nessa execução é fechada pelo Streamlit."""
    st.session_state["dlg_tk"] = tk
    if _DLG_NESTA_EXECUCAO:                          # uma janela por execução
        return
    _DLG_NESTA_EXECUCAO.append(tk)
    _janela_analise(tk)


# ---------------- Ranking de quedas ----------------
def _cartao_rank(pos, r, per, ib_var, px):
    from html import escape as esc
    col, n, jan = rk.PERIODOS[per]
    tk = r["Ticker"]
    v = r[col]
    nome_ = nome_empresa(tk)
    medidor = ""
    if per == "Pontuação":
        cor_v = "#c23b3b" if v >= 50 else "#b7791f" if v >= 30 else "#6b7280"
        grande = f"{v:.0f}"
        sub = "queda forte" if v >= 50 else "queda moderada" if v >= 30 else "queda leve"
        medidor = ('<span class="rkm">' + "".join(
            f'<i style="background:{cor_v if v >= k_ * 20 else ""}"></i>' for k_ in range(5)) + '</span>')
    else:
        grande, sub, cor_v = _pct(v, 1), rk.NOME_LONGO[per], "#c23b3b" if v < 0 else "#1f8a4c"
    selo = f'<span class="sl">{esc(r["Selo"])}</span>' if r.get("Selo") else ""
    h = (f'<div class="sm"><div class="smh"><span style="opacity:.55;font-weight:700">#{pos}</span>'
         f'<a class="tk" href="{link_acao(tk)}" target="_self"><b>{esc(tk)} ›</b></a>{selo}'
         f'<span style="margin-left:auto;text-align:right;line-height:1.1"><b style="color:{cor_v};font-size:1.35rem">'
         f'{grande}</b>{medidor if medidor else "<br>"}<span class="smsub">{esc(sub)}</span></span></div>'
         f'<div class="cr">{esc(nome_ + " · " if nome_ else "")}{esc(r["Setor"])}</div>')
    if tk in px:
        svg, _ = sm.sparkline(px[tk].iloc[-jan:] if jan else px[tk], np.nan)
        h += svg + f'<div class="smlg">últimos {jan // 21} meses · ponto cinza = máxima do trecho</div>'
    cel = [("Preço", f'R$ {_br(r["Preço (R$)"])}'),
           ("Da máxima", _pct(r["Da máx. 52s %"], 0)),
           ("RSI", f'{r["RSI 14"]:.0f}' if pd.notna(r["RSI 14"]) else "—")]
    if per != "Pontuação" and pd.notna(ib_var):
        cel.insert(1, ("vs Ibovespa", f'{_br(v - ib_var, 1).replace("-", "−")} p.p.' if v - ib_var < 0
                       else f'+{_br(v - ib_var, 1)} p.p.'))
    else:
        cel.insert(1, ("1 mês", _pct(r["1 mês %"], 1)))
    h += '<div class="smd">' + "".join(f'<div><span class="cr">{esc(a_)}</span><br><b>{esc(b_)}</b></div>'
                                      for a_, b_ in cel) + '</div>'
    bad = rk.selos(r)
    n_r = n if per != "Pontuação" else None            # na pontuação: distância da máxima de 52 semanas
    v_r = v if per not in ("Pontuação", "Da máxima") else np.nan
    rar = rk.raridade(px[tk], n_r) if tk in px else {}
    if rar and rar["atual"] < 0 and rar["pior_que"] >= 90:
        bad.insert(0, (f'A pior queda do histórico desde {rar["desde"]:%Y}' if rar["pior_que"] >= 99.5 else
                       f'Queda rara: pior que {rar["pior_que"]:.0f}% do histórico desde {rar["desde"]:%Y}',
                       "#c23b3b"))
    leit = r.get("Sr. Mercado") or ""
    cor_l = "#1f8a4c" if leit.startswith(("Sr. Mercado deprimido", "Boa empresa")) else \
        "#c23b3b" if leit.startswith(("Evitar", "Especulativa")) else "#6b7280"
    if leit:
        bad.append((leit.split(":")[0], cor_l))
    h += '<div class="smb">' + "".join(f'<span style="color:{c_}">{esc(t_)}</span>' for t_, c_ in bad) + '</div>'
    q_ = _queda(tk)
    if q_:
        cq = {"bom": "#1f8a4c", "ruim": "#c23b3b", "atencao": "#d07a00", "neutro": "#6b7280"}[q_.get("tom", "neutro")]
        h += (f'<div class="rkq">🔍 <b>Por que caiu:</b> <b style="color:{cq}">{esc(q_["curto"])}</b>'
              + (f' · {len(q_["fatos"])} fato{"s" if len(q_["fatos"]) > 1 else ""} relevante'
                 f'{"s" if len(q_["fatos"]) > 1 else ""}' if q_.get("fatos") else "") + '</div>')
    q_cart = next((c_["q"] for c_ in st.session_state.get("cart", []) if c_.get("t") == tk), None)
    if q_cart:
        h += f'<div class="rkq" style="color:#3b6fd6">📂 Você tem {ofn.qtd(q_cart)} desta empresa.</div>'

    d = '<details><summary>Quão rara é a queda e o que veio depois</summary><div style="margin-top:6px">'
    if rar:
        jn = rk.NOME_JANELA.get(n_r, "janelas") if n_r else "dias"
        d += ((f'<div><b>Distância da máxima de 52 semanas</b> (a pontuação junta vários períodos; aqui vale '
               f'a queda desde a máxima).</div>' if per == "Pontuação" else "")
              + (f'<div>Hoje: {_pct(rar["atual"], 1)}. Desde {rar["desde"]:%m/%Y}, quase nunca esteve tão ruim: '
                 f'o pior momento foi {_pct(rar["pior"], 1)} em {rar["data_pior"]:%d/%m/%Y}.</div>'
                 if rar["pior_que"] >= 99.5 else
                 f'<div>Hoje: {_pct(rar["atual"], 1)}. Desde {rar["desde"]:%m/%Y}, em {rar["pior_que"]:.0f}% dos '
                 f'{jn} a ação estava melhor que agora. Pior momento: {_pct(rar["pior"], 1)} em '
                 f'{rar["data_pior"]:%d/%m/%Y}.</div>'))
    dp = rk.depois(px[tk], n_r) if tk in px else {}
    if dp.get("mediana") is not None:
        d += (f'<div style="margin-top:6px"><b>Depois de quedas assim</b> ({dp["n"]} vezes desde '
              f'{px[tk].dropna().index[0]:%Y}), a ação estava, 3 meses depois, mais alta em {dp["positivos"]} delas. '
              f'Resultado mediano: {_pct(dp["mediana"], 1)}; melhor {_pct(dp["melhor"], 0)}, pior '
              f'{_pct(dp["pior"], 0)}.</div>')
    elif dp and dp["n"] == 0:
        d += ('<div style="margin-top:6px">Uma queda desse tamanho não tinha acontecido antes no histórico: não há '
              'casos parecidos para ver o que veio depois.</div>')
    elif dp:
        d += (f'<div style="margin-top:6px">Queda desse tamanho apareceu só {dp["n"]} '
              f'vez{"es" if dp["n"] != 1 else ""} no histórico: pouco para tirar conclusão.</div>')
    if pd.notna(v_r) and v_r < 0:
        d += (f'<div style="margin-top:6px">Para voltar ao preço do início do período, precisa subir '
              f'{_pct(rk.recuperacao(v_r), 0)}.</div>')
    if pd.notna(r["Da máx. 52s %"]) and r["Da máx. 52s %"] < -1:
        d += (f'<div style="margin-top:6px">Para voltar à máxima de 52 semanas, precisa subir '
              f'{_pct(rk.recuperacao(r["Da máx. 52s %"]), 0)}.</div>')
    if leit:
        d += f'<div style="margin-top:6px"><b>Leitura pelos livros:</b> {esc(leit)}.</div>'
    d += ('<div class="smsub" style="margin-top:6px">O passado não garante o futuro: Graham lembra que só o '
          'valor da empresa sustenta a recuperação do preço.</div></div></details>')
    return h + d + '</div>'


RKP_CSS = """<style>
.rkp{border:1px solid rgba(128,128,128,.22);border-radius:18px;padding:14px 14px 10px;margin:6px 0 14px;text-align:left;
box-shadow:0 2px 10px rgba(0,0,0,.04)}
.rkp .hd{font-weight:800;font-size:1.06rem;line-height:1.25}
.rkp .sb{font-size:.8rem;opacity:.72;margin:3px 0 10px;line-height:1.45}
.rkp .lgd{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:.73rem;margin-bottom:8px}
.rkp .lgd span{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.rkp .lgd i{display:inline-block;width:10px;height:10px;border-radius:3px}
.rkp .rw{display:grid;grid-template-columns:24px 80px 1fr 50px;align-items:center;gap:0 6px;padding:5px 0;
text-decoration:none!important;color:inherit}
.rkp .rw .n{font-size:.72rem;font-weight:700;opacity:.5}
.rkp .rw .t{font-weight:800;font-size:.86rem;white-space:nowrap;line-height:1.1}
.rkp .rw .t small{display:inline-block;font-size:.58rem;font-weight:700;color:#fff;background:#3b6fd6;border-radius:6px;
padding:0 4px;margin-left:3px;vertical-align:2px}
.rkp .rw .br{position:relative;height:16px;border-radius:5px;background:rgba(128,128,128,.10)}
.rkp .rw .br i{position:absolute;left:0;top:0;bottom:0;border-radius:5px}
.rkp .rw .br em{position:absolute;top:-3px;bottom:-3px;width:0;border-left:1.5px dashed rgba(25,25,25,.55)}
.rkp .rw .v{text-align:right;font-weight:800;font-size:.9rem;font-variant-numeric:tabular-nums}
.rkp .rw .w{grid-column:3/5;font-size:.68rem;opacity:.75;margin-top:1px;line-height:1.2}
.rkp .ib{display:grid;grid-template-columns:24px 80px 1fr 50px;gap:0 6px;font-size:.66rem;opacity:.7;margin:2px 0 4px}
.rkp .ib span{grid-column:3/4;position:relative;height:12px}
.rkp .ib span b{position:absolute;transform:translateX(-50%);white-space:nowrap;font-weight:700}
.rkp .ft{border-top:1px solid rgba(128,128,128,.16);margin-top:8px;padding-top:9px;font-size:.8rem;line-height:1.45}
.rkp .ft .ch{display:flex;flex-wrap:wrap;gap:5px;margin:5px 0 6px}
.rkp .ft .ch a{display:inline-block;border:1px solid rgba(59,111,214,.45);background:rgba(59,111,214,.06);border-radius:11px;
padding:1px 9px;font-size:.78rem;font-weight:700;text-decoration:none!important}
.rkp .ft .ch a small{font-weight:600;opacity:.7;margin-left:3px}
.rkc{width:100%;border-collapse:separate;border-spacing:3px;table-layout:fixed;font-size:.72rem;margin:2px 0 4px}
.rkc th{font-size:.64rem;opacity:.65;font-weight:600;text-align:center;padding:2px 0;border:none}
.rkc td{text-align:center;border-radius:6px;padding:6px 0;font-weight:700;font-variant-numeric:tabular-nums;border:none}
.rkc tr,.rkc th,.rkc td{border:none!important}
.rkc td.tk,.rkc th.tk{text-align:left;padding-left:2px;width:64px;background:none}
.rkc td.tk a{font-weight:800;text-decoration:none!important}
</style>"""
_RK_TOM = {"bom": ("#1f8a4c", "parece exagero"), "atencao": ("#d07a00", "pede leitura"),
           "ruim": ("#c23b3b", "caiu com motivo"), "neutro": ("#9aa4b2", "sem leitura clara")}


def _rk_painel(t, per, col, ib_var):
    """As 10 maiores quedas em barras, coloridas pelo motivo da queda, com o Ibovespa como referência."""
    from html import escape as esc
    pont = per == "Pontuação"
    top = t.head(10) if pont else t[t[col] < 0].head(10)
    if top.empty:
        st.markdown(RKP_CSS + f'<div class="rkp"><div class="hd">📈 Nenhuma ação caiu {rk.NOME_LONGO[per]}</div>'
                    '<div class="sb">Com os filtros escolhidos, todas ficaram estáveis ou subiram.</div></div>',
                    unsafe_allow_html=True)
        return
    toms = {}
    for tk_ in top["Ticker"]:
        q_ = _queda(tk_)
        toms[tk_] = (q_.get("tom", "neutro") if q_ else "neutro", q_.get("curto", "") if q_ else "")
    cnt = {k: sum(1 for v_ in toms.values() if v_[0] == k) for k in _RK_TOM}
    if pont:
        mx = 100.0
        fortes = int((t[col] >= 50).sum())
        sub = (f'{len(t)} ações analisadas · {fortes} com queda forte (pontuação 50 ou mais) · mediana '
               f'{t[col].median():.0f} de 100.')
    else:
        mx = max(float(-top[col].min()), abs(ib_var) if pd.notna(ib_var) else 0, 1.0)
        caiu = int((t[col] < 0).sum())
        sub = ((f'Ibovespa {_pct(ib_var, 1)} {rk.NOME_LONGO[per]} · ' if pd.notna(ib_var) else "")
               + f'{caiu} de {len(t)} caíram · mediana {_pct(t[col].median(), 1)}.')
    tem_c = {c["t"] for c in st.session_state.get("cart", [])}
    h = (RKP_CSS + '<div class="rkp"><div class="hd">📉 '
         + (f'As {len(top)} quedas mais intensas' if pont else f'As {len(top)} maiores quedas {rk.NOME_LONGO[per]}')
         + f'</div><div class="sb">{esc(sub)}</div><div class="lgd">'
         + "".join(f'<span><i style="background:{c_}"></i>{cnt[k]} {esc(n_)}</span>'
                   for k, (c_, n_) in _RK_TOM.items() if cnt[k]) + '</div>')
    ib_pos = None
    if not pont and pd.notna(ib_var) and ib_var < 0:
        ib_pos = min(-ib_var / mx * 100, 100)
        h += f'<div class="ib"><span><b style="left:{ib_pos:.1f}%">Ibovespa {_pct(ib_var, 1)}</b></span></div>'
    elif pont:
        h += '<div class="ib"><span><b style="left:50%">forte a partir de 50</b></span></div>'
        ib_pos = 50.0
    for i, (_, r) in enumerate(top.iterrows()):
        tk = r["Ticker"]
        v = float(r[col])
        tom, curto = toms[tk]
        cor = _RK_TOM[tom][0]
        larg = (v / mx * 100) if pont else max(-v, 0) / mx * 100
        val = f"{v:.0f}" if pont else _pct(v, 1)
        h += (f'<a class="rw" href="{link_acao(tk)}" target="_self"><span class="n">#{i + 1}</span>'
              f'<span class="t">{esc(tk)}' + ('<small>sua</small>' if tk in tem_c else "") + '</span>'
              f'<span class="br"><i style="width:{max(larg, 1.5):.1f}%;background:{cor}"></i>'
              + (f'<em style="left:{ib_pos:.1f}%"></em>' if ib_pos is not None else "") + '</span>'
              f'<span class="v" style="color:{cor if tom != "neutro" else "inherit"}">{val}</span>'
              f'<span class="n"></span><span></span><span class="w">{esc(curto or _RK_TOM[tom][1])}</span></a>')
    pos_c = [(tk_, i + 1) for i, tk_ in enumerate(t["Ticker"]) if tk_ in tem_c]
    h += '<div class="ft">'
    if pos_c:
        h += ('<b>📂 Suas ações no ranking</b><div class="ch">' + "".join(
            f'<a class="tk" href="{link_acao(tk_)}" target="_self">{esc(tk_)}<small>#{p_} de {len(t)}</small></a>'
            for tk_, p_ in pos_c) + '</div>')
    h += ('<span style="opacity:.8">Cor = o que o “Por que caiu” encontrou. Graham: ação que caiu não está barata só '
          'por isso. As que seguem aprovadas pelos livros e ficaram abaixo do preço máximo estão em “Ações em '
          'promoção”.</span></div></div>')
    st.markdown(h, unsafe_allow_html=True)


def _rk_cor(v):
    """Cor da célula do mapa de calor: vermelho (caiu), cinza claro (0) e verde (subiu), limitada a ±30%."""
    if pd.isna(v):
        return "rgba(128,128,128,.08)", "inherit"
    f = min(abs(v) / 30, 1) ** .8
    a, b = (0xf1, 0xf1, 0xf3), ((0xc2, 0x3b, 0x3b) if v < 0 else (0x1f, 0x8a, 0x4c))
    c = tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3))
    return "#%02x%02x%02x" % c, ("#ffffff" if f > .5 else "#191919")


def ranking_quedas():
    from html import escape as esc
    per0 = rk.DA_COLUNA.get(horizonte, "Pontuação")
    per = st.segmented_control("Período", list(rk.PERIODOS), default=per0, key="rk_per") or per0
    filtros = st.pills("Filtros", ["Aprovadas pelos livros", "Sobrevendidas", "Abaixo da MM200", "Volume alto",
                                   "Perto da mínima"], selection_mode="multi", key="rk_filtros") or []
    setores_ = ["Todos os setores"] + sorted(tab["Setor"].unique())
    setor = st.selectbox("Setor", setores_, key="rk_setor", label_visibility="collapsed")
    col, n, _ = rk.PERIODOS[per]
    base = tab.copy()
    if so_sobrevendidas:
        base = base[base["RSI 14"] < 30]
    if so_abaixo_mm200:
        base = base[base["vs MM200 %"] < 0]
    if so_graham:
        base = base[base["Aprovada"]]
    if queda_min and per != "Pontuação":
        base = base[base[col] <= -queda_min]
    t = rk.ordenar(rk.filtrar(base, filtros, None if setor == setores_[0] else setor), per)
    ib = ibov_hist()
    ib_var = rk.ibov_periodo(ib, n) if per != "Pontuação" else np.nan
    px = sm._precos(dados)

    if t.empty:
        st.info("Nenhuma ação com esses filtros.")
        return
    _rk_painel(t, per, col, ib_var)

    st.subheader(f"Maiores quedas · {rk.NOME_LONGO[per]}" if per != "Pontuação" else "Quedas mais intensas")
    todas = st.toggle(f"Mostrar todas as {len(t)}", value=False, key="rk_todas") if len(t) > 10 else True
    mostra = t if todas else t.head(10)
    st.markdown(SM_CSS + "".join(_cartao_rank(i + 1, r, per, ib_var, px)
                                 for i, (_, r) in enumerate(mostra.iterrows())), unsafe_allow_html=True)
    if per == "Pontuação":
        st.caption("A **pontuação de queda** resume, de 0 a 100, o quanto a ação está apanhando: queda do dia, da "
                   "semana e do mês, distância da máxima de 52 semanas, RSI e distância da média de 200 dias. "
                   "**Forte** a partir de 50, **moderada** de 30 a 49. Não é nota de qualidade: uma queda forte pode "
                   "ser oportunidade ou aviso, e o **Por que caiu** de cada ação ajuda a separar os dois.")
    st.caption("**Queda rara** aparece quando a variação está entre as 10% piores do histórico de 5 anos da própria "
               "ação. Toque no ticker para abrir a análise.")

    # ---- Mapa de calor ----
    st.subheader("🗺️ Mapa de calor")
    st.caption("Cada linha é uma ação, cada coluna um período. Vermelho = caiu, verde = subiu. Mostra se a queda é "
               "de agora ou vem de longe.")
    cols_h = ["Dia %", "5 dias %", "1 mês %", "3 meses %", "6 meses %", "12 meses %", "Da máx. 52s %"]
    rot_h = ["Hoje", "5d", "1m", "3m", "6m", "12m", "Máx."]
    hm = t.head(30 if not todas else len(t))
    h_ = ('<table class="rkc"><tr><th class="tk"></th>' + "".join(f'<th>{r_}</th>' for r_ in rot_h) + '</tr>')
    for _, r in hm.iterrows():
        h_ += f'<tr><td class="tk"><a class="tk" href="{link_acao(r["Ticker"])}" target="_self">{r["Ticker"]}</a></td>'
        for c_ in cols_h:
            v_ = r[c_]
            bg, fg = _rk_cor(v_)
            txt_ = "" if pd.isna(v_) else "0" if round(v_) == 0 else f"{round(v_):+d}".replace("-", "−")
            h_ += f'<td style="background:{bg};color:{fg}" title="{r["Ticker"]} · {c_}: {_pct(v_, 1)}">{txt_}</td>'
        h_ += '</tr>'
    st.markdown(RKP_CSS + h_ + '</table>', unsafe_allow_html=True)
    st.caption("Números em %. Cores limitadas a ±30% para não esconder as diferenças menores; o número mostra a "
               "variação real. Toque no ticker para abrir a análise.")

    panorama_quedas()

    # ---- Tabela ----
    with st.expander("📋 Tabela completa"):
        cols = ["Ticker", "Setor", "Preço (R$)", "Dia %", "5 dias %", "1 mês %", "3 meses %", "12 meses %",
                "Da máx. 52s %", "RSI 14", "vs MM200 %", "Volume x média", "Pontuação de queda", "Sinais"]
        if CELULAR:
            cols = ["Ticker", "Dia %", "1 mês %", "Da máx. 52s %", "Pontuação de queda"]
        pct = {k: st.column_config.NumberColumn(format="%.2f%%") for k in cols if k.endswith("%")}
        st.caption("Toque numa ação da tabela para abrir a análise.")
        ev_rk = st.dataframe(
            t[cols], hide_index=True, width="stretch", height=420 if CELULAR else 520,
            on_select="rerun", selection_mode="single-cell", key=f"tab_rank_{per}_{len(t)}",
            column_config={**pct,
                           "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                           "RSI 14": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f"),
                           "Volume x média": st.column_config.NumberColumn(format="%.1fx"),
                           "Pontuação de queda": st.column_config.ProgressColumn(min_value=0, max_value=100,
                                                                                 format="%.0f")})
        ao_tocar(ev_rk, t[cols], "rank")
        st.download_button("Baixar tabela (CSV)", t.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                           "quedas_b3.csv", "text/csv")


# ---------------- Quedas por setor ----------------
SE_CSS = """<style>
.sep{border:1px solid rgba(128,128,128,.22);border-radius:18px;padding:14px 14px 10px;margin:6px 0 14px;text-align:left;
box-shadow:0 2px 10px rgba(0,0,0,.04)}
.sep .hd{font-weight:800;font-size:1.06rem;line-height:1.25}
.sep .sb{font-size:.8rem;opacity:.72;margin:3px 0 8px;line-height:1.45}
.sep .ld{font-size:.86rem;line-height:1.45;margin:0 0 10px;padding:8px 10px;border-radius:10px}
.sep .lgd{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:.73rem;margin-bottom:8px}
.sep .lgd span{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.sep .lgd i{display:inline-block;width:10px;height:10px;border-radius:3px}
.sep .lgd i.ln{width:0;height:12px;border-radius:0;border-left:1.5px dashed #3b6fd6}
.sep .lgd i.bl{border-radius:50%;box-shadow:0 0 0 1.5px #fff,0 1px 2px rgba(0,0,0,.25)}
.sep .rw{display:grid;grid-template-columns:124px 1fr 52px;align-items:center;gap:0 8px;padding:6px 0 5px;
border-top:1px solid rgba(128,128,128,.10)}
.sep .rw .t{font-weight:800;font-size:.8rem;line-height:1.15;word-break:keep-all;overflow-wrap:normal}
.sep .rw .br{position:relative;height:18px}
.sep .rw .br .z{position:absolute;top:-4px;bottom:-4px;width:0;border-left:1px solid rgba(128,128,128,.55)}
.sep .rw .br .i{position:absolute;top:-5px;bottom:-5px;width:0;border-left:1.5px dashed #3b6fd6;z-index:1}
.sep .rw .br b{position:absolute;top:0;bottom:0}
.sep .rw .v{text-align:right;font-weight:800;font-size:.92rem;font-variant-numeric:tabular-nums}
.sep .rw .w{grid-column:1/4;font-size:.7rem;opacity:.75;margin-top:3px;line-height:1.3}
.sep .rw .w a{font-weight:700;text-decoration:none!important}
.sep .ib{display:grid;grid-template-columns:124px 1fr 52px;gap:0 8px;font-size:.66rem;margin:0 0 4px}
.sep .ib span{grid-column:2/3;position:relative;height:13px}
.sep .ib span b{position:absolute;transform:translateX(-50%);white-space:nowrap;font-weight:700;color:#3b6fd6}
.sep .ft{border-top:1px solid rgba(128,128,128,.16);margin-top:6px;padding-top:9px;font-size:.8rem;line-height:1.45}
.sep .ft .ch{display:flex;flex-wrap:wrap;gap:5px;margin:5px 0 9px}
.sep .ft .ch a{display:inline-block;border:1px solid rgba(59,111,214,.45);background:rgba(59,111,214,.06);border-radius:11px;
padding:1px 9px;font-size:.78rem;font-weight:700;text-decoration:none!important}
.sep .ft .ch a small{font-weight:600;opacity:.7;margin-left:4px}
.sep .pl{position:relative;margin:4px 4px 30px 30px}
.sep .pl .q{position:absolute;width:50%;height:50%}
.sep .pl .qn{position:absolute;font-size:.66rem;font-weight:800;white-space:nowrap;display:flex;align-items:center;gap:4px;
opacity:.85}
.sep .pl .qn i{display:inline-block;width:8px;height:8px;border-radius:50%}
.sep .pl .gy{position:absolute;left:0;right:0;height:0;border-top:1px dashed rgba(128,128,128,.18)}
.sep .pl .gx{position:absolute;top:0;bottom:0;width:0;border-left:1px dashed rgba(128,128,128,.18)}
.sep .pl .gy.z{border-top:1.5px solid rgba(128,128,128,.55)}.sep .pl .gx.z{border-left:1.5px solid rgba(128,128,128,.55)}
.sep .pl .gy span{position:absolute;left:-32px;top:-7px;width:27px;text-align:right;font-size:.62rem;opacity:.6}
.sep .pl .gx span{position:absolute;bottom:-18px;left:0;transform:translateX(-50%);font-size:.62rem;opacity:.6;
white-space:nowrap}
.sep .pl .pt{position:absolute;border-radius:50%;transform:translate(-50%,-50%);z-index:2;
box-shadow:0 0 0 2px #fff,0 1px 4px rgba(0,0,0,.28)}
.sep .pl .lb{position:absolute;font-size:.68rem;font-weight:700;line-height:1;white-space:nowrap;z-index:3}
.sep .xt{text-align:center;font-size:.68rem;opacity:.6;margin-top:-4px}
.sep .yt{font-size:.68rem;opacity:.6;margin:0 0 4px}
.sep .fs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:12px 0 4px}
.sep .fs>div{border-radius:12px;padding:8px 10px;font-size:.76rem;line-height:1.35}
.sep .fs .h{font-weight:800;font-size:.82rem;display:flex;align-items:center;gap:5px}
.sep .fs .h i{display:inline-block;width:9px;height:9px;border-radius:50%}
.sep .fs .e{opacity:.7;font-size:.7rem;margin:1px 0 5px}
.sep .fs .s{display:flex;justify-content:space-between;gap:6px;padding:2px 0;border-top:1px solid rgba(128,128,128,.12)}
.sep .fs .s b{font-weight:700}.sep .fs .s span{opacity:.75;white-space:nowrap;font-variant-numeric:tabular-nums}
</style>"""
_SE_FASE = {"Liderando": ("#1f8a4c", "melhor que o Ibovespa em 3 meses e no último mês"),
            "Perdendo força": ("#b7791f", "melhor em 3 meses, mas pior no último mês"),
            "Ficando para trás": ("#c23b3b", "pior que o Ibovespa em 3 meses e no último mês"),
            "Melhorando": ("#3b6fd6", "pior em 3 meses, mas melhor no último mês")}


def _pp(v):
    """Diferença em pontos percentuais com sinal."""
    return "—" if pd.isna(v) else (f'+{_br(v, 1)}' if v >= 0 else _br(v, 1).replace("-", "−")) + " p.p."


def _se_painel(res, nl, ib_var, prom, cart_):
    """Os setores em barras divergentes a partir do zero, com a linha do Ibovespa e onde olhar."""
    from html import escape as esc
    lk = lambda t_: f'<a class="tk" href="{link_acao(t_)}" target="_self">{esc(t_)}</a>'
    vals = list(res["var"]) + ([ib_var] if pd.notna(ib_var) else [])
    lo, hi = min(min(vals), 0.0), max(max(vals), 0.0)
    pad = max(hi - lo, 1.0) * .06
    lo, hi = lo - (pad if lo < 0 else 0), hi + (pad if hi > 0 else 0)
    P = lambda v: (v - lo) / (hi - lo) * 100
    z = P(0)
    caindo = int((res["var"] < 0).sum())
    pior_ = res.iloc[0]
    if pior_["var"] < 0:
        gen_ = pior_["caindo"] >= 75
        cor_l = "#c23b3b" if gen_ else "#d07a00"
        ld = (f'<b>{esc(pior_["Setor"])}</b> é o setor que mais caiu ({_pct(pior_["var"], 1)} {esc(nl)}'
              + (f', {_br(abs(pior_["vs_ibov"]), 1)} p.p. pior que o Ibovespa' if pd.notna(pior_["vs_ibov"])
                 and pior_["vs_ibov"] < 0 else "") + '). '
              + ("A queda é geral no setor: o motivo costuma ser o setor ou o mercado, não uma empresa."
                 if gen_ else "A queda se concentra em poucas empresas: vale ver o que aconteceu com elas."))
    else:
        cor_l = "#1f8a4c"
        ld = f'Nenhum setor caiu {esc(nl)}: com tudo subindo, promoções ficam raras.'
    h = (SE_CSS + f'<div class="sep"><div class="hd">🏭 Os setores {esc(nl)}</div><div class="sb">'
         + (f'Ibovespa {_pct(ib_var, 1)} · ' if pd.notna(ib_var) else "")
         + f'{caindo} de {len(res)} setores caíram · cada barra é a mediana das ações do setor.</div>'
         f'<div class="ld" style="background:{cor_l}12;border-left:3px solid {cor_l}">{ld}</div>'
         '<div class="lgd"><span><i style="background:#c23b3b"></i>caiu</span>'
         '<span><i style="background:#1f8a4c"></i>subiu</span>'
         + ('<span><i class="ln"></i>Ibovespa</span>' if pd.notna(ib_var) else "") + '</div>')
    if pd.notna(ib_var):
        h += f'<div class="ib"><span><b style="left:{min(max(P(ib_var), 12), 88):.1f}%">Ibovespa {_pct(ib_var, 1)}</b></span></div>'
    for _, r in res.iterrows():
        v = float(r["var"])
        cor = "#c23b3b" if v < 0 else "#1f8a4c"
        a_, b_ = sorted((z, P(v)))
        raio = "4px 0 0 4px" if v < 0 else "0 4px 4px 0"
        nc = round(r["caindo"] / 100 * r["n"])
        em_prom = [t_ for t_, *_ in r["acoes"] if t_ in prom]
        meus = [t_ for t_, *_ in r["acoes"] if t_ in cart_]
        w_ = [f'{nc} de {r["n"]} caíram']
        if pd.notna(r["vs_ibov"]):
            w_.append(f'{_pp(r["vs_ibov"])} vs Ibovespa')
        if em_prom:
            w_.append('🏷️ ' + ", ".join(lk(t_) for t_ in em_prom))
        if meus:
            w_.append('<span style="color:#3b6fd6">📂 ' + ", ".join(lk(t_) for t_ in meus) + '</span>')
        h += (f'<div class="rw"><span class="t">{esc(r["Setor"])}</span><span class="br">'
              f'<b style="left:{a_:.2f}%;width:{max(b_ - a_, .8):.2f}%;background:{cor};border-radius:{raio}"></b>'
              f'<span class="z" style="left:{z:.2f}%"></span>'
              + (f'<span class="i" style="left:{P(ib_var):.2f}%"></span>' if pd.notna(ib_var) else "")
              + f'</span><span class="v" style="color:{cor}">{_pct(v, 1)}</span>'
              f'<span class="w">{" · ".join(w_)}</span></div>')
    olhar = [(t_, r_["Setor"]) for _, r_ in res.iterrows() if r_["var"] < 0
             for t_, *_ in r_["acoes"] if t_ in prom]
    h += '<div class="ft">'
    if olhar:
        h += ('<b style="color:#1f8a4c">🏷️ Onde olhar</b>: setores em queda com ações em promoção pelos livros.'
              '<div class="ch">' + "".join(f'<a class="tk" href="{link_acao(t_)}" target="_self">{esc(t_)}'
                                           f'<small>{esc(s_)}</small></a>' for t_, s_ in olhar) + '</div>')
    meus_ = [(t_, r_["Setor"], r_["var"]) for _, r_ in res.iterrows() for t_, *_ in r_["acoes"] if t_ in cart_]
    if meus_:
        h += ('<b style="color:#3b6fd6">📂 Sua carteira por setor</b><div class="ch">' + "".join(
            f'<a class="tk" href="{link_acao(t_)}" target="_self">{esc(t_)}<small>{esc(s_)} {_pct(v_, 1)}</small></a>'
            for t_, s_, v_ in meus_) + '</div>')
    h += ('<span style="opacity:.8">Mediana: uma ação muito fora da curva não distorce o setor. Barra à esquerda da '
          'linha azul = setor pior que o Ibovespa. 🏷️ = em promoção pelos livros (aprovada e abaixo do preço '
          'máximo).</span></div></div>')
    st.markdown(h, unsafe_allow_html=True)


def _se_rotacao(rot, aprov_fase):
    """Rotação setorial desenhada em HTML: quadrantes, bolhas por setor e a lista de cada fase."""
    from html import escape as esc
    def faixa(v):
        """Limites do eixo: os dados com folga e pelo menos 28% do espaço de cada lado do zero."""
        neg, pos_ = max(-float(v.min()), 0.0), max(float(v.max()), 0.0)
        tot = max(neg + pos_, 2.0)
        neg, pos_ = neg + tot * .16, pos_ + tot * .16
        neg, pos_ = max(neg, pos_ * .39), max(pos_, neg * .39)
        return -neg, pos_
    x0_, x1_ = faixa(rot["rel3"])
    y0_, y1_ = faixa(rot["rel1"])
    W, H = (300, 290) if CELULAR else (720, 400)
    X = lambda v: (v - x0_) / (x1_ - x0_) * 100
    Y = lambda v: (y1_ - v) / (y1_ - y0_) * 100
    raio = lambda n_: min(max(9 + n_ * 1.2, 12), 24) / 2
    pts = [(X(a_) * W / 100, Y(b_) * H / 100, raio(n_) + 2) for a_, b_, n_ in zip(rot["rel3"], rot["rel1"], rot["n"])]
    caixas = [(0, 92, 0, 18), (W - 80, W, 0, 18), (0, 112, H - 18, H), (W - 100, W, H - 18, H)]
    pos = {}

    def custo(b):
        a0, a1, b0, b1 = b
        c = sum(1 for px_, py_, r_ in pts if a0 - r_ < px_ < a1 + r_ and b0 - r_ < py_ < b1 + r_)
        c += sum(3 for c0, c1, d0, d1 in caixas if a0 < c1 and c0 < a1 and b0 < d1 and d0 < b1)
        c += 6 * (a0 < -26 or a1 > W + 2 or b0 < 0 or b1 > H)
        return c
    for i, r in rot.sort_values("rel1", ascending=False).iterrows():
        px_, py_ = X(r["rel3"]) * W / 100, Y(r["rel1"]) * H / 100
        w_, h_, o = len(r["Setor"]) * 6.2 + 2, 12, raio(r["n"]) + 4
        cand = [("t", (px_ - w_ / 2, px_ + w_ / 2, py_ - o - h_, py_ - o)),
                ("b", (px_ - w_ / 2, px_ + w_ / 2, py_ + o, py_ + o + h_)),
                ("r", (px_ + o, px_ + o + w_, py_ - h_ / 2, py_ + h_ / 2)),
                ("l", (px_ - o - w_, px_ - o, py_ - h_ / 2, py_ + h_ / 2))]
        k_, bx = min(cand, key=lambda c_: custo(c_[1]))
        pos[i] = (k_, o)
        caixas.append(bx)
    def marcas(a0, a1):
        pa = next(p_ for p_ in (.5, 1, 2, 5, 10, 20, 50, 100) if (a1 - a0) / p_ <= 4.5)
        return [k * pa for k in range(int(np.ceil(a0 / pa)), int(np.floor(a1 / pa)) + 1)
                if a0 + (a1 - a0) * .06 < k * pa < a1 - (a1 - a0) * .06 or k == 0]
    fmt = lambda v: "0" if v == 0 else (f"+{v:g}" if v > 0 else f"−{abs(v):g}").replace(".", ",")
    h = (SE_CSS + '<div class="sep"><div class="hd">🔄 Rotação setorial</div>'
         '<div class="sb">Cada bolha é um setor (maior = mais ações), comparado ao Ibovespa. Para a <b>direita</b>: '
         'melhor em 3 meses (tendência). Para <b>cima</b>: melhor no último mês (momento). Os setores costumam girar '
         'no sentido horário: Melhorando → Liderando → Perdendo força → Ficando para trás.</div>'
         '<div class="yt">↑ melhor no último mês</div>'
         f'<div class="pl" style="height:{H}px">')
    cx, cy = X(0), Y(0)
    for (css_, f_) in ((f"left:0;top:0;width:{cx:.2f}%;height:{cy:.2f}%", "Melhorando"),
                       (f"left:{cx:.2f}%;top:0;width:{100 - cx:.2f}%;height:{cy:.2f}%", "Liderando"),
                       (f"left:{cx:.2f}%;top:{cy:.2f}%;width:{100 - cx:.2f}%;height:{100 - cy:.2f}%", "Perdendo força"),
                       (f"left:0;top:{cy:.2f}%;width:{cx:.2f}%;height:{100 - cy:.2f}%", "Ficando para trás")):
        h += f'<div class="q" style="{css_};background:{_SE_FASE[f_][0]}0d"></div>'
    for (css_, f_) in (("left:6px;top:6px", "Melhorando"), ("right:6px;top:6px", "Liderando"),
                       ("right:6px;bottom:6px", "Perdendo força"), ("left:6px;bottom:6px", "Ficando para trás")):
        h += f'<div class="qn" style="{css_}"><i style="background:{_SE_FASE[f_][0]}"></i>{f_}</div>'
    for v in marcas(y0_, y1_):
        h += f'<div class="gy{" z" if v == 0 else ""}" style="top:{Y(v):.2f}%"><span>{fmt(v)}</span></div>'
    for v in marcas(x0_, x1_):
        h += f'<div class="gx{" z" if v == 0 else ""}" style="left:{X(v):.2f}%"><span>{fmt(v)}</span></div>'
    for i, r in rot.iterrows():
        c_ = _SE_FASE[r["Fase"]][0]
        d_ = raio(r["n"]) * 2
        tit = (f'{r["Setor"]} · 3 meses {_pct(r["r3"], 1)} ({_pp(r["rel3"])} vs Ibov) · 1 mês {_pct(r["r1"], 1)} '
               f'({_pp(r["rel1"])})')
        h += (f'<span class="pt" title="{esc(tit)}" style="left:{X(r["rel3"]):.2f}%;top:{Y(r["rel1"]):.2f}%;'
              f'width:{d_:.0f}px;height:{d_:.0f}px;background:{c_}"></span>')
        k_, o = pos[i]
        tr = {"t": f"translate(-50%,calc(-100% - {o:.0f}px))", "r": f"translate({o:.0f}px,-50%)",
              "l": f"translate(calc(-100% - {o:.0f}px),-50%)", "b": f"translate(-50%,{o:.0f}px)"}[k_]
        h += (f'<span class="lb" style="left:{X(r["rel3"]):.2f}%;top:{Y(r["rel1"]):.2f}%;transform:{tr}">'
              f'{esc(r["Setor"])}</span>')
    h += '</div><div class="xt">vs Ibovespa em 3 meses, em p.p. · melhor →</div><div class="fs">'
    for f_ in ("Melhorando", "Liderando", "Ficando para trás", "Perdendo força"):
        c_, e_ = _SE_FASE[f_]
        d_ = rot[rot["Fase"] == f_].sort_values("rel3", ascending=False)
        h += (f'<div style="background:{c_}0f"><div class="h"><i style="background:{c_}"></i>{f_}</div>'
              f'<div class="e">{e_}</div>'
              + ("".join(f'<div class="s"><b>{esc(r_["Setor"])}</b><span>{_pp(r_["rel3"]).replace(" p.p.", "")} · '
                         f'{_pp(r_["rel1"]).replace(" p.p.", "")}</span></div>' for _, r_ in d_.iterrows())
                 if len(d_) else '<div class="s"><span>nenhum setor</span></div>') + '</div>')
    h += ('</div><div class="sb" style="margin:2px 0 0">Números: 3 meses · 1 mês, em p.p. contra o Ibovespa.</div>'
          '<div class="ft"><b>Graham:</b> o investidor não precisa adivinhar a próxima rotação. Setores ficando para '
          'trás com empresas aprovadas pelos livros são onde o Sr. Mercado costuma oferecer preços melhores.')
    if aprov_fase:
        h += ('<div class="ch">' + "".join(
            f'<a class="tk" href="{link_acao(t_)}" target="_self">{esc(t_)}<small>{esc(s_)}</small></a>'
            for t_, s_ in aprov_fase) + '</div>')
    st.markdown(h + '</div></div>', unsafe_allow_html=True)


def quedas_por_setor():
    from html import escape as esc
    per = st.segmented_control("Período", list(se.PERIODOS), default="1 mês", key="st_per") or "1 mês"
    col, dias = se.PERIODOS[per]
    grupo = se.grupos(tab, a.BESST if so_besst else None)
    ib = ibov_hist()
    ib_var = rk.ibov_periodo(ib, None if per == "Da máxima" else dias)
    px = sm._precos(dados)
    jan = max(dias, 21)
    res = se.resumo(tab, grupo, col, ib_var, px, jan)
    if res.empty:
        st.info("Sem setores para mostrar.")
        return
    nl = se.NOME_LONGO[per]
    prom = set(pl.indicadas(tab)["Ticker"]) if len(tab) else set()
    cart_ = {c_["t"]: c_["q"] for c_ in st.session_state.get("cart", [])}
    _se_painel(res, nl, ib_var, prom, cart_)

    # ---- cartões por setor ----
    st.subheader("Setor a setor")
    h = SM_CSS
    for _, r in res.iterrows():
        cor_v = "#c23b3b" if r["var"] < 0 else "#1f8a4c"
        h += (f'<div class="sm"><div class="smh"><b style="color:inherit;font-size:1.15rem">{esc(r["Setor"])}</b>'
              f'<span style="margin-left:auto;text-align:right;line-height:1.1"><b style="color:{cor_v};'
              f'font-size:1.3rem">{_pct(r["var"], 1)}</b><br><span class="smsub">{esc(nl)}</span></span></div>'
              f'<div class="cr">{r["n"]} ações · mediana do setor</div>')
        if col != "Da máx. 52s %":
            idx = se.indice(px, [x[0] for x in r["acoes"]], jan)
            if len(idx) > 2:
                h += se.linhas_svg(idx, se.ibov_base(ib, idx.index))
                h += (f'<div class="smlg">setor (peso igual) × <span style="color:#3b6fd6">Ibovespa tracejado</span>'
                      f' · últimos {jan} pregões</div>')
        cel = [("vs Ibovespa", (f'{_br(r["vs_ibov"], 1)} p.p.'.replace("-", "−") if r["vs_ibov"] < 0
                                else f'+{_br(r["vs_ibov"], 1)} p.p.') if pd.notna(r["vs_ibov"]) else "—"),
               ("Em queda", f'{r["caindo"]:.0f}%'), ("Sob MM200", f'{r["abaixo_mm200"]:.0f}%'),
               ("Yield", f'{_br(r["dy"], 1)}%' if pd.notna(r["dy"]) else "—"),
               ("P/L", _br(r["pl"], 1) if pd.notna(r["pl"]) else "—")]
        cel = [c_ for c_ in cel if c_[0] in ("vs Ibovespa", "Em queda", "Yield", "P/L")]
        cel = [("Caíram", f'{round(r["caindo"] / 100 * r["n"]):.0f} de {r["n"]}') if a_ == "Em queda" else
               ("Dividendos", b_) if a_ == "Yield" else (a_, b_) for a_, b_ in cel]
        h += '<div class="smd">' + "".join(f'<div><span class="cr">{esc(a_)}</span><br><b>{esc(b_)}</b></div>'
                                          for a_, b_ in cel) + '</div>'
        h += (f'<div class="smsub">Pior: <b>{esc(r["pior"])}</b> {_pct(r["pior_v"], 1)} · Melhor: '
              f'<b>{esc(r["melhor"])}</b> {_pct(r["melhor_v"], 1)}</div>')
        lk_ = lambda ts: ", ".join(f'<a class="tk" href="{link_acao(t_)}" target="_self">{esc(t_)}</a>' for t_ in ts)
        em_prom = [t_ for t_, *_ in r["acoes"] if t_ in prom]
        meus = [t_ for t_, *_ in r["acoes"] if t_ in cart_]
        if em_prom:
            h += f'<div class="rkq">🏷️ <b style="color:#1f8a4c">Em promoção pelos livros:</b> {lk_(em_prom)}</div>'
        elif r["aprovadas"]:
            h += (f'<div class="rkq">✅ <b>Aprovadas pelos livros</b> (mas acima do preço máximo): '
                  f'{lk_(r["aprovadas"])}</div>')
        if meus:
            h += f'<div class="rkq" style="color:#3b6fd6">📂 <b>Você tem:</b> {lk_(meus)}</div>'
        lt = se.leitura(r, nl, dy_min)
        if lt:
            h += f'<div class="smsub" style="margin-top:4px">{esc(lt[0].upper() + lt[1:])}</div>'
        h += ('<details><summary>Ações do setor e mais números</summary><div style="margin-top:6px">'
              + f'<div class="smsub" style="margin-bottom:6px">P/VPA mediano '
              f'{_br(r["pvpa"], 2) if pd.notna(r["pvpa"]) else "—"} · margem de Graham mediana '
              f'{_pct(r["margem"], 0) if pd.notna(r["margem"]) else "—"} · '
              f'{r["abaixo_mm200"]:.0f}% das ações abaixo da média de 200 dias</div>'
              + se.barras_acoes(r["acoes"], link_acao)
              + '<div class="smsub">★ aprovada por Graham ou Bazin · toque no ticker para abrir a análise</div>'
              '</div></details></div>')
    st.markdown(h, unsafe_allow_html=True)
    st.caption("**vs Ibovespa:** quanto o setor foi melhor (+) ou pior (−) que o índice, em pontos percentuais. "
               "**Dividendos** e **P/L** são medianas do setor. **Em promoção:** ações aprovadas por Graham ou Bazin "
               "e abaixo do preço máximo de compra. Toque num ticker para abrir a análise.")

    # ---- rotação setorial ----
    rot = se.rotacao(px, tab, grupo, ib)
    if len(rot):
        atras = set(rot.loc[rot["Fase"] == "Ficando para trás", "Setor"])
        tg_ = tab.assign(_g=grupo.values)
        aprov_fase = [(r_["Ticker"], r_["_g"]) for _, r_ in tg_[tg_["Aprovada"] & tg_["_g"].isin(atras)].iterrows()]
        _se_rotacao(rot, aprov_fase)

    # ---- evolução ----
    with st.expander("📈 Evolução dos setores (base 100)"):
        jan_e = {"Hoje": 21, "5 dias": 21, "1 mês": 63, "3 meses": 63, "6 meses": 126, "12 meses": 252,
                 "Da máxima": 252}[per]
        fig = go.Figure()
        paleta = ["#c23b3b", "#1f8a4c", "#b7791f", "#7c3aed", "#0f766e", "#db2777", "#4b5563", "#ea580c",
                  "#2563eb", "#65a30d", "#9333ea", "#0891b2", "#a16207", "#be123c", "#15803d"]
        ult = None
        for i, (_, r) in enumerate(res.iterrows()):
            idx = se.indice(px, [x[0] for x in r["acoes"]], jan_e)
            if len(idx) > 2:
                ult = idx.index
                fig.add_trace(go.Scatter(x=idx.index, y=idx.values, name=r["Setor"], mode="lines",
                                         line=dict(width=1.8, color=paleta[i % len(paleta)]),
                                         hovertemplate="%{x|%d/%m}: %{y:.1f}<extra>" + r["Setor"] + "</extra>"))
        if ult is not None:
            ibb = se.ibov_base(ib, ult)
            if len(ibb):
                fig.add_trace(go.Scatter(x=ibb.index, y=ibb.values, name="Ibovespa", mode="lines",
                                         line=dict(width=2.4, color="#111", dash="dash")))
        fig.add_hline(y=100, line_color="#9aa4b2", line_width=1)
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.15),
                          yaxis_title="base 100" if not CELULAR else None, hovermode="x unified" if not CELULAR else "closest")
        mostrar(fig, 460, 440)
        st.caption(f"Cada setor como uma carteira com o mesmo valor em cada ação, começando em 100 há {jan_e} pregões.")

    # ---- mapa de ações ----
    with st.expander("🎯 Mapa das ações: queda desde a máxima × RSI"):
        tg = tab.assign(_g=grupo.values)
        fig = go.Figure()
        paleta2 = ["#c23b3b", "#1f8a4c", "#b7791f", "#7c3aed", "#0f766e", "#db2777", "#4b5563", "#ea580c",
                   "#2563eb", "#65a30d", "#9333ea", "#0891b2", "#a16207", "#be123c", "#15803d"]
        for i, (g_, d_) in enumerate(tg.groupby("_g")):
            fig.add_trace(go.Scatter(
                x=d_["Da máx. 52s %"], y=d_["RSI 14"], mode="markers" if CELULAR else "markers+text", name=g_,
                text=d_["Ticker"], textposition="top center", textfont_size=9,
                marker=dict(size=[13 if ap else 8 for ap in d_["Aprovada"]], color=paleta2[i % len(paleta2)],
                            symbol=["star" if ap else "circle" for ap in d_["Aprovada"]]),
                hovertemplate="%{text}: %{x:.0f}% da máxima · RSI %{y:.0f}<extra>" + g_ + "</extra>"))
        fig.add_hline(y=30, line_dash="dot", annotation_text="RSI 30 (sobrevenda)")
        fig.add_vline(x=-20, line_dash="dot", annotation_text="−20% da máx.")
        fig.update_layout(xaxis_title="Distância da máx. 52s (%)", yaxis_title="RSI 14",
                          margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2))
        mostrar(fig, 560, 460)
        st.caption("★ = aprovada por Graham ou Bazin. Canto inferior esquerdo: caiu muito e está sobrevendida.")


# ---------------- Lições dos livros ----------------
LV_CSS = """<style>
.lv{border:1px solid rgba(128,128,128,.25);border-radius:14px;padding:14px 16px;margin:10px 0}
.lv .t{display:flex;align-items:center;gap:8px;font-weight:700;font-size:1.08rem}
.lv .t .e{font-size:1.4rem}.lv .t .c{margin-left:auto;font-size:.72rem;font-weight:600;opacity:.65;
border:1px solid rgba(128,128,128,.4);border-radius:10px;padding:1px 8px;white-space:nowrap}
.lv .i{margin:8px 0 6px;padding:6px 0 6px 12px;border-left:3px solid #1f8a4c;font-style:italic;opacity:.92}
.lv.bz .i{border-left-color:#b7791f}.lv.jt .i{border-left-color:#3b6fd6}
.lv .h{background:rgba(31,138,76,.08);border-radius:10px;padding:8px 10px;margin-top:8px;font-size:.92rem}
.lv.bz .h{background:rgba(183,121,31,.09)}.lv.jt .h{background:rgba(59,111,214,.09)}
.lv .h b.k{display:block;font-size:.72rem;text-transform:uppercase;letter-spacing:.04em;opacity:.7;margin-bottom:2px}
.lv .h a{margin-right:8px;white-space:nowrap}
.lv details{margin-top:6px}.lv summary{cursor:pointer;font-weight:600;font-size:.92rem}
.lv details div{margin-top:6px;font-size:.93rem}
.lvck{display:flex;gap:10px;align-items:flex-start;padding:7px 0;border-bottom:1px solid rgba(128,128,128,.15)}
.lvck .s{font-size:1.1rem;width:22px;text-align:center}.lvck .d{font-size:.82rem;opacity:.7}
.cmp{width:100%;border-collapse:collapse;font-size:.88rem}.cmp td,.cmp th{padding:6px 4px;
border-bottom:1px solid rgba(128,128,128,.18);vertical-align:top;text-align:left}
.cmp th{font-size:.75rem;text-transform:uppercase;opacity:.7}
.gl dt{font-weight:700;margin-top:8px}.gl dd{margin:0 0 4px 0;opacity:.9}
</style>"""


LVX_CSS = """<style>
.lvh{border:1px solid rgba(128,128,128,.22);border-radius:18px;padding:14px 14px 12px;margin:4px 0 12px;text-align:left;
box-shadow:0 2px 10px rgba(0,0,0,.04)}
.lvh .hd{font-weight:800;font-size:1.06rem;line-height:1.25}
.lvh .sb{font-size:.8rem;opacity:.72;margin:3px 0 6px;line-height:1.45}
.lvh .vn{position:relative;height:184px;margin:2px auto 4px;max-width:330px}
.lvh .vn .c{position:absolute;top:8px;width:172px;height:172px;border-radius:50%;border:2px solid}
.lvh .vn .c.g{left:calc(50% - 142px);background:rgba(31,138,76,.12);border-color:rgba(31,138,76,.55)}
.lvh .vn .c.b{left:calc(50% - 30px);background:rgba(183,121,31,.12);border-color:rgba(183,121,31,.6)}
.lvh .vn .n{position:absolute;top:96px;transform:translate(-50%,-50%);text-align:center;line-height:1.05}
.lvh .vn .n b{display:block;font-size:1.75rem;font-weight:800}
.lvh .vn .n small{font-size:.64rem;opacity:.75;font-weight:700;white-space:nowrap}
.lvh .vn .tt{position:absolute;top:34px;transform:translateX(-50%);font-size:.74rem;font-weight:800;white-space:nowrap}
.lvh .gr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:6px}
.lvh .gr>div{border-radius:10px;padding:7px 8px;font-size:.72rem;line-height:1.3}
.lvh .gr .k{font-weight:800;font-size:.74rem;margin-bottom:4px}
.lvh .gr a{display:inline-block;font-weight:700;font-size:.76rem;margin:0 6px 3px 0;text-decoration:none!important}
.lvh .gr span.v{opacity:.6}
.lvh .ft{border-top:1px solid rgba(128,128,128,.16);margin-top:9px;padding-top:8px;font-size:.78rem;line-height:1.45;
opacity:.85}
.lvb{border-radius:18px;padding:14px 14px 12px;margin:10px 0 6px;text-align:left;color:#fff;
box-shadow:0 4px 14px rgba(0,0,0,.10);scroll-margin-top:64px}
.lvb .tp{display:flex;gap:12px;align-items:center}
.lvb .ic{flex:0 0 auto;width:48px;height:48px;border-radius:12px;background:rgba(255,255,255,.95);display:flex;
align-items:center;justify-content:center;font-size:1.6rem}
.lvb .ti{font-weight:800;font-size:1.08rem;line-height:1.2}
.lvb .au{font-size:.78rem;opacity:.88;margin-top:2px}
.lvb .es{font-size:.86rem;line-height:1.45;margin:10px 0 8px;font-style:italic;opacity:.96}
.lvb .st{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:9px}
.lvb .st span{background:rgba(255,255,255,.18);border-radius:10px;padding:2px 9px;font-size:.74rem;font-weight:700}
.lvb .ix{display:flex;flex-wrap:wrap;gap:5px}
.lvb .ix a{display:inline-flex;align-items:center;gap:5px;background:rgba(255,255,255,.95);color:#191919!important;
border-radius:11px;padding:3px 9px;font-size:.76rem;font-weight:700;text-decoration:none!important}
.lvb .ix a i{font-style:normal;font-size:.66rem;font-weight:800;opacity:.55}
.lv{scroll-margin-top:64px}
.lv .t .nr{flex:0 0 auto;width:22px;height:22px;border-radius:50%;background:rgba(128,128,128,.14);display:flex;
align-items:center;justify-content:center;font-size:.7rem;font-weight:800}
.lv a.up{display:block;text-align:right;font-size:.74rem;font-weight:700;margin-top:8px;text-decoration:none!important;
opacity:.7}
.glc{border:1px solid rgba(128,128,128,.2);border-radius:12px;padding:9px 12px;margin:6px 0;text-align:left}
.glc b{display:block;font-size:.92rem;margin-bottom:2px}.glc span{font-size:.86rem;line-height:1.45;opacity:.9}
.glc mark{background:rgba(244,114,48,.22);color:inherit;border-radius:3px;padding:0 1px}
.gll{font-size:.8rem;font-weight:800;opacity:.5;margin:12px 0 2px;letter-spacing:.05em}
</style>"""
_LV_LIVRO = {
    "Graham": ("📘", "O Investidor Inteligente", "Benjamin Graham",
               "Compre com margem de segurança e trate o mercado como um sócio de humor instável, nunca como um guia.",
               "linear-gradient(135deg,#1f8a4c 0%,#2f6f9f 100%)", "g"),
    "Bazin": ("📗", "Faça Fortuna com Ações, Antes que Seja Tarde", "Décio Bazin",
              "Ação boa é a que entrega pelo menos 6% ao ano em dividendos, com regularidade. O resto é ruído.",
              "linear-gradient(135deg,#b7791f 0%,#c2410c 100%)", "b"),
    "Juntos": ("🤝", "Graham + Bazin", "Onde os dois livros se encontram",
               "Margem no preço (Graham) e margem na renda (Bazin): quem passa nos dois tem dupla proteção.",
               "linear-gradient(135deg,#3b6fd6 0%,#6d4bc4 100%)", "j")}


def _lv_hero():
    """Quem passa em cada livro hoje, num diagrama de dois círculos."""
    from html import escape as esc
    g_ = set(tab.loc[tab["Aprovada Graham"], "Ticker"])
    b_ = set(tab.loc[tab["Bazin aprovada"], "Ticker"])
    so_g, dois, so_b = sorted(g_ - b_), sorted(g_ & b_), sorted(b_ - g_)
    nenhum = len(tab) - len(g_ | b_)
    lk = lambda ts: "".join(f'<a class="tk" href="{link_acao(t_)}" target="_self">{esc(t_)}</a>' for t_ in ts) \
        or '<span class="v">nenhuma</span>'
    h = (LVX_CSS + '<div class="lvh"><div class="hd">📚 O que os livros aprovam hoje</div>'
         f'<div class="sb">Das {len(tab)} ações analisadas, quem passa nos critérios de cada livro. No meio, as que '
         'passam nos dois ao mesmo tempo.</div><div class="vn">'
         '<div class="c g"></div><div class="c b"></div>'
         '<div class="tt" style="left:calc(50% - 82px);color:#1f8a4c">📘 Graham</div>'
         '<div class="tt" style="left:calc(50% + 82px);color:#b7791f">📗 Bazin</div>'
         f'<div class="n" style="left:calc(50% - 86px)"><b>{len(so_g)}</b><small>só Graham</small></div>'
         f'<div class="n" style="left:50%"><b>{len(dois)}</b><small>os dois</small></div>'
         f'<div class="n" style="left:calc(50% + 86px)"><b>{len(so_b)}</b><small>só Bazin</small></div></div>'
         '<div class="gr">'
         f'<div style="background:rgba(31,138,76,.08)"><div class="k" style="color:#1f8a4c">Só Graham</div>{lk(so_g)}</div>'
         f'<div style="background:rgba(59,111,214,.08)"><div class="k" style="color:#3b6fd6">Os dois</div>{lk(dois)}</div>'
         f'<div style="background:rgba(183,121,31,.09)"><div class="k" style="color:#b7791f">Só Bazin</div>{lk(so_b)}</div>'
         f'</div><div class="ft">{nenhum} {"ação não passa" if nenhum == 1 else "ações não passam"} em nenhum dos dois '
         'livros hoje. Graham aprova pelo defensivo, empreendedor ou net-net; Bazin, pelo yield de '
         f'{_br(dy_min, 0)}% ou mais com regularidade. Toque num ticker para abrir a análise.</div></div>')
    st.markdown(h, unsafe_allow_html=True)


def _capa_livro(livro):
    """Capa do livro com a ideia central, os números de hoje e o índice das lições."""
    from html import escape as esc
    emo, tit, aut, ess, fundo, sl = _LV_LIVRO[livro]
    lcs = [x for x in lv.LICOES if x[0] == livro]
    if livro == "Graham":
        n_ap = f'{int(tab["Aprovada Graham"].sum())} aprovadas hoje'
    elif livro == "Bazin":
        n_ap = f'{int(tab["Bazin aprovada"].sum())} aprovadas hoje'
    else:
        n_ap = f'{int((tab["Selo"] == "Graham + Bazin").sum())} passam nos dois hoje'
    h = (LVX_CSS + f'<div class="lvb" id="lv-capa-{sl}" style="background:{fundo}"><div class="tp">'
         f'<div class="ic">{emo}</div><div><div class="ti">{esc(tit)}</div><div class="au">{esc(aut)}</div></div></div>'
         f'<div class="es">“{esc(ess)}”</div><div class="st"><span>{len(lcs)} '
         f'{"lição" if len(lcs) == 1 else "lições"}</span><span>{n_ap}</span></div>')
    if len(lcs) > 1:
        h += ('<div class="ix">' + "".join(f'<a href="#lv-{sl}-{i + 1}" target="_self"><i>{i + 1}</i>{x[1]} '
                                           f'{esc(x[2])}</a>' for i, x in enumerate(lcs)) + '</div>')
    st.markdown(h + '</div>', unsafe_allow_html=True)


def _cartoes_licoes(livro):
    from html import escape as esc
    cls = {"Graham": "", "Bazin": " bz", "Juntos": " jt"}[livro]
    sl = _LV_LIVRO[livro][5]
    h = LV_CSS
    lcs = [x for x in lv.LICOES if x[0] == livro]
    for n_, lc in enumerate(lcs, 1):
        _, emo, tit, cap, ideia, expl, app_, _f = lc
        txt, tks = lv.hoje(lc, tab, taxa_rf, dy_min)
        links = "".join(f'<a class="tk" href="{link_acao(t)}" target="_self"><b>{esc(t)} ›</b></a>' for t in tks)
        h += (f'<div class="lv{cls}" id="lv-{sl}-{n_}"><div class="t">'
              + (f'<span class="nr">{n_}</span>' if len(lcs) > 1 else "")
              + f'<span class="e">{emo}</span>{esc(tit)}'
              f'<span class="c">{esc(cap)}</span></div><div class="i">{esc(ideia)}</div>'
              f'<details><summary>Entenda</summary><div>{esc(expl)}</div>'
              f'<div><b>No app:</b> {esc(app_)}</div></details>')
        if txt:
            h += (f'<div class="h"><b class="k">Hoje no app</b>{esc(txt)}'
                  + (f'<div style="margin-top:4px">{links}</div>' if links else "") + '</div>')
        if len(lcs) > 1:
            h += f'<a class="up" href="#lv-capa-{sl}" target="_self">↑ lições de {livro}</a>'
        h += '</div>'
    st.markdown(h, unsafe_allow_html=True)


def _checklist_livros():
    from html import escape as esc
    st.caption("Escolha uma ação e veja, item por item, como ela se sai nas regras principais dos dois livros.")
    ordem = tab.assign(_o=tab["Selo"].map({"Graham + Bazin": 0, "Graham": 1, "Bazin": 1}).fillna(2)) \
        .sort_values(["_o", "Ticker"])["Ticker"].tolist()
    tk = st.selectbox("Ação", ordem, key="lv_ck_tk",
                      format_func=lambda t: f"{t} · {nome_empresa(t)}" if nome_empresa(t) else t)
    r = tab.set_index("Ticker").loc[tk]
    itens = lv.checklist(r, fund.get(tk, {}), taxa_rf, dy_min)
    ok = sum(1 for *_, v, _ in itens if v)
    h = LV_CSS
    for livro in ("Graham", "Bazin"):
        sub = [x for x in itens if x[0] == livro]
        n_ok = sum(1 for x in sub if x[2])
        h += f'<div style="margin-top:12px;font-weight:700">{"📘" if livro == "Graham" else "📗"} {livro} · {n_ok} de {len(sub)}</div>'
        for _, item, v, det in sub:
            s_ = "✅" if v else "❌" if v is False else "➖"
            h += (f'<div class="lvck"><span class="s">{s_}</span><div>{esc(item)}<div class="d">{esc(det)}</div>'
                  f'</div></div>')
    st.markdown(h, unsafe_allow_html=True)
    pct = ok / len(itens) * 100 if itens else 0
    if r["Selo"] == "Graham + Bazin":
        st.success(f"{tk} passa nos dois livros: {ok} de {len(itens)} itens deste resumo.")
    elif r["Selo"]:
        st.info(f"{tk} é aprovada por {r['Selo']}: {ok} de {len(itens)} itens deste resumo.")
    elif pct >= 60:
        st.warning(f"{tk} cumpre {ok} de {len(itens)} itens, mas não passa na avaliação completa de nenhum livro.")
    else:
        st.error(f"{tk} cumpre só {ok} de {len(itens)} itens: longe do que os livros pedem.")
    st.markdown(f'[Abrir a análise completa de {tk} ›]({link_acao(tk)})')
    st.caption("Resumo didático. A aprovação oficial do app usa todos os critérios (os 7 defensivos, os do "
               "empreendedor, net-net e a seleção completa de Bazin).")


def _calculadoras():
    opc = ["Digitar valores"] + sorted(tab["Ticker"])
    st.markdown("##### 🧱 Número de Graham")
    st.caption("√(22,5 × LPA × VPA): o preço máximo que P/L ≤ 15 e P/VPA ≤ 1,5 admitem juntos.")
    tg = st.selectbox("Preencher com a ação", opc, key="lv_cg_tk")
    av_ = aval.get(tg, {}) if tg != opc[0] else {}
    v0 = lambda k, d: float(av_.get(k)) if pd.notna(av_.get(k, np.nan)) else d
    c1, c2, c3 = st.columns(3)
    lpa = c1.number_input("LPA (R$)", value=round(v0("LPA (R$)", 2.0), 2), step=0.1, key=f"lv_lpa_{tg}")
    vpa = c2.number_input("VPA (R$)", value=round(v0("VPA (R$)", 15.0), 2), step=0.5, key=f"lv_vpa_{tg}")
    prc = c3.number_input("Preço (R$)", value=round(v0("Preço (R$)", 20.0), 2), step=0.5, key=f"lv_prc_{tg}")
    ng = lv.numero_graham(lpa, vpa)
    if pd.notna(ng):
        mg = (ng / prc - 1) * 100 if prc > 0 else np.nan
        cartoes([("Nº de Graham", f"R$ {_br(ng)}", f"√(22,5 × {_br(lpa)} × {_br(vpa)})", None),
                 ("Margem", _pct(mg, 0) if pd.notna(mg) else "—",
                  "preço abaixo do nº" if mg > 0 else "preço acima do nº", "verde" if mg > 0 else "vermelho"),
                 ("P/L × P/VPA", _br(prc / lpa * prc / vpa, 1), "Graham: até 22,5",
                  "verde" if prc / lpa * prc / vpa <= 22.5 else "vermelho")])
    else:
        st.warning("Com LPA ou VPA negativo não há número de Graham: a empresa teve prejuízo ou patrimônio negativo.")

    st.markdown("##### 🎯 Preço teto de Bazin")
    st.caption("Dividendo anual ÷ yield mínimo. Pagando até esse preço, o dividendo rende pelo menos o mínimo.")
    tb = st.selectbox("Preencher com a ação", opc, key="lv_cb_tk")
    r_ = tab.set_index("Ticker").loc[tb] if tb != opc[0] else None
    d0 = float(r_["Dividendo médio 3a (R$)"]) if r_ is not None and pd.notna(r_["Dividendo médio 3a (R$)"]) else 1.2
    p0 = float(r_["Preço (R$)"]) if r_ is not None else 18.0
    c1, c2, c3 = st.columns(3)
    div = c1.number_input("Dividendo/ano (R$)", value=round(d0, 2), step=0.05, key=f"lv_div_{tb}")
    ym = c2.number_input("Yield mínimo (%)", value=float(dy_min), step=0.5, key=f"lv_ym_{tb}")
    pb = c3.number_input("Preço (R$)", value=round(p0, 2), step=0.5, key=f"lv_pb_{tb}")
    teto = lv.preco_teto(div, ym)
    if pd.notna(teto) and pb > 0:
        y_ = div / pb * 100
        falta = (teto / pb - 1) * 100
        cartoes([("Preço teto", f"R$ {_br(teto)}", f"{_br(div)} ÷ {_br(ym, 1)}%", None),
                 ("Yield no preço atual", f"{_br(y_, 1)}%", f"mínimo {_br(ym, 1)}%", "verde" if y_ >= ym else "vermelho"),
                 ("Folga", _pct(falta, 0), "abaixo do teto" if falta >= 0 else "precisa cair até o teto",
                  "verde" if falta >= 0 else "vermelho")])
    else:
        st.warning("Sem dividendo, não existe preço teto: para Bazin a ação “não existe”.")


def _teste():
    import random
    n_q = 8
    st.caption(f"{n_q} perguntas sorteadas de {len(lv.QUIZ)}. Toque em “Novo teste” para outras. Nada é salvo.")
    rodada = st.session_state.setdefault("lv_rodada", 0)
    idx = sorted(random.Random(rodada).sample(range(len(lv.QUIZ)), min(n_q, len(lv.QUIZ))))
    perg = [lv.QUIZ[i] for i in idx]
    with st.form(f"lv_quiz_{rodada}"):
        resp = []
        for i, (q, ops, _, _) in enumerate(perg):
            resp.append(st.radio(f"**{i + 1}.** {q}", ops, index=None, key=f"lv_q{rodada}_{i}"))
        enviado = st.form_submit_button("Corrigir", type="primary", width="stretch")
    if st.button("🔄 Novo teste", key="lv_novo", width="stretch"):
        st.session_state["lv_rodada"] = rodada + 1
        st.rerun()
    if enviado:
        acertos = sum(1 for (q, ops, c, _), r_ in zip(perg, resp) if r_ == ops[c])
        msg = ("Excelente: Graham e Bazin aprovariam! 🏆" if acertos >= 7 else
               "Bom resultado: revise as que errou." if acertos >= 5 else
               "Vale reler as lições de Graham e Bazin acima.")
        (st.success if acertos >= 7 else st.info if acertos >= 5 else st.warning)(
            f"Você acertou **{acertos} de {len(perg)}**. {msg}")
        for i, ((q, ops, c, expl), r_) in enumerate(zip(perg, resp)):
            certo = r_ == ops[c]
            st.markdown(f"{'✅' if certo else '❌'} **{i + 1}.** "
                        + ("" if certo else f"Resposta: *{ops[c]}*. ") + expl)


LH_CSS = """<style>
.lvh{border-radius:14px;padding:12px 14px;margin:8px 0 12px;text-align:left;border:1px solid}
.lvh .k{font-size:.72rem;font-weight:800;text-transform:uppercase;letter-spacing:.05em;opacity:.75}
.lvh .t{font-weight:800;font-size:1.05rem;margin:2px 0 4px}
.lvh .q{font-style:italic;font-size:.92rem;margin:4px 0 6px;line-height:1.45}
.lvh .l{font-size:.86rem;line-height:1.5;margin:4px 0}
.lvh .ch a{display:inline-block;margin:4px 6px 0 0;padding:2px 10px;border-radius:12px;font-size:.82rem;
border:1px solid rgba(128,128,128,.4);text-decoration:none!important;font-weight:700}
.lvc{display:grid;grid-template-columns:34px 1fr auto;gap:2px 10px;padding:10px 0;align-items:start;
border-bottom:1px solid rgba(128,128,128,.15);text-align:left}
.lvc .e{font-size:1.35rem;line-height:1.2;text-align:center}
.lvc .n b{font-size:.92rem}.lvc .n small{display:block;font-size:.72rem;opacity:.65}
.lvc .n .d{font-size:.84rem;line-height:1.45;margin-top:3px}
.lvc .n .ch a{display:inline-block;margin:4px 5px 0 0;font-size:.8rem;font-weight:700;text-decoration:none}
.lvc .s{font-size:.72rem;font-weight:800;border-radius:9px;padding:2px 8px;color:#fff;white-space:nowrap}
.lvs{display:flex;align-items:center;gap:12px;border:1px solid rgba(128,128,128,.25);border-radius:14px;
padding:10px 14px;margin:6px 0 8px}
.lvs .g{flex:none;width:58px;height:58px;border-radius:50%;display:flex;align-items:center;justify-content:center;
font-weight:800;font-size:1.05rem;color:#fff}
.lvs .x{font-size:.86rem;line-height:1.45}
</style>"""


def _licao_de_hoje():
    """A lição que o mercado de hoje pede, pelo humor do Sr. Mercado."""
    from html import escape as esc
    try:
        hm = _humor_dados()[2]
        faixa = hm.get("faixa")
    except Exception:
        hm, faixa = {}, None
    por_titulo = {lc[2]: lc for lc in lv.LICOES}
    escolha = {"Deprimido": ("Crashes necessários", "O mercado está deprimido. Bazin diria que é agora que os bons "
                             "pagadores ficam baratos; Graham, que o pessimismo é seu aliado, desde que haja lucro."),
               "Pessimista": ("O Sr. Mercado", "O Sr. Mercado está pessimista: ele oferece preços baixos. Você não é "
                              "obrigado a vender para ele; pode comprar dele."),
               "Indeciso": ("Margem de segurança", "Sem euforia nem pânico, as boas compras aparecem uma a uma. O que "
                            "decide é a margem de cada preço."),
               "Otimista": ("Margem de segurança", "Com o Sr. Mercado otimista, as margens encolhem. Compre só o que "
                            "ainda tiver folga e guarde o resto."),
               "Eufórico": ("Investimento × especulação", "Euforia é quando a especulação parece investimento. Graham "
                            "pede para separar as duas coisas, principalmente agora.")}
    if faixa in escolha:
        tit, porque = escolha[faixa]
        lc = por_titulo.get(tit, lv.LICOES[0])
    else:
        lc = lv.LICOES[pd.Timestamp.today().toordinal() % len(lv.LICOES)]
        porque = "A lição muda todo dia."
    cor = hm.get("cor") or "#3b6fd6"
    txt, tks = lv.hoje(lc, tab, taxa_rf, dy_min)
    h = (LH_CSS + f'<div class="lvh" style="border-color:{cor}66;background:{cor}10">'
         f'<div class="k">📌 Lição de hoje' + (f' · Sr. Mercado {esc(faixa.lower())}' if faixa else "") + '</div>'
         f'<div class="t">{lc[1]} {esc(lc[2])} <span style="font-weight:500;font-size:.78rem;opacity:.65">'
         f'({esc(lc[0])}, {esc(lc[3])})</span></div><div class="q">“{esc(lc[4])}”</div>'
         f'<div class="l"><b>Por que hoje:</b> {esc(porque)}</div>')
    if txt:
        h += f'<div class="l"><b>No app agora:</b> {esc(txt)}</div>'
    if tks:
        h += '<div class="ch">' + "".join(f'<a class="tk" href="{link_acao(t)}" target="_self">{esc(t)} ›</a>'
                                          for t in tks[:6]) + '</div>'
    st.markdown(h + '</div>', unsafe_allow_html=True)


def _licoes_carteira():
    """As lições dos dois livros aplicadas à carteira do usuário."""
    from html import escape as esc
    cart = st.session_state.get("cart", [])
    if not cart:
        st.info("Cadastre suas ações na aba **Minha carteira** para ver como ela se sai em cada lição dos livros.")
        return
    try:
        base_ = _carteira_base(cart)
        tab_c, fund_c = base_[0], base_[4]
    except Exception:
        tab_c, fund_c = tab, fund
    t_ = tab_c.set_index("Ticker")
    pos = [(c, t_.loc[c["t"]]) for c in cart if c["t"] in t_.index]
    fora = [c["t"] for c in cart if c["t"] not in t_.index]
    if not pos:
        st.info("Nenhuma ação da sua carteira tem dados para a análise agora.")
        return
    val = {c["t"]: c["q"] * float(l["Preço (R$)"]) for c, l in pos}
    tot = sum(val.values()) or 1
    lk = lambda tks: '<div class="ch">' + "".join(
        f'<a class="tk" href="{link_acao(t)}" target="_self">{esc(t)} ›</a>' for t in tks) + '</div>' if tks else ""
    TOM = {"ok": ("#1f8a4c", "segue"), "at": ("#b7791f", "atenção"), "no": ("#c23b3b", "não segue"),
           "ne": ("#8a8f98", "ainda não")}
    linhas = []

    def add(emo, tit, fonte, tom, txt, tks=()):
        linhas.append((emo, tit, fonte, tom, txt, list(tks)))

    # Diversificação
    n_ = len(pos)
    setores = {str(l.get("Setor", "")) for _, l in pos}
    maior = max(val, key=val.get)
    pm_ = val[maior] / tot * 100
    tom = "ok" if 10 <= n_ <= 30 and pm_ <= 25 else "at" if n_ >= 5 else "no"
    add("🧺", "Diversificação", "Graham, cap. 5", tom,
        f"{n_} {'ação' if n_ == 1 else 'ações'} de {len(setores)} {'setor' if len(setores) == 1 else 'setores'}. Graham pede "
        f"de 10 a 30. A maior posição, {maior}, é {_br(pm_, 0)}% da carteira"
        + (" (Bazin prefere cotas iguais)." if pm_ > 25 else "."))
    # Especulação
    tem_bal = lambda t: bool([x for x in (fund_c.get(t, {}).get("lucros") or []) if x is not None])
    sem_bal = [c["t"] for c, _ in pos if not tem_bal(c["t"])]
    esp = [c["t"] for c, l in pos if tem_bal(c["t"])
           and str(l.get("Classificação de Graham", "")).startswith("Especulação")]
    add("⚖️", "Investimento × especulação", "Graham, cap. 1", "ok" if not esp else "no",
        ("Todas as suas ações com balanço dão lucro: nenhuma é especulação pelo critério de Graham." if not esp else
         f"{len(esp)} {'ação está' if len(esp) == 1 else 'ações estão'} sem lucro recente. Para Graham isso é "
         "especulação, por mais barata que pareça.")
        + (f" Sem balanço de empresa na CVM (fundos e similares), fora desta lição: {', '.join(sem_bal)}."
           if sem_bal else ""), esp)
    # Margem de segurança
    mg = [(c["t"], l.get("Margem de Graham %")) for c, l in pos]
    com = [t for t, m in mg if pd.notna(m) and m > 0]
    sem = [t for t, m in mg if pd.notna(m) and m <= 0]
    pc_ = sum(val[t] for t in com) / tot * 100
    add("🧱", "Margem de segurança", "Graham, cap. 20", "ok" if pc_ >= 60 else "at" if pc_ >= 30 else "no",
        f"{_br(pc_, 0)}% do dinheiro está em ações abaixo do número de Graham ({len(com)} de {n_})."
        + (f" Sem margem hoje: {', '.join(sem[:5])}{'…' if len(sem) > 5 else ''}." if sem else ""), com)
    # Rendimento dos lucros
    ey = [(val[c["t"]], 100 / l["P/L"]) for c, l in pos if pd.notna(l.get("P/L")) and l["P/L"] > 0]
    if ey:
        ey_m = sum(v * e for v, e in ey) / sum(v for v, _ in ey)
        add("📈", "Rendimento dos lucros × renda fixa", "Graham, cap. 20",
            "ok" if ey_m >= taxa_rf else "at" if ey_m >= taxa_rf * .7 else "no",
            f"Suas empresas lucram, juntas, {_br(ey_m, 1)}% do que você pagaria por elas hoje, contra "
            f"{_br(taxa_rf, 1)}% da renda fixa." + (" A ação precisa compensar com crescimento." if ey_m < taxa_rf else ""))
    # Regra dos 6%
    dys = [(val[c["t"]], l.get("DY médio 3a %")) for c, l in pos]
    dy_c = sum(v * (d if pd.notna(d) else 0) for v, d in dys) / tot
    baixo = [c["t"] for c, l in pos if not (pd.notna(l.get("DY médio 3a %")) and l["DY médio 3a %"] >= dy_min)]
    add("6️⃣", f"A regra dos {dy_min:g}%", "Bazin", "ok" if dy_c >= dy_min else "at" if dy_c >= dy_min * .75 else "no",
        f"A carteira rende {_br(dy_c, 1)}% ao ano em dividendos (média de 3 anos, pelo preço de hoje)."
        + (f" Abaixo de {dy_min:g}%: {', '.join(baixo[:6])}{'…' if len(baixo) > 6 else ''}." if baixo else ""))
    # Sem dividendos
    sd = [c["t"] for c, l in pos if not (pd.notna(l.get("DY médio 3a %")) and l["DY médio 3a %"] > 0)]
    if sd:
        add("💰", "Dividendos, a única motivação", "Bazin", "no",
            f"Para Bazin, ação sem dividendo “não existe”: {', '.join(sd)}.", sd)
    # Quando vender
    try:
        vd = sorted(set(dv.venderia(tab_c)["Ticker"]) & {c["t"] for c, _ in pos})
    except Exception:
        vd = []
    add("🚪", "Quando vender", "Bazin", "ok" if not vd else "at",
        "Nenhuma das suas ações está na regra de venda de Bazin." if not vd else
        f"{len(vd)} {'ação está' if len(vd) == 1 else 'ações estão'} com yield abaixo de {dy_min:g}% há dois anos: "
        "pela regra, o dinheiro renderia mais em outra pagadora.", vd)
    # Preço teto
    acima = [c["t"] for c, l in pos if pd.notna(l.get("Margem Bazin %")) and l["Margem Bazin %"] < 0
             and pd.notna(l.get("DY médio 3a %")) and l["DY médio 3a %"] > 0]
    if acima:
        add("🎯", "O preço teto", "Bazin", "at",
            f"Acima do preço teto hoje (não compraria mais): {', '.join(acima[:6])}{'…' if len(acima) > 6 else ''}.",
            acima)
    # Selo
    gb = [c["t"] for c, l in pos if l.get("Selo") == "Graham + Bazin"]
    add("🤝", "Onde os dois se encontram", "Graham + Bazin", "ok" if gb else "ne",
        (f"{len(gb)} {'ação passa' if len(gb) == 1 else 'ações passam'} nos dois livros ao mesmo tempo: dupla proteção."
         if gb else "Nenhuma das suas ações passa nos dois livros ao mesmo tempo hoje."), gb)

    ok = sum(1 for x in linhas if x[3] == "ok")
    aval_ = [x for x in linhas if x[3] != "ne"]
    pct = ok / len(aval_) * 100 if aval_ else 0
    cor = "#1f8a4c" if pct >= 70 else "#b7791f" if pct >= 40 else "#c23b3b"
    frase = ("Graham e Bazin reconheceriam essa carteira." if pct >= 70 else
             "No caminho, com alguns pontos a ajustar." if pct >= 40 else "Bem longe do que os dois livros pedem.")
    h = (LH_CSS + f'<div class="lvs"><span class="g" style="background:{cor}">{ok}/{len(aval_)}</span>'
         f'<div class="x"><b>Sua carteira segue {ok} de {len(aval_)} lições.</b> {frase}</div></div>')
    for emo, tit, fonte, tom, txt, tks in linhas:
        c_, rot = TOM[tom]
        h += (f'<div class="lvc"><span class="e">{emo}</span><div class="n"><b>{esc(tit)}</b><small>{esc(fonte)}</small>'
              f'<div class="d">{esc(txt)}</div>{lk(tks[:8])}</div>'
              f'<span class="s" style="background:{c_}">{rot}</span></div>')
    st.markdown(h, unsafe_allow_html=True)
    if fora:
        st.caption(f"Sem dados agora: {', '.join(fora)}.")
    st.caption("Pesos pelo valor de cada posição a preço de hoje. Resumo didático, não recomendação.")


LVS_CSS = """<style>
.st-key-lv_sec,.st-key-lv_sec [data-testid="stButtonGroup"]{width:100%!important}
.st-key-lv_sec [role="radiogroup"]{width:100%!important;max-width:none!important;display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px!important;
background:none!important;padding:0!important}
@media (min-width:700px){.st-key-lv_sec [role="radiogroup"]{grid-template-columns:repeat(8,minmax(0,1fr))}}
.st-key-lv_sec button{border:1px solid rgba(128,128,128,.22)!important;border-radius:14px!important;padding:9px 3px 8px!important;
min-height:62px;background:rgba(128,128,128,.05)!important;width:100%}
.st-key-lv_sec button span[data-has-shortcut]{display:flex!important;flex-direction:column;align-items:center;gap:4px}
.st-key-lv_sec button [data-testid="stIconEmoji"]{font-size:1.4rem;line-height:1;margin:0!important}
.st-key-lv_sec button p{font-size:.72rem!important;font-weight:700;line-height:1.1;white-space:normal;text-align:center!important;
-webkit-hyphens:none!important;hyphens:none!important}
.st-key-lv_sec button[aria-checked="true"]{border-color:transparent!important;box-shadow:0 4px 12px rgba(0,0,0,.18)!important;
background:linear-gradient(135deg,#d64545,#a8326e)!important}
.st-key-lv_sec button[aria-checked="true"] p{color:#fff!important}
.st-key-lv_sec button:nth-child(1)[aria-checked="true"]{background:linear-gradient(135deg,#1f8a4c,#2f6f9f)!important}
.st-key-lv_sec button:nth-child(2)[aria-checked="true"]{background:linear-gradient(135deg,#b7791f,#c2410c)!important}
.st-key-lv_sec button:nth-child(3)[aria-checked="true"]{background:linear-gradient(135deg,#3b6fd6,#6d4bc4)!important}
</style>"""


def licoes_livros():
    from html import escape as esc
    _lv_hero()
    _licao_de_hoje()
    st.caption("Cada lição mostra a ideia do livro, como o app a aplica e quais ações a ilustram **hoje**. "
               "Toque no ticker para abrir a análise.")
    st.markdown(LVS_CSS, unsafe_allow_html=True)
    sec = st.segmented_control("Seção", ["📘 Graham", "📗 Bazin", "🤝 Juntos", "💼 Sua carteira", "✅ Checklist",
                                         "🧮 Calcular", "🎓 Teste", "📖 Glossário"], default="📘 Graham", key="lv_sec",
                               label_visibility="collapsed") or "📘 Graham"
    if sec == "📘 Graham":
        _capa_livro("Graham")
        _cartoes_licoes("Graham")
    elif sec == "📗 Bazin":
        _capa_livro("Bazin")
        _cartoes_licoes("Bazin")
    elif sec == "🤝 Juntos":
        _capa_livro("Juntos")
        _cartoes_licoes("Juntos")
        linhas = [("Objetivo", "Segurança do capital e retorno adequado", "Renda: dividendos de pelo menos 6% ao ano"),
                  ("Margem", "Preço abaixo do nº de Graham (lucro e patrimônio)", "Preço abaixo do teto (dividendo ÷ 6%)"),
                  ("Histórico", "Lucro em todos os anos, 20 anos de dividendos", "Três anos seguidos de bom yield"),
                  ("Quando comprar", "Quando o Sr. Mercado está pessimista", "Quando o crash leva o yield a 6% ou mais"),
                  ("Quando vender", "Preço bem acima do valor", "Yield abaixo de 6% por dois períodos"),
                  ("Diversificação", "10 a 30 ações", "Cotas iguais de dinheiro"),
                  ("Gráficos", "O preço do dia não muda o valor", "Contra a “tecnomania”")]
        st.markdown(LV_CSS + '<table class="cmp"><tr><th></th><th>📘 Graham</th><th>📗 Bazin</th></tr>' + "".join(
            f'<tr><td><b>{esc(a_)}</b></td><td>{esc(b_)}</td><td>{esc(c_)}</td></tr>' for a_, b_, c_ in linhas)
            + '</table>', unsafe_allow_html=True)
        with st.expander("⚠️ Limitações honestas do app"):
            st.markdown("""
- Bazin não define “endividamento excessivo” com um número; o app usa dívida de longo prazo maior que o patrimônio
  como alerta. Bancos ficam fora desse teste.
- O yield de cada ano usa o preço médio daquele ano; dividendos extraordinários podem inflar a média.
- Lucros de 10 anos, receita e balanço vêm das demonstrações entregues à **CVM** (DFP e ITR). Os proventos recentes
  vêm da **B3**; como a B3 mostra só cerca de um ano, os anos anteriores vêm do Yahoo. LPA, VPA e cotações vêm do
  Yahoo, e o Investidor10 cobre o que faltar.
- Graham pedia 10 anos de lucros e 20 de dividendos; o app usa o histórico disponível.
- O lucro usado é o atribuído aos sócios da controladora; o patrimônio é o consolidado.
- Bancos e seguradoras não têm ativo/passivo circulante; o critério de liquidez não se aplica a eles.
- Nada aqui substitui ler os relatórios da empresa, como o próprio Graham recomenda.
""")
    elif sec == "💼 Sua carteira":
        st.markdown("#### Sua carteira pelas lições dos livros")
        _licoes_carteira()
    elif sec == "✅ Checklist":
        _checklist_livros()
    elif sec == "🧮 Calcular":
        _calculadoras()
    elif sec == "🎓 Teste":
        _teste()
    else:
        _glossario()


def _glossario():
    """Glossário com busca (sem diferenciar acentos e maiúsculas) e os termos em ordem alfabética."""
    import re
    import unicodedata
    from html import escape as esc
    sem = lambda x: "".join(c for c in unicodedata.normalize("NFD", x.lower()) if unicodedata.category(c) != "Mn")
    q = st.text_input("Buscar", placeholder="🔎 Buscar termo: P/L, teto, yield, JCP…", key="lv_gl_q",
                      label_visibility="collapsed").strip()
    itens = sorted(lv.GLOSSARIO.items(), key=lambda kv: sem(kv[0]))
    if q:
        itens = [(k_, v_) for k_, v_ in itens if sem(q) in sem(k_ + " " + v_)]
    if not itens:
        st.info(f"Nenhum termo com “{q}”.")
        return

    def marca(t_):
        t_ = esc(t_)
        if not q:
            return t_
        alvo, out, i_ = sem(t_), [], 0
        for m in re.finditer(re.escape(sem(esc(q))), alvo):
            out.append(t_[i_:m.start()] + "<mark>" + t_[m.start():m.end()] + "</mark>")
            i_ = m.end()
        return "".join(out) + t_[i_:]
    h = LVX_CSS + (f'<div class="gll">{len(itens)} DE {len(lv.GLOSSARIO)} TERMOS</div>' if q else "")
    letra = None
    for k_, v_ in itens:
        l_ = sem(k_)[0].upper()
        if not q and l_ != letra:
            h += f'<div class="gll">{l_}</div>'
            letra = l_
        h += f'<div class="glc"><b>{marca(k_)}</b><span>{marca(v_)}</span></div>'
    st.markdown(h, unsafe_allow_html=True)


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
    if _analisavel(_pedida):
        if st.session_state.get("cart_auth"):
            abrir_analise(_pedida)
        else:
            # Sessão nova: a carteira guardada no aparelho chega logo em seguida e faz o app rodar de novo. Abrir
            # a janela agora faria ela aparecer, sumir nessa nova execução e voltar (Streamlit 1.69). Ela abre
            # na execução seguinte, pelo "dlg_tk" abaixo.
            st.session_state["dlg_tk"] = _pedida
    else:
        st.session_state.pop("dlg_tk", None)
        st.toast(f"{_pedida} não está no universo analisado agora.")
elif st.session_state.get("dlg_tk") and _analisavel(st.session_state["dlg_tk"]):
    abrir_analise(st.session_state["dlg_tk"])           # continua aberta numa nova execução (ex.: carteira carregou)


# ---------------- Open Finance (Meu Pluggy) ----------------
OF_COOKIE = "qb3_of"


def _tz_aparelho():
    """Fuso do aparelho (o navegador informa); Brasília se não vier."""
    try:
        tz = st.context.timezone
        pd.Timestamp.now(tz=tz)
        return tz or "America/Sao_Paulo"
    except Exception:
        return "America/Sao_Paulo"


def _of_cfg():
    """Credenciais do Meu Pluggy nos Secrets do Streamlit (ou None). Nunca saem do servidor."""
    try:
        c = st.secrets.get("pluggy")
    except Exception as e:                       # Secrets com erro de digitação (ex.: aspas curvas do iPhone)
        st.session_state["of_cfg_erro"] = type(e).__name__
        return None
    st.session_state.pop("of_cfg_erro", None)
    if not c or not c.get("client_id") or not c.get("client_secret") or not c.get("item_ids"):
        return None
    ids = c["item_ids"]
    ids = [ids] if isinstance(ids, str) else list(ids)
    return {"client_id": str(c["client_id"]), "item_ids": tuple(str(x) for x in ids if x),
            "pin": str(c.get("pin") or ""), "api": str(c.get("api_url") or ofn.API)}


def _of_autorizado(cfg) -> bool:
    """Este aparelho já digitou o PIN (cookie com um resumo do PIN, válido por 400 dias)."""
    if not cfg or st.session_state.get("of_desligado"):
        return False
    if st.session_state.get("of_ok"):
        return True
    if not cfg["pin"]:
        return False
    try:
        tok = st.context.cookies.get(OF_COOKIE)
    except Exception:
        tok = None
    ok = bool(tok) and tok == ofn.token_aparelho(cfg["pin"], cfg["client_id"])
    if ok:
        st.session_state["of_ok"] = True
    return ok


def _of_cookie(valor):
    """Grava (ou apaga) o cookie do aparelho autorizado."""
    idade = 34560000 if valor else 0
    _script(f"""<script>(function(){{let D=document;try{{D=window.parent.document}}catch(e){{}}
D.cookie="{OF_COOKIE}={valor or ''}; path=/; SameSite=Lax; Secure; max-age={idade}";}})();</script>""")


@st.cache_data(ttl=1800, show_spinner=False)
def _of_dados(client_id, item_ids, api, rodada=0):
    """Posições da corretora pela Pluggy (30 min de cache; "Atualizar agora" troca a rodada)."""
    sec = str(st.secrets["pluggy"]["client_secret"])
    try:
        return ofn.buscar(client_id, sec, list(item_ids), api)
    except ofn.ErroOF as e:
        return {"erro": str(e)}


def _of_sincronizar(cfg, forcar=False):
    """Aplica na carteira do aparelho o que a corretora informa. Uma vez por sessão (ou quando pedido)."""
    if not forcar and st.session_state.get("of_feito"):
        return
    if not st.session_state.get("cart_auth"):           # espera a carteira guardada chegar, para não somar duas vezes
        return
    st.session_state["of_feito"] = True
    with st.spinner("Atualizando a carteira pelo Open Finance…"):
        d = _of_dados(cfg["client_id"], cfg["item_ids"], cfg["api"], st.session_state.get("of_rodada", 0))
    agora = pd.Timestamp.now(tz=_tz_aparelho())
    if d.get("erro"):
        st.session_state["of_info"] = {"hora": agora, "erro": d["erro"]}
        return
    cart_ = st.session_state.get("cart", [])
    tem = {c["t"] for c in cart_}
    extra = {t: p for t, p in (d.get("outros") or {}).items() if t in tem}   # FII/ETF que você já acompanha
    novo, mud = ofn.reconciliar(cart_, {**d["pos"], **extra})
    if mud:
        _salvar_carteira(novo)
        st.toast("🔗 Carteira atualizada pelo Open Finance: " + "; ".join(mud[:3])
                 + (f" e mais {len(mud) - 3}" if len(mud) > 3 else ""))
    fora = dict(d["fora"])
    for p_ in extra.values():                        # o que foi atualizado não conta como "ficou de fora"
        if fora.get(p_.get("tipo"), 0) > 0:
            fora[p_["tipo"]] -= 1
    fora = {k: n for k, n in fora.items() if n > 0}
    st.session_state["of_info"] = {"hora": agora, "mud": mud, "fora": fora, "conexoes": d["conexoes"],
                                   "so_app": sorted({c["t"] for c in novo} - set(d["pos"]) - set(extra)),
                                   "extra": sorted(extra)}


def _of_painel():
    """Expansor da aba Minha carteira: como ligar, autorizar o aparelho e o estado das conexões."""
    cfg = _of_cfg()
    info = st.session_state.get("of_info") or {}
    aberto = bool(info.get("erro") or info.get("mud"))
    with st.expander("🔗 Open Finance: atualização automática", expanded=aberto):
        if not cfg:
            if st.session_state.get("of_cfg_erro"):
                st.error("Os **Secrets** do app têm um erro de digitação e não puderam ser lidos. O mais comum no "
                         "iPhone são as **aspas curvas** (“ ”) no lugar das retas (\"): copie o modelo abaixo pelo "
                         "botão de copiar e troque só o que está entre as aspas, ou desligue Ajustes → Geral → "
                         "Teclado → Pontuação Inteligente antes de colar.")
            st.markdown(
                "A carteira pode se atualizar **sozinha** com o que está na sua corretora, pelo **Open Finance**, "
                "usando o **Meu Pluggy** (gratuito para uso pessoal). Você autoriza o acesso no app da sua corretora "
                "ou banco; **nenhuma senha passa pelo app**.\n\n"
                "1. No iPhone, entre em **meu.pluggy.ai**, crie a conta e conecte a sua corretora pelo Open Finance "
                "(a autorização é feita no app da corretora).\n"
                "2. Ainda no Meu Pluggy, abra **Acesso à API**, ative o acesso e selecione a conexão. Copie o "
                "**Client ID**, o **Client Secret** e o **itemId** da conexão.\n"
                "3. Em **share.streamlit.io**, no seu app, toque em **⋮ → Settings → Secrets** e cole (com os seus "
                "dados no lugar dos exemplos):")
            st.code('[pluggy]\nclient_id = "cole-o-client-id"\nclient_secret = "cole-o-client-secret"\n'
                    'item_ids = ["cole-o-itemId"]\npin = "escolha-um-pin"', language="toml")
            st.markdown(
                "4. Salve, volte aqui, digite o **PIN** e toque em **Autorizar este aparelho**. Pronto: toda vez que "
                "você abrir o app neste aparelho, as compras e vendas da corretora entram na carteira.\n\n"
                "Tem ações em mais de uma corretora? Conecte todas no Meu Pluggy e coloque os itemIds separados por "
                "vírgula: `item_ids = [\"id1\", \"id2\"]`.")
            st.caption("Os dados ficam só nos Secrets do seu app no Streamlit (não vão para o GitHub nem para "
                       "ninguém). O Client Secret vence a cada 180 dias e a autorização do Meu Pluggy dura 1 ano: o "
                       "app avisa quando for preciso renovar. O PIN impede que outra pessoa que abra o endereço do "
                       "app veja a sua carteira.")
            return
        if not _of_autorizado(cfg):
            if not cfg["pin"]:
                st.warning("Falta o `pin` nos Secrets (a linha `pin = \"...\"`): sem ele qualquer pessoa com o "
                           "endereço do app veria a sua carteira, então a conexão fica desligada.")
                return
            st.markdown("O Open Finance está configurado. Digite o **PIN** que você colocou nos Secrets para "
                        "autorizar **este aparelho** (o app lembra por 400 dias).")
            with st.form("of_pin_f", clear_on_submit=True, border=False):
                pin_ = st.text_input("PIN", type="password", key="of_pin")
                if st.form_submit_button("Autorizar este aparelho", type="primary"):
                    import hmac
                    if hmac.compare_digest(str(pin_), cfg["pin"]):
                        st.session_state["of_ok"] = True
                        st.session_state.pop("of_desligado", None)
                        st.session_state["of_set_cookie"] = True
                        st.session_state.pop("of_feito", None)
                        st.rerun()
                    else:
                        st.error("PIN errado.")
            return
        if st.session_state.pop("of_set_cookie", False):
            _of_cookie(ofn.token_aparelho(cfg["pin"], cfg["client_id"]))
        if info.get("erro"):
            st.error(f"Não deu para atualizar: {info['erro']}.")
        elif info:
            mud = info.get("mud") or []
            st.success(f"Atualizada pelo Open Finance às {info['hora']:%H:%M}. "
                       + ("Nenhuma mudança desde a última vez." if not mud else
                          f"{len(mud)} mudança{'s' if len(mud) > 1 else ''}:"))
            if mud:
                st.markdown("\n".join(f"- {m}" for m in mud))
            for c in info.get("conexoes") or []:
                st_ = (c.get("status") or "").upper()
                ok_ = st_ in ("UPDATED", "UPDATING", "")
                quando = pd.Timestamp(c["atualizado"]).tz_convert(_tz_aparelho()) if c.get("atualizado") else None
                ate = str(c.get("consentimento_ate") or "")[:10]
                st.markdown(f"{'🟢' if ok_ else '🟠'} **{c['nome']}**: {ofn.qtd(c['n_acoes'])} na carteira"
                            + (f" · dados da corretora de {quando:%d/%m %H:%M}" if quando is not None else "")
                            + (f" · autorização até {ate[8:10]}/{ate[5:7]}/{ate[:4]}" if ate else ""))
                if not ok_:
                    st.warning(("A autorização do Meu Pluggy venceu ou caiu: entre em meu.pluggy.ai e reconecte "
                                "a corretora; se o itemId mudar, troque nos Secrets.")
                               if c.get("erro") in ("USER_AUTHORIZATION_EXPIRED", "INVALID_CREDENTIALS")
                               or st_ == "LOGIN_ERROR" else
                               f"A conexão está com status {st_}: a Pluggy tenta de novo sozinha.")
            fora = info.get("fora") or {}
            if info.get("extra"):
                st.caption("Também atualizados, porque você já os acompanha no app: " + ", ".join(info["extra"]) + ".")
            if fora:
                st.caption("Não entram na carteira (o app analisa ações; fundos imobiliários e ETFs só são "
                           "atualizados se você já os cadastrou): " + ofn.tipos_texto(fora) + ".")
            if info.get("so_app"):
                st.caption("Só no app (não vieram da corretora conectada; ficam como estão): "
                           + ", ".join(info["so_app"]) + ".")
        c1, c2 = st.columns(2)
        if c1.button("🔄 Atualizar agora", key="of_agora", width="stretch"):
            try:
                for iid in cfg["item_ids"]:
                    ofn.atualizar_item(ofn.chave(cfg["client_id"], str(st.secrets["pluggy"]["client_secret"]),
                                                 cfg["api"]), iid, cfg["api"])
                st.toast("Pedi à corretora os dados mais novos; em alguns minutos eles chegam.")
            except ofn.ErroOF:
                pass
            st.session_state["of_rodada"] = st.session_state.get("of_rodada", 0) + 1
            _of_sincronizar(cfg, forcar=True)
            st.rerun()
        if c2.button("Desconectar este aparelho", key="of_sair", width="stretch"):
            st.session_state["of_ok"] = False
            st.session_state["of_desligado"] = True          # o cookie antigo ainda vem nesta sessão
            st.session_state.pop("of_info", None)
            _of_cookie(None)
            st.toast("Este aparelho não atualiza mais pelo Open Finance (a carteira continua aqui).")
        st.caption("As posições vêm da sua corretora pela Pluggy, que sincroniza uma vez por dia. Ações novas "
                   "entram com o preço das compras; quando a corretora não manda o histórico, o preço médio é "
                   "aproximado e o app avisa para conferir. Ações cadastradas só no app continuam como estão.")


_OF_CFG = _of_cfg()
if _OF_CFG and _of_autorizado(_OF_CFG):
    _of_sincronizar(_OF_CFG)

painel_topo()
_status_dados()

# Só a aba aberta é calculada e enviada ao celular (o resto espera o toque); a aba fica no endereço, para o
# toque num ticker (que recarrega a página) voltar para a mesma aba.
aba_hoje, aba_comprar, aba_cart, aba_graham, aba_bazin, aba_rank, aba_setor, aba_detalhe, aba_licoes = st.tabs(
    ABAS, key="aba", bind="query-params")

if aba_hoje.open:
    with aba_hoje:
        o_que_fazer_hoje()

CORES = {"Net-net (abaixo do capital de giro)": "#0b7a4b", "Defensivo: aprovada": "#1f8a4c",
         "Empreendedor: aprovada": "#59b36b", "Abaixo do nº de Graham, mas reprovada": "#e0a100",
         "Sem margem de segurança": "#9aa4b2", "Especulação: sem lucro": "#c23b3b",
         "Dados inconsistentes no Yahoo": "#d0d4da"}

if aba_comprar.open:
    with aba_comprar:
        acoes_em_promocao()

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

if aba_cart.open:
    with aba_cart:
        minha_carteira()

if aba_graham.open:
    with aba_graham:
        _hist_humor, _ib = termometro_sr_mercado(dados, tab)
        st.divider()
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
                from html import escape as _esc
                h_al = SMX_CSS
                for _, e in rec.sort_values("data", ascending=False).head(12).iterrows():
                    quando = e["data"].strftime("%d/%m %H:%M")
                    if e["evento"] == "entrou":
                        cor_, txt_ = "#1f8a4c", (f'entrou na lista ({_esc(str(e["selo"]))}) a R$&nbsp;{_br(e["preco"])}, '
                                                 f'{_br(e["da_max_52s"], 0)}% da máxima')
                    else:
                        cor_, txt_ = "#8a8f98", "saiu da lista"
                    h_al += (f'<div class="smal"><span class="w">{quando}</span><div><a class="tk" href="'
                             f'{link_acao(e["ticker"])}" target="_self"><span class="ev" style="color:{cor_}">'
                             f'{_esc(str(e["ticker"]))} ›</span></a> {txt_}</div></div>')
                st.markdown(h_al, unsafe_allow_html=True)
        # ---- Listas: deprimidas, na fila e armadilhas ----
        lista_sr_mercado(tab, dados, _ib, hist, novas)
        with st.expander("🔔 Receber alertas no iPhone"):
            st.markdown(
                "Um robô no GitHub confere a lista **em todo dia útil, uma vez durante o pregão e outra depois do fechamento,** e "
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

        st.divider()

        st.markdown(
            "Para Graham, a queda de uma ação **não é sinal de venda nem de compra**. Ela só importa quando abre uma "
            "**margem de segurança**: preço bem abaixo do valor que os lucros e o patrimônio da empresa sustentam. "
            "Ações que caíram muito e ainda têm margem ficam na área azul, no canto de cima à esquerda.")

        _sm_dispersao(tab)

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

if aba_bazin.open:
    with aba_bazin:
        ab = tab[tab["Bazin aprovada"]].sort_values("Margem Bazin %", ascending=False)
        info_bz = _dados_bazin(tab)
        provs = {t_: do.proventos(t_) for t_ in tab["Ticker"]}
        ag = dv.agenda(provs)
        ag = ag[ag["Ticker"].isin(tab["Ticker"])]
        dy_ab = ab["DY médio 3a %"].mean() if len(ab) else np.nan
        cls_ = tab["Classificação Bazin"]
        aceit = tab[cls_ == "Bazin: faixa aceitável (5–6%)"].sort_values("DY médio 3a %", ascending=False)
        venda_ = tab[cls_.str.startswith("Abaixo")].sort_values("DY 12m %")
        semdiv = tab[cls_ == "Sem dividendos: " + chr(39) + "não existe" + chr(39)].sort_values("Ticker")
        ab_dy = ab.dropna(subset=["DY médio 3a %"]).sort_values("DY médio 3a %", ascending=False)
        tempo_ = (ag[ag["Ainda dá tempo"]].sort_values("Data com").drop_duplicates("Ticker"))

        def _dy(v):
            return f"{_br(v, 1)}% ao ano" if pd.notna(v) else ""
        atalhos([
            ("✅", "Aprovadas por Bazin", f"{len(ab)} de {len(tab)}", f"yield ≥ {dy_min:g}% nos 3 últimos anos",
             "#1f8a4c", list(ab["Ticker"]),
             {"vals": {r["Ticker"]: f'margem {_br(r["Margem Bazin %"], 0)}%' for _, r in ab.iterrows()
                       if pd.notna(r["Margem Bazin %"])}}),
            ("🟡", "Faixa aceitável", len(aceit), "yield entre 5% e 6%", "#b7791f", list(aceit["Ticker"]),
             {"vals": {r["Ticker"]: _dy(r["DY médio 3a %"]) for _, r in aceit.iterrows()}}),
            ("🔴", "Abaixo do mínimo", len(venda_), "há 2 anos: Bazin venderia", "#c23b3b", list(venda_["Ticker"]),
             {"vals": {r["Ticker"]: f'{_br(r["DY 12m %"], 1)}% em 12 meses' for _, r in venda_.iterrows()
                       if pd.notna(r["DY 12m %"])}}),
            ("🚫", "Sem dividendos", len(semdiv), "“como se não existisse”", "#6b7280", list(semdiv["Ticker"]),
             {"vals": {}}),
            ("💰", "Yield das aprovadas", f"{_br(dy_ab, 1)}%" if pd.notna(dy_ab) else "—",
             (f"{_br(abs(dy_ab - taxa_rf), 1)} p.p. {'acima' if dy_ab >= taxa_rf else 'abaixo'} da renda fixa "
              f"({_br(taxa_rf, 1)}%)") if pd.notna(dy_ab) else "nenhuma aprovada",
             "#1f8a4c" if pd.notna(dy_ab) and dy_ab >= taxa_rf else "#0e7c86", list(ab_dy["Ticker"]),
             {"vals": {r["Ticker"]: _dy(r["DY médio 3a %"]) for _, r in ab_dy.iterrows()}, "vazio": "nenhuma aprovada"}),
            ("⏰", "Ainda dá tempo", len(tempo_), "data com ainda por vir", "#3b6fd6", list(tempo_["Ticker"]),
             {"vals": {r["Ticker"]: f'data com {r["Data com"]:%d/%m}' for _, r in tempo_.iterrows()},
              "vazio": "nenhuma data com à vista"}),
        ])
        st.markdown(_bz_metodo(), unsafe_allow_html=True)

        st.markdown(_bz_hoje(tab, ab, info_bz, ag), unsafe_allow_html=True)
        meta_dividendos(tab, dy_ab)

        st.subheader("Ações pela ótica de Bazin")
        listas_bazin(tab, info_bz, ag)
        _bz_minha(tab, info_bz, ag)
        st.divider()
        agenda_bazin(ag, tab)
        st.divider()

        st.subheader("💲 Preço teto × preço de hoje")
        _bz_teto(tab)

        st.subheader("🗓️ Calendário de pagamentos")
        _bz_calendario(tab, info_bz, provs)
        st.divider()

        st.subheader("⚖️ Carteira em cotas iguais")
        st.caption("Bazin: “Se houver dez empresas que lhe deem dividendos satisfatórios, ele aplica um décimo em cada "
                   "uma delas. Se uma falir, o Investidor perde 10% do seu capital, jamais 100%.”")
        base = st.segmented_control("Montar com", ["Aprovadas por Bazin", "Aprovadas por Graham ou Bazin"],
                                    default="Aprovadas por Bazin", key="bz_cot_base") or "Aprovadas por Bazin"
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
            c_ord = c_.sort_values("Dividendos/ano (R$)", ascending=False)
            atalhos([("🏢", "Empresas", len(c_), f"R$ {_br(cota, 0)} em cada", "#3b6fd6", list(c_ord["Ticker"]),
                      {"vals": {r["Ticker"]: f'{r["Ações"]} ações' for _, r in c_ord.iterrows()}}),
                     ("💵", "Investido", f"R$ {_br(tot_inv, 0)}", f"sobra R$ {_br(valor - tot_inv, 0)} (ações inteiras)",
                      "#6b7280", list(c_ord["Ticker"]),
                      {"vals": {r["Ticker"]: f'R$ {_br(r["Investido (R$)"], 0)}' for _, r in c_ord.iterrows()}}),
                     ("💰", "Dividendos por ano", f"R$ {_br(tot_div, 0)}",
                      f"{_br(tot_div / tot_inv * 100, 1)}% ao ano, se a média de 3 anos se repetir" if tot_inv else "",
                      "#1f8a4c", list(c_ord["Ticker"]),
                      {"vals": {r["Ticker"]: f'R$ {_br(r["Dividendos/ano (R$)"], 0)}/ano' for _, r in c_ord.iterrows()}}),
                     ("🗓️", "Por mês, em média", f"R$ {_br(tot_div / 12, 0)}", "a renda cai em meses diferentes",
                      "#0e7c86", [], {"vazio": "veja em que meses no calendário acima"})])
            st.dataframe(c_.drop(columns=["Cota (R$)"]), hide_index=True, width="stretch", column_config={
                "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                "DY médio 3a %": st.column_config.NumberColumn("Yield", format="%.1f%%"),
                "Dividendo médio 3a (R$)": st.column_config.NumberColumn("Div./ação", format="R$ %.2f"),
                "Investido (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                "Dividendos/ano (R$)": st.column_config.NumberColumn(format="R$ %.2f")})
            if len(c_) < 10:
                st.warning(f"Só {len(c_)} empresas: Bazin e Graham falam em pelo menos 10 para diluir o risco.")
            rm = dv.renda_mensal(c_[["Ticker", "Dividendos/ano (R$)"]], fund, provs)
            if rm.values.sum() > 0:
                fig = go.Figure()
                for tk_ in rm.columns:
                    if rm[tk_].sum() > 0:
                        fig.add_trace(go.Bar(x=rm.index, y=rm[tk_], name=tk_,
                                             hovertemplate="%{x}: R$ %{y:,.0f}<extra>" + tk_ + "</extra>"))
                tot_m = rm.sum(axis=1)
                fig.add_trace(go.Scatter(x=rm.index, y=tot_m, mode="text", text=[f"{v:,.0f}".replace(",", ".") if v > 0 else ""
                                         for v in tot_m], textposition="top center", showlegend=False, hoverinfo="skip"))
                fig.update_layout(barmode="stack", title="Em que meses a renda cai na conta",
                                  yaxis_tickprefix="R$ ", margin=dict(l=10, r=10, t=30, b=10),
                                  legend=dict(orientation="h", y=-0.2), yaxis_range=[0, tot_m.max() * 1.18])
                mostrar(fig, 400, 360)
                st.caption("Meses estimados pelas datas de pagamento anunciadas na B3 (ou, sem elas, pelos proventos "
                           "dos últimos 2 anos), com o valor médio de 3 anos de cada empresa.")

        simulador_bola_de_neve(dy_ab if pd.notna(dy_ab) else dy_min)

        with st.expander("📋 Tabela completa de dividendos"):
            tb_ = tab.assign(**{"Nota Bazin": tab["Ticker"].map(lambda t_: info_bz[t_]["nota"]),
                                "Anos seguidos": tab["Ticker"].map(lambda t_: info_bz[t_]["c"]["seguidos"]),
                                "Dividendos": tab["Ticker"].map(lambda t_: info_bz[t_]["c"]["tendencia"].replace("Dividendos ", "")),
                                "Payout %": tab["Ticker"].map(lambda t_: info_bz[t_]["payout"])})
            bc = (["Ticker", "Nota Bazin", "DY médio 3a %", "Margem Bazin %"] if CELULAR else
                  ["Ticker", "Setor", "Nota Bazin", "Preço (R$)", "DY 12m %", "DY médio 3a %", "Dividendo médio 3a (R$)",
                   "Preço teto Bazin (R$)", "Margem Bazin %", "Anos seguidos", "Dividendos", "Payout %",
                   "Classificação Bazin", "Graham", "Da máx. 52s %"])
            st.dataframe(tb_.sort_values("Nota Bazin", ascending=False)[bc], hide_index=True, width="stretch",
                         height=480, column_config={
                             "Nota Bazin": st.column_config.ProgressColumn("Nota", min_value=0, max_value=100, format="%d"),
                             "Payout %": st.column_config.NumberColumn("Payout", format="%.0f%%"),
                             "Preço (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                             "DY 12m %": st.column_config.NumberColumn("Yield 12 meses", format="%.1f%%"),
                             "DY médio 3a %": st.column_config.NumberColumn("Yield 3 anos" if not CELULAR else "Yield",
                                                                            format="%.1f%%"),
                             "Dividendo médio 3a (R$)": st.column_config.NumberColumn("Dividendo médio", format="R$ %.2f"),
                             "Preço teto Bazin (R$)": st.column_config.NumberColumn("Preço teto", format="R$ %.2f"),
                             "Margem Bazin %": st.column_config.NumberColumn("Margem", format="%+.0f%%"),
                             "Da máx. 52s %": st.column_config.NumberColumn("Da máx. 52s", format="%.0f%%"),
                         })
        st.divider()
        carteiras_automatizadas(tab, info_bz)

if aba_rank.open:
    with aba_rank:
        ranking_quedas()

if aba_setor.open:
    with aba_setor:
        quedas_por_setor()

if aba_detalhe.open:
    with aba_detalhe:
        aba_analise_individual()

if aba_licoes.open:
    with aba_licoes:
        licoes_livros()

st.divider()
st.caption("Como ler: **Pontuação de queda** (0–100) combina variação do dia, 5 dias, 1 mês, distância da máxima "
           "de 52 semanas, RSI e distância da MM200. Ação que caiu muito não está necessariamente barata — "
           "verifique fundamentos e notícias antes de qualquer decisão.")

sincronizar_carteira()
