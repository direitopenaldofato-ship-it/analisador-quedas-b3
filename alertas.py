"""Alerta automático: avisa quando uma ação ENTRA (ou sai) da lista do "Sr. Mercado deprimido".

Roda no GitHub Actions (.github/workflows/alertas.yml), em dias úteis. A cada execução:
  1. baixa cotações e balanços e classifica as ações com os mesmos critérios do app (pipeline.py);
  2. compara a lista de hoje com a da execução anterior (alertas/estado.json);
  3. manda uma notificação ao iPhone pelo ntfy (https://ntfy.sh) para cada ação que entrou,
     e um resumo das que saíram;
  4. registra os eventos em alertas/historico.csv (o app mostra esse histórico).

Variáveis de ambiente:
  NTFY_TOPIC  tópico do ntfy em que o iPhone está inscrito (sem ele, só imprime as mensagens)
  APP_URL     endereço do app, aberto ao tocar na notificação
"""
from __future__ import annotations

import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import analise as a
import graham as g
import pipeline as pl

PASTA = Path(__file__).parent / "alertas"
ESTADO = PASTA / "estado.json"
HISTORICO = PASTA / "historico.csv"
BRT = timezone(timedelta(hours=-3))
CAMPOS = ["data", "ticker", "evento", "selo", "preco", "da_max_52s", "margem_graham", "preco_teto_bazin",
          "margem_bazin", "dy_3a"]


def notificar(titulo: str, mensagem: str, tags: list[str], prioridade: int = 3) -> None:
    topico = os.environ.get("NTFY_TOPIC", "").strip()
    print(f"\n[{titulo}]\n{mensagem}")
    if not topico:
        return
    corpo = {"topic": topico, "title": titulo, "message": mensagem, "tags": tags, "priority": prioridade}
    if os.environ.get("APP_URL"):
        corpo["click"] = os.environ["APP_URL"]
    req = urllib.request.Request("https://ntfy.sh", data=json.dumps(corpo).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        print("ntfy:", r.status)


def fmt(v, padrao: str, pre: str = "", suf: str = "") -> str:
    try:
        if v != v:          # NaN
            return "—"
        return f"{pre}{v:{padrao}}{suf}".replace(".", ",")
    except (TypeError, ValueError):
        return "—"


def linha(r) -> dict:
    return {"ticker": r["Ticker"], "selo": r["Selo"], "preco": round(float(r["Preço (R$)"]), 2),
            "da_max_52s": round(float(r["Da máx. 52s %"]), 1),
            "margem_graham": None if r["Margem de Graham %"] != r["Margem de Graham %"] else round(float(r["Margem de Graham %"]), 1),
            "preco_teto_bazin": None if r["Preço teto Bazin (R$)"] != r["Preço teto Bazin (R$)"] else round(float(r["Preço teto Bazin (R$)"]), 2),
            "margem_bazin": None if r["Margem Bazin %"] != r["Margem Bazin %"] else round(float(r["Margem Bazin %"]), 1),
            "dy_3a": None if r["DY médio 3a %"] != r["DY médio 3a %"] else round(float(r["DY médio 3a %"]), 1)}


def descrever(d: dict) -> str:
    partes = [f"{d['selo']}", f"R$ {fmt(d['preco'], '.2f')}", f"{fmt(d['da_max_52s'], '.0f')}% da máxima"]
    if d.get("margem_graham") is not None:
        partes.append(f"margem Graham {fmt(d['margem_graham'], '+.0f')}%")
    if d.get("preco_teto_bazin") is not None:
        partes.append(f"teto Bazin R$ {fmt(d['preco_teto_bazin'], '.2f')}")
    if d.get("dy_3a") is not None:
        partes.append(f"dividendos {fmt(d['dy_3a'], '.1f')}% a.a.")
    return " · ".join(partes)


UNIVERSO = "BESST"


def main() -> int:
    agora = datetime.now(BRT)
    # Só os 5 setores do BESST: Bancos, Energia elétrica, Saneamento, Seguros e Telecomunicações.
    tickers = list(dict.fromkeys(t for d in a.BESST.values() for t in d["tickers"]))
    dados = a.baixar(tickers, "5y")
    if len(dados) < 0.7 * len(tickers):
        print(f"Só {len(dados)} de {len(tickers)} ações baixadas: dados incompletos, nada foi alterado.")
        return 1
    tab = a.tabela(dados)
    fund = g.baixar_fundamentos(sorted(dados))
    tab, _, _ = pl.combinar(tab, dados, fund)
    dep = pl.deprimidas(tab)
    hoje = {r["Ticker"]: linha(r) for _, r in dep.iterrows()}

    PASTA.mkdir(exist_ok=True)
    anterior = json.loads(ESTADO.read_text("utf-8")) if ESTADO.exists() else None
    if anterior is not None and anterior.get("universo") != UNIVERSO:
        anterior = None  # o universo vigiado mudou: recomeça a lista sem avisar saídas falsas
    eventos = []

    if anterior is None:
        notificar("Alertas do Sr. Mercado ativados (setores do BESST)",
                  f"{len(hoje)} ações do BESST na lista hoje: {', '.join(hoje) or 'nenhuma'}. "
                  "Você será avisado quando uma nova ação entrar.", ["bell"])
        eventos = [{"evento": "na lista (início)", **d} for d in hoje.values()]
    else:
        antes = set(anterior.get("lista", {}))
        # Ações que não puderam ser baixadas hoje não contam como "saíram".
        entrou = [t for t in hoje if t not in antes]
        saiu = [t for t in antes if t not in hoje and t in dados]
        for t in entrou:
            d = hoje[t]
            notificar(f"{t} entrou na lista do Sr. Mercado deprimido", descrever(d),
                      ["chart_with_downwards_trend", "moneybag"], 4)
            eventos.append({"evento": "entrou", **d})
        if saiu:
            notificar("Saíram da lista do Sr. Mercado", ", ".join(saiu) +
                      ". Subiram, perderam a margem ou deixaram de passar nos critérios.", ["outbox_tray"], 2)
            for t in saiu:
                eventos.append({"evento": "saiu", **anterior["lista"][t]})
        if not entrou and not saiu:
            print(f"Sem mudanças. {len(hoje)} ações na lista: {', '.join(hoje)}")

    ESTADO.write_text(json.dumps({"atualizado": agora.isoformat(timespec="minutes"), "universo": UNIVERSO, "lista": hoje},
                                 ensure_ascii=False, indent=1), "utf-8")
    if eventos:
        novo = not HISTORICO.exists()
        with HISTORICO.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CAMPOS)
            if novo:
                w.writeheader()
            for e in eventos:
                w.writerow({"data": agora.isoformat(timespec="minutes"), **{k: e.get(k) for k in CAMPOS if k != "data"}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
