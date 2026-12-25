/* Calendário de pregões da B3 e situação do pregão agora: a mesma regra de feriados.py e painel.py do app.
   Feriados nacionais, Carnaval, Sexta-feira Santa, Corpus Christi, 24 e 31/12; 20/11 desde 2024; Quarta-feira de
   Cinzas abre às 13h; fechamento às 17h55 (leilão até 18h) ou 16h55/17h no horário de verão dos EUA. */
(function () {
  "use strict";
  const S = window.S;
  const F = (S.fer = {});
  const DIAS_SEM = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"];
  const d0 = (iso) => new Date(iso + "T12:00:00Z");
  const iso = (d) => d.toISOString().slice(0, 10);
  const mais = (isoD, n) => S.isoMais(isoD, n);
  const sem = (isoD) => d0(isoD).getUTCDay();          // 0 = domingo

  F.pascoa = (ano) => {
    const a = ano % 19, b = Math.floor(ano / 100), c = ano % 100, d = Math.floor(b / 4), e = b % 4;
    const f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30;
    const i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
    const mes = Math.floor((h + l - 7 * m + 114) / 31), dia = ((h + l - 7 * m + 114) % 31) + 1;
    return `${ano}-${String(mes).padStart(2, "0")}-${String(dia).padStart(2, "0")}`;
  };
  const cache = {};
  F.feriados = (ano) => {
    if (cache[ano]) return cache[ano];
    const p = F.pascoa(ano), y = String(ano);
    const dias = {
      [y + "-01-01"]: "Confraternização Universal", [mais(p, -48)]: "Carnaval", [mais(p, -47)]: "Carnaval",
      [mais(p, -2)]: "Sexta-feira Santa", [y + "-04-21"]: "Tiradentes", [y + "-05-01"]: "Dia do Trabalho",
      [mais(p, 60)]: "Corpus Christi", [y + "-09-07"]: "Independência do Brasil",
      [y + "-10-12"]: "Nossa Senhora Aparecida", [y + "-11-02"]: "Finados", [y + "-11-15"]: "Proclamação da República",
      [y + "-12-24"]: "véspera de Natal", [y + "-12-25"]: "Natal", [y + "-12-31"]: "véspera de Ano-Novo",
    };
    if (ano >= 2024) dias[y + "-11-20"] = "Dia da Consciência Negra";
    return (cache[ano] = dias);
  };
  F.feriado = (isoD) => F.feriados(+isoD.slice(0, 4))[isoD] || null;
  F.ehPregao = (isoD) => sem(isoD) % 6 !== 0 && !F.feriado(isoD);
  F.abertura = (isoD) => (isoD === mais(F.pascoa(+isoD.slice(0, 4)), -46) ? [13, 0] : [10, 0]);
  F.veraoEUA = (isoD) => {
    const ano = isoD.slice(0, 4), mar = ano + "-03-01", nov = ano + "-11-01";
    const inicio = mais(mar, ((7 - sem(mar)) % 7) + 7), fim = mais(nov, (7 - sem(nov)) % 7);
    return isoD >= inicio && isoD < fim;
  };
  F.horario = (isoD) => [F.abertura(isoD)].concat(F.veraoEUA(isoD) ? [[16, 55], [17, 0]] : [[17, 55], [18, 0]]);
  F.horaTxt = (t) => t[0] + "h" + (t[1] ? String(t[1]).padStart(2, "0") : "");
  F.proximo = (isoD) => { let d = mais(isoD, 1); while (!F.ehPregao(d)) d = mais(d, 1); return d; };
  F.anterior = (isoD) => { let d = mais(isoD, -1); while (!F.ehPregao(d)) d = mais(d, -1); return d; };
  F.quando = (d, hoje) => (d === mais(hoje, 1) ? "amanhã" : `${DIAS_SEM[sem(d)]}, ${S.dm(d)}`);
  F.diaSem = (isoD) => DIAS_SEM[sem(isoD)];

  /** [estado, "rótulo: explicação"], como painel.pregao do app. */
  F.pregao = () => {
    const a = S.agoraSP(), hoje = a.iso, ant = F.anterior(hoje), prox = F.proximo(hoje);
    const volta = `a bolsa volta a abrir ${F.quando(prox, hoje)}, às ${F.abertura(prox)[0]}h`;
    const nome = F.feriado(hoje);
    if (nome) {
      const rot = nome.startsWith("véspera") ? "Sem pregão" : "Feriado";
      return ["fechado", `${rot}: ${nome[0].toUpperCase() + nome.slice(1)}, a B3 não abre hoje. Cotações do pregão de ${DIAS_SEM[sem(ant)]}, ${S.dm(ant)}; ${volta}`];
    }
    if (sem(hoje) % 6 === 0) return ["fechado", `Fim de semana: cotações do pregão de ${DIAS_SEM[sem(ant)]}, ${S.dm(ant)}; ${volta}`];
    const m = a.h * 60 + a.m, [ab, fim, leilao] = F.horario(hoje);
    if (m < ab[0] * 60 + ab[1])
      return ["fechado", `Antes da abertura (${ab[0]}h): cotações do pregão de ${DIAS_SEM[sem(ant)]}, ${S.dm(ant)}` + (ab[0] !== 10 ? " (hoje é Quarta-feira de Cinzas)" : "")];
    if (m < fim[0] * 60 + fim[1]) return ["aberto", `Pregão aberto: a negociação vai até ${F.horaTxt(fim)}`];
    if (m < leilao[0] * 60 + leilao[1]) return ["aberto", `Leilão de fechamento: os preços de fechamento saem às ${F.horaTxt(leilao)}`];
    let pula = null;
    for (let d = mais(hoje, 1); d < prox; d = mais(d, 1)) if (F.feriado(d)) { pula = F.feriado(d); break; }
    return ["fechado", "Pregão encerrado: cotações de fechamento; " + volta + (pula ? ` (${pula})` : "")];
  };
  F.iso = iso;
})();
