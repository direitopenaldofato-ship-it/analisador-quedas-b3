"""Calendário de pregões da B3: feriados, vésperas de Natal e de Ano-Novo e os horários do pregão (abertura,
fechamento e leilão de fechamento).

Só usa a biblioteca padrão (os robôs do GitHub também usam este arquivo).

A B3 não abre nos feriados nacionais, no Carnaval (segunda e terça), na Sexta-feira Santa, em Corpus Christi
e nos dias 24 e 31 de dezembro. Na Quarta-feira de Cinzas o pregão só começa às 13h. Desde 2022 ela funciona
nos feriados da cidade e do estado de São Paulo (25/01 e 09/07); o 20 de novembro virou feriado nacional em 2024.

O fechamento acompanha o horário de verão dos EUA: enquanto ele vale (do 2º domingo de março ao 1º domingo de
novembro), a negociação de ações vai até 16h55, com leilão de fechamento até 17h; no resto do ano, até 17h55,
com leilão até 18h.
"""
from __future__ import annotations

from datetime import date, time, timedelta
from functools import lru_cache

ABERTURA = time(10, 0)
ABERTURA_CINZAS = time(13, 0)
DIAS_SEM = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def pascoa(ano: int) -> date:
    """Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes = (h + l_ - 7 * m + 114) // 31
    dia = (h + l_ - 7 * m + 114) % 31 + 1
    return date(ano, mes, dia)


@lru_cache(maxsize=64)
def feriados(ano: int) -> dict[date, str]:
    """Dias sem pregão na B3 no ano (fora sábados e domingos), com o nome do feriado."""
    p = pascoa(ano)
    dias = {
        date(ano, 1, 1): "Confraternização Universal",
        p - timedelta(days=48): "Carnaval",
        p - timedelta(days=47): "Carnaval",
        p - timedelta(days=2): "Sexta-feira Santa",
        date(ano, 4, 21): "Tiradentes",
        date(ano, 5, 1): "Dia do Trabalho",
        p + timedelta(days=60): "Corpus Christi",
        date(ano, 9, 7): "Independência do Brasil",
        date(ano, 10, 12): "Nossa Senhora Aparecida",
        date(ano, 11, 2): "Finados",
        date(ano, 11, 15): "Proclamação da República",
        date(ano, 12, 24): "véspera de Natal",
        date(ano, 12, 25): "Natal",
        date(ano, 12, 31): "véspera de Ano-Novo",
    }
    if ano >= 2024:
        dias[date(ano, 11, 20)] = "Dia da Consciência Negra"
    return dias


def feriado(d: date) -> str | None:
    """Nome do feriado em que a B3 não abre, ou None (sábados e domingos não contam aqui)."""
    return feriados(d.year).get(d)


def eh_pregao(d: date) -> bool:
    return d.weekday() < 5 and feriado(d) is None


def abertura(d: date) -> time:
    """Hora em que o pregão começa nesse dia (13h na Quarta-feira de Cinzas)."""
    return ABERTURA_CINZAS if d == pascoa(d.year) - timedelta(days=46) else ABERTURA


def verao_eua(d: date) -> bool:
    """Se os EUA estão no horário de verão nesse dia: do 2º domingo de março ao sábado antes do 1º domingo de
    novembro (regra americana desde 2007). A B3 muda a grade no primeiro pregão depois da troca."""
    mar, nov = date(d.year, 3, 1), date(d.year, 11, 1)
    inicio = mar + timedelta(days=(6 - mar.weekday()) % 7 + 7)
    fim = nov + timedelta(days=(6 - nov.weekday()) % 7)
    return inicio <= d < fim


def horario(d: date) -> tuple[time, time, time]:
    """(abertura, fim da negociação contínua, fim do leilão de fechamento) do pregão de ações nesse dia."""
    fim, leilao = (time(16, 55), time(17, 0)) if verao_eua(d) else (time(17, 55), time(18, 0))
    return abertura(d), fim, leilao


def hora_txt(t: time) -> str:
    """10h, 17h55."""
    return f"{t.hour}h" + (f"{t.minute:02d}" if t.minute else "")


def proximo_pregao(d: date) -> date:
    """O primeiro dia de pregão depois de d."""
    d += timedelta(days=1)
    while not eh_pregao(d):
        d += timedelta(days=1)
    return d


def pregao_anterior(d: date) -> date:
    """O último dia de pregão antes de d."""
    d -= timedelta(days=1)
    while not eh_pregao(d):
        d -= timedelta(days=1)
    return d


def pregoes_entre(inicio: date, fim: date) -> int:
    """Quantos dias de pregão há depois de inicio até fim, incluindo fim."""
    n, d = 0, inicio + timedelta(days=1)
    while d <= fim:
        n += eh_pregao(d)
        d += timedelta(days=1)
    return n


def quando(d: date, hoje: date) -> str:
    """'amanhã', 'segunda, 29/12' etc., para dizer quando a bolsa volta a abrir."""
    if d == hoje + timedelta(days=1):
        return "amanhã"
    return f"{DIAS_SEM[d.weekday()]}, {d:%d/%m}"
