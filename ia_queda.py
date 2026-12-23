"""Explicação da queda escrita pela IA (Claude), a partir dos dados da CVM e da B3 que o app já reuniu.

A IA não busca nada por conta própria: recebe só os números e documentos que o app mostra (preço, balanços da CVM,
comunicados com seus resumos e proventos da B3) e escreve a leitura pelos livros de Graham e Bazin.
"""
from __future__ import annotations

import json
import math

import anthropic

MODELO = "claude-opus-5-6"

SISTEMA = """Você é um analista de ações que escreve para um investidor pessoa física brasileiro, iniciante, que segue \
dois livros: "O Investidor Inteligente", de Benjamin Graham, e "Faça Fortuna com Ações", de Décio Bazin.

Sua tarefa: explicar por que a ação caiu, usando SOMENTE os dados do JSON que o usuário envia (preços, balanços \
entregues à CVM, comunicados à CVM com resumos tirados dos próprios documentos, e proventos anunciados na B3).

Regras:
- Não invente números, notícias, datas ou fatos. Se os dados não explicam algo, diga claramente que os dados oficiais \
não mostram o motivo e sugira o que procurar.
- Diferencie o que é fato (número, documento) do que é interpretação.
- Cite datas e valores dos dados quando ajudarem (ex.: "lucro de R$ 982 mi no 3T26, -56% contra o 3T25").
- Não dê ordem de compra ou venda. Diga como Graham e Bazin olhariam a situação e o que o investidor deve conferir.
- Português do Brasil, frases curtas, sem jargão sem explicação. Números no formato brasileiro (1.234,5).
- Entre 350 e 600 palavras.

Formato (markdown, exatamente estas seções, nesta ordem):
### Em uma frase
### O que aconteceu com o preço
### O que a CVM mostra
### O que a B3 mostra
### Leitura pelos livros
### O que conferir antes de decidir
"""


def _limpo(x):
    """Deixa o contexto serializável e curto (NaN some, números arredondados)."""
    if isinstance(x, dict):
        return {str(k): _limpo(v) for k, v in x.items() if not _vazio(v)}
    if isinstance(x, (list, tuple)):
        return [_limpo(v) for v in x if not _vazio(v)]
    if isinstance(x, float):
        return round(x, 2) if abs(x) < 1e6 else round(x)
    if hasattr(x, "item"):                                # numpy
        return _limpo(x.item())
    if hasattr(x, "isoformat"):
        return x.isoformat()[:10]
    return x


def _vazio(v):
    if v is None:
        return True
    try:
        return isinstance(v, float) and math.isnan(v)
    except TypeError:
        return False


def contexto(tk: str, nome: str, setor: str, linha: dict, e: dict, ofi: dict, fund: dict) -> dict:
    """Junta os dados que a IA recebe. Tudo vem do que o app já mostra."""
    cols = ["Preço (R$)", "Dia %", "5 dias %", "1 mês %", "3 meses %", "Da máx. 52s %", "RSI", "vs MM200 %", "P/L",
            "P/VPA", "DY médio 3a %", "Margem de Graham %", "Selo", "Sr. Mercado", "Critérios defensivos"]
    queda = {}
    if e:
        queda = {
            "janela_medida": e.get("janela"), "variacao_acao_%": e.get("acao"), "variacao_ibovespa_%": e.get("ibov"),
            "variacao_setor_%": e.get("setor"), "setor_comparado": e.get("setor_nome"),
            "partes_da_queda_%": e.get("partes"), "dividendos_no_periodo_%": e.get("div_pct"),
            "piores_pregoes": [{"dia": p.get("dia"), "queda_%": p.get("queda"), "ibovespa_no_dia_%": p.get("ibov"),
                                "provento_descontado_%": p.get("dividendo"),
                                "documentos_perto": [d.get("assunto") or d.get("tipo") for d in p.get("docs") or []]}
                               for p in (e.get("piores") or [])[:5]],
            "leitura_automatica_do_app": {"classificacao": e.get("curto"), "titulo": e.get("titulo"),
                                          "frase": e.get("frase"),
                                          "itens": [f"{a}: {b}" for a, b in e.get("itens") or []]},
        }
    b = (ofi or {}).get("balanco") or {}
    cvm = {}
    if b:
        cvm["balanco"] = {"ultimo_trimestre": b.get("trimestre"), "lucro_trimestre_R$": b.get("lucro_3m"),
                          "variacao_vs_mesmo_tri_ano_anterior_%": b.get("var_3m"),
                          "trimestre_comparado": b.get("nome_ant"), "lucro_12m_R$": b.get("lucro_ttm"),
                          "variacao_12m_%": b.get("var_ttm"), "roe_12m_%": b.get("roe"),
                          "patrimonio_liquido_R$": b.get("patrimonio"),
                          "lucro_por_trimestre_R$": dict(b.get("serie") or []),
                          "lucro_por_ano_R$": {str(a): v for a, v in b.get("anual") or []}}
    elif (fund or {}).get("lucros"):
        cvm["lucro_por_ano_R$"] = {str(a): v for a, v in zip(fund.get("anos_lucros") or [], fund["lucros"])}
    d = (ofi or {}).get("docs") or {}
    if d:
        cvm["comunicados_30_dias"] = {
            "total": d.get("n"), "negativos": d.get("ruins"), "pedem_leitura": d.get("atencao"),
            "positivos": d.get("bons"),
            "documentos": [{"data": x.get("data"), "tema": x.get("tema"), "tom": x.get("tom"),
                            "categoria": x.get("categoria"), "assunto": x.get("assunto") or x.get("tipo"),
                            "resumo_do_documento": (x.get("resumo") or "")[:600]} for x in d.get("itens", [])[:12]]}
    p = (ofi or {}).get("b3") or {}
    b3 = {}
    if p:
        b3 = {"dados_desde": p.get("desde"), "soma_proventos_periodo_R$_por_acao": p.get("soma_ano"),
              "rendimento_periodo_%_do_preco": p.get("yield_ano"), "proxima_data_com": p.get("proxima"),
              "ultimos_anuncios": p.get("hist")}
    return _limpo({"acao": {"ticker": tk, "empresa": nome, "setor": setor,
                            **{k: linha.get(k) for k in cols if k in linha}},
                   "queda": queda, "cvm": cvm, "b3": b3})


def gerar(ctx: dict, api_key: str, modelo: str = MODELO, base_url: str | None = None) -> str:
    """Pede a explicação à IA. Lança RuntimeError com mensagem legível quando não dá."""
    client = anthropic.Anthropic(api_key=api_key, base_url=base_url, timeout=120.0, max_retries=2)
    pedido = ("Explique por que esta ação caiu, com os dados oficiais abaixo.\n\n"
              + json.dumps(ctx, ensure_ascii=False, indent=1))
    try:
        r = client.beta.messages.create(
            model=modelo, max_tokens=16000, system=SISTEMA,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            messages=[{"role": "user", "content": pedido}])
    except anthropic.AuthenticationError:
        raise RuntimeError("A chave da IA (Anthropic) não foi aceita. Confira a chave nos Secrets do app.")
    except anthropic.PermissionDeniedError:
        raise RuntimeError("A chave da IA não tem permissão para este modelo.")
    except anthropic.RateLimitError:
        raise RuntimeError("A IA está com muitos pedidos agora. Tente de novo em alguns minutos.")
    except anthropic.BadRequestError as e_:
        msg = str(getattr(e_, "message", e_))
        if "credit" in msg.lower() or "billing" in msg.lower():
            raise RuntimeError("A conta da IA (Anthropic) está sem créditos.")
        raise RuntimeError(f"A IA recusou o pedido: {msg[:200]}")
    except anthropic.APIStatusError as e_:
        raise RuntimeError(f"A IA respondeu com erro ({e_.status_code}). Tente de novo mais tarde.")
    except anthropic.APIConnectionError:
        raise RuntimeError("Não foi possível falar com a IA (sem conexão). Tente de novo.")
    if r.stop_reason == "refusal":
        raise RuntimeError("A IA não quis analisar este caso.")
    txt = "".join(b_.text for b_ in r.content if b_.type == "text").strip()
    if not txt:
        raise RuntimeError("A IA não devolveu texto.")
    return txt
