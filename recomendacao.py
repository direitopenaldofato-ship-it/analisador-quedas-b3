"""Quadro de recomendação e preço-alvo, no formato dos aplicativos de corretora.

Dois blocos:
  * Nossa recomendação: a do próprio app, tirada dos critérios de Graham e Bazin (parecer.py).
    Preço justo = média dos valores justos disponíveis (nº de Graham e preço teto de Bazin).
  * Estimativa de mercado: consenso dos analistas que cobrem a ação, compilado pelo Yahoo Finance
    (arquivo data/consenso_analistas.json, atualizado todo dia pelo GitHub Actions).
"""
from __future__ import annotations

import math


def _ok(v) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(v)) and v > 0


# título do parecer -> (recomendação, complemento, cor)
_REC = [
    ("Compra pelos dois livros", "Comprar", "aprovada por Graham e Bazin", "verde"),
    ("Compra pela ótica", "Comprar", None, "verde"),
    ("Boa empresa, mas cara", "Aguardar", "esperar preço melhor", "amarelo"),
    ("Bazin venderia", "Vender", "yield abaixo do mínimo", "vermelho"),
    ("Evitar", "Evitar", "especulação, sem lucro", "vermelho"),
    ("Barata, mas reprovada", "Neutra", "barata, mas reprovada", "amarelo"),
    ("Fora dos critérios", "Neutra", "fora dos critérios", "cinza"),
    ("Dados inconsistentes", "Sem recomendação", "dados inconsistentes", "cinza"),
]

_CHAVE = {"strong_buy": ("Compra forte", "verde"), "buy": ("Comprar", "verde"), "hold": ("Manter", "amarelo"),
          "underperform": ("Abaixo da média", "vermelho"), "sell": ("Vender", "vermelho"),
          "strong_sell": ("Venda forte", "vermelho")}


def nossa(pr: dict, av: dict, bv: dict, preco: float) -> dict:
    rec, comp, cor = "Neutra", None, "cinza"
    for prefixo, r, c, k in _REC:
        if pr["titulo"].startswith(prefixo):
            rec, comp, cor = r, c, k
            if prefixo == "Compra pela ótica":
                comp = pr["titulo"].replace("Compra pela ótica de ", "aprovada por ")
            break
    valores = []
    ng, teto = av.get("Nº de Graham (R$)"), bv.get("Preço teto Bazin (R$)")
    if _ok(ng):
        valores.append(("nº de Graham", float(ng)))
    if _ok(teto):
        valores.append(("preço teto de Bazin", float(teto)))
    # Preço-alvo: o limite de compra do parecer (só livros que aprovam a ação); se nenhum aprova,
    # a média dos valores justos disponíveis, apenas como referência.
    if pr.get("comprar_ate"):
        origem, alvo = pr["comprar_ate"][0], float(pr["comprar_ate"][1])
    elif valores:
        alvo = sum(v for _, v in valores) / len(valores)
        origem = valores[0][0] if len(valores) == 1 else "média de Graham e Bazin"
    else:
        origem, alvo = None, None
    return {"recomendacao": rec, "complemento": comp, "cor": cor, "alvo": alvo, "origem": origem, "valores": valores,
            "potencial": (alvo / preco - 1) * 100 if alvo else None,
            "aprovada": bool(pr.get("comprar_ate"))}


def mercado(c: dict, preco: float) -> dict | None:
    if not c or not _ok(c.get("alvo_medio")):
        return None
    rec, cor = _CHAVE.get(c.get("recomendacao") or "", ("—", "cinza"))
    ind = c.get("indicacoes") or {}
    atual = ind.get("0m")
    dist = None
    if atual and sum(atual):
        tot = sum(atual)
        dist = {"Comprar": (atual[0] + atual[1]) / tot * 100, "Manter": atual[2] / tot * 100,
                "Vender": (atual[3] + atual[4]) / tot * 100, "total": tot}
    antes = None
    if ind.get("-3m") and sum(ind["-3m"]):
        a = ind["-3m"]
        antes = (a[0] + a[1]) / sum(a) * 100
    alvos = {k: c.get(f"alvo_{k}") for k in ("maior", "medio", "menor")}
    return {"recomendacao": rec, "cor": cor, "n": c.get("n_analistas"), "alvos": alvos,
            "potenciais": {k: (v / preco - 1) * 100 if _ok(v) else None for k, v in alvos.items()},
            "dist": dist, "comprar_3m": antes, "atualizado": c.get("atualizado")}


def comparacao(n: dict, m: dict | None, preco: float) -> str:
    if not m:
        return ""
    pm = m["potenciais"]["medio"]
    partes = [f"Os analistas esperam {'alta' if pm >= 0 else 'queda'} de {abs(pm):.0f}% até o preço-alvo médio"]
    if n["alvo"]:
        po = n["potencial"]
        partes.append(f"pelos livros, o preço-alvo fica {abs(po):.0f}% {'acima' if po >= 0 else 'abaixo'} do preço atual")
        mesmo = (pm >= 0) == (po >= 0)
        partes.append("as duas leituras apontam na mesma direção" if mesmo else
                      "as duas leituras discordam: vale entender por quê antes de decidir")
    txt = "; ".join(partes) + "."
    txt = txt[0].upper() + txt[1:]
    return (txt + " Graham lembra que previsões de preço costumam errar e que o investidor deve se apoiar no "
            "valor que a empresa já entrega hoje, com margem de segurança, e não no que se espera dela.")
