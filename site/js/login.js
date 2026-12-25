/* Senhor Mercado (site): tela de entrada.
   O site é estático, então a senha é conferida no próprio navegador: o resumo PBKDF2-SHA256 do usuário e da senha
   digitados tem de bater com o de js/acesso.js. Isso barra quem abre o site, mas não esconde os arquivos de dados
   de quem os baixa direto (são dados públicos de Yahoo, CVM e B3; a carteira fica só no aparelho). */
(function () {
  "use strict";
  const S = window.S;
  const ITER = 300000;
  const K_LOCAL = "sm_acesso_local", K_SESSAO = "sm_sessao", K_FALHAS = "sm_falhas";
  const DIAS_LEMBRAR = 30, HORAS_SESSAO = 12, MAX_FALHAS = 5, ESPERA_S = 30;

  // ---------------------------------------------------------------- SHA-256 e PBKDF2 em JavaScript puro
  // Usados quando o navegador não oferece crypto.subtle (por exemplo, num endereço http:// da rede local).
  // Dão o mesmo resultado do WebCrypto e do hashlib.pbkdf2_hmac do Python.
  const K = new Int32Array([
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]);
  const IV = new Int32Array([0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]);
  const W = new Int32Array(64);

  function bloco(st) {                       // processa W[0..15] sobre o estado st
    for (let i = 16; i < 64; i++) {
      const x = W[i - 15], y = W[i - 2];
      const s0 = ((x >>> 7) | (x << 25)) ^ ((x >>> 18) | (x << 14)) ^ (x >>> 3);
      const s1 = ((y >>> 17) | (y << 15)) ^ ((y >>> 19) | (y << 13)) ^ (y >>> 10);
      W[i] = (W[i - 16] + s0 + W[i - 7] + s1) | 0;
    }
    let a = st[0], b = st[1], c = st[2], d = st[3], e = st[4], f = st[5], g = st[6], h = st[7];
    for (let i = 0; i < 64; i++) {
      const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
      const t1 = (h + S1 + ((e & f) ^ (~e & g)) + K[i] + W[i]) | 0;
      const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
      const t2 = (S0 + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      h = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
    }
    st[0] = (st[0] + a) | 0; st[1] = (st[1] + b) | 0; st[2] = (st[2] + c) | 0; st[3] = (st[3] + d) | 0;
    st[4] = (st[4] + e) | 0; st[5] = (st[5] + f) | 0; st[6] = (st[6] + g) | 0; st[7] = (st[7] + h) | 0;
  }
  function estado64(bytes) {                 // estado depois de um bloco de 64 bytes, sem fechar o resumo
    const st = Int32Array.from(IV), dv = new DataView(bytes.buffer);
    for (let i = 0; i < 16; i++) W[i] = dv.getInt32(i * 4);
    bloco(st);
    return st;
  }
  function sha(ini, bytes, antes) {          // resumo de `bytes`, continuando de um estado que já leu `antes` bytes
    const st = Int32Array.from(ini), n = bytes.length, bits = (antes + n) * 8;
    const m = new Uint8Array(((n + 9 + 63) >> 6) << 6), dv = new DataView(m.buffer);
    m.set(bytes); m[n] = 0x80;
    dv.setUint32(m.length - 8, Math.floor(bits / 0x100000000));
    dv.setUint32(m.length - 4, bits >>> 0);
    for (let o = 0; o < m.length; o += 64) {
      for (let i = 0; i < 16; i++) W[i] = dv.getInt32(o + i * 4);
      bloco(st);
    }
    return st;
  }
  function sha32(ini, p) {                   // resumo de 32 bytes depois de um bloco de 64: cabe num bloco só
    const st = Int32Array.from(ini);
    for (let i = 0; i < 8; i++) W[i] = p[i];
    W[8] = 0x80000000; W[9] = W[10] = W[11] = W[12] = W[13] = W[14] = 0; W[15] = 768;
    bloco(st);
    return st;
  }
  const bytesDe = (st) => { const b = new Uint8Array(32), dv = new DataView(b.buffer); st.forEach((w, i) => dv.setInt32(i * 4, w)); return b; };
  function pbkdf2Js(senha, salt, iter) {
    const k = senha.length > 64 ? bytesDe(sha(IV, senha, 0)) : senha;
    const ip = new Uint8Array(64), op = new Uint8Array(64);
    for (let i = 0; i < 64; i++) { const b = k[i] || 0; ip[i] = b ^ 0x36; op[i] = b ^ 0x5c; }
    const sI = estado64(ip), sO = estado64(op);
    const msg = new Uint8Array(salt.length + 4);
    msg.set(salt); msg[salt.length + 3] = 1;
    let u = sha32(sO, sha(sI, msg, 64));
    const t = Int32Array.from(u);
    for (let i = 1; i < iter; i++) {
      u = sha32(sO, sha32(sI, u));
      for (let j = 0; j < 8; j++) t[j] ^= u[j];
    }
    return bytesDe(t);
  }
  async function pbkdf2(senha, salt, iter) {
    const sub = window.isSecureContext && window.crypto && window.crypto.subtle;
    if (sub) {
      try {
        const k = await sub.importKey("raw", senha, "PBKDF2", false, ["deriveBits"]);
        return new Uint8Array(await sub.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations: iter }, k, 256));
      } catch (e) { /* segue no JavaScript puro */ }
    }
    await new Promise((r) => setTimeout(r, 30));   // deixa a tela mostrar "Conferindo…"
    return pbkdf2Js(senha, salt, iter);
  }
  const hex = (b) => Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
  const deHex = (h) => new Uint8Array(h.match(/../g).map((x) => parseInt(x, 16)));
  // O usuário não diferencia maiúsculas; a senha, sim. Os dois entram juntos no resumo.
  const segredo = (u, s) => new TextEncoder().encode(String(u).normalize("NFC").trim().toLowerCase() + "\u0000" + String(s).normalize("NFC"));

  // ---------------------------------------------------------------- configuração e sessão
  const A = (S.acesso = { ITER, _pbkdf2Js: pbkdf2Js, _pbkdf2: pbkdf2, _segredo: segredo, _hex: hex });
  const valido = (c) => !!c && typeof c === "object" && /^[0-9a-f]{64}$/.test(c.hash) && /^[0-9a-f]{16,}$/.test(c.salt) && c.iter >= 1000;
  const ler = (st, k) => { try { return JSON.parse(st.getItem(k)); } catch (e) { return null; } };
  const gravar = (st, k, v) => { try { st.setItem(k, JSON.stringify(v)); } catch (e) { /* armazenamento bloqueado */ } };
  const apagar = (st, k) => { try { st.removeItem(k); } catch (e) { /* idem */ } };

  A.global = () => (valido(window.SM_ACESSO) ? window.SM_ACESSO : null);     // js/acesso.js: vale para todos
  A.local = () => { const c = ler(localStorage, K_LOCAL); return valido(c) ? c : null; };   // criada neste aparelho
  A.config = () => A.global() || A.local();
  A.conferir = async (u, s, c = A.config()) => !!c && hex(await pbkdf2(segredo(u, s), deHex(c.salt), c.iter)) === c.hash;
  A.novo = async (u, s) => {
    const salt = crypto.getRandomValues(new Uint8Array(16));
    return { v: 1, alg: "PBKDF2-SHA256", iter: ITER, salt: hex(salt), hash: hex(await pbkdf2(segredo(u, s), salt, ITER)) };
  };
  A.arquivo = (c) => {
    const d = new Date(), dd = (n) => String(n).padStart(2, "0");
    return `// Acesso ao site Senhor Mercado, gerado em ${dd(d.getDate())}/${dd(d.getMonth() + 1)}/${d.getFullYear()}.\n` +
      "// Guarda só um resumo (PBKDF2-SHA256) do usuário e da senha; a senha não fica gravada.\n" +
      "// Para trocar, rode  python site/definir_senha.py  ou use o botão 🔑 da tela de entrada.\n" +
      `window.SM_ACESSO = ${JSON.stringify(c)};\n`;
  };
  A.sessao = () => {
    for (const [st, lembrar] of [[sessionStorage, false], [localStorage, true]]) {
      const x = ler(st, K_SESSAO);
      if (x && x.ate > Date.now()) return Object.assign({}, x, { lembrar });
    }
    return null;
  };
  A.liberado = () => {
    const c = A.config(), x = A.sessao();
    return !!c && !!x && x.h === c.hash.slice(0, 24);   // trocar a senha desconecta todo mundo
  };
  function abrirSessao(c, u, lembrar) {
    apagar(sessionStorage, K_SESSAO); apagar(localStorage, K_SESSAO);
    const ate = Date.now() + (lembrar ? DIAS_LEMBRAR * 864e5 : HORAS_SESSAO * 36e5);
    gravar(lembrar ? localStorage : sessionStorage, K_SESSAO, { h: c.hash.slice(0, 24), u, ate });
  }
  A.sair = () => { apagar(sessionStorage, K_SESSAO); apagar(localStorage, K_SESSAO); location.reload(); };

  const falhas = () => ler(localStorage, K_FALHAS) || { n: 0, ate: 0 };
  function registrarFalha() {
    const f = falhas();
    f.n = (f.n || 0) + 1;
    if (f.n >= MAX_FALHAS) { f.n = 0; f.ate = Date.now() + ESPERA_S * 1000; }
    gravar(localStorage, K_FALHAS, f);
    return f;
  }

  // ---------------------------------------------------------------- tela
  let modo = "entrar", depois = null, pronto = null, verificado = false, fundoSvg = "";

  function fundo() {                          // o humor do Sr. Mercado: um gráfico que sobe e desce sem parar
    if (fundoSvg) return fundoSvg;
    let s = 11;
    const r = () => (s = (s * 16807) % 2147483647) / 2147483647, pts = [];
    for (let x = 0; x <= 1200; x += 10) {
      const y = 215 + 95 * Math.sin(x / 165 + 0.6) + 38 * Math.sin(x / 47) + (r() - 0.5) * 34;
      pts.push(`${x} ${Math.max(40, Math.min(380, y)).toFixed(1)}`);
    }
    const d = "M" + pts.join("L");
    fundoSvg = `<div class="lg-fundo" aria-hidden="true"><svg viewBox="0 0 1200 400" preserveAspectRatio="none">
      <defs><linearGradient id="lgL" x1="0" x2="1"><stop offset="0" stop-color="#8b5cf6"/><stop offset="1" stop-color="#e05252"/></linearGradient>
      <linearGradient id="lgA" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#7c3aed" stop-opacity=".26"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></linearGradient></defs>
      <path d="${d}L1200 400L0 400Z" fill="url(#lgA)"/>
      <path d="${d}" fill="none" stroke="url(#lgL)" stroke-width="2" vector-effect="non-scaling-stroke"/></svg></div>`;
    return fundoSvg;
  }

  const campoU = (ac) => `<label class="sr" for="lg-u">Usuário</label>
    <input id="lg-u" name="username" class="lg-in" placeholder="Usuário" autocomplete="${ac}" autocapitalize="none" autocorrect="off" spellcheck="false">`;
  const campoS = (id, ph, ac) => `<div class="lg-senha"><label class="sr" for="${id}">${ph}</label>
    <input id="${id}" name="${id === "lg-s" ? "password" : "password2"}" type="password" class="lg-in" placeholder="${ph}" autocomplete="${ac}">
    <button type="button" class="lg-olho" data-lg="olho" aria-label="Mostrar a senha" title="Mostrar a senha">👁</button></div>`;
  const lembrar = `<label class="lg-lembrar"><input type="checkbox" id="lg-l"> Lembrar-me</label>`;
  const textoVerif = () => verificado
    ? "<b>Verificado!</b><small>📘 Investidor, não especulador</small>"
    : "<b>Sou investidor, não especulador</b><small>Marque para confirmar</small>";
  const verif = () => `<label class="lg-verif${verificado ? " ok" : ""}"><input type="checkbox" id="lg-v"${verificado ? " checked" : ""}>
    <span class="lg-vt">${textoVerif()}</span><span class="lg-vi" aria-hidden="true">🎭</span></label>`;
  const msg = `<div class="lg-msg" id="lg-msg" role="alert" aria-live="assertive"></div>`;

  function corpo() {
    if (modo === "entrar") {
      const local = !A.global() && !!A.local();
      return `<form class="lg-cartao" data-lgf="entrar" novalidate>
        ${campoU("username")}${campoS("lg-s", "Senha", "current-password")}${lembrar}${verif()}${msg}
        <div class="lg-botoes"><button class="lg-btn" type="submit">Entrar</button>
          <button class="lg-chave" type="button" data-lg="nova" title="Criar ou trocar a senha" aria-label="Criar ou trocar a senha">🔑</button></div>
        ${local ? `<p class="lg-nota">Senha guardada só neste aparelho. Para valer em todos, gere o arquivo no 🔑 e envie ao GitHub.</p>` : ""}
      </form>`;
    }
    if (modo === "criar" || modo === "nova") {
      const criar = modo === "criar";
      return `<form class="lg-cartao" data-lgf="${modo}" novalidate>
        <div class="lg-tit"><b>${criar ? "Primeiro acesso" : "Nova senha do site"}</b>
          <small>${criar ? "Crie o usuário e a senha que vão abrir o site." :
            "Gera o arquivo <code>acesso.js</code> com o novo usuário e a nova senha. A senha atual vale até você trocar esse arquivo no GitHub."}</small></div>
        ${campoU("username")}${campoS("lg-s", "Senha (mínimo 6 caracteres)", "new-password")}${campoS("lg-s2", "Repita a senha", "new-password")}
        ${criar ? lembrar + verif() : ""}${msg}
        <div class="lg-botoes"><button class="lg-btn" type="submit">${criar ? "Criar acesso" : "Gerar arquivo"}</button></div>
      </form>`;
    }
    if (modo === "pronto") {
      const criado = pronto.criado;
      return `<div class="lg-cartao">
        <div class="lg-ok" aria-hidden="true">✅</div>
        <div class="lg-tit"><b>${criado ? "Acesso criado neste aparelho" : "Arquivo da nova senha pronto"}</b>
          <small>${criado ? "Este navegador já pede o usuário e a senha. Para pedir em todos os aparelhos, envie o arquivo ao GitHub:" :
            "Para a nova senha valer, troque o arquivo no GitHub:"}</small></div>
        <ol class="lg-passos"><li>Baixe o arquivo <code>acesso.js</code>.</li>
          <li>No GitHub, abra a pasta <code>site/js</code> do branch <code>site-navegador</code>.</li>
          <li>Toque em <b>Add file › Upload files</b>, envie o arquivo e confirme em <b>Commit changes</b>.</li>
          <li>Em um ou dois minutos o site publicado passa a pedir essa senha.</li></ol>
        <div class="lg-botoes"><button class="lg-btn sec" type="button" data-lg="baixar">⬇️ Baixar acesso.js</button>
          <button class="lg-chave" type="button" data-lg="copiar" title="Copiar o conteúdo do arquivo" aria-label="Copiar o conteúdo do arquivo">📋</button></div>
        ${msg}
        ${criado ? `<button class="lg-btn" type="button" data-lg="seguir">Entrar no site →</button>` : ""}
      </div>`;
    }
    return `<div class="lg-cartao">
      <div class="lg-tit"><b>🔑 Recuperar senha</b></div>
      <p class="lg-p">O site não tem servidor nem e-mail. A senha existe só como um código no arquivo <code>site/js/acesso.js</code>,
        então não há como reenviar a senha antiga.</p>
      <p class="lg-p">Crie uma nova e troque esse arquivo no GitHub. No computador, também dá para rodar
        <code>python site/definir_senha.py</code>.</p>
      <div class="lg-botoes"><button class="lg-btn" type="button" data-lg="nova">Criar nova senha</button></div>
    </div>`;
  }

  function desenhar(focar) {
    const el = document.getElementById("login");
    const volta = modo === "entrar" ? `<button type="button" class="lg-link" data-lg="ajuda">Recuperar senha</button>`
      : (modo === "nova" || modo === "ajuda") && A.config() ? `<button type="button" class="lg-link" data-lg="voltar">← Voltar para a entrada</button>` : "";
    el.innerHTML = `${fundo()}<div class="lg-caixa">
      <div class="lg-marca"><div class="lg-ic" aria-hidden="true">🎭</div>
        <h1 class="lg-t1">Senhor Mercado</h1><div class="lg-t2">Maníaco depressivo</div>
        <p class="lg-frase">Compre dele quando está deprimido; venda quando está eufórico.</p></div>
      ${corpo()}
      <div class="lg-links">${volta}</div>
      <div class="lg-rod">Senhor Mercado © ${new Date().getFullYear()} · 📘 Graham · 📗 Bazin</div></div>`;
    const i = el.querySelector("input.lg-in");
    if (focar && i && !window.matchMedia("(pointer: coarse)").matches) i.focus();
  }

  function liberar() {
    const el = document.getElementById("login");
    document.body.classList.remove("trancado");
    if (depois) depois();
    if (el) { el.classList.add("lg-sai"); setTimeout(() => el.remove(), 360); }
  }

  async function enviar(form) {
    const tipo = form.dataset.lgf, $ = (id) => form.querySelector("#" + id), m = $("lg-msg");
    const u = $("lg-u").value, s = $("lg-s").value;
    const erro = (t, campo) => {
      m.textContent = t; m.className = "lg-msg err";
      form.classList.remove("treme"); void form.offsetWidth; form.classList.add("treme");
      if (campo) $(campo).focus();
    };
    if (!u.trim()) return erro("Digite o usuário.", "lg-u");
    if (!s) return erro("Digite a senha.", "lg-s");
    if (tipo !== "entrar") {
      if (u.trim().length < 3) return erro("O usuário precisa ter pelo menos 3 letras.", "lg-u");
      if (s.length < 6) return erro("A senha precisa ter pelo menos 6 caracteres.", "lg-s");
      if (s !== $("lg-s2").value) return erro("As duas senhas não são iguais.", "lg-s2");
    }
    if (tipo !== "nova" && !$("lg-v").checked) return erro("Marque a verificação: “Sou investidor, não especulador”.");
    if (tipo === "entrar") {
      const f = falhas();
      if (f.ate > Date.now()) return erro(`Muitas tentativas. Tente de novo em ${Math.ceil((f.ate - Date.now()) / 1000)} s.`);
    }
    const bt = form.querySelector("[type=submit]"), txt = bt.textContent;
    bt.disabled = true;
    bt.textContent = tipo === "entrar" ? "Conferindo…" : "Gerando…";
    try {
      if (tipo === "entrar") {
        const c = A.config();
        if (await A.conferir(u, s, c)) {
          apagar(localStorage, K_FALHAS);
          abrirSessao(c, u.trim(), $("lg-l").checked);
          return liberar();
        }
        const f = registrarFalha();
        $("lg-s").value = "";
        erro(f.ate > Date.now() ? `Usuário ou senha incorretos. Muitas tentativas: espere ${ESPERA_S} s.` : "Usuário ou senha incorretos.", "lg-s");
      } else {
        const c = await A.novo(u, s);
        if (tipo === "criar") {
          gravar(localStorage, K_LOCAL, c);
          abrirSessao(c, u.trim(), $("lg-l").checked);
        }
        pronto = { c, criado: tipo === "criar" };
        modo = "pronto";
        desenhar(false);
      }
    } catch (e) {
      erro("Não deu para conferir a senha neste navegador (" + e.message + ").");
    } finally {
      if (bt.isConnected) { bt.disabled = false; bt.textContent = txt; }
    }
  }

  function copiar(texto) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(texto);
    const t = document.createElement("textarea");
    t.value = texto; t.style.position = "fixed"; t.style.opacity = "0";
    document.body.appendChild(t); t.select();
    const ok = document.execCommand("copy");
    t.remove();
    return ok ? Promise.resolve() : Promise.reject(new Error("cópia bloqueada"));
  }

  function ligar(el) {
    el.addEventListener("submit", (ev) => { ev.preventDefault(); enviar(ev.target); });
    el.addEventListener("change", (ev) => {
      if (ev.target.id !== "lg-v") return;
      verificado = ev.target.checked;
      const caixa = ev.target.closest(".lg-verif");
      caixa.classList.toggle("ok", verificado);
      caixa.querySelector(".lg-vt").innerHTML = textoVerif();
    });
    el.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-lg]");
      if (!b) return;
      const ac = b.dataset.lg;
      if (ac === "olho") {
        const i = b.parentNode.querySelector("input"), ver = i.type === "password";
        i.type = ver ? "text" : "password";
        b.textContent = ver ? "🙈" : "👁";
        b.setAttribute("aria-label", ver ? "Esconder a senha" : "Mostrar a senha");
        return;
      }
      if (ac === "baixar") {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([A.arquivo(pronto.c)], { type: "text/javascript" }));
        a.download = "acesso.js";
        document.body.appendChild(a); a.click();
        setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
        return;
      }
      if (ac === "copiar") {
        const m = el.querySelector("#lg-msg");
        copiar(A.arquivo(pronto.c)).then(
          () => { m.textContent = "Conteúdo copiado. Cole num arquivo chamado acesso.js."; m.className = "lg-msg ok"; },
          () => { m.textContent = "O navegador não deixou copiar; use o botão de baixar."; m.className = "lg-msg err"; });
        return;
      }
      if (ac === "seguir") return liberar();
      modo = ac === "voltar" ? (A.config() ? "entrar" : "criar") : ac;   // nova, ajuda, voltar
      desenhar(true);
    });
  }

  A.mostrar = (aoEntrar) => {
    depois = aoEntrar;
    modo = A.config() ? "entrar" : "criar";
    document.title = "Entrar · Senhor Mercado";
    let el = document.getElementById("login");
    if (!el) {
      el = document.createElement("div");
      el.id = "login"; el.className = "lg";
      document.body.appendChild(el);
      ligar(el);
    }
    desenhar(true);
  };
})();
