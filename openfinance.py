"""Carteira pelo Open Finance, com a API pessoal do Meu Pluggy (Pluggy Passport).

Como funciona (sem nenhuma senha passar pelo app):
1. Em https://meu.pluggy.ai você conecta a sua corretora ou banco pelo Open Finance: a autorização é feita no app da
   própria instituição.
2. Em "Acesso à API" o Meu Pluggy dá um Client ID, um Client Secret e o itemId de cada conexão.
3. Esses dados ficam nos Secrets do Streamlit (nunca no código). O app troca o Client ID e o Secret por uma chave de
   2 horas (POST /auth) e lê as posições (GET /investments) e as operações (GET /investments/{id}/transactions).

A Pluggy sincroniza as conexões sozinha uma vez por dia. Uso pessoal pelo Meu Pluggy é do plano gratuito.
"""
from __future__ import annotations

import hashlib
from collections import Counter
from datetime import date

import carteira as ct

API = "https://api.pluggy.ai"
TIPOS_ACAO = {("EQUITY", "STOCK"), ("EQUITY", None), ("EQUITY", "BDR")}
NOMES_TIPO = {"REAL_ESTATE_FUND": "fundos imobiliários", "ETF": "ETFs", "FIXED_INCOME": "renda fixa",
              "MUTUAL_FUND": "fundos", "SECURITY": "previdência", "COE": "COE", "DERIVATIVES": "derivativos",
              "OPTION": "opções", "TREASURY": "Tesouro Direto"}


SINGULAR = {"fundos imobiliários": "fundo imobiliário", "ETFs": "ETF", "fundos": "fundo", "opções": "opção",
            "derivativos": "derivativo"}


def qtd(n: float, um: str = "ação", varios: str = "ações") -> str:
    """'1 ação', '7 ações'."""
    return f"{ct._br(n, 0)} {um if round(n, 4) == 1 else varios}"


def tipos_texto(c: dict) -> str:
    """{'fundos imobiliários': 1, 'Tesouro Direto': 3} -> '3 Tesouro Direto, 1 fundo imobiliário'."""
    return ", ".join(f"{n} {SINGULAR.get(k, k) if n == 1 else k}" for k, n in sorted(c.items(), key=lambda x: -x[1]))


class ErroOF(Exception):
    """Erro da Pluggy com uma frase que pode ir para a tela."""


def _req(metodo: str, url: str, sessao=None, **kw):
    import requests
    s = sessao or requests
    try:
        r = s.request(metodo, url, timeout=kw.pop("timeout", 30), **kw)
    except Exception as e:                                   # rede fora do ar, DNS, tempo esgotado
        raise ErroOF(f"não foi possível falar com a Pluggy ({type(e).__name__})") from e
    if r.status_code in (401, 403):
        raise ErroOF("a Pluggy recusou as credenciais: confira o Client ID e o Client Secret nos Secrets "
                     "(o Client Secret vence em 180 dias)")
    if r.status_code == 404:
        raise ErroOF("a Pluggy não encontrou esta conexão: confira o itemId nos Secrets")
    if r.status_code >= 400:
        try:
            msg = r.json().get("message") or r.text[:120]
        except Exception:
            msg = r.text[:120]
        raise ErroOF(f"a Pluggy respondeu {r.status_code}: {msg}")
    try:
        return r.json()
    except Exception as e:
        raise ErroOF("resposta inesperada da Pluggy") from e


def chave(client_id: str, client_secret: str, api: str = API, sessao=None) -> str:
    """API key de 2 horas (POST /auth)."""
    d = _req("POST", f"{api}/auth", sessao, json={"clientId": client_id, "clientSecret": client_secret})
    k = d.get("apiKey") if isinstance(d, dict) else None
    if not k:
        raise ErroOF("a Pluggy não devolveu a chave de acesso")
    return k


def _lista(path: str, key: str, params: dict, api: str = API, sessao=None, max_paginas: int = 30) -> list[dict]:
    """GET paginado: aceita {"results", "totalPages"} ou uma lista simples."""
    out, pagina = [], 1
    while pagina <= max_paginas:
        d = _req("GET", f"{api}{path}", sessao, headers={"X-API-KEY": key},
                 params={**params, "page": pagina, "pageSize": 500})
        if isinstance(d, list):
            return out + d
        out += d.get("results") or []
        if pagina >= int(d.get("totalPages") or 1):
            break
        pagina += 1
    return out


def item(key: str, item_id: str, api: str = API, sessao=None) -> dict:
    return _req("GET", f"{api}/items/{item_id}", sessao, headers={"X-API-KEY": key})


def atualizar_item(key: str, item_id: str, api: str = API, sessao=None) -> dict:
    """Pede à Pluggy uma sincronização agora (PATCH /items/{id})."""
    return _req("PATCH", f"{api}/items/{item_id}", sessao, headers={"X-API-KEY": key}, json={})


def investimentos(key: str, item_id: str, api: str = API, sessao=None) -> list[dict]:
    return _lista("/investments", key, {"itemId": item_id}, api, sessao)


def transacoes(key: str, inv_id: str, api: str = API, sessao=None) -> list[dict]:
    return _lista(f"/investments/{inv_id}/transactions", key, {}, api, sessao)


def ticker_de(inv: dict) -> str | None:
    """Ticker da posição (o campo code); tira o F do mercado fracionário."""
    t = ct.normalizar(str(inv.get("code") or ""))
    if len(t) in (6, 7) and t.endswith("F") and ct.ticker_valido(t[:-1]):
        t = t[:-1]
    return t if ct.ticker_valido(t) else None


def eh_acao(inv: dict) -> bool:
    return (inv.get("type"), inv.get("subtype")) in TIPOS_ACAO


def _num(v) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x else None


def _dia(v) -> str | None:
    return ct.data_iso(str(v)[:10]) if v else None


def custo_por_operacoes(trans: list[dict]) -> dict:
    """Preço médio e data média (pesada pelo valor) das compras que ainda estão na posição.

    Mesma regra do importador da B3: as vendas tiram ações pelo preço médio. Devolve {"q", "pm", "d", "ult_compra"}.
    """
    q = custo = 0.0
    d = None
    ult = None
    for x in sorted(trans or [], key=lambda x: str(x.get("tradeDate") or x.get("date") or "")):
        tipo = (x.get("type") or "").upper()
        qx = _num(x.get("quantity")) or 0.0
        if qx <= 0:
            continue
        dia = _dia(x.get("tradeDate") or x.get("date"))
        if tipo == "BUY":
            px = _num(x.get("value"))
            if px is None and _num(x.get("amount")):
                px = _num(x.get("amount")) / qx
            px = px or 0.0
            d = ct.data_media(d, custo, dia, qx * px) if d and custo > 0 else (dia or d)
            q += qx
            custo += qx * px
            ult = {"q": qx, "px": px, "d": dia}
        elif tipo == "SELL" and q > 0:
            pm = custo / q
            q = max(0.0, q - qx)
            custo = pm * q
    return {"q": q, "pm": custo / q if q > 0 else None, "d": d, "ult_compra": ult}


def posicao(inv: dict, trans: list[dict]) -> dict:
    """Posição de uma ação: quantidade da Pluggy e o melhor preço médio disponível.

    fonte do preço médio: "operações" (as compras explicam toda a posição), "valor aplicado" (amountOriginal) ou
    "preço de hoje" (sem histórico; o app avisa para conferir).
    """
    q = _num(inv.get("quantity")) or 0.0
    c = custo_por_operacoes(trans)
    out = {"t": ticker_de(inv), "q": q, "d": c["d"], "ult_compra": c["ult_compra"],
           "valor": _num(inv.get("value")) or ((_num(inv.get("amount")) or 0) / q if q > 0 else None)}
    if q > 0 and c["pm"] and abs(c["q"] - q) <= max(0.5, q * 0.005):
        out.update(pm=c["pm"], fonte="operações")
    elif q > 0 and (_num(inv.get("amountOriginal")) or 0) > 0:
        out.update(pm=_num(inv["amountOriginal"]) / q, fonte="valor aplicado")
    else:                                       # sem histórico: preço de hoje (value, ou amount ÷ quantidade)
        px = _num(inv.get("value"))
        if not px and q > 0:
            px = (_num(inv.get("amount")) or _num(inv.get("balance")) or 0) / q or None
        out.update(pm=px, fonte="preço de hoje")
    if (inv.get("status") or "").upper() == "TOTAL_WITHDRAWAL":
        out["q"] = 0.0
    return out


def juntar_posicoes(lista: list[dict]) -> dict[str, dict]:
    """A mesma ação em duas corretoras vira uma posição (quantidade somada, preço e data médios)."""
    out: dict[str, dict] = {}
    for p in lista:
        t = p.get("t")
        if not t:
            continue
        if t not in out:
            out[t] = dict(p)
            continue
        a = out[t]
        v1, v2 = a["q"] * (a.get("pm") or 0), p["q"] * (p.get("pm") or 0)
        q = a["q"] + p["q"]
        a["d"] = ct.data_media(a.get("d"), v1, p.get("d"), v2)
        a["pm"] = (v1 + v2) / q if q > 0 else a.get("pm")
        a["q"] = q
        if p.get("fonte") != "operações":
            a["fonte"] = p.get("fonte")
    return out


def ignorados(invs: list[dict]) -> Counter:
    """O que veio da corretora e não entra na carteira de ações (FIIs, renda fixa, fundos...)."""
    c = Counter()
    for i in invs:
        if eh_acao(i) or (i.get("status") or "").upper() == "TOTAL_WITHDRAWAL":
            continue
        c[tipo_de(i)] += 1
    return c


def tipo_de(inv: dict) -> str:
    return NOMES_TIPO.get(inv.get("subtype") or "", NOMES_TIPO.get(inv.get("type") or "", "outros"))


def _q(v: float) -> float:
    return round(float(v), 4)


def reconciliar(cart: list[dict], of_pos: dict[str, dict]) -> tuple[list[dict], list[str]]:
    """Aplica as posições do Open Finance na carteira do app. Devolve (carteira nova, frases das mudanças).

    - Ação que a corretora informa: a quantidade passa a ser a da corretora. Se aumentou, as ações novas entram
      pelo preço da última compra (ou pelo preço médio da corretora); se diminuiu, o preço médio não muda (venda).
    - Ação zerada na corretora sai da carteira.
    - Ação que só existe no app (cadastrada à mão, outra corretora não conectada) fica como está.
    """
    novo, mud = [], []
    vistos = set()
    def un(tk, n):
        return qtd(n, "cota", "cotas") if of_pos.get(tk, {}).get("cotas") else qtd(n)

    for c in cart:
        t = c["t"]
        p = of_pos.get(t)
        if p is None:
            novo.append(c)
            continue
        vistos.add(t)
        q_of, q_ap = _q(p["q"]), _q(c["q"])
        if q_of <= 0:
            mud.append(f"{t}: vendeu tudo ({un(t, q_ap)}), saiu da carteira")
            continue
        if q_of == q_ap:
            novo.append(c)
            continue
        if q_of > q_ap:
            extra = q_of - q_ap
            uc = p.get("ult_compra") or {}
            px = uc.get("px") or p.get("pm") or c["pm"]
            d_ = uc.get("d") or date.today().isoformat()
            pm = (q_ap * c["pm"] + extra * px) / q_of
            d = ct.data_media(c.get("d"), q_ap * c["pm"], d_, extra * px) if c.get("d") else c.get("d")
            novo.append({**c, "q": q_of, "pm": round(pm, 4), **({"d": d} if d else {})})
            mud.append(f"{t}: comprou {un(t, extra)} (agora {ct._br(q_of, 0)})")
        else:
            novo.append({**c, "q": q_of})
            mud.append(f"{t}: vendeu {un(t, q_ap - q_of)} (agora {ct._br(q_of, 0)})")
    for t, p in of_pos.items():
        if t in vistos or _q(p["q"]) <= 0 or not p.get("pm"):
            continue
        novo.append({"t": t, "q": _q(p["q"]), "pm": round(p["pm"], 4), **({"d": p["d"]} if p.get("d") else {})})
        mud.append(f"{t}: entrou {qtd(p['q'])}"
                   + ("" if p.get("fonte") == "operações" else
                      f" (preço médio pelo {p.get('fonte')}: confira)"))
    return novo, mud


def token_aparelho(pin: str, client_id: str) -> str:
    """O que fica no cookie do aparelho autorizado: um resumo do PIN, nunca o PIN nem as credenciais."""
    return hashlib.sha256(f"qb3-of|{client_id}|{pin}".encode()).hexdigest()[:40]


def buscar(client_id: str, client_secret: str, item_ids: list[str], api: str = API) -> dict:
    """Tudo o que o app precisa numa ida: posições de ações juntas, o que ficou de fora e o estado de cada conexão."""
    import requests
    s = requests.Session()
    key = chave(client_id, client_secret, api, s)
    conexoes, todas, outros, fora = [], [], [], Counter()
    for iid in item_ids:
        it = item(key, iid, api, s)
        invs = investimentos(key, iid, api, s)
        acoes = [i for i in invs if eh_acao(i)]
        for inv in acoes:
            try:
                tr = transacoes(key, inv["id"], api, s) if inv.get("id") else []
            except ErroOF:
                tr = inv.get("transactions") or []
            todas.append(posicao(inv, tr))
        fora += ignorados(invs)
        for inv in invs:                    # FIIs, ETFs e BDRs com código: atualizados só se já estão na carteira
            if not eh_acao(inv) and ticker_de(inv) and inv.get("type") in ("EQUITY", "ETF"):
                outros.append({**posicao(inv, []), "cotas": True, "tipo": tipo_de(inv)})
        conexoes.append({"id": iid, "nome": ((it.get("connector") or {}).get("name") or "Conexão"),
                         "status": it.get("status"), "execucao": it.get("executionStatus"),
                         "atualizado": it.get("lastUpdatedAt") or it.get("updatedAt"),
                         "consentimento_ate": it.get("consentExpiresAt"),
                         "erro": ((it.get("error") or {}).get("code")), "n_acoes": sum(1 for i in acoes if (_num(i.get("quantity")) or 0) > 0)})
    return {"pos": juntar_posicoes(todas), "outros": juntar_posicoes(outros), "fora": dict(fora),
            "conexoes": conexoes}
