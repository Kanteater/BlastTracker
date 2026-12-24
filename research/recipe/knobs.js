// The live wire knobs (knobs.py puts this on its page). Adds a hit's two layers up again as behave.hit() does, and ports engine.finish()
document.addEventListener('DOMContentLoaded', () => {
  const SR = 44100, PRE = 90, el = i => document.getElementById(i), all = q => [...document.querySelectorAll(q)], raws = {};
  const st = {n: Object.keys(W.names)[0], v: 'recipe'}, IDS = ['lv', 'de', 'ga', 're'], FIT = [0, 100, 500, 100], mem = {}, now = () => IDS.map(i => +el(i).value), put = v => IDS.forEach((i, j) => el(i).value = v[j]), first = n => W.names[n].saved ?? FIT, one = n => W.names[n].label.split(',')[0]; let last = null, loop = null, busy = 0;
  const raw64 = w => { const s = atob(w), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return ac.decodeAudioData(u.buffer).then(b => b.getChannelData(0)); };
  const pcm = (k, w) => raws[k] ??= raw64(w);
  const awake = async () => { ac ??= new AudioContext({sampleRate: SR}); if (ac.state != 'running') await ac.resume(); };
  const knobs = () => ({lv: +el('lv').value, de: +el('de').value / 100, ga: +el('ga').value >= 500 ? null : +el('ga').value / 1000, re: +el('re').value / 1000, fin: el('fin').checked});
  const lerp = (x, X, Y) => { if (x <= X[0]) return Y[0]; const m = X.length - 1; if (x >= X[m]) return Y[m]; let i = 1; while (X[i] < x) i++; return Y[i - 1] + (Y[i] - Y[i - 1]) * (x - X[i - 1]) / (X[i] - X[i - 1]); };
  function gains(q, p, k, n) {
    const G = q.grip[p], lx = q.loose.map(Math.log), c = q.kt.map((_, j) => lerp(Math.log(k.de), lx, G.map(r => r[j]))), g = new Float32Array(n); let j = 1;
    for (let i = 0; i < n; i++) { const t = (i - PRE) / SR; while (j < q.kt.length - 1 && q.kt[j] < t) j++; const u = Math.min(1, Math.max(0, (t - q.kt[j - 1]) / (q.kt[j] - q.kt[j - 1]))); let d = k.lv + c[j - 1] + (c[j] - c[j - 1]) * u; if (k.ga !== null) { const z = (t - k.ga) / (.08 * k.re); d -= Math.min(3.2 * (z > 30 ? z : Math.log1p(Math.exp(z))), 90); } g[i] = 10 ** (d / 20); }
    return g;
  }
  function finish(y, f, d) {
    const n = y.length, s = SR / f.rate, o = PRE % s, M = Math.floor((n - 2 - o) / s) + 1, top = f.top, z = new Float64Array(M), fc = .47 * f.rate / SR, H = 48, clip = v => v / (1 + (Math.abs(v) / top) ** 20) ** .05;
    for (let k = 0; k < M; k++) { const c = o + k * s, a = Math.ceil(c - H), b = Math.floor(c + H); let v = 0; for (let i = Math.max(a, 0); i <= Math.min(b, n - 1); i++) { const x = i - c, w = .42 + .5 * Math.cos(Math.PI * x / H) + .08 * Math.cos(2 * Math.PI * x / H); v += y[i] * w * (Math.abs(x) < 1e-9 ? 2 * fc : Math.sin(2 * Math.PI * fc * x) / (Math.PI * x)); } z[k] = clip(v); }
    const w = Math.floor(.018 * f.rate), mx = new Float64Array(M), dq = []; let h = 0;
    for (let i = 0; i < M + w; i++) { if (i < M) { const v = Math.abs(z[i]); while (dq.length > h && Math.abs(z[dq[dq.length - 1]]) <= v) dq.pop(); dq.push(i); } const c = i - w; if (c >= 0) { while (dq[h] < c - w) h++; mx[c] = Math.abs(z[dq[h]]); } }
    const cs = new Float64Array(M + 1); for (let i = 0; i < M; i++) cs[i + 1] = cs[i] + mx[i];
    const v = mx.map((_, i) => { const a = Math.max(0, i - (w >> 1)), b = Math.min(M, i - (w >> 1) + w); return (cs[b] - cs[a]) / (b - a); }), vm = v.reduce((a, b) => Math.max(a, b), 1e-12), e0 = top / 2 ** (f.bits - 1) * Math.min(1, 10 ** (d / 20));
    for (let i = 0; i < M; i++) { const e = Math.max(e0 * v[i] / vm, 1e-9); z[i] = Math.round(z[i] / e) * e; }
    const out = new Float32Array(n), a = Math.exp(-2 * Math.PI * 5 / SR); let px = 0, py = 0;
    for (let i = 0; i < n; i++) { const u = (i + .5 - o) / s, j = Math.floor(u), q = Math.min(1, Math.max(0, 1 - (u - j) * s)), c = k => z[Math.min(M - 1, Math.max(0, k))], x = c(j) * (1 - q) + c(j - 1) * q; py = a * (py + x - px); px = x; out[i] = py; }
    return out;
  }
  async function hit(p, i, v = st.v, k = knobs()) {
    const q = W.names[st.n];
    if (v == 'sample') { const x = await pcm(st.n + 'x', q.x), g = q.xg * 10 ** (.21 * (p - 100) / 20) * W.norm; return x.map(s => s * g); }
    if (v == 'real') { const k = Object.keys(q.real).reduce((a, b) => Math.abs(b - p) < Math.abs(a - p) ? b : a), x = await pcm(st.n + 'real' + k, q.real[k].x), g = q.real[k].g * 10 ** (.21 * (p - 100) / 20) * W.norm; return x.map(s => s * g); }
    const h = q.hits[p + '|' + i], r = await pcm(st.n + p + i + 'r', h.r), w = await pcm(st.n + p + i + 'w', h.w), g = gains(q, p, k, r.length), f = k.fin && q.fin.rate, m = h.m * (f ? W.drive : 1); let y = new Float32Array(r.length);
    for (let j = 0; j < y.length; j++) y[j] = m * (r[j] + g[j] * w[j]);
    if (f) y = finish(y, q.fin, .21 * (p - q.at));
    const gain = h.g[f ? 1 : 0] * W.norm, F = 3000; for (let j = 0; j < y.length; j++) y[j] *= gain * Math.min(1, (y.length - j) / F); return y;
  }
  const buf_ = y => { const b = ac.createBuffer(1, y.length, SR); b.copyToChannel(y instanceof Float32Array ? y : Float32Array.from(y), 0); return b; };
  async function pattern(name) {
    const [step, steps, H, K] = W.pat[name], N = Math.round(steps * step * SR), y = new Float32Array(N), kick = await pcm('kick', W.kick), k = knobs(), v = st.v;
    for (let a = 0; a < H.length; a++) { const z = await hit(H[a][1], H[a][2], v, k), j = Math.round(H[a][0] * step * SR), nx = a + 1 < H.length ? Math.round(H[a + 1][0] * step * SR) - j : Infinity; for (let i = 0; i < z.length && i < nx + 132; i++) y[(j + i) % N] += z[i] * (i < nx ? 1 : 1 - (i - nx) / 132); }
    for (const [s, g] of K) { const j = Math.round(s * step * SR), c = .88 * g * W.kg * W.norm; for (let i = 0; i < kick.length; i++) y[(j + i) % N] += c * kick[i]; }
    return buf_(y);
  }
  function start(b, at, off, looped, fade) { const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = b; s.loop = looped; g.gain.setValueAtTime(fade ? 0 : 1, at); if (fade) g.gain.linearRampToValueAtTime(1, at + .012); s.connect(g).connect(out()); s.start(at, off); live.push(s); return {s, g}; }
  const clear = stop; stop = function () { clear(); loop = null; };
  async function refresh() {          // the knobs moved: the running beat goes on where it is, with the new sound
    if (!loop) return; const me = ++busy, name = loop.name, b = await pattern(name); if (me != busy || !loop || loop.name != name) return;
    const t = ac.currentTime + .02, off = ((t - loop.t0) % b.duration + b.duration) % b.duration; loop.now.g.gain.setValueAtTime(1, t); loop.now.g.gain.linearRampToValueAtTime(0, t + .012); loop.now.s.stop(t + .03); loop.now = start(b, t, off, true, true);
  }
  async function go(btn) {
    await awake(); const w = btn.dataset.p, me = ++busy; last = btn;
    if (W.pat[w]) { const b = await pattern(w); if (me != busy) return; stop(); const t = ac.currentTime + .05; loop = {name: w, t0: t, now: start(b, t, 0, true)}; btn.classList.add('on'); return; }
    const L = {one: [[80]], ab: [[80, 'sample'], [80, 'recipe'], [80, 'sample'], [80, 'recipe']], run: [100, 80, 60, 40, 25, 10].map(p => [p])}[w], q = []; for (const [p, v] of L) q.push(buf_(await hit(p, 0, v ?? st.v)));
    if (me != busy) return; stop(); btn.classList.add('on'); const t = ac.currentTime + .05; q.forEach((b, i) => start(b, t + i * .6, 0, false)); timers.push(setTimeout(() => btn.classList.remove('on'), ((q.length - 1) * .6 + .8) * 1000));
  }
  function show() {
    const k = knobs(), q = W.names[st.n]; el('lvo').textContent = (k.lv > 0 ? '+' : '') + k.lv + ' dB'; el('deo').textContent = Math.round(k.de * 100) + '%'; el('gao').textContent = k.ga === null ? 'off' : Math.round(k.ga * 1000) + ' ms'; el('reo').textContent = Math.round(k.re * 1000) + ' ms'; el('re').disabled = k.ga === null;
    el('say').textContent = `${q.label}: level ${el('lvo').textContent}, decay ${el('deo').textContent}, gate ${el('gao').textContent}${k.ga === null ? '' : ', release ' + el('reo').textContent}${q.fin.rate ? ', clipping and crunch ' + (k.fin ? 'on' : 'off') : ''}`;
    mem[st.n] = now(); el('fin').disabled = !q.fin.rate; all('[data-v=real]').forEach(b => b.hidden = !q.real); el('all').textContent = Object.keys(mem).filter(n => n != st.n && mem[n].join() != first(n).join()).map(n => `${W.names[n].label}: level ${mem[n][0]} dB, decay ${mem[n][1]}%, gate ${mem[n][2] >= 500 ? 'off' : mem[n][2] + ' ms, release ' + mem[n][3] + ' ms'}`).join(' · ');
    all('[data-n]').forEach(b => { const o = b.dataset.n == st.n; b.classList.toggle('pick', o); b.setAttribute('aria-pressed', o); }); all('[data-v]').forEach(b => { const o = b.dataset.v == st.v; b.classList.toggle('pick', o); b.setAttribute('aria-pressed', o); });
  }
  let wait; const moved = () => { show(); clearTimeout(wait); wait = setTimeout(refresh, 40); }, again = () => { if (!loop && last && !W.pat[last.dataset.p]) go(last); };
  for (const i of ['lv', 'de', 'ga', 're']) { el(i).addEventListener('input', moved); el(i).addEventListener('change', again); } el('fin').addEventListener('change', () => { moved(); again(); });
  all('[data-n]').forEach(b => b.onclick = () => { const m = b.dataset.n, v = now(); mem[st.n] = v; if (one(m) == one(st.n)) put([v[0], v[1], v[2] >= 500 ? 500 : Math.min(495, v[2] * W.names[m].stop / W.names[st.n].stop), v[3]]); else put(mem[m] ?? first(m)); st.n = m; if (st.v == 'real' && !W.names[m].real) st.v = 'recipe'; moved(); again(); }); all('[data-v]').forEach(b => b.onclick = () => { st.v = b.dataset.v; moved(); again(); }); all('[data-p]').forEach(b => b.onclick = () => go(b));
  all('[data-s]').forEach(b => b.onclick = () => { put({fit: FIT, stop: [0, 100, Math.min(495, W.names[st.n].stop), 240], tight: [-3, 75, 200, 240], saved: first(st.n)}[b.dataset.s]); moved(); again(); });
  el('halt').onclick = () => { busy++; stop(); }; put(first(st.n)); show(); window.TEST = {hit, knobs, st, awake, pattern, loop: () => loop};
});
