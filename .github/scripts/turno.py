"""Diz se uma execução agendada ainda precisa rodar (só biblioteca padrão).

O agendador do GitHub costuma atrasar de 2 a 7 horas. Por isso cada robô tem vários horários; o primeiro que
chegar na janela certa faz o trabalho e os outros terminam aqui, sem repetir nada.

Uso: python turno.py alertas <estado.json>
     python turno.py dados            (lê da entrada padrão os títulos dos últimos commits de data/)
Escreve rodar=true ou rodar=false em GITHUB_OUTPUT.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # feriados.py fica na raiz do repositório
import feriados as fer  # noqa: E402

BRT = timezone(timedelta(hours=-3))
ABRE, FECHA = time(11, 0), time(18, 15)      # com folga: o Yahoo atrasa uns 15 min


def turno(quando: datetime) -> tuple[date, str] | None:
    """Turno a que a hora pertence: "pregao" (11h às 18h15) ou "fechamento" (18h15 às 10h do dia seguinte).
    Em fins de semana e feriados da B3 não há turno: a bolsa não abriu e não há nada novo para conferir."""
    q = quando.astimezone(BRT)
    dia, h = q.date(), q.time()
    if h < time(10, 0):                      # madrugada e manhã: ainda valem os preços do fechamento de ontem
        dia, nome = dia - timedelta(days=1), "fechamento"
    elif h < ABRE:                           # logo após a abertura: cedo demais
        return None
    else:
        nome = "pregao" if h < FECHA else "fechamento"
    return (dia, nome) if fer.eh_pregao(dia) else None


def alertas(agora: datetime, ultimo: datetime | None) -> bool:
    t = turno(agora)
    return t is not None and (ultimo is None or turno(ultimo) != t)


def dados(agora: datetime, titulos: str) -> bool:
    """Uma vez por dia, a partir das 5h (a CVM publica de madrugada)."""
    q = agora.astimezone(BRT)
    return q.hour >= 5 and f"Dados: CVM e B3 de {q:%d/%m/%Y}" not in titulos


def main() -> None:
    agora = datetime.now(BRT)
    if sys.argv[1] == "alertas":
        try:
            ultimo = datetime.fromisoformat(json.loads(Path(sys.argv[2]).read_text("utf-8"))["atualizado"])
        except (OSError, ValueError, KeyError):
            ultimo = None
        rodar = alertas(agora, ultimo)
    else:
        rodar = dados(agora, sys.stdin.read())
    print(f"{agora:%d/%m %H:%M} (Brasília): {'rodar' if rodar else 'nada a fazer neste horário'}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as fh:
            fh.write(f"rodar={'true' if rodar else 'false'}\n")


if __name__ == "__main__":
    main()
