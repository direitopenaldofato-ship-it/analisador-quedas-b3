/* Senhor Mercado (site): utilidades, formatação e gráficos SVG feitos à mão (sem bibliotecas externas). */
(function () {
  "use strict";
  const S = (window.S = { estado: {}, paginas: {}, acoes: {}, _g: {}, _det: {}, _pend: {} });
  S.D = window.DADOS || null;
  // Dentro do app do iPhone (ios/), o Swift marca window.SM_APP antes de tudo carregar.
  S.app = !!window.SM_APP;
  if (S.app) document.documentElement.classList.add("app");
  S.oSite = S.app ? "o app" : "o site";
  S.aqui = S.app ? "neste aparelho" : "neste navegador";

  // vibração leve do iPhone (o Swift escuta "toque"; no navegador não faz nada)
  S.toque = (tipo) => {
    try { if (S.app && window.webkit) window.webkit.messageHandlers.toque.postMessage(tipo || "leve"); } catch (e) { /* sem vibração */ }
  };

  // aviso rápido no pé da tela (o app do iPhone usa para contar que baixou dados novos)
  S.toast = (txt) => {
    let t = document.getElementById("toast");
    if (!t) { t = document.createElement("div"); t.id = "toast"; t.className = "toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
    t.textContent = txt;
    t.classList.add("on");
    clearTimeout(S._toast);
    S._toast = setTimeout(() => t.classList.remove("on"), 4500);
  };

  // ---------------------------------------------------------------- DOM e texto
  S.$ = (q, el = document) => el.querySelector(q);
  S.$$ = (q, el = document) => Array.from(el.querySelectorAll(q));
  S.esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  S.md = (s) => S.esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br>");
  S.ok = (v) => typeof v === "number" && isFinite(v);
  S.num = (v, d = 2) => S.ok(v) ? v.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d })
    .replace("-", "−") : "—";
  S.brl = (v, d = 2) => S.ok(v) ? "R$ " + S.num(v, d) : "—";
  S.brlc = (v) => {                              // R$ 12,3 mil · R$ 1,2 mi
    if (!S.ok(v)) return "—";
    const a = Math.abs(v);
    if (a >= 1e9) return "R$ " + S.num(v / 1e9, 1) + " bi";
    if (a >= 1e6) return "R$ " + S.num(v / 1e6, 1) + " mi";
    if (a >= 1e4) return "R$ " + S.num(v / 1e3, 1) + " mil";
    return S.brl(v, a >= 1000 ? 0 : 2);
  };
  S.pct = (v, d = 1, sinal = true) => S.ok(v) ? (sinal && v > 0 ? "+" : "") + S.num(v, d) + "%" : "—";
  S.pp = (v, d = 1) => S.ok(v) ? (v > 0 ? "+" : "") + S.num(v, d) + " p.p." : "—";
  S.cv = (v) => (S.ok(v) && v < 0 ? "var(--verm)" : "var(--verde)");
  S.cls = (v) => (S.ok(v) ? (v < 0 ? "neg" : v > 0 ? "pos" : "") : "mut");
  S.dm = (iso) => iso ? iso.slice(8, 10) + "/" + iso.slice(5, 7) : "—";
  S.dmy = (iso) => iso ? iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(0, 4) : "—";
  S.dmyy = (iso) => iso ? iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(2, 4) : "—";
  S.MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  S.pgto = (iso) => (iso && iso < "9000" ? iso : null);          // a B3 usa 31/12/9999 para "a definir"
  S.mesAno = (iso) => S.MESES[+iso.slice(5, 7) - 1] + "/" + iso.slice(2, 4);
  S.plural = (n, um, varios) => n + " " + (n === 1 ? um : varios);
  S.soma = (arr) => arr.reduce((a, b) => a + (S.ok(b) ? b : 0), 0);
  S.mediana = (arr) => {
    const v = arr.filter(S.ok).sort((a, b) => a - b);
    if (!v.length) return NaN;
    const m = v.length >> 1;
    return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
  };
  S.clip = (v, a, b) => Math.max(a, Math.min(b, v));

  // datas no fuso de São Paulo
  S.agoraSP = () => {
    const p = {};
    new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(new Date()).forEach((x) => (p[x.type] = x.value));
    return { iso: `${p.year}-${p.month}-${p.day}`, h: +p.hour % 24, m: +p.minute };
  };
  S.isoMais = (iso, dias) => {
    const d = new Date(iso + "T12:00:00Z");
    d.setUTCDate(d.getUTCDate() + dias);
    return d.toISOString().slice(0, 10);
  };
  S.isoMeses = (iso, meses) => {
    const d = new Date(iso + "T12:00:00Z"), dia = d.getUTCDate();
    d.setUTCDate(1);
    d.setUTCMonth(d.getUTCMonth() + meses);
    const fim = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate();
    d.setUTCDate(Math.min(dia, fim));
    return d.toISOString().slice(0, 10);
  };
  S.dias = (a, b) => Math.round((new Date(b + "T12:00:00Z") - new Date(a + "T12:00:00Z")) / 864e5);

  // ---------------------------------------------------------------- dados
  S.uni = localStorage.getItem("site_uni") || "besst";
  S.A = (tk) => (S.D.acoes || {})[tk];
  S.L = (tk) => ((S.D.acoes || {})[tk] || {}).linha || {};
  S.U = () => S.D.universos[S.uni] || S.D.universos.besst;
  S.tks = () => S.U().tickers.filter((t) => S.D.acoes[t]);
  S.linhas = (tks) => (tks || S.tks()).map((t) => Object.assign({ Ticker: t, _a: S.D.acoes[t] }, S.D.acoes[t].linha));
  S.nome = (tk) => (S.A(tk) || {}).nome || tk;
  S.grupo = (tk) => (S.uni === "besst" && S.A(tk) && S.A(tk).grupo_besst) || S.L(tk).Setor || "—";
  S.nota = (tk) => (((S.A(tk) || {}).notas) || {}).Nota;
  S.deprimida = (l) => String(l["Sr. Mercado"] || "").startsWith("Sr. Mercado deprimido");

  // Detalhes de uma ação (dados/acoes/TK.js), carregados sob demanda por <script> (funciona até sem servidor).
  window.ACAO_CARREGADA = (obj) => {
    S._det[obj.ticker] = obj;
    (S._pend[obj.ticker] || []).forEach((f) => f[0](obj));
    delete S._pend[obj.ticker];
  };
  S.detalhe = (tk) => new Promise((ok, erro) => {
    if (S._det[tk]) return ok(S._det[tk]);
    if (S._pend[tk]) return S._pend[tk].push([ok, erro]);
    S._pend[tk] = [[ok, erro]];
    const s = document.createElement("script");
    s.src = "dados/acoes/" + encodeURIComponent(tk) + ".js?v=" + encodeURIComponent(S.D.meta.gerado);
    s.onerror = () => { (S._pend[tk] || []).forEach((f) => f[1](new Error("sem dados"))); delete S._pend[tk]; };
    document.head.appendChild(s);
  });

  // ---------------------------------------------------------------- pedaços de HTML
  S.lnk = (tk) => `<a class="tk" href="#acao/${encodeURIComponent(tk)}">${S.esc(tk)}</a>`;
  S.chip = (txt, cor) => `<span class="chip" style="--c:${cor || "var(--cinza)"}">${txt}</span>`;
  S.sec = (titulo, cnt) => `<h2 class="sec">${titulo}${cnt != null ? ` <span class="cnt">${cnt}</span>` : ""}</h2>`;
  S.cap = (t) => `<p class="cap">${t}</p>`;
  S.vazio = (t) => `<div class="vazio">${t}</div>`;
  S.aviso = (t, cor) => `<div class="aviso" style="--c:${cor || "var(--azul)"}">${t}</div>`;
  S.k = (itens, n) => `<div class="k${n === "3m" ? " k3m" : ""}" style="--n:${n === "3m" ? 3 : n || itens.length}">` +
    itens.map((x) => `<div><small>${x.r}</small><b style="${x.c ? `color:${x.c};` : ""}${x.w ? "white-space:normal;font-size:.95rem" : ""}">${x.v}</b>${x.i ? `<i>${x.i}</i>` : ""}</div>`)
      .join("") + "</div>";
  S.bar = (p, cor) => `<div class="bar"><span style="width:${S.clip(p || 0, 0, 100).toFixed(1)}%;--c:${cor || "var(--azul)"}"></span></div>`;
  S.notaCor = (n) => (!S.ok(n) ? "var(--cinza)" : n >= 70 ? "var(--verde)" : n >= 50 ? "var(--azul)" : n >= 35 ? "var(--ambar)" : "var(--verm)");
  S.notaHtml = (n) => `<span class="nota" style="--c:${S.notaCor(n)}" title="Nota de 0 a 100">${S.ok(n) ? Math.round(n) : "—"}</span>`;
  S.selos = (l) => {
    const out = [];
    if (l["Aprovada Graham"]) out.push(S.chip("📘 " + S.esc(l.Graham || "Graham"), "var(--azul)"));
    if (l["Bazin aprovada"]) out.push(S.chip("📗 Bazin ✓", "var(--verde)"));
    if (S.deprimida(l)) out.push(S.chip("🎭 Sr. Mercado deprimido", "var(--roxo)"));
    return out.join("");
  };
  S.limite = (l) => {
    const v = [];
    if (l["Aprovada Graham"] && S.ok(l["Nº de Graham (R$)"])) v.push(l["Nº de Graham (R$)"]);
    if (l["Bazin aprovada"] && S.ok(l["Preço teto Bazin (R$)"])) v.push(l["Preço teto Bazin (R$)"]);
    return v.length ? Math.min(...v) : NaN;
  };
  S.regua = (l, lim) => {
    const preco = l["Preço (R$)"], mn = l["Mín. 52s (R$)"], mx = l["Máx. 52s (R$)"];
    const vals = [preco, lim, mn, mx].filter((v) => S.ok(v) && v > 0);
    if (vals.length < 2) return "";
    const lo = Math.min(...vals) * 0.95, hi = Math.max(...vals) * 1.03;
    const p = (v) => S.clip((v - lo) / (hi - lo) * 100, 0, 100).toFixed(1);
    return `<div class="regua" title="Mínima e máxima de 52 semanas, preço máximo de compra (verde) e preço de hoje">
      <div class="tr"></div>${S.ok(mn) ? `<div class="mk" style="left:${p(mn)}%"></div>` : ""}${S.ok(mx) ? `<div class="mk" style="left:${p(mx)}%"></div>` : ""}
      ${S.ok(lim) ? `<div class="mk lim" style="left:${p(lim)}%"></div>` : ""}<div class="pt" style="left:${p(preco)}%"></div></div>
      <div class="regua-l">${[[mn, `mín. ${S.brl(mn)}`, ""], [lim, `comprar até ${S.brl(lim)}`, "color:var(--verde);font-weight:700"], [mx, `máx. ${S.brl(mx)}`, ""]]
        .filter((x) => S.ok(x[0])).sort((a, b) => a[0] - b[0]).map((x) => `<span style="${x[2]}">${x[1]}</span>`).join("")}</div>`;
  };

  // ---------------------------------------------------------------- gráficos
  let nG = 0;
  S.largura = (folga = 32) => {
    const p = document.getElementById("pagina");
    return Math.max(260, Math.min(940, (p ? p.clientWidth : 360) - folga));
  };
  function passo(min, max, n) {
    const bruto = (max - min) / n || 1, mag = Math.pow(10, Math.floor(Math.log10(bruto)));
    const f = bruto / mag;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * mag;
  }
  /** Linhas no tempo, todas no mesmo eixo. series: [{nome, cor, v:[...], tracejado, area, larg}]
      Segue o método de gráficos: linhas de 2 px, grade em fio, referência tracejada cinza com nome e valor,
      ponto e valor no fim de cada linha (o texto fica na cor do texto; o ponto colorido diz de quem é). */
  S.grafLinhas = (o) => {
    const id = "g" + ++nG, W = o.w || S.largura(o.folga), H = o.h || 220;
    const n = o.datas.length;
    const fmt = o.fmt || ((v) => S.num(v, 0)), fmtFim = o.fmtFim || o.fmtTip || fmt;
    const fins = o.fim === false ? [] : o.series.map((s, si) => {
      let u = -1;
      s.v.forEach((x, i) => { if (S.ok(x)) u = i; });
      return u < 0 ? null : { si, i: u, v: s.v[u], txt: String((s.fmtFim || fmtFim)(s.v[u])) };
    }).filter(Boolean);
    const largTxt = (t) => t.length * 6.9 + 4;
    const pl = o.padL || 48, pr = fins.length ? 14 + Math.max(...fins.map((f) => largTxt(f.txt))) : 10;
    const pt = 12, pb = 24, iw = W - pl - pr, ih = H - pt - pb;
    let vals = [];
    o.series.forEach((s) => s.v.forEach((x) => S.ok(x) && vals.push(x)));
    (o.refs || []).forEach((r) => S.ok(r.v) && vals.push(r.v));
    let lo = o.ymin != null ? o.ymin : Math.min(...vals), hi = o.ymax != null ? o.ymax : Math.max(...vals);
    if (!(hi > lo)) { hi = lo + 1; lo -= 1; }
    const st = passo(lo, hi, o.nTicks || 4);
    if (o.ymin == null) lo = Math.floor(lo / st) * st;
    if (o.ymax == null) hi = Math.ceil(hi / st) * st;
    const X = (i) => pl + (n > 1 ? (i / (n - 1)) * iw : iw / 2), Y = (v) => pt + ih - ((v - lo) / (hi - lo)) * ih;
    let g = "", topo = "";
    (o.faixas || []).forEach((f) => {
      const y1 = Y(Math.min(hi, f.ate)), y2 = Y(Math.max(lo, f.de));
      if (y2 > y1) g += `<rect x="${pl}" y="${y1.toFixed(1)}" width="${iw}" height="${(y2 - y1).toFixed(1)}" fill="${f.cor}" opacity=".09"/>`;
    });
    for (let v = lo; v <= hi + st / 1e6; v += st) {
      g += `<line class="grade-l" x1="${pl}" x2="${pl + iw}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/>` +
        `<text x="${pl - 6}" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${S.esc(fmt(v, true))}</text>`;
    }
    if (o.zero && lo < 0 && hi > 0) g += `<line class="zero" x1="${pl}" x2="${pl + iw}" y1="${Y(0)}" y2="${Y(0)}"/>`;
    const nx = Math.max(2, Math.min(5, Math.floor(iw / 95)));
    const span = n > 1 ? S.dias(o.datas[0], o.datas[n - 1]) : 0;
    for (let k = 0; k < nx; k++) {
      const i = Math.round((k / (nx - 1)) * (n - 1)), d = o.datas[i];
      const txt = span > 400 ? S.mesAno(d) : span > 60 ? S.dm(d) + "/" + d.slice(2, 4) : S.dm(d);
      g += `<text x="${X(i).toFixed(1)}" y="${H - 6}" text-anchor="${k === 0 ? "start" : k === nx - 1 ? "end" : "middle"}">${txt}</text>`;
    }
    // referências: por baixo das linhas de dados; o rótulo (nome e valor) vai por cima, com contorno, para não ser riscado
    const refs = (o.refs || []).filter((r) => S.ok(r.v) && r.v >= lo && r.v <= hi).map((r) => Object.assign({ y: Y(r.v) }, r)).sort((a, b) => a.y - b.y);
    refs.forEach((r, k) => {
      const abaixo = k > 0 && r.y - refs[k - 1].y < 17;
      g += `<line class="ref" x1="${pl}" x2="${pl + iw}" y1="${r.y.toFixed(1)}" y2="${r.y.toFixed(1)}"/>`;
      topo += `<text class="ref" x="${(pl + iw - 2).toFixed(1)}" y="${(abaixo ? r.y + 14 : r.y - 5).toFixed(1)}" text-anchor="end">${S.esc(r.nome + " " + (r.fmt || fmtFim)(r.v))}</text>`;
    });
    o.series.forEach((s, si) => {
      let d = "", ab = false, primeiro = null, ult = null;
      s.v.forEach((v, i) => {
        if (!S.ok(v)) { ab = false; return; }
        d += (ab ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1);
        ab = true;
        if (primeiro == null) primeiro = i;
        ult = i;
      });
      if (s.area && primeiro != null) {
        const base = Y(S.clip(s.base != null ? s.base : lo, lo, hi));
        g += `<path d="${d}L${X(ult).toFixed(1)} ${base}L${X(primeiro).toFixed(1)} ${base}Z" fill="${s.cor}" opacity=".1"/>`;
      }
      g += `<path d="${d}" fill="none" stroke="${s.cor}" stroke-width="${s.larg || 2}" stroke-linejoin="round" stroke-linecap="round"${s.tracejado ? ' stroke-dasharray="4 4"' : ""}/>`;
    });
    // fim das linhas: ponto com anel da cor do cartão e o último valor; se dois valores se encostam, fica só o da linha principal
    const princ = o.series.reduce((m, s, si) => ((s.larg || 2) > (o.series[m].larg || 2) ? si : m), 0);
    const mostrar = [];
    fins.slice().sort((a, b) => (a.si === princ ? -1 : b.si === princ ? 1 : a.si - b.si)).forEach((f) => {
      if (mostrar.every((m) => Math.abs(Y(m.v) - Y(f.v)) >= 14)) mostrar.push(f);
    });
    fins.forEach((f) => {
      topo += `<circle class="fimpt" cx="${X(f.i).toFixed(1)}" cy="${Y(f.v).toFixed(1)}" r="4" fill="${o.series[f.si].cor}"/>`;
      if (mostrar.includes(f)) topo += `<text class="fimv" x="${(X(f.i) + 8).toFixed(1)}" y="${(Y(f.v) + 4).toFixed(1)}">${S.esc(f.txt)}</text>`;
    });
    g += topo;
    o.series.forEach((s, si) => { g += `<circle class="pt pt${si}" r="4" fill="${s.cor}" opacity="0"/>`; });
    g += `<line class="cruz" x1="0" x2="0" y1="${pt}" y2="${pt + ih}"/>`;
    S._g[id] = { o, X, Y, W, pl, iw, n, fmt };
    const leg = o.legenda === false || o.series.length < 2 ? "" : `<div class="leg">${o.series.map((s) =>
      `<span><i class="${s.tracejado ? "tr" : ""}" style="background:${s.cor};--c:${s.cor}"></i>${S.esc(s.nome)}</span>`).join("")}</div>`;
    const resumo = (o.rotulo || "gráfico") + (fins.length ? ". Último valor: " + fins.map((f) => o.series[f.si].nome + " " + f.txt).join(", ") : "") +
      (refs.length ? ". Referências: " + refs.map((r) => r.nome + " " + (r.fmt || fmtFim)(r.v)).join(", ") : "");
    return `<div class="gl" data-g="${id}" tabindex="0" aria-label="${S.esc(resumo)}. Use as setas para ler os valores."><svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${S.esc(resumo)}">${g}</svg><div class="tip" aria-live="polite"></div></div>${leg}`;
  };
  // cruz e dica: o dedo (ou o mouse) só precisa chegar perto da data; as setas do teclado andam dia a dia
  function mostrarEm(el, G, i) {
    const svg = el.querySelector("svg"), r = svg.getBoundingClientRect(), esc = G.W / r.width;
    el._i = i;
    const xi = G.X(i), cruz = svg.querySelector(".cruz");
    cruz.setAttribute("x1", xi); cruz.setAttribute("x2", xi); cruz.style.opacity = 1;
    let linhas = "";
    G.o.series.forEach((s, si) => {
      const c = svg.querySelector(".pt" + si), v = s.v[i];
      if (S.ok(v)) {
        c.setAttribute("cx", xi); c.setAttribute("cy", G.Y(v)); c.style.opacity = 1;
        linhas += `<div><i style="background:${s.cor}"></i><b>${S.esc((s.fmtTip || G.o.fmtTip || G.fmt)(v))}</b> <span class="mut">${S.esc(s.nome)}</span></div>`;
      } else c.style.opacity = 0;
    });
    const tip = el.querySelector(".tip");
    tip.innerHTML = `<div class="mut">${S.dmy(G.o.datas[i])}${G.o.extraTip ? " " + G.o.extraTip(i) : ""}</div>${linhas}`;
    tip.style.opacity = 1;
    const px = xi / esc, larg = tip.offsetWidth;
    tip.style.left = (px + 12 + larg > r.width ? Math.max(0, px - larg - 12) : px + 12) + "px";
    tip.style.top = "4px";
  }
  function moverGrafico(ev) {
    const el = ev.target.closest && ev.target.closest(".gl");
    if (!el) return;
    const G = S._g[el.dataset.g];
    if (!G) return;
    const r = el.querySelector("svg").getBoundingClientRect(), x = (ev.clientX - r.left) * (G.W / r.width);
    mostrarEm(el, G, S.clip(Math.round(((x - G.pl) / G.iw) * (G.n - 1)), 0, G.n - 1));
  }
  function sairGrafico(ev) {
    const el = ev.target.closest && ev.target.closest(".gl");
    if (!el) return;
    el.querySelector(".tip").style.opacity = 0;
    S.$$(".pt,.cruz", el).forEach((c) => (c.style.opacity = 0));
  }
  document.addEventListener("keydown", (ev) => {
    const el = ev.target.closest && ev.target.closest(".gl");
    const G = el && S._g[el.dataset.g];
    if (!G || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(ev.key)) return;
    ev.preventDefault();
    const i = el._i == null ? G.n - 1 : el._i, passo = ev.shiftKey ? 10 : 1;
    mostrarEm(el, G, S.clip(ev.key === "Home" ? 0 : ev.key === "End" ? G.n - 1 : i + (ev.key === "ArrowLeft" ? -passo : passo), 0, G.n - 1));
  });
  document.addEventListener("focusin", (ev) => {
    const el = ev.target.classList && ev.target.classList.contains("gl") ? ev.target : null;
    const G = el && S._g[el.dataset.g];
    if (G) mostrarEm(el, G, el._i == null ? G.n - 1 : el._i);
  });
  document.addEventListener("focusout", (ev) => { if (ev.target.classList && ev.target.classList.contains("gl")) sairGrafico(ev); });
  document.addEventListener("pointermove", moverGrafico);
  document.addEventListener("pointerdown", moverGrafico);
  document.addEventListener("pointerout", (ev) => { if (ev.pointerType === "mouse") sairGrafico(ev); });

  /** Minigráfico de linha. fim = ponto no último valor (com anel da cor do cartão) e véu de área a 10%. */
  S.spark = (vals, cor, w = 120, h = 34, fim = false) => {
    const v = vals.filter(S.ok);
    if (v.length < 2) return "";
    const lo = Math.min(...v), hi = Math.max(...v), r = hi - lo || 1, m = fim ? 6 : 1;
    const xy = v.map((x, i) => [(i / (v.length - 1)) * (w - 2 * m) + m, h - m - ((x - lo) / r) * (h - 2 * m)]);
    const pts = xy.map(([x, y]) => x.toFixed(1) + "," + y.toFixed(1)).join(" ");
    const [ux, uy] = xy[xy.length - 1];
    return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">` +
      (fim ? `<polygon points="${m},${h} ${pts} ${ux.toFixed(1)},${h}" fill="${cor}" opacity=".1"/>` : "") +
      `<polyline points="${pts}" fill="none" stroke="${cor}" stroke-width="${fim ? 2 : 1.8}" stroke-linejoin="round" stroke-linecap="round"/>` +
      (fim ? `<circle cx="${ux.toFixed(1)}" cy="${uy.toFixed(1)}" r="4" fill="${cor}" stroke="var(--card)" stroke-width="2"/>` : "") + "</svg>";
  };
  /** Colunas verticais em HTML: itens [{r: rótulo, v: valor, c: cor, t: texto do topo}] */
  S.colunas = (itens, fmt, altura) => {
    const mx = Math.max(...itens.map((x) => Math.abs(x.v) || 0), 1e-9);
    return `<div class="cols" style="height:${altura || 120}px">${itens.map((x) =>
      `<div title="${S.esc(x.r + ": " + (fmt || S.brl)(x.v))}"><u>${x.t != null ? x.t : ""}</u><span style="height:${(Math.abs(x.v) / mx * 100).toFixed(1)}%;--c:${x.c || "var(--verde)"}"></span><em>${S.esc(x.r)}</em></div>`).join("")}</div>`;
  };
  /** Termômetro em semicírculo de 0 a 100. faixas: [[limite, nome, cor]] */
  S.gauge = (v, faixas) => {
    const W = 220, H = 130, cx = 110, cy = 112, R = 92, ri = 64;
    const pol = (val, r) => { const a = Math.PI * (1 - val / 100); return [cx + r * Math.cos(a), cy - r * Math.sin(a)]; };
    let g = "", de = 0;
    faixas.forEach(([ate, , cor]) => {
      const a = Math.min(ate, 100), [x1, y1] = pol(de, R), [x2, y2] = pol(a, R), [x3, y3] = pol(a, ri), [x4, y4] = pol(de, ri);
      g += `<path d="M${x1} ${y1}A${R} ${R} 0 0 1 ${x2} ${y2}L${x3} ${y3}A${ri} ${ri} 0 0 0 ${x4} ${y4}Z" fill="${cor}" opacity=".85" stroke="var(--card)" stroke-width="2"/>`;
      de = a;
    });
    const [nx, ny] = pol(S.clip(v, 0, 100), R - 4);
    g += `<line x1="${cx}" y1="${cy}" x2="${nx}" y2="${ny}" stroke="var(--tx)" stroke-width="4" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="8" fill="var(--tx)"/>`;
    g += `<text x="16" y="${H - 2}" style="font-size:10px">eufórico</text><text x="${W - 16}" y="${H - 2}" text-anchor="end" style="font-size:10px">deprimido</text>`;
    return `<div class="gl" style="max-width:240px;margin:0 auto"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Humor ${Math.round(v)} de 100">${g}</svg></div>`;
  };
  /** Gráfico de área do Ibovespa (igual ao do app principal): máxima, mínima, datas embaixo e toque para ver o valor de cada dia. */
  let nIb = 0;
  S._ib = {};
  const txIb = (x) => (x < 10 ? 4 : x > 90 ? 96 : 50);          // rótulos perto das bordas não saem do gráfico
  S.ibGraf = (v, ds, tit, fdat, fx) => {
    const n = v.length;
    if (n < 2) return "";
    const lo = Math.min(...v), hi = Math.max(...v), rng = hi - lo || 1;
    const xs = v.map((_, i) => (i / (n - 1)) * 100), ys = v.map((x) => 8 + ((hi - x) / rng) * 84);
    const chg = (v[n - 1] / v[0] - 1) * 100, cor = chg >= 0 ? "var(--verde)" : "var(--verm)", id = "ib" + ++nIb;
    const pts = xs.map((x, i) => (x * 10).toFixed(1) + "," + ys[i].toFixed(2)).join(" ");
    const imx = v.indexOf(hi), imn = v.indexOf(lo);
    S._ib[id] = { v, ds, xs, ys, fdat };
    let h = `<div class="igh"><span>${S.esc(tit)}</span><b style="--c:${cor}">${S.pct(chg, 1)}</b></div>
      <div class="igp" data-ib="${id}" role="img" aria-label="${S.esc(`Ibovespa, ${tit.toLowerCase()}: ${S.pct(chg, 1)}; máxima ${S.num(hi, 0)} em ${fdat(ds[imx])}, mínima ${S.num(lo, 0)} em ${fdat(ds[imn])}`)}">
      <div class="igl" style="top:8%"></div><div class="igl" style="top:50%"></div><div class="igl" style="top:92%"></div>
      <svg viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="${id}g" x1="0" x2="0" y1="0" y2="1">
      <stop offset="0" style="stop-color:${cor};stop-opacity:.3"/><stop offset="1" style="stop-color:${cor};stop-opacity:0"/></linearGradient></defs>
      <polygon points="0,100 ${pts} 1000,100" fill="url(#${id}g)"/>
      <polyline points="${pts}" fill="none" style="stroke:${cor}" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>`;
    [[imx, "máx", true], [imn, "mín", false]].forEach(([j, rot, cima]) => {
      h += `<i class="dt" style="left:${xs[j].toFixed(2)}%;top:${ys[j].toFixed(2)}%"></i><span class="mk" style="left:${xs[j].toFixed(2)}%;top:${ys[j].toFixed(2)}%;` +
        `transform:translate(-${txIb(xs[j])}%,${cima ? "calc(-100% - 7px)" : "7px"})">${rot} ${S.num(v[j], 0)}</span>`;
    });
    h += `<i class="dt f" style="left:100%;top:${ys[n - 1].toFixed(2)}%;background:${cor}"></i>`;
    [0.1, 0.37, 0.63, 0.9].forEach((f) => {
      const j = Math.round(f * (n - 1));
      h += `<span class="xl" style="left:${xs[j].toFixed(2)}%;transform:translateX(-${txIb(xs[j])}%)">${S.esc(fx(ds[j]))}</span>`;
    });
    return h + `<i class="hvl"></i><i class="hvd" style="background:${cor}"></i><b class="hvb"></b></div>`;
  };
  function ibToque(ev) {
    const el = ev.target.closest && ev.target.closest(".igp");
    if (!el) {
      if (ev.type === "pointerdown") S.$$(".igp.ver").forEach((e) => e.classList.remove("ver"));
      return;
    }
    const G = S._ib[el.dataset.ib];
    if (!G) return;
    const r = el.getBoundingClientRect(), i = Math.round(S.clip((ev.clientX - r.left) / r.width, 0, 1) * (G.v.length - 1));
    const x = G.xs[i].toFixed(2) + "%";
    el.classList.add("ver");
    el.querySelector(".hvl").style.left = x;
    const d = el.querySelector(".hvd");
    d.style.left = x; d.style.top = G.ys[i].toFixed(2) + "%";
    const b = el.querySelector(".hvb");
    b.style.left = x; b.style.transform = `translateX(-${txIb(G.xs[i])}%)`;
    b.textContent = G.fdat(G.ds[i]) + " · " + S.num(G.v[i], 0);
  }
  document.addEventListener("pointerdown", ibToque);
  document.addEventListener("pointermove", ibToque);
  document.addEventListener("pointerout", (ev) => {
    const el = ev.pointerType === "mouse" && ev.target.closest && ev.target.closest(".igp");
    if (el && !el.contains(ev.relatedTarget)) el.classList.remove("ver");
  });

  /** Medidor em semicírculo do humor (0 = eufórico à esquerda, 100 = deprimido à direita), igual ao do app principal. */
  S.medidor = (valor, faixas) => {
    const cx = 60, cy = 60, r = 48;
    const pt = (ang, rr = r) => { const a = (ang * Math.PI) / 180; return [cx + rr * Math.cos(a), cy - rr * Math.sin(a)]; };
    let h = `<svg viewBox="0 0 120 72" role="img" aria-label="Humor ${Math.round(valor)} de 100">`;
    faixas.forEach((f, k) => {
      const [x1, y1] = pt(180 - k * 36 - 1.6), [x2, y2] = pt(180 - (k + 1) * 36 + 1.6);
      h += `<path d="M${x1.toFixed(2)} ${y1.toFixed(2)} A${r} ${r} 0 0 1 ${x2.toFixed(2)} ${y2.toFixed(2)}" fill="none" stroke="${f[2]}" stroke-width="11" opacity=".9"/>`;
    });
    const [xn, yn] = pt(180 - S.clip(valor, 0, 100) * 1.8, r - 15);
    return h + `<line x1="${cx}" y1="${cy}" x2="${xn.toFixed(2)}" y2="${yn.toFixed(2)}" stroke="currentColor" stroke-width="3.2" stroke-linecap="round"/>` +
      `<circle cx="${cx}" cy="${cy}" r="5.5" fill="currentColor"/><text x="4" y="71" font-size="7.5" fill="currentColor" opacity=".6">eufórico</text>` +
      `<text x="116" y="71" font-size="7.5" fill="currentColor" opacity=".6" text-anchor="end">deprimido</text></svg>`;
  };

  /** Radar das 6 notas: vals e med em 0–100 */
  S.radar = (eixos, vals, med) => {
    const W = 300, H = 250, cx = 150, cy = 125, R = 80, n = eixos.length;
    const pt = (i, v) => { const a = -Math.PI / 2 + (i * 2 * Math.PI) / n; return [cx + (R * v / 100) * Math.cos(a), cy + (R * v / 100) * Math.sin(a)]; };
    let g = "";
    [25, 50, 75, 100].forEach((v) => (g += `<polygon points="${eixos.map((_, i) => pt(i, v).join(",")).join(" ")}" fill="none" stroke="var(--ln)"/>`));
    eixos.forEach((e, i) => {
      const [x, y] = pt(i, 100), [lx, ly] = pt(i, 122);
      g += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="var(--ln2)"/>` +
        `<text x="${lx}" y="${ly + 4}" text-anchor="${Math.abs(lx - cx) < 8 ? "middle" : lx > cx ? "start" : "end"}" style="font-size:10.5px">${S.esc(e)}</text>`;
    });
    if (med) g += `<polygon points="${eixos.map((e, i) => pt(i, med[i] || 0).join(",")).join(" ")}" fill="none" stroke="var(--cinza)" stroke-width="1.5" stroke-dasharray="4 3"/>`;
    g += `<polygon points="${eixos.map((e, i) => pt(i, vals[i] || 0).join(",")).join(" ")}" fill="var(--roxo)" fill-opacity=".18" stroke="var(--roxo)" stroke-width="2"/>`;
    return `<div class="gl" style="max-width:330px;margin:0 auto"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Raio-X em 6 notas">${g}</svg></div>`;
  };
})();
