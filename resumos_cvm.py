"""Resumo curto dos documentos entregues à CVM (fatos relevantes, comunicados, avisos).

Baixa o PDF de cada documento recente, lê o texto das primeiras páginas e tira um resumo extrativo: a frase em que a
empresa diz o que está comunicando ("comunica ao mercado que …") e as frases seguintes que trazem informação, sem o
cabeçalho jurídico (CNPJ, NIRE, "nos termos da Resolução CVM …") nem a assinatura. Sem inteligência artificial: o
texto do resumo sai do próprio documento.

Usado por atualizar_dados.py, que grava data/cvm_resumos.json ({protocolo: resumo}).
"""
from __future__ import annotations

import io
import re
import time
from urllib.parse import parse_qs, urlparse

RAD = "https://www.rad.cvm.gov.br/ENET"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
MAX_CHARS = 330


def protocolo(link: str) -> str | None:
    """Número do protocolo de entrega no link de download da CVM."""
    try:
        q = parse_qs(urlparse(link).query)
    except Exception:
        return None
    v = (q.get("numProtocolo") or q.get("NumeroProtocoloEntrega") or [None])[0]
    return v if v and v.isdigit() else None


def link_visualizar(link: str) -> str:
    """Link que abre o documento no visualizador da CVM (funciona no celular).

    O link de download do arquivo de dados da CVM manda o PDF como anexo e com tipo text/html, e o Safari do iPhone
    mostra erro; o visualizador oficial abre o mesmo documento na tela."""
    p = protocolo(link or "")
    return f"{RAD}/frmExibirArquivoIPEExterno.aspx?NumeroProtocoloEntrega={p}" if p else link


def texto_pdf(raw: bytes, paginas: int = 3) -> str:
    """Texto das primeiras páginas (pypdfium2, que separa as palavras melhor que o pypdf)."""
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(raw)
    partes = []
    try:
        for i in range(min(paginas, len(pdf))):
            try:
                partes.append(pdf[i].get_textpage().get_text_range() or "")
            except Exception:
                pass
    finally:
        pdf.close()
    return "\n".join(partes)


# Frases de cabeçalho, rodapé e linguagem jurídica que não dizem nada do conteúdo
_LIXO = re.compile(
    r"cnpj|c\.n\.p\.j|nire|código cvm|codigo cvm|companhia aberta|capital aberto|registro cvm|"
    r"www\.|http|@|telefone|tel\.|fax|cep |avenida|av\. |rua |andar|sala \d|"
    r"diretor(a)? (financeir[oa] e )?de relações com investidores|relações com investidores|"
    r"manterá (os seus acionistas|o mercado)|manterá seus acionistas|permanece à disposição|"
    r"esclarecimentos adicionais|maiores informações|mais informações|"
    r"^\s*(fato relevante|comunicado ao mercado|aviso aos acionistas|ata da|página \d)|"
    r"este (documento|comunicado) (não|nao) constitui|forward[- ]looking|declarações prospectivas|"
    r"^em conformidade com a lei|^nos termos d[aoe]|logotipo|classificação: |informação pública|public information|refere-se exclusivamente|não se refere|nao se refere|não deve ser interpretad|"
    r"são paulo, \d|rio de janeiro, \d|brasília, \d|belo horizonte, \d|\d{1,2} de \w+ de 20\d\d\.?$",
    re.I)
# Onde a empresa diz o que está comunicando
_VERBO = r"\b(comunica|comunicamos|comunicar|informa|informamos|informar|anuncia|divulga|esclarece|vem a público|vem,? por meio dest[ea],?)\b"
_ABRE_QUE = re.compile(_VERBO + r"[^;]{0,420}?\bque\b", re.I)
_ABRE = re.compile(_VERBO + r"[^;]{0,420}?\b(?:sobre|a aprovação|o resultado|a celebração|a conclusão|as? seguintes?)\b",
                   re.I)
_CABECALHO = re.compile(r"FATO RELEVANTE|COMUNICADO AO MERCADO|AVISO AOS ACIONISTAS|COMUNICADO À IMPRENSA|"
                        r"Fato Relevante\s+(?=[A-Z])")
_JURIDICO = re.compile(r",?\s*(?:em (?:atendimento|cumprimento|continuidade|complemento|observância)|nos termos|"
                       r"conforme (?:o )?disposto|para os fins)[^–]*?(?=,\s*(?:" + _VERBO[3:-3] + r")\b)", re.I)
_APELIDO = re.compile(r"\s*\((?:[^()]*[“\"][^()]*|B3:[^()]*|NYSE:[^()]*|OTC:[^()]*)\)")


def _limpar(t: str) -> str:
    t = t.replace("\ufffe", "-").replace("\uffff", "").replace("\u00ad", "").replace("\uf0b7", " ").replace("•", " ").replace("\u2022", " ")
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)               # palavra quebrada no fim da linha
    t = re.sub(r"[ \t]*\n[ \t]*", " ", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def _frases(t: str) -> list[str]:
    # protege abreviações comuns antes de dividir nas frases
    prot = re.sub(r"\b(S\.A|Ltda|Sr|Sra|art|arts|nº|n|inc|Av|R\$ ?\d+)\.", lambda m: m.group(0).replace(".", "§"), t,
                  flags=re.I)
    prot = re.sub(r"(\d)\.(\d)", r"\1§\2", prot)
    out = []
    for f in re.split(r"(?<=[.;!?])\s+(?=[A-ZÀ-Ú\"“(])", prot):
        f = f.replace("§", ".").strip()
        if f:
            out.append(f)
    return out


_EN = re.compile(r"\b(the|of|and|is|are|which|with|that|has|its|company|shares)\b", re.I)
_PT = re.compile(r"\b(o|a|de|do|da|e|é|que|com|para|em|os|as|dos|das|companhia|ações)\b", re.I)


def _ingles(f: str) -> bool:
    return len(_EN.findall(f)) > len(_PT.findall(f))


def _capitalizar(s: str) -> str:
    return s[:1].upper() + s[1:]


_TABELA = re.compile(r",?\s*(?:conforme|como)?\s*(?:detalhad[oa]s?|demonstrad[oa]s?|descrit[oa]s?|indicad[oa]s?)?\s*"
                     r"(?:a seguir|abaixo)\s*:.*$|:\s*(?:Provento|Data|Valor|R\$ (?:milhões|bilhões|mil))\b.*$", re.I)


def _arrumar(f: str) -> tuple[str, bool]:
    """Tira numeração de lista e "Segue:" do início; corta onde começa uma tabela. Devolve (frase, cortou)."""
    f = re.sub(r"^(?:\d{1,2}[.)]|[a-z]\))\s+(?=[A-ZÀ-Ú])", "", f)
    f = re.sub(r"^\W*(?:Segue|Seguem)\s*:\s*", "", f)
    g = _TABELA.sub("", f).rstrip(" ,;:")
    if g != f.rstrip(" ,;:"):
        return (g + "." if g and not g.endswith(".") else g), True
    return f, False


def resumir(texto: str, assunto: str = "") -> str | None:
    """Resumo de até ~330 caracteres, tirado do próprio texto. None quando o PDF não tem texto aproveitável."""
    t = _limpar(texto or "")
    if len(t) < 80:
        return None
    m = _CABECALHO.search(t[:2500])                       # pula o cabeçalho (nome, CNPJ, NIRE) e o título
    if m:
        t = t[m.end():].strip()
        if assunto and t.lower().startswith(assunto.strip().lower()[:60]):
            t = t[len(assunto.strip()):].strip()
    t = _APELIDO.sub("", t)
    frases = _frases(t)
    escolhidas: list[str] = []
    inicio = None
    for i, f in enumerate(frases[:15]):                  # a primeira frase em que a empresa diz o que comunica
        m = _ABRE_QUE.search(f) or _ABRE.search(f)
        if not m:
            continue
        resto, _ = _arrumar(f[m.end():].strip(" ,:;-–"))
        if len(resto) > 40:
            escolhidas.append(_capitalizar(resto))
        else:                                               # "A B3 anuncia suas projeções para 2027."
            f2 = _JURIDICO.sub("", f).strip()
            if not re.search(r"Resolução|Lei n|artigo \d|Instrução", f2):
                escolhidas.append(f2)
        inicio = i + 1
        break
    if inicio is None:
        inicio = 0
    for f in frases[inicio:inicio + 30]:
        f, cortou = _arrumar(f)
        if sum(len(x) for x in escolhidas) >= MAX_CHARS * 0.7:
            break
        if (len(f) < 45 or _LIXO.search(f) or f.isupper() or sum(c.isdigit() for c in f) > len(f) * 0.25
                or re.match(r"^[(\d¹²³*]", f) or _ingles(f)):
            continue
        if assunto and f.strip(" .").lower() == assunto.strip(" .").lower():
            continue
        if not escolhidas and re.match(r"(Isso|Isto|Esse|Essa|Assim|Além disso|Adicionalmente|Ainda)\b", f):
            continue                                        # frase que depende da anterior não abre o resumo
        escolhidas.append(f)
        if cortou:                                          # depois vem tabela: para aqui
            break
    if not escolhidas:
        return None
    r = " ".join(escolhidas)
    if len(r) > MAX_CHARS:
        corte = r[:MAX_CHARS]
        corte = corte[:corte.rfind(" ")] if " " in corte else corte
        r = corte.rstrip(" ,;:-–") + "…"
    elif not r.endswith((".", "!", "?", "…")):
        r += "."
    return r


def baixar(link: str, sessao=None, timeout: int = 40) -> bytes | None:
    import requests
    s = sessao or requests
    try:
        r = s.get(link, timeout=timeout, headers={"User-Agent": UA})
    except Exception:
        return None
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        return None
    return r.content


def atualizar(docs: dict, cache: dict, dias: int = 45, max_novos: int = 300, pausa: float = 0.3,
              rotina=None) -> tuple[dict, int]:
    """Resume os documentos dos últimos `dias` que ainda não estão no cache. Devolve (cache, novos)."""
    import requests
    from datetime import date, timedelta
    ini = (date.today() - timedelta(days=dias)).isoformat()
    vistos: dict[str, tuple[str, str]] = {}
    for itens in (docs.get("acoes") or {}).values():
        for x in itens:
            if x[0] < ini:
                continue
            if rotina and rotina({"tipo": x[2], "assunto": x[3]}):
                continue
            p = protocolo(x[4])
            if p and p not in cache:
                vistos[p] = (x[4], x[3] or x[2])
    s = requests.Session()
    novos = 0
    for p, (link, assunto) in sorted(vistos.items(), reverse=True)[:max_novos]:
        raw = baixar(link, s)
        res = None
        if raw:
            try:
                res = resumir(texto_pdf(raw), assunto)
            except Exception:
                res = None
        cache[p] = res or ""                                  # "" = já tentou (sem texto): não baixa de novo
        novos += 1
        time.sleep(pausa)
    # o cache guarda só o que ainda pode aparecer no app
    validos = {protocolo(x[4]) for itens in (docs.get("acoes") or {}).values() for x in itens}
    return {k: v for k, v in cache.items() if k in validos}, novos
