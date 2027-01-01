#!/usr/bin/env python3
"""Gera os dados da versão para navegador (site/) a partir dos mesmos módulos do app.

Roda a mesma análise do app (Yahoo + CVM + B3, Graham + Bazin) sem o Streamlit e grava:
  site/dados/dados.js          tudo o que as abas precisam (window.DADOS = {...})
  site/dados/acoes/TICKER.js   detalhes de cada ação, carregados só quando a análise individual abre
  site/dados/versao.json       quando os dados foram gerados e o formato (o app do iPhone compara com o da internet)

Os arquivos são .js (e não .json) para o site abrir até com dois cliques no index.html, sem servidor.

Uso:
  python site/gerar_dados.py                       # padrões do app: renda fixa 12%, yield 6%, receita R$ 4 bi
  python site/gerar_dados.py --rf 13.25 --dy 6 --extras CASH3,LWSA3
  python site/gerar_dados.py --pacote /tmp/pub    # também grava versao.json + pacote.json para o app baixar
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ))

import analise as a  # noqa: E402
import dados_oficiais as do  # noqa: E402
import dividendos as dv  # noqa: E402
import ficha as fi  # noqa: E402
import graham as g  # noqa: E402
import licoes as lv  # noqa: E402
import parecer as pc  # noqa: E402
import pipeline as pl  # noqa: E402
import promocao as pm  # noqa: E402
import queda as qd  # noqa: E402
import ranking as rk  # noqa: E402
import setores as se  # noqa: E402
import sr_mercado as sm  # noqa: E402

SP = ZoneInfo("America/Sao_Paulo")
SAIDA = AQUI / "dados"
DIAS_PX = 420          # pregões de cotação no arquivo principal (carteira, gráficos pequenos)
# Suba este número quando mudar os dados de um jeito que as telas antigas não entendam: o app do iPhone
# só baixa pacotes do mesmo formato que veio com ele (site/dados/versao.json).
FORMATO = 1


# ---------------------------------------------------------------- conversão para JSON
def limpo(v, casas: int = 4):
    """Converte pandas/numpy/datas para tipos do JSON; NaN e infinito viram null."""
    if v is None or isinstance(v, (str, bool)):
        return v
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        f = float(v)
        if not math.isfinite(f):
            return None
        return round(f, casas) if abs(f) < 1e6 else round(f)
    if isinstance(v, pd.Timestamp):
        return None if pd.isna(v) else v.date().isoformat() if v == v.normalize() else v.isoformat()
    if isinstance(v, datetime):
        return v.isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, dict):
        return {str(k): limpo(x, casas) for k, x in v.items()}
    if isinstance(v, (list, tuple, set)):
        return [limpo(x, casas) for x in v]
    if isinstance(v, pd.Series):
        return [limpo(x, casas) for x in v.tolist()]
    if isinstance(v, pd.DataFrame):
        return [limpo(r, casas) for r in v.to_dict("records")]
    if v is pd.NaT:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass
    return str(v)


def gravar_js(caminho: Path, antes: str, obj, depois: str) -> int:
    """Grava o objeto como JavaScript: antes + JSON + depois."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(limpo(obj), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    caminho.write_text(f"{antes}{txt}{depois}\n", encoding="utf-8")
    return len(txt)


def gravar_pacote(pasta: Path, versao: dict) -> int:
    """Junta site/dados num pacote.json (um download só) e grava versao.json ao lado, para o app do iPhone."""
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = {p.relative_to(SAIDA).as_posix(): p.read_text(encoding="utf-8")
                for p in sorted(SAIDA.rglob("*.js"))}
    pacote = {**versao, "arquivos": arquivos}
    txt = json.dumps(pacote, ensure_ascii=False, separators=(",", ":"))
    (pasta / "pacote.json").write_text(txt, encoding="utf-8")
    (pasta / "versao.json").write_text(json.dumps(versao, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(txt.encode("utf-8"))


def tentar(rotulo: str, fn, padrao=None):
    try:
        return fn()
    except Exception as e:                       # uma seção com problema não derruba o site inteiro
        print(f"  ! {rotulo}: {type(e).__name__}: {e}")
        return padrao


# ---------------------------------------------------------------- dados de mercado
def ibovespa() -> pd.Series | None:
    import yfinance as yf
    for per in ("10y", "5y"):
        try:
            s = yf.Ticker("^BVSP").history(period=per)["Close"].dropna()
            if getattr(s.index, "tz", None) is not None:
                s.index = s.index.tz_localize(None)
            s.index = s.index.normalize()
            s = s[~s.index.duplicated(keep="last")]
            if len(s) > 20:
                return s
        except Exception:
            continue
    return None


def cdi() -> tuple[list, str | None]:
    """Série diária do CDI (% ao dia) gravada pelo robô em data/cdi.json (fonte: Banco Central, série 12)."""
    try:
        d = json.loads((RAIZ / "data" / "cdi.json").read_text("utf-8"))
        corte = (date.today() - timedelta(days=365 * 6)).isoformat()
        return [[x[0], x[1]] for x in d.get("serie", []) if x[0] >= corte], d.get("atualizado")
    except (OSError, ValueError):
        return [], None


def alertas() -> tuple[dict | None, pd.DataFrame]:
    estado, hist = None, pd.DataFrame()
    try:
        estado = json.loads((RAIZ / "alertas" / "estado.json").read_text("utf-8"))
        hist = pd.read_csv(RAIZ / "alertas" / "historico.csv")
        hist["data"] = pd.to_datetime(hist["data"], utc=True).dt.tz_convert("America/Sao_Paulo")
    except Exception:
        pass
    return estado, hist


# ---------------------------------------------------------------- por ação
CAMPOS = ["Setor", "Preço (R$)", "Dia %", "5 dias %", "1 mês %", "3 meses %", "6 meses %", "12 meses %",
          "Da máx. 52s %", "Máx. 52s (R$)", "Mín. 52s (R$)", "vs MM50 %", "vs MM200 %", "RSI 14", "Volume x média",
          "Volatilidade %", "Dias em queda", "Data", "Sinais", "Pontuação de queda", "Nº de Graham (R$)",
          "Margem de Graham %", "P/L", "P/L médio 3a", "P/VPA", "Rendimento dos lucros %",
          "Prêmio sobre renda fixa %", "Liquidez corrente", "Capital de giro líq./ação (R$)",
          "Anos seguidos de dividendos", "Critérios defensivos", "Classificação de Graham", "DY 12m %",
          "DY médio 3a %", "Dividendo médio 3a (R$)", "Preço teto Bazin (R$)", "Margem Bazin %",
          "Classificação Bazin", "Bazin aprovada", "Bazin", "Sr. Mercado", "Aprovada Graham", "Aprovada", "Graham",
          "Selo"]


def nome_empresa(tk: str, f: dict) -> str:
    return a.NOMES.get(tk) or (f or {}).get("nome") or tk


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rf", type=float, default=pl.TAXA_RF, help="taxa da renda fixa de referência, %% a.a.")
    ap.add_argument("--dy", type=float, default=pl.DY_MIN, help="dividend yield mínimo de Bazin, %% a.a.")
    ap.add_argument("--receita", type=float, default=pl.RECEITA_MIN / 1e9, help="receita mínima, R$ bilhões")
    ap.add_argument("--extras", default="", help="tickers extras separados por vírgula (ex.: CASH3,LWSA3)")
    ap.add_argument("--pacote", default="", help="pasta onde gravar versao.json + pacote.json (dados do app do iPhone)")
    arg = ap.parse_args()
    rf, dy, rec = arg.rf, arg.dy, arg.receita * 1e9
    extras = [t.strip().upper().replace(".SA", "") for t in arg.extras.replace(";", ",").split(",") if t.strip()]

    t0 = time.time()
    besst_tk = list(dict.fromkeys(t for d in a.BESST.values() for t in d["tickers"]))
    universo = list(dict.fromkeys(besst_tk + a.TICKERS_PADRAO + extras))
    print(f"1/6 Cotações de {len(universo)} ações (Yahoo, 5 anos)…")
    dados = a.baixar(universo, "5y")
    if len(dados) < 0.6 * len(universo):
        print(f"Só {len(dados)} de {len(universo)} ações baixadas: verifique a internet e tente de novo.")
        return 1
    tab = a.tabela(dados)
    print(f"2/6 Balanços e dividendos (Yahoo, CVM, B3, Investidor10)… [{time.time() - t0:.0f}s]")
    fund = g.baixar_fundamentos(sorted(dados))
    tab, aval, avb = pl.combinar(tab, dados, fund, rf, rec, dy)
    tab = tab.reset_index(drop=True)
    ib = tentar("Ibovespa", ibovespa)
    notas = fi.tabela_notas(tab, rf, dy)
    ind = pl.indicadas(tab).set_index("Ticker")
    px = sm._precos(dados)
    estado_al, hist_al = alertas()
    agora = datetime.now(SP)

    print(f"3/6 Análise de cada ação… [{time.time() - t0:.0f}s]")
    grupo_besst = {t: n for n, d in a.BESST.items() for t in d["tickers"]}
    tv = tab.set_index("Ticker")
    acoes: dict[str, dict] = {}
    detalhes: dict[str, dict] = {}
    for _, r in tab.iterrows():
        tk = r["Ticker"]
        f = fund.get(tk, {}) or {}
        prov = do.proventos(tk)
        close = px[tk].dropna() if tk in px else pd.Series(dtype=float)
        lin = {c: r.get(c) for c in CAMPOS}
        reg = {
            "nome": nome_empresa(tk, f), "grupo_besst": grupo_besst.get(tk), "linha": lin,
            "notas": notas.loc[tk].to_dict() if tk in notas.index else {},
            "limite": pm.limite(r),
            "graham": {"lpa": aval.get(tk, {}).get("LPA (R$)"), "vpa": aval.get(tk, {}).get("VPA (R$)"),
                       "defensivo": aval.get(tk, {}).get("_defensivo") or [],
                       "empreendedor": aval.get(tk, {}).get("_empreendedor") or []},
            "bazin": {k: avb.get(tk, {}).get(k) for k in ("_bazin", "_anos", "_ys", "_divs", "Teto 20x (R$)")},
            "selos": rk.selos(r),
            "fontes": f.get("fontes") or [],
            "div_datas": [[str(d_)[:10], v_] for d_, v_ in (f.get("div_datas") or [])
                          if str(d_)[:10] >= (date.today() - timedelta(days=365 * 3)).isoformat()],
            "proventos": prov.get("itens") or [],
        }
        if tk in ind.index:
            reg["indicada"] = {k: ind.loc[tk, k] for k in ("Comprar até (R$)", "Folga %", "Nível", "Em promoção",
                                                          "Motivos")}
        reg["diag"] = tentar(f"diagnóstico {tk}", lambda: sm.diagnostico(r, f, px, a.SETOR_DE, ib))
        rr = {}
        for per, (col, n, _) in rk.PERIODOS.items():
            if per == "Pontuação" or len(close) < 30:
                continue
            rr[per] = {"raridade": tentar(f"raridade {tk}", lambda: rk.raridade(close, n), {}),
                       "depois": tentar(f"depois {tk}", lambda: rk.depois(close, n), {})}
        reg["ranking"] = rr

        def _div():
            c_ = dv.consistencia(f)
            pay = dv.payout(f, c_["d12"], tk)
            n_, comp = dv.nota(r, avb.get(tk, {}), c_, pay, dy)
            return {"consistencia": c_, "payout": pay, "nota": n_, "comp": comp,
                    "meses": dv.meses_pagamento(f, prov)}
        reg["div"] = tentar(f"dividendos {tk}", _div, {})
        docs, _ = tentar(f"documentos {tk}", lambda: do.documentos(tk), ([], None))
        reg["docs_recentes"] = [d_ for d_ in docs[:3]]
        acoes[tk] = reg

        # ---- detalhes (arquivo próprio)
        s5 = dados[tk]["Close"].dropna()
        if getattr(s5.index, "tz", None) is not None:
            s5.index = s5.index.tz_localize(None)
        det = {
            "ticker": tk,
            "datas": [d_.date().isoformat() for d_ in s5.index], "fech": [round(float(v_), 4) for v_ in s5],
            "parecer": tentar(f"parecer {tk}", lambda: pc.parecer(tv.loc[tk], aval[tk], avb[tk], rf, dy)),
            "livros": tentar(f"livros {tk}", lambda: pc.livros(tv.loc[tk], aval[tk], avb[tk], rf, dy)),
            "checklist": tentar(f"checklist {tk}", lambda: lv.checklist(tv.loc[tk], f, rf, dy), []),
            "docs": [{k: d_.get(k) for k in ("data", "categoria", "tipo", "assunto", "link", "resumo")}
                     | {"tema": list(qd.tema(d_))} for d_ in docs[:25]],
            "consenso": tentar(f"consenso {tk}", lambda: do.consenso(tk), {}),
            "links": tentar(f"links {tk}", lambda: fi.links(tk, nome_empresa(tk, f)), []),
            "historico": tentar(f"histórico {tk}", lambda: fi.historico(hist_al, tk, float(r["Preço (R$)"])), []),
            "fund": {k: f.get(k) for k in ("lucros", "anos_lucros", "div_ano", "receita", "balanco_ref", "lpa",
                                           "vpa", "pl", "dlp", "ac", "pc", "fonte")},
            "proventos_b3": prov,
        }
        detalhes[tk] = det

    print(f"4/6 Por que caiu (preço × setor × Ibovespa × CVM)… [{time.time() - t0:.0f}s]")
    grupo_todos = se.grupos(tab, None)
    for _, r in tab.iterrows():
        tk = r["Ticker"]
        g_ = grupo_todos[tab["Ticker"] == tk].iloc[0]
        pares = {t: dados[t]["Close"] for t in tab.loc[grupo_todos == g_, "Ticker"] if t in dados}
        docs, _ = tentar(f"documentos {tk}", lambda: do.documentos(tk), ([], None))

        def _ex():
            e = qd.explicar(tk, dados[tk]["Close"], ib, pares, fund.get(tk, {}), docs, avb.get(tk, {}),
                            bool(r["Aprovada Graham"]), bool(r["Bazin aprovada"]), g_)
            fora = {"serie", "todos_docs", "periodos", "p_ini"}
            return {k: v for k, v in e.items() if k not in fora}
        detalhes[tk]["queda"] = tentar(f"por que caiu {tk}", _ex)

    print(f"5/6 Humor do Sr. Mercado, lições e agenda… [{time.time() - t0:.0f}s]")
    universos = {"besst": besst_tk, "todos": list(dict.fromkeys(a.TICKERS_PADRAO + extras))}
    por_uni = {}
    for nome_u, tks in universos.items():
        tks = [t for t in tks if t in dados]
        tab_u = tab[tab["Ticker"].isin(tks)]
        hist = tentar("humor", lambda: sm.humor_historico({t: dados[t] for t in tks}, ib), pd.DataFrame())
        hum = tentar("humor hoje", lambda: sm.humor(hist, tab_u, rf), {}) if hist is not None else {}
        h_sem = pd.DataFrame()
        if hist is not None and len(hist):
            h_sem = hist.iloc[::5]
            if h_sem.index[-1] != hist.index[-1]:
                h_sem = pd.concat([h_sem, hist.iloc[[-1]]])
        lic = []
        for l_ in lv.LICOES:
            txt, tks_l = lv.hoje(l_, tab_u, rf, dy)
            lic.append({"txt": txt, "tks": tks_l})
        por_uni[nome_u] = {
            "tickers": tks,
            "humor": hum,
            "humor_hist": [[d_.date().isoformat(), round(float(x["Humor"]), 1),
                            None if pd.isna(x["Ibovespa"]) else round(float(x["Ibovespa"]))]
                           for d_, x in h_sem.iterrows()],
            "depois": tentar("depois", lambda: sm.depois(hist), pd.DataFrame()) if hist is not None else [],
            "licoes": lic,
            "lista_desde": tentar("lista", lambda: sm.historico_lista(hist_al, list(tks)), {}),
        }

    provs = {t: do.proventos(t) for t in tab["Ticker"]}
    agenda = tentar("agenda", lambda: dv.agenda(provs), pd.DataFrame())

    ib_out = {}
    if ib is not None:
        ib_out = {"datas": [d_.date().isoformat() for d_ in ib.index], "v": [round(float(x), 0) for x in ib]}

    px_curto = px.iloc[-DIAS_PX:]
    cot = {"datas": [d_.date().isoformat() for d_ in px_curto.index],
           "acoes": {t: [None if pd.isna(x) else round(float(x), 4) for x in px_curto[t]] for t in px_curto.columns}}

    serie_cdi, cdi_atual = cdi()
    hist_rows = []
    if hist_al is not None and len(hist_al):
        h2 = hist_al.copy()
        h2["data"] = h2["data"].dt.strftime("%Y-%m-%dT%H:%M")
        hist_rows = h2.to_dict("records")

    licoes_txt = [{"livro": l_[0], "emoji": l_[1], "titulo": l_[2], "cap": l_[3], "frase": l_[4], "texto": l_[5],
                   "no_app": l_[6]} for l_ in lv.LICOES]

    ult = max((d_ for d_ in tab["Data"] if d_ is not None), default=None)
    principal = {
        "meta": {"gerado": agora.isoformat(timespec="minutes"), "ultimo_pregao": ult,
                 "rf": rf, "dy": dy, "receita": rec, "n": len(acoes), "pedidas": len(universo),
                 "faltando": sorted(set(universo) - set(dados)),
                 "cvm": do.atualizado("cvm"), "b3": do.atualizado("b3"), "cdi": cdi_atual, "extras": extras},
        "besst": a.BESST, "setores": a.SETORES,
        "acoes": acoes, "universos": por_uni,
        "ordem_deprimidas": list(pl.deprimidas(tab)["Ticker"]),
        "ordem_indicadas": list(ind.index),
        "agenda": agenda,
        "ibov": ib_out, "cot": cot, "cdi": serie_cdi,
        "alertas": {"estado": estado_al, "historico": hist_rows},
        "licoes": licoes_txt, "quiz": lv.QUIZ, "glossario": lv.GLOSSARIO,
        "faixas_humor": sm.FAIXAS, "leitura_humor": sm.LEITURA_HUMOR, "eixos": fi.EIXOS,
    }

    print(f"6/6 Gravando arquivos em {SAIDA.relative_to(RAIZ)}/… [{time.time() - t0:.0f}s]")
    pasta_acoes = SAIDA / "acoes"
    pasta_acoes.mkdir(parents=True, exist_ok=True)
    for velho in pasta_acoes.glob("*.js"):
        if velho.stem not in detalhes:
            velho.unlink()
    tam = gravar_js(SAIDA / "dados.js", "window.DADOS = ", principal, ";")
    tam_d = sum(gravar_js(pasta_acoes / f"{tk}.js", "window.ACAO_CARREGADA(", det, ");") for tk, det in detalhes.items())
    meta = principal["meta"]
    versao = {"formato": FORMATO, "gerado": meta["gerado"], "ultimo_pregao": str(meta["ultimo_pregao"]),
              "acoes": len(detalhes)}
    (SAIDA / "versao.json").write_text(json.dumps(versao, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Pronto em {time.time() - t0:.0f}s: {len(acoes)} ações; dados.js {tam / 1024:.0f} KB, "
          f"detalhes {tam_d / 1024 / 1024:.1f} MB.")
    if arg.pacote:
        tam_p = gravar_pacote(Path(arg.pacote), versao)
        print(f"Pacote do app: {Path(arg.pacote) / 'pacote.json'} ({tam_p / 1024 / 1024:.1f} MB).")
    print("Para ver o site: python -m http.server 8000 -d site  e abra http://localhost:8000")
    return 0


if __name__ == "__main__":
    sys.exit(main())
