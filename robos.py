"""Situação dos robôs do GitHub Actions: o app mostra no quadro "Robôs" e o vigia avisa no iPhone.

Só usa a biblioteca padrão. O vigia roda dentro de .github/workflows/acordar.yml:
    python robos.py vigiar   confere os robôs e avisa pelo ntfy (no máximo um aviso por dia para cada problema)
    python robos.py testar   manda um aviso de teste
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import feriados as fer

BRT = timezone(timedelta(hours=-3))
REPO = "direitopenaldofato-ship-it/analisador-quedas-b3"
AQUI = Path(__file__).parent
VIGIA = AQUI / "alertas" / "vigia.json"
NOMES = {"alertas": "Alertas do Sr. Mercado", "dados": "Dados oficiais (CVM e B3)",
         "acordar": "Manter o app acordado"}
FALHAS = {"failure", "timed_out", "startup_failure"}
MAX_ACORDAR = timedelta(hours=11)        # o Streamlit dorme com 12 horas sem visitas


def _hora(v) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=BRT)).astimezone(BRT)


def _em(dia: date, h: int, m: int = 0) -> datetime:
    return datetime.combine(dia, time(h, m), BRT)


def alertas_desde(agora: datetime) -> datetime:
    """A última verificação dos alertas tem de ser posterior a esta hora, já com folga para o atraso do GitHub:
    a do pregão (11h) é cobrada às 19h; a do fechamento (18h15), às 10h do dia seguinte. Só dias de pregão
    (sem fins de semana, feriados da B3 nem as vésperas de Natal e Ano-Novo)."""
    dia = agora.date()
    while True:
        if fer.eh_pregao(dia):
            if agora >= _em(dia + timedelta(days=1), 10):
                return _em(dia, 18, 15)
            if agora >= _em(dia, 19):
                return _em(dia, 11)
        dia -= timedelta(days=1)


def dados_desde(agora: datetime) -> date:
    """Os dados oficiais do dia são cobrados às 15h."""
    return agora.date() if agora.hour >= 15 else agora.date() - timedelta(days=1)


def execucoes(token: str = "") -> list[dict] | None:
    """Últimas execuções concluídas (None se o GitHub não responder)."""
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/runs?status=completed&per_page=60",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "robos"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))["workflow_runs"]
    except (OSError, ValueError, KeyError):
        return None


def situacao(agora: datetime, alertas_em, dados_em, runs: list[dict] | None) -> list[dict]:
    """[{id, nome, estado: "ok" | "atrasado" | "falhou" | "sem", ultima, texto}], um por robô."""
    agora = agora.astimezone(BRT)
    ultima_run: dict[str, dict] = {}
    ultimo_ok: dict[str, datetime] = {}
    for r in sorted(runs or [], key=lambda r: r.get("created_at") or "", reverse=True):
        rid = Path(r.get("path") or "").stem
        if r.get("conclusion") in FALHAS | {"success"}:
            ultima_run.setdefault(rid, r)
        if r.get("conclusion") == "success" and _hora(r.get("updated_at")):
            ultimo_ok.setdefault(rid, _hora(r["updated_at"]))
    a = _hora(alertas_em) if alertas_em else None
    d = str(dados_em or "")[:10]
    ac = ultimo_ok.get("acordar")
    fmt = lambda h: f"{h:%d/%m} às {h:%H:%M}" if h else "—"
    linhas = [
        ("alertas", fmt(a), None if a is None else a >= alertas_desde(agora)),
        ("dados", f"{d[8:10]}/{d[5:7]}" if d else "—", None if not d else d >= dados_desde(agora).isoformat()),
        ("acordar", fmt(ac), (None if runs is None else False) if ac is None else agora - ac <= MAX_ACORDAR),
    ]
    saida = []
    for rid, ultima, em_dia in linhas:
        estado = "sem" if em_dia is None else "ok" if em_dia else "atrasado"
        if (ultima_run.get(rid) or {}).get("conclusion") in FALHAS:
            estado = "falhou"
        saida.append({"id": rid, "nome": NOMES[rid], "estado": estado, "ultima": ultima,
                      "texto": {"ok": "em dia", "atrasado": "atrasado", "falhou": "falhou na última execução",
                                "sem": "sem informação"}[estado]})
    return saida


# ---------------- Vigia (GitHub Actions) ----------------
def notificar(titulo: str, mensagem: str) -> None:
    print(f"[{titulo}] {mensagem}")
    topico = os.environ.get("NTFY_TOPIC", "").strip()
    if not topico:
        return
    corpo = {"topic": topico, "title": titulo, "message": mensagem, "tags": ["robot", "warning"], "priority": 4,
             "click": f"https://github.com/{REPO}/actions"}
    req = urllib.request.Request("https://ntfy.sh", data=json.dumps(corpo).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        print("ntfy:", r.status)


def _json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def problemas(sit: list[dict], abriu: str) -> dict[str, str]:
    """{robô: mensagem}. O "acordar" é julgado por esta própria execução (abriu = resultado do passo)."""
    out = {}
    for s in sit:
        if s["id"] == "acordar":
            continue
        if s["estado"] == "falhou":
            out[s["id"]] = f"Falhou na última execução. Último resultado bom: {s['ultima']}."
        elif s["estado"] in ("atrasado", "sem"):
            out[s["id"]] = f"Não rodou quando devia. Último resultado: {s['ultima']}."
    if abriu == "failure":
        out["acordar"] = "O app não abriu. Ele pode estar fora do ar."
    return out


def vigiar() -> None:
    agora = datetime.now(BRT)
    sit = situacao(agora, _json(AQUI / "alertas" / "estado.json").get("atualizado"),
                   _json(AQUI / "data" / "proventos_b3.json").get("atualizado"),
                   execucoes(os.environ.get("GH_TOKEN", "")))
    for s in sit:
        print(f"{s['nome']}: {s['texto']} ({s['ultima']})")
    avisos, hoje = _json(VIGIA).get("avisos", {}), agora.date().isoformat()
    for rid, msg in problemas(sit, os.environ.get("ABRIU", "")).items():
        if avisos.get(rid) == hoje:
            print(f"{rid}: já avisado hoje")
            continue
        notificar(f"Robô com problema: {NOMES[rid]}", msg)
        avisos[rid] = hoje
        VIGIA.write_text(json.dumps({"avisos": avisos}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["testar"]:
        notificar("Teste do vigia dos robôs", "Tudo certo: é por aqui que você será avisado se um robô parar ou falhar.")
    elif sys.argv[1:] == ["vigiar"]:
        vigiar()
    else:
        sys.exit(__doc__)
