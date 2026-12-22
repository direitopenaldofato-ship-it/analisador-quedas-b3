"""Lê os dados oficiais gravados em data/ por atualizar_dados.py (CVM e B3).

  * cvm(ticker): lucros anuais, receita e balanço das demonstrações entregues à CVM.
  * proventos(ticker): dividendos, JCP e rendimentos informados pela B3 (data com e valor por ação).
  * mesclar_proventos(base, ticker): troca, na janela que a B3 cobre, os proventos da outra fonte pelos da B3.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

PASTA = Path(__file__).parent / "data"
_cache: dict[str, tuple[float, dict]] = {}


def _ler(nome: str) -> dict:
    p = PASTA / nome
    try:
        m = p.stat().st_mtime
    except OSError:
        return {}
    if nome in _cache and _cache[nome][0] == m:
        return _cache[nome][1]
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    _cache[nome] = (m, d)
    return d


def versao() -> str:
    """Muda quando os arquivos são atualizados: entra na chave do cache do app."""
    return "|".join(str(_ler(n).get("atualizado", "")) for n in ("cvm_fundamentos.json", "proventos_b3.json"))


def atualizado(qual: str) -> str | None:
    return _ler({"cvm": "cvm_fundamentos.json", "b3": "proventos_b3.json"}[qual]).get("atualizado")


def cvm(ticker: str) -> dict:
    """Dados da CVM prontos para o app (só os que estão em dia). Valores em reais."""
    c = (_ler("cvm_fundamentos.json").get("acoes") or {}).get(ticker)
    if not c:
        return {}
    out: dict = {}
    hoje = date.today()
    lucros = sorted((int(a), float(v)) for a, v in (c.get("lucros") or {}).items())
    if lucros and lucros[-1][0] >= hoje.year - 2:           # empresa que parou de entregar fica de fora
        lucros = lucros[-10:]
        out["lucros"] = [v for _, v in lucros]
        out["anos_lucros"] = [a for a, _ in lucros]
    if c.get("receita") and c.get("receita_ano", 0) >= hoje.year - 2:
        out["receita"] = float(c["receita"])
    if c.get("trimestres"):
        out["trimestres"] = c["trimestres"]
    ref = c.get("balanco_ref")
    if ref and date.fromisoformat(ref) >= hoje - timedelta(days=550):
        out["balanco_ref"] = ref
        for k in ("ac", "pc", "dlp", "pt", "pl"):
            out[k] = float(c[k]) if c.get(k) is not None else float("nan")
    return out


def documentos(ticker: str) -> tuple[list[dict], str | None]:
    """Fatos relevantes, comunicados e avisos entregues à CVM, do mais novo para o mais antigo."""
    import resumos_cvm as rc
    d = _ler("cvm_documentos.json")
    res = _ler("cvm_resumos.json").get("resumos") or {}
    itens = (d.get("acoes") or {}).get(ticker) or []
    out = []
    for x in itens:
        p = rc.protocolo(x[4])
        out.append({"data": x[0], "categoria": x[1], "tipo": x[2], "assunto": x[3],
                    "link": rc.link_visualizar(x[4]),          # o link de download dá erro no iPhone
                    "resumo": res.get(p) or ""})
    return out, d.get("ultimo")


def consenso(ticker: str) -> dict:
    d = _ler("consenso_analistas.json")
    c = (d.get("acoes") or {}).get(ticker) or {}
    return dict(c, atualizado=d.get("atualizado")) if c else {}


def proventos(ticker: str) -> dict:
    return (_ler("proventos_b3.json").get("acoes") or {}).get(ticker) or {}


def mesclar_proventos(base: list[tuple[str, float]], ticker: str) -> tuple[list[tuple[str, float]], bool]:
    """base: [(data ISO, valor)] de outra fonte (Yahoo pela data ex, Investidor10 pela data com).

    Da data em que a B3 começa a cobrir até alguns dias antes da última atualização, valem só os
    proventos da B3. Antes disso fica a outra fonte (histórico longo). Depois, junta as duas,
    porque a B3 às vezes demora um ou dois dias para publicar um anúncio novo."""
    p = proventos(ticker)
    itens = [(i[0], float(i[1])) for i in p.get("itens", []) if i[0] <= date.today().isoformat()]
    if not itens:
        return base, False
    desde = p.get("desde") or min(d for d, _ in itens)
    fim = (date.fromisoformat(atualizado("b3") or date.today().isoformat()) - timedelta(days=3)).isoformat()
    antes = [(d, v) for d, v in base if d < desde]
    janela = [(d, v) for d, v in itens if d <= fim]
    depois_b3 = [(d, v) for d, v in itens if d > fim]
    depois_base = [(d, v) for d, v in base if d > fim]
    datas_base = {d for d, _ in depois_base}
    depois = depois_base + [(d, v) for d, v in depois_b3
                            if not any(abs((date.fromisoformat(d) - date.fromisoformat(x)).days) <= 3 for x in datas_base)]
    return sorted(antes + janela + depois), True
