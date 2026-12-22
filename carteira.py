"""Minha carteira: posições do usuário, leitura dos livros sobre cada uma e sugestão de aporte.

A carteira fica no localStorage do próprio navegador ("BBAS3:100:14.53|ITSA4:200:9.8") e num CSV de backup.
"""
from __future__ import annotations

import io
import math
import re

import numpy as np
import pandas as pd

COOKIE = "qb3_carteira"


def normalizar(t: str) -> str:
    return str(t).strip().upper().replace(".SA", "")


def ticker_valido(t: str) -> bool:
    return bool(re.match(r"^[A-Z]{4}[0-9]{1,2}$", normalizar(t)))


def ler(txt: str | None) -> list[dict]:
    """Texto guardado no navegador -> lista de posições."""
    out = []
    for parte in (txt or "").split("|"):
        try:
            t, q, p = parte.split(":")
            t, q, p = normalizar(t), float(q), float(p)
            if ticker_valido(t) and q > 0 and p > 0:
                out.append({"t": t, "q": q, "pm": p})
        except ValueError:
            continue
    return out


def escrever(cart: list[dict]) -> str:
    return "|".join(f'{c["t"]}:{c["q"]:g}:{c["pm"]:.4f}'.rstrip("0").rstrip(".") for c in cart)


def juntar(cart: list[dict], t: str, q: float, pm: float) -> list[dict]:
    """Nova compra: soma a quantidade e recalcula o preço médio."""
    t = normalizar(t)
    novo = [dict(c) for c in cart]
    for c in novo:
        if c["t"] == t:
            tot = c["q"] + q
            c["pm"] = (c["q"] * c["pm"] + q * pm) / tot
            c["q"] = tot
            return novo
    return novo + [{"t": t, "q": q, "pm": pm}]


def _num(v) -> float:
    if isinstance(v, (int, float, np.number)):
        return float(v)
    s = str(v).strip().replace("R$", "").replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


def de_tabela(df: pd.DataFrame) -> list[dict]:
    """Tabela editada ou CSV carregado -> lista de posições (ignora linhas inválidas e junta repetidas)."""
    cols = {c.lower().strip(): c for c in df.columns}
    ct = next((cols[k] for k in cols if k.startswith("ticker") or k == "ação" or k == "acao"), None)
    cq = next((cols[k] for k in cols if k.startswith("quant")), None)
    cp = next((cols[k] for k in cols if "médio" in k or "medio" in k or k.startswith("preço") or k.startswith("preco")),
              None)
    if not (ct and cq and cp):
        raise ValueError("A tabela precisa das colunas Ticker, Quantidade e Preço médio.")
    cart: list[dict] = []
    for _, r in df.iterrows():
        try:
            t, q, p = normalizar(r[ct]), _num(r[cq]), _num(r[cp])
        except (ValueError, TypeError):
            continue
        if ticker_valido(t) and q > 0 and p > 0 and not (math.isnan(q) or math.isnan(p)):
            cart = juntar(cart, t, q, p)
    return cart


def de_csv(dados: bytes) -> list[dict]:
    txt = dados.decode("utf-8-sig", errors="ignore")
    sep = ";" if txt.count(";") >= txt.count(",") else ","
    return de_tabela(pd.read_csv(io.StringIO(txt), sep=sep, dtype=str))


def para_csv(cart: list[dict]) -> bytes:
    df = pd.DataFrame([{"Ticker": c["t"], "Quantidade": c["q"], "Preço médio (R$)": round(c["pm"], 4)} for c in cart])
    return df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")


def tabela_edicao(cart: list[dict]) -> pd.DataFrame:
    return pd.DataFrame({"Ticker": [c["t"] for c in cart], "Quantidade": [c["q"] for c in cart],
                         "Preço médio (R$)": [round(c["pm"], 2) for c in cart]})


# ---------------- leitura dos livros ----------------
ORDEM = {"Avaliar venda": 0, "Atenção": 1, "Pode comprar mais": 2, "Manter": 3, "Sem dados": 4}
COR = {"Avaliar venda": "#c23b3b", "Atenção": "#d07a00", "Pode comprar mais": "#1f8a4c", "Manter": "#3b6fd6",
       "Sem dados": "#8a8f98"}


def _br(v, d=2):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ler_livros(r: pd.Series, b: dict, lim: float, dy_min: float, resultado_pct: float) -> tuple[str, list, list]:
    """Veredito, motivos a favor e sinais contra, segundo Graham e Bazin."""
    preco = float(r["Preço (R$)"])
    bons, sinais = [], []          # sinais: (gravidade, texto) com gravidade "venda" ou "atencao"
    crit = {n.split(" ")[0]: v for n, v, _ in (b.get("_bazin") or [])}
    divs, ys, anos = b.get("_divs") or [], b.get("_ys") or [], b.get("_anos") or []

    if r.get("Aprovada Graham"):
        bons.append("Graham aprova: passa nos critérios de " + str(r.get("Classificação de Graham", "")).split(":")[0].lower())
    if r.get("Bazin aprovada"):
        bons.append(f"Bazin aprova: dividendos de pelo menos {dy_min:g}% nos últimos 3 anos")
    if pd.notna(lim) and preco <= lim:
        bons.append(f"Abaixo do preço máximo de compra (R$ {_br(lim)}): ainda está em promoção")

    if divs and all(d <= 0 for d in divs):
        sinais.append(("venda", "Não pagou dividendos nos últimos 3 anos: para Bazin, ação sem dividendo 'não existe'"))
    elif len(ys) >= 2 and all(pd.notna(y) and y < dy_min for y in ys[-2:]) and not r.get("Bazin aprovada"):
        sinais.append(("venda", f"Bazin: yield abaixo de {dy_min:g}% em {anos[-2]} ({_br(ys[-2], 1)}%) e "
                                f"{anos[-1]} ({_br(ys[-1], 1)}%), a regra de venda dele"))
    if crit.get("Empresa") is False:
        sinais.append(("venda", "A empresa teve prejuízo: dividendo sólido só sai de lucro"))
    if crit.get("Endividamento") is False:
        sinais.append(("atencao", "Dívida de longo prazo maior que o patrimônio: Bazin vende quando a empresa se "
                                  "endivida demais"))
    g = r.get("Nº de Graham (R$)")
    if pd.notna(g) and g > 0 and preco > 1.5 * g:
        sinais.append(("atencao", f"Preço {(preco / g - 1) * 100:.0f}% acima do nº de Graham (R$ {_br(g)}): "
                                  "a margem de segurança acabou"))

    if pd.notna(resultado_pct) and resultado_pct <= -15 and not any(s[0] == "venda" for s in sinais):
        bons.append(f"Caiu {abs(resultado_pct):.0f}% desde a compra, mas sem sinal de venda dos livros: "
                    "Graham e Bazin não vendem só porque o preço caiu")

    if any(s[0] == "venda" for s in sinais):
        v = "Avaliar venda"
    elif sinais:
        v = "Atenção"
    elif pd.notna(lim) and preco <= lim:
        v = "Pode comprar mais"
    else:
        v = "Manter"
        if not (r.get("Aprovada Graham") or r.get("Bazin aprovada")):
            bons.append("Hoje não passa nos critérios dos livros, mas também não há sinal de venda")
        elif pd.notna(lim):
            bons.append(f"Aprovada, mas acima do preço máximo de compra (R$ {_br(lim)}): segure e não aumente")
    return v, bons, [s[1] for s in sinais]


def posicoes(cart: list[dict], tab: pd.DataFrame, avb: dict, limite, notas: pd.DataFrame,
             dy_min: float) -> pd.DataFrame:
    t_ = tab.set_index("Ticker")
    linhas = []
    for c in cart:
        tk = c["t"]
        base = {"Ticker": tk, "Quantidade": c["q"], "Preço médio (R$)": c["pm"], "Custo (R$)": c["q"] * c["pm"]}
        if tk not in t_.index:
            linhas.append({**base, "Veredito": "Sem dados", "A favor": [], "Sinais": ["Sem cotação: confira o código da ação em Editar ou remover"],
                           "Setor": "—"})
            continue
        r = t_.loc[tk]
        preco = float(r["Preço (R$)"])
        valor = c["q"] * preco
        res_pct = (preco / c["pm"] - 1) * 100
        lim = limite(r.to_dict() | {"Ticker": tk})
        v, bons, sinais = ler_livros(r, avb.get(tk, {}), lim, dy_min, res_pct)
        div = r.get("Dividendo médio 3a (R$)")
        div = float(div) if pd.notna(div) else 0.0
        linhas.append({**base, "Setor": r["Setor"], "Preço (R$)": preco, "Valor (R$)": valor,
                       "Resultado (R$)": valor - base["Custo (R$)"], "Resultado %": res_pct,
                       "Dia %": r.get("Dia %", np.nan), "Dividendos/ano (R$)": c["q"] * div,
                       "Yield s/ custo %": div / c["pm"] * 100, "Comprar até (R$)": lim,
                       "Nota": notas["Nota"].get(tk, np.nan) if notas is not None else np.nan,
                       "Veredito": v, "A favor": bons, "Sinais": sinais})
    p = pd.DataFrame(linhas)
    if p.empty:
        return p
    tot = p["Valor (R$)"].sum() if "Valor (R$)" in p else 0
    p["Peso %"] = p.get("Valor (R$)", 0) / tot * 100 if tot else np.nan
    p["_o"] = p["Veredito"].map(ORDEM)
    return p.sort_values(["_o", "Peso %"], ascending=[True, False]).drop(columns="_o").reset_index(drop=True)


def aporte(pos: pd.DataFrame, ind: pd.DataFrame, valor: float, notas: pd.DataFrame, n_min: int = 10) -> pd.DataFrame:
    """Cotas iguais (Bazin): completa as posições que ainda podem receber aporte e, se a carteira tiver menos de
    n_min ações, inclui as melhores ações em promoção que você ainda não tem."""
    if valor <= 0 or pos.empty:
        return pd.DataFrame()
    pos_ok = pos[pos["Veredito"] != "Sem dados"]
    ja = pos_ok[pos_ok["Veredito"] == "Pode comprar mais"][["Ticker", "Preço (R$)", "Valor (R$)", "Setor"]].assign(
        Situação="Já tem")
    novas = ind[~ind["Ticker"].isin(pos["Ticker"])].copy()
    if len(novas):
        novas["Nota"] = novas["Ticker"].map(notas["Nota"])
        novas = novas.sort_values("Nota", ascending=False).head(max(n_min - len(pos_ok), 0))
    novas = novas.assign(**{"Valor (R$)": 0.0, "Situação": "Nova"})[["Ticker", "Preço (R$)", "Valor (R$)", "Setor",
                                                                    "Situação"]] if len(novas) else novas
    cands = pd.concat([ja, novas], ignore_index=True) if len(novas) else ja.reset_index(drop=True)
    if cands.empty:
        return cands
    total = pos_ok["Valor (R$)"].sum() + valor
    alvo = total / (len(pos_ok) + (cands["Situação"] == "Nova").sum())
    gap = (alvo - cands["Valor (R$)"]).clip(lower=0)
    if gap.sum() <= 0:
        gap = pd.Series(1.0, index=cands.index)
    verba = valor * gap / gap.sum()
    cands["Ações"] = (verba // cands["Preço (R$)"]).astype(int)
    sobra = valor - (cands["Ações"] * cands["Preço (R$)"]).sum()
    # o troco compra mais uma ação de quem está mais longe da cota igual
    for _ in range(200):
        falta = alvo - (cands["Valor (R$)"] + cands["Ações"] * cands["Preço (R$)"])
        opc = cands[(cands["Preço (R$)"] <= sobra) & (falta > 0)]
        if opc.empty:
            break
        i = falta[opc.index].idxmax()
        cands.loc[i, "Ações"] += 1
        sobra -= cands.loc[i, "Preço (R$)"]
    cands["Comprar (R$)"] = cands["Ações"] * cands["Preço (R$)"]
    return cands[cands["Ações"] > 0].sort_values("Comprar (R$)", ascending=False).reset_index(drop=True)
