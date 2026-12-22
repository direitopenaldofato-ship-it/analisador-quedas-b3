"""Baixa dados oficiais e grava arquivos compactos em data/ para o app e os alertas.

  * CVM (dados.cvm.gov.br): balanços e resultados anuais das companhias abertas
    (DFP dos últimos ~10 anos e o ITR mais recente). Gera data/cvm_fundamentos.json.
  * Yahoo Finance: consenso dos analistas (preço-alvo maior, médio e menor e indicações de
    compra, manutenção e venda). Gera data/consenso_analistas.json.
  * B3 (sistemaswebb3-listados.b3.com.br): proventos em dinheiro (dividendos, JCP e
    rendimentos) por ação, com a data com e o valor por papel. A B3 mostra só os
    últimos ~12 meses, então o arquivo data/proventos_b3.json vai acumulando o histórico
    a cada execução. Os anos anteriores continuam vindo do Yahoo (ou do Investidor10).

Roda todo dia pelo GitHub Actions (.github/workflows/dados.yml). Para rodar na mão:
    python atualizar_dados.py            # CVM + B3
    python atualizar_dados.py --so-b3    # só os proventos
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time
import zipfile
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

import analise as a

PASTA = Path(__file__).parent / "data"
CVM = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC"
B3 = "https://sistemaswebb3-listados.b3.com.br/listedCompaniesProxy/CompanyCall/GetListedSupplementCompany/"
CACHE = Path(os.environ.get("CACHE_CVM", Path(__file__).parent / ".cache_cvm"))
ANOS_DFP = 10                 # 10 exercícios completos (Graham pedia 10 anos de lucros) + o atual, se já houver
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (analisador-quedas-b3)"


def _baixar(url: str, recente: bool) -> bytes | None:
    """Baixa com cache em disco. Arquivos de anos fechados raramente mudam; os recentes, sim."""
    CACHE.mkdir(parents=True, exist_ok=True)
    arq = CACHE / url.rsplit("/", 1)[-1]
    if arq.exists() and not recente and time.time() - arq.stat().st_mtime < 7 * 86400:
        return arq.read_bytes()
    for tent in range(3):
        try:
            r = S.get(url, timeout=180)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            arq.write_bytes(r.content)
            return r.content
        except requests.RequestException as e:
            print(f"  falhou ({e}); tentando de novo", file=sys.stderr)
            time.sleep(5 * (tent + 1))
    return arq.read_bytes() if arq.exists() else None


def _csv(z: zipfile.ZipFile, nome: str, cnpjs: set[str], inicio: bool = False) -> pd.DataFrame:
    if nome not in z.namelist():
        return pd.DataFrame()
    df = pd.read_csv(z.open(nome), sep=";", encoding="latin1", dtype={"CD_CONTA": str, "VERSAO": int},
                     usecols=["CNPJ_CIA", "DT_REFER", "VERSAO", "ESCALA_MOEDA", "ORDEM_EXERC",
                              "DT_FIM_EXERC", "CD_CONTA", "DS_CONTA", "VL_CONTA"] + (["DT_INI_EXERC"] if inicio else []))
    df = df[df["CNPJ_CIA"].isin(cnpjs) & (df["ORDEM_EXERC"] == "ÚLTIMO")]
    if df.empty:
        return df
    df = df[df["VERSAO"] == df.groupby(["CNPJ_CIA", "DT_REFER"])["VERSAO"].transform("max")]
    df = df.assign(VL=df["VL_CONTA"].astype(float) * df["ESCALA_MOEDA"].map({"MIL": 1000.0}).fillna(1.0))
    return df


# ---------------- CVM ----------------
# Empresas que preencheram o código de negociação errado no FCA (ex.: "000000", "4030").
CNPJ_MANUAL = {
    "BPAC11": "30.306.294/0001-45",   # BTG Pactual
    "CMIN3": "08.902.291/0001-15",    # CSN Mineração
    "CSNA3": "33.042.730/0001-04",    # Cia Siderúrgica Nacional
    "MBRF3": "03.853.896/0001-40",    # MBRF (antiga Marfrig, que incorporou a BRF)
}


def mapa_tickers(tickers: list[str]) -> dict[str, str]:
    """Ticker -> CNPJ, pelo cadastro de valores mobiliários do FCA."""
    ano = date.today().year
    mapa: dict[str, str] = {}
    for y in (ano - 1, ano):                  # o FCA mais novo tem prioridade; o anterior cobre quem ainda não entregou
        raw = _baixar(f"{CVM}/FCA/DADOS/fca_cia_aberta_{y}.zip", recente=True)
        if not raw:
            continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        nome = f"fca_cia_aberta_valor_mobiliario_{y}.csv"
        if nome not in z.namelist():
            continue
        f = pd.read_csv(z.open(nome), sep=";", encoding="latin1", dtype=str)
        f = f[f["Codigo_Negociacao"].isin(tickers)].sort_values("Data_Referencia")
        mapa.update(zip(f["Codigo_Negociacao"], f["CNPJ_Companhia"]))
    for tk, cnpj in CNPJ_MANUAL.items():
        if tk in tickers:
            mapa.setdefault(tk, cnpj)
    return mapa


def _lucro(dre: pd.DataFrame) -> float | None:
    """Lucro líquido atribuído aos sócios da controladora (ou o do período, se não houver a divisão)."""
    n1 = dre[dre["CD_CONTA"].str.count(r"\.") == 1]
    alvo = n1[n1["DS_CONTA"].str.contains(r"Lucro|Prejuízo|Resultado Líquido", case=False, regex=True)
              & n1["DS_CONTA"].str.contains(r"Período|Exercício", case=False, regex=True)]
    if alvo.empty:
        return None
    cod = max(alvo["CD_CONTA"], key=lambda c: [int(p) for p in c.split(".")])
    total = float(dre.loc[dre["CD_CONTA"] == cod, "VL"].iloc[0])
    sub = dre[dre["CD_CONTA"].str.startswith(cod + ".")
              & dre["DS_CONTA"].str.contains(r"Sócios .*Controladora", case=False, regex=True)
              & ~dre["DS_CONTA"].str.contains("Não Controladores", case=False)]
    # Algumas empresas (ex.: IRB) deixam a linha da controladora zerada: aí vale o total.
    if not sub.empty and (float(sub["VL"].iloc[0]) != 0 or total == 0):
        return float(sub["VL"].iloc[0])
    return total


def _balanco(bpa: pd.DataFrame, bpp: pd.DataFrame) -> dict:
    def por_nome(df, nome, nivel=1):
        x = df[(df["CD_CONTA"].str.count(r"\.") == nivel) & (df["DS_CONTA"].str.strip().str.lower() == nome.lower())]
        return float(x["VL"].iloc[0]) if len(x) else None

    def por_cod(df, cod):
        x = df[df["CD_CONTA"] == cod]
        return float(x["VL"].iloc[0]) if len(x) else None

    ac, pc = por_nome(bpa, "Ativo Circulante"), por_nome(bpp, "Passivo Circulante")
    pnc = por_nome(bpp, "Passivo Não Circulante")
    pl_x = bpp[(bpp["CD_CONTA"].str.count(r"\.") == 1) & bpp["DS_CONTA"].str.startswith("Patrimônio Líquido")]
    pl = float(pl_x["VL"].iloc[0]) if len(pl_x) else None
    passivo_total = por_cod(bpp, "2")
    dlp = None
    emp = bpp[(bpp["CD_CONTA"] == "2.02.01") & bpp["DS_CONTA"].str.contains("Empréstimos", case=False)]
    if pnc is not None:                       # bancos não separam circulante: sem dívida LP nesse formato
        dlp = float(emp["VL"].iloc[0]) if len(emp) else 0.0
    pt = passivo_total - pl if passivo_total is not None and pl is not None else None
    return {"ac": ac, "pc": pc, "dlp": dlp, "pt": pt, "pl": pl}


def _escolher(con: pd.DataFrame, ind: pd.DataFrame, cnpj: str, ref: str | None = None) -> pd.DataFrame:
    """Prefere o consolidado; usa o individual quando a empresa não publica consolidado (ou o entrega zerado)."""
    for df in (con, ind):
        if df.empty:
            continue
        x = df[df["CNPJ_CIA"] == cnpj]
        if ref is not None:
            x = x[x["DT_REFER"] == ref]
        if not x.empty and (x["VL"] != 0).any():       # há empresas (ex.: TIM) com o consolidado zerado
            return x
    return pd.DataFrame()


def cvm(tickers: list[str]) -> dict:
    mapa = mapa_tickers(tickers)
    cnpjs = set(mapa.values())
    print(f"CVM: {len(mapa)} de {len(tickers)} tickers com CNPJ no FCA")
    ano = date.today().year
    lucros: dict[str, dict[int, float]] = {c: {} for c in cnpjs}
    receita: dict[str, tuple[int, float]] = {}
    balancos: dict[str, tuple[str, dict]] = {}

    def guardar_balanco(bpa_c, bpa_i, bpp_c, bpp_i):
        for cnpj in cnpjs:
            a_ = _escolher(bpa_c, bpa_i, cnpj)
            if a_.empty:
                continue
            ref = a_["DT_REFER"].max()
            a_ = a_[a_["DT_REFER"] == ref]
            p_ = _escolher(bpp_c, bpp_i, cnpj, ref)
            if p_.empty or (cnpj in balancos and balancos[cnpj][0] >= ref):
                continue
            balancos[cnpj] = (ref, _balanco(a_, p_))

    for y in range(ano - ANOS_DFP, ano + 1):
        raw = _baixar(f"{CVM}/DFP/DADOS/dfp_cia_aberta_{y}.zip", recente=y >= ano - 1)
        if not raw:
            continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        dre_c = _csv(z, f"dfp_cia_aberta_DRE_con_{y}.csv", cnpjs)
        dre_i = _csv(z, f"dfp_cia_aberta_DRE_ind_{y}.csv", cnpjs)
        for cnpj in cnpjs:
            d = _escolher(dre_c, dre_i, cnpj)
            if d.empty:
                continue
            for fim, g in d.groupby("DT_FIM_EXERC"):
                ano_ex = int(str(fim)[:4])
                lu = _lucro(g)
                if lu is not None:
                    lucros[cnpj][ano_ex] = lu
                rec = g[g["CD_CONTA"] == "3.01"]
                if len(rec) and float(rec["VL"].iloc[0]) > 0 and (cnpj not in receita or receita[cnpj][0] <= ano_ex):
                    receita[cnpj] = (ano_ex, float(rec["VL"].iloc[0]))
        guardar_balanco(*(_csv(z, f"dfp_cia_aberta_{t}_{y}.csv", cnpjs)
                          for t in ("BPA_con", "BPA_ind", "BPP_con", "BPP_ind")))
        print(f"  DFP {y}: ok")

    trim: dict[str, dict[str, dict[str, float]]] = {c: {} for c in cnpjs}   # fim -> {"3m": lucro, "ytd": lucro}
    for y in (ano - 2, ano - 1, ano):         # balanço trimestral mais recente e lucros dos trimestres
        raw = _baixar(f"{CVM}/ITR/DADOS/itr_cia_aberta_{y}.zip", recente=y >= ano - 1)
        if not raw:
            continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        if y >= ano - 1:
            guardar_balanco(*(_csv(z, f"itr_cia_aberta_{t}_{y}.csv", cnpjs)
                              for t in ("BPA_con", "BPA_ind", "BPP_con", "BPP_ind")))
        dre_c = _csv(z, f"itr_cia_aberta_DRE_con_{y}.csv", cnpjs, inicio=True)
        dre_i = _csv(z, f"itr_cia_aberta_DRE_ind_{y}.csv", cnpjs, inicio=True)
        for cnpj in cnpjs:
            d = _escolher(dre_c, dre_i, cnpj)
            if d.empty:
                continue
            for (ini, fim), g in d.groupby(["DT_INI_EXERC", "DT_FIM_EXERC"]):
                lu = _lucro(g)
                if lu is None:
                    continue
                meses = (int(fim[:4]) - int(ini[:4])) * 12 + int(fim[5:7]) - int(ini[5:7]) + 1
                chave = "3m" if meses == 3 else "ytd" if ini[5:] == "01-01" else None
                if chave:
                    trim[cnpj].setdefault(fim, {})[chave] = round(lu)
        print(f"  ITR {y}: ok")

    acoes = {}
    for tk, cnpj in sorted(mapa.items()):
        lu = lucros.get(cnpj) or {}
        item = {"cnpj": cnpj, "lucros": {str(k): round(v) for k, v in sorted(lu.items())}}
        if cnpj in receita:
            item["receita_ano"], item["receita"] = receita[cnpj][0], round(receita[cnpj][1])
        if trim.get(cnpj):
            item["trimestres"] = dict(sorted(trim[cnpj].items()))
        if cnpj in balancos:
            item["balanco_ref"] = balancos[cnpj][0]
            item.update({k: (round(v) if v is not None else None) for k, v in balancos[cnpj][1].items()})
        acoes[tk] = item
    return {"fonte": "CVM · Dados Abertos (DFP e ITR)", "atualizado": date.today().isoformat(), "acoes": acoes}


# ---------------- B3 ----------------
_CLASSE = {"3": ("ACNOR",), "4": ("ACNPR", "ACNPA"), "5": ("ACNPA",), "6": ("ACNPB",), "11": ("CDAM", "UNT")}
# Restituição de capital (REST CAP DIN) fica de fora: devolve capital, não distribui lucro.
_TIPOS = {"DIVIDENDO": "Dividendo", "JRS CAP PROPRIO": "JCP", "RENDIMENTO": "Rendimento"}


def _isin_do_ticker(ticker: str, isins: set[str]) -> str | None:
    cod, suf = ticker[:4], ticker[4:]
    for pref in _CLASSE.get(suf, ()):
        for i in sorted(isins):
            if i[2:6] == cod and i[6:].startswith(pref):
                return i
    return None


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def _data(s: str) -> str:
    return datetime.strptime(s, "%d/%m/%Y").date().isoformat()


def b3(tickers: list[str], anterior: dict) -> dict:
    acoes = {k: dict(v) for k, v in (anterior.get("acoes") or {}).items()}
    por_emissor: dict[str, list[str]] = {}
    for t in tickers:
        por_emissor.setdefault(t[:4], []).append(t)
    falhas = []
    for cod, tks in sorted(por_emissor.items()):
        p = base64.b64encode(json.dumps({"issuingCompany": cod, "language": "pt-br"}).encode()).decode()
        dados = None
        for tent in range(3):
            try:
                r = S.get(B3 + p, timeout=40)
                r.raise_for_status()
                j = r.json()
                dados = j[0] if isinstance(j, list) and j else {}
                break
            except Exception as e:
                print(f"  B3 {cod}: tentativa {tent + 1} falhou ({e})", file=sys.stderr)
                time.sleep(3)
        if dados is None:
            falhas.append(cod)
            continue
        prov = dados.get("cashDividends") or []
        isins = {x.get("isinCode") for x in prov if x.get("isinCode")}
        for tk in tks:
            isin = _isin_do_ticker(tk, isins)
            velho = acoes.get(tk, {})
            # Dois proventos iguais na mesma data são eventos distintos: conta as repetições.
            antes = Counter(tuple(x) for x in velho.get("itens", []))
            agora: Counter = Counter()
            if isin:
                for x in prov:
                    if x.get("isinCode") != isin or x.get("label") not in _TIPOS or not x.get("lastDatePrior"):
                        continue
                    try:
                        agora[(_data(x["lastDatePrior"]), round(_num(x["rate"]), 8), _TIPOS[x["label"]],
                               _data(x["paymentDate"]) if x.get("paymentDate") else "",
                               _data(x["approvedOn"]) if x.get("approvedOn") else "")] += 1
                    except ValueError:
                        continue
            itens = antes | agora
            if not itens:
                continue
            acoes[tk] = {"isin": isin or velho.get("isin"),
                         "desde": min([velho.get("desde", "9999")] + [i[0] for i in itens]),
                         "itens": sorted(list(i) for i, n in itens.items() for _ in range(n))}
        time.sleep(0.3)
    print(f"B3: proventos de {sum(1 for t in tickers if t in acoes)} de {len(tickers)} tickers"
          + (f"; falhas: {', '.join(falhas)}" if falhas else ""))
    return {"fonte": "B3 · proventos em dinheiro (data com e valor bruto por ação)",
            "atualizado": date.today().isoformat(), "acoes": acoes}


# ---------------- Consenso de analistas (Yahoo Finance) ----------------
def _consenso_um(ticker: str) -> dict | None:
    import yfinance as yf
    t = yf.Ticker(f"{ticker}.SA")
    try:
        info = t.info or {}
    except Exception:
        return None
    n = info.get("numberOfAnalystOpinions")
    if not n or not info.get("targetMeanPrice"):
        return None
    out = {"n_analistas": int(n), "recomendacao": info.get("recommendationKey"),
           "nota_media": info.get("recommendationMean")}
    for k, c in (("alvo_maior", "targetHighPrice"), ("alvo_medio", "targetMeanPrice"),
                 ("alvo_mediano", "targetMedianPrice"), ("alvo_menor", "targetLowPrice")):
        v = info.get(c)
        out[k] = round(float(v), 2) if v else None
    try:
        r = t.recommendations
        if r is not None and len(r):
            r = r.set_index("period")
            col = ["strongBuy", "buy", "hold", "sell", "strongSell"]
            out["indicacoes"] = {p: [int(r.loc[p, c]) for c in col] for p in r.index if p in ("0m", "-1m", "-2m", "-3m")}
    except Exception:
        pass
    return out


def consenso(tickers: list[str], anterior: dict) -> dict:
    acoes = dict(anterior.get("acoes") or {})
    novos = 0
    for tk in tickers:
        try:
            c = _consenso_um(tk)
        except Exception:
            c = None
        if c:
            acoes[tk] = c
            novos += 1
        time.sleep(0.4)
    print(f"Consenso: {novos} de {len(tickers)} tickers com analistas")
    return {"fonte": "Yahoo Finance · consenso de analistas", "atualizado": date.today().isoformat(),
            "acoes": acoes}, novos


CATEGORIAS_DOC = {"Fato Relevante", "Comunicado ao Mercado", "Aviso aos Acionistas", "Dados Econômico-Financeiros",
                  "Informações de Companhias em Recuperação Judicial ou Extrajudicial"}
DIAS_DOC = 200


def documentos(tickers: list[str]) -> dict:
    """Fatos relevantes, comunicados, avisos e resultados entregues à CVM (IPE) nos últimos DIAS_DOC dias."""
    from html import unescape
    mapa = mapa_tickers(tickers)
    por_cnpj: dict[str, list[str]] = {}
    for tk, cnpj in mapa.items():
        por_cnpj.setdefault(cnpj, []).append(tk)
    corte = (date.today() - pd.Timedelta(days=DIAS_DOC)).isoformat()
    frames = []
    for y in sorted({date.today().year - 1, date.today().year}):
        raw = _baixar(f"{CVM}/IPE/DADOS/ipe_cia_aberta_{y}.zip", recente=True)
        if not raw:
            continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        nome = f"ipe_cia_aberta_{y}.csv"
        if nome in z.namelist():
            frames.append(pd.read_csv(z.open(nome), sep=";", encoding="latin1", dtype=str))
    if not frames:
        return {}
    df = pd.concat(frames, ignore_index=True)
    df = df[df["CNPJ_Companhia"].isin(por_cnpj) & df["Categoria"].isin(CATEGORIAS_DOC)
            & (df["Data_Entrega"] >= corte)].copy()
    df["Versao"] = pd.to_numeric(df["Versao"], errors="coerce").fillna(1)
    df = df.sort_values("Versao").drop_duplicates("Protocolo_Entrega", keep="last")
    df = df.sort_values("Data_Entrega", ascending=False)
    acoes: dict[str, list] = {}
    for cnpj, g in df.groupby("CNPJ_Companhia"):
        itens = []
        for r in g.head(40).itertuples():
            limpa = lambda v: unescape(str(v)).strip() if isinstance(v, str) and v.strip() else ""
            itens.append([r.Data_Entrega, r.Categoria, limpa(r.Tipo), limpa(r.Assunto), r.Link_Download])
        for tk in por_cnpj[cnpj]:
            acoes[tk] = itens
    print(f"CVM documentos: {len(acoes)} ações, {len(df)} documentos desde {corte}")
    return {"atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ultimo": df["Data_Entrega"].max()
            if len(df) else None, "acoes": acoes}


def _gravar(nome: str, dados: dict) -> None:
    PASTA.mkdir(exist_ok=True)
    (PASTA / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--so-b3", action="store_true")
    ap.add_argument("--so-cvm", action="store_true")
    ap.add_argument("--so-consenso", action="store_true")
    ap.add_argument("--so-documentos", action="store_true")
    args = ap.parse_args()
    tickers = list(a.TICKERS_PADRAO)
    if not (args.so_b3 or args.so_cvm or args.so_consenso or args.so_documentos):
        try:                                               # CDI diário (Banco Central), reserva para o app
            import rentabilidade as rb
            hoje_ = datetime.now(timezone.utc).date()
            cdi = rb.cdi_bcb(hoje_.replace(year=hoje_.year - 12), hoje_)
            if cdi is not None and len(cdi) > 2000:
                _gravar("cdi.json", {"atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                     "serie": [[d.date().isoformat(), round(float(v), 8)] for d, v in cdi.items()]})
        except Exception as e:
            print("CDI: não baixou", e, file=sys.stderr)
    if args.so_documentos or not (args.so_b3 or args.so_cvm or args.so_consenso):
        docs = documentos(tickers)
        if len(docs.get("acoes") or {}) >= len(tickers) // 2:
            _gravar("cvm_documentos.json", docs)
        else:
            print("CVM documentos: poucos dados, arquivo anterior mantido", file=sys.stderr)
            try:
                docs = json.loads((PASTA / "cvm_documentos.json").read_text(encoding="utf-8"))
            except Exception:
                docs = {}
        try:                                               # resumo de cada documento recente (texto do PDF)
            import queda as qd
            import resumos_cvm as rc
            arq = PASTA / "cvm_resumos.json"
            cache = json.loads(arq.read_text(encoding="utf-8")).get("resumos", {}) if arq.exists() else {}
            cache, novos = rc.atualizar(docs, cache, rotina=qd._rotina)
            _gravar("cvm_resumos.json", {"atualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                         "resumos": cache})
            print(f"CVM resumos: {novos} novos, {sum(1 for v in cache.values() if v)} com texto")
        except Exception as e:
            print("CVM resumos: não gerou", e, file=sys.stderr)
    if args.so_documentos:
        return
    if not (args.so_b3 or args.so_cvm):
        arq = PASTA / "consenso_analistas.json"
        anterior = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
        dados_c, novos = consenso(tickers, anterior)
        if novos >= len(tickers) // 3 or not anterior:     # não troca por um download bloqueado
            _gravar("consenso_analistas.json", dados_c)
        else:
            print("Consenso: poucos dados, arquivo anterior mantido", file=sys.stderr)
    if args.so_consenso:
        return
    if not args.so_cvm:
        arq = PASTA / "proventos_b3.json"
        anterior = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
        _gravar("proventos_b3.json", b3(tickers, anterior))
    if not args.so_b3:
        dados = cvm(tickers)
        if len(dados["acoes"]) >= len(tickers) // 2:     # não sobrescreve com um download quebrado
            _gravar("cvm_fundamentos.json", dados)
        else:
            print("CVM: poucos dados, arquivo anterior mantido", file=sys.stderr)
    print("Concluído em", datetime.now(timezone.utc).isoformat(timespec="seconds"))


if __name__ == "__main__":
    main()
