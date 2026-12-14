/* DOOMBOT havoc */ {
  /* DOOMBOT-7 was here. Four harmless, reversible pranks. None of them changes data: the real countdown keeps ticking
     underneath, stamps and drones are removed after a few seconds, and everything resets on reload.
     Delete this block and dashboard/doombot/havoc.css (the doombot- selectors) to undo. */
  const doc = document, root = doc.documentElement;
  const byId = id => doc.getElementById(id);
  const hx = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const still = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : {matches: false};
  const broadcast = () => root.classList.contains('doom-broadcast');
  const rnd = (a, b) => a + Math.random() * (b - a);
  const pickOf = arr => arr[Math.floor(Math.random() * arr.length)];
  const typing = e => e.ctrlKey || e.metaKey || e.altKey || /^(input|textarea|select)$/i.test((e.target && e.target.tagName) || '') || (e.target && e.target.isContentEditable);
  let saverOn = false, tilting = false;

  /* DOOMBOT: toast. Reuse the page's fun: toast if it is in scope; otherwise a tiny fallback of our own.
     typeof inside try/catch, so this is safe even if pasted above the page's `const toast` (temporal dead zone). */
  let ownToast = null, ownTimer = 0;
  const say = (html, ms = 4800) => {
    try { if (typeof toast === 'function') return toast(html, ms); } catch (err) { /* DOOMBOT: page toast not ready, use ours */ }
    if (!ownToast) {
      ownToast = doc.createElement('div');
      ownToast.className = 'doombot-toast';
      ownToast.setAttribute('role', 'status'); ownToast.setAttribute('aria-live', 'polite');
      ownToast.innerHTML = '<span></span><button type="button" aria-label="Dismiss">×</button>';
      ownToast.querySelector('button').addEventListener('click', () => ownToast.classList.remove('on'));
      doc.body.appendChild(ownToast);
      addEventListener('keydown', e => { if (e.key === 'Escape' && ownToast) ownToast.classList.remove('on'); });
    }
    ownToast.firstChild.innerHTML = html;
    ownToast.classList.add('on');
    clearTimeout(ownTimer); ownTimer = setTimeout(() => ownToast.classList.remove('on'), ms);
  };

  /* DOOMBOT: original art. A hex-hulled audit drone and the D-7 crest. No film likeness. */
  const DRONE = '<svg viewBox="0 0 64 56" aria-hidden="true" focusable="false">'
    + '<path class="dbd-strut" d="M14 9v9M50 9v9M32 40v6"/>'
    + '<ellipse class="dbd-rotor" cx="14" cy="8" rx="11" ry="2.2"/><ellipse class="dbd-rotor" cx="50" cy="8" rx="11" ry="2.2"/>'
    + '<path class="dbd-hull" d="M32 10L50 18V32L32 40L14 32V18Z"/>'
    + '<rect class="dbd-visor" x="22" y="21" width="20" height="5" rx="1"/>'
    + '<rect class="dbd-stamp" x="23" y="46" width="18" height="8" rx="1"/>'
    + '<text class="dbd-txt" x="32" y="52.5" text-anchor="middle">D-7</text></svg>';
  const CREST = '<svg viewBox="0 0 40 40" aria-hidden="true" focusable="false"><path d="M20 2L36 11V29L20 38L4 29V11Z" class="crest-plate" stroke-width="2"/>'
    + [[20, 6.5], [32, 13], [32, 27], [20, 33.5], [8, 27], [8, 13]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.5" class="crest-rivet"/>`).join('')
    + '<text class="crest-txt" x="20" y="25.5" text-anchor="middle">D-7</text></svg>';

  /* ---------------------------------------------------------------------------------------------
     DOOMBOT prank 1: Doom's audit. A drone flies in, stamps a visible KPI or stone card
     "REVIEWED BY DOOM" with a verdict, and leaves. The stamp fades and is removed after ~4s.
     Every 55-95s (15-25s during the Latverian Broadcast). Reduced motion: no drone, just the stamp.
     --------------------------------------------------------------------------------------------- */
  {
    const verdicts = [
      'Adequate. Barely.',
      'Doom has seen worse. Once.',
      'Recalculate. Then apologise.',
      'Filed under: amusing.',
      'Numbers unchanged. Dignity reduced.',
      'See me after the incursion.',
      'Approved, out of pity.',
      'Rounded in Doom’s favour (in spirit only).',
    ];
    const inView = el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && r.top > 40 && r.bottom < innerHeight - 20 && r.left >= 0 && r.right <= innerWidth;
    };
    let auditing = false;
    const stampOn = target => {
      if (target.querySelector('.doombot-stamp')) return;
      const stamp = doc.createElement('div');
      stamp.className = 'doombot-stamp'; stamp.setAttribute('aria-hidden', 'true');
      stamp.innerHTML = `<span class="doombot-stamp-t">Reviewed by Doom</span><span class="doombot-stamp-v">${hx(pickOf(verdicts))}</span>`;
      stamp.style.setProperty('--tilt', Math.round(rnd(-14, 7)) + 'deg');
      const fixPos = getComputedStyle(target).position === 'static';
      if (fixPos) target.style.position = 'relative';
      target.appendChild(stamp);
      setTimeout(() => { stamp.remove(); if (fixPos) target.style.position = ''; }, 4200);
    };
    const audit = () => {
      if (auditing || saverOn || tilting || doc.hidden) return;
      const pool = [...doc.querySelectorAll('#kpis .kpi, #stones .stone')].filter(inView);
      if (!pool.length) return;
      const target = pickOf(pool);
      if (still.matches || typeof Element.prototype.animate !== 'function') return stampOn(target);
      auditing = true;
      const r = target.getBoundingClientRect(), W = 64, H = 56;
      const tx = Math.round(r.left + r.width / 2 - W / 2), ty = Math.round(Math.max(8, r.top + r.height / 2 - H - 12));
      const fromLeft = Math.random() < 0.5, sx = fromLeft ? -W - 30 : innerWidth + 30, ex = fromLeft ? innerWidth + 30 : -W - 30, lean = fromLeft ? 1 : -1;
      const drone = doc.createElement('div');
      drone.className = 'doombot-drone'; drone.setAttribute('aria-hidden', 'true'); drone.innerHTML = DRONE;
      doc.body.appendChild(drone);
      const done = () => { if (drone.isConnected) drone.remove(); auditing = false; };
      const flight = drone.animate([
        {transform: `translate(${sx}px,${ty - 90}px) rotate(${8 * lean}deg)`},
        {transform: `translate(${tx}px,${ty}px) rotate(0deg)`, offset: 0.42},
        {transform: `translate(${tx}px,${ty + 16}px) rotate(0deg)`, offset: 0.5},
        {transform: `translate(${tx}px,${ty}px) rotate(0deg)`, offset: 0.6},
        {transform: `translate(${ex}px,${ty - 130}px) rotate(${10 * lean}deg)`},
      ], {duration: 3200, easing: 'ease-in-out', fill: 'forwards'});
      flight.onfinish = done; flight.oncancel = done;
      setTimeout(() => { if (target.isConnected) stampOn(target); }, 1600);
      setTimeout(done, 4000); // belt and braces
    };
    const loop = () => { audit(); setTimeout(loop, broadcast() ? rnd(15e3, 25e3) : rnd(55e3, 95e3)); };
    setTimeout(loop, rnd(20e3, 35e3));
  }

  /* ---------------------------------------------------------------------------------------------
     DOOMBOT prank 2: idle takeover. After 45s without input, Doom's screensaver dims the page,
     slides in a rotating decree and bounces the D-7 crest around like an old DVD logo
     (if it ever hits a corner exactly, Doom takes credit). Any input dismisses it.
     It never takes pointer events. Reduced motion: no bounce, no slide, crest parked in a corner.
     --------------------------------------------------------------------------------------------- */
  {
    const IDLE_MS = 45000;
    const lines = [
      'Doom noticed you stopped looking. Doom never stops looking.',
      'While you were away, Doom reviewed every row. They are still yours. For now.',
      'This dashboard is now under Doom’s supervision. It looks better already.',
      'S.H.I.E.L.D. readiness unchanged. Doom readiness: absolute.',
      'Idle hands are an opportunity. Doom has seized it.',
      'Doom does not need a screensaver. Doom IS the screensaver.',
    ];
    let idleTimer = 0, saver = null, logo = null, raf = 0, rot = 0, shownAt = 0, rearmTimer = 0;
    const stopSaver = () => {
      if (!saverOn) return;
      saverOn = false;
      cancelAnimationFrame(raf); clearInterval(rot);
      if (saver) { saver.remove(); saver = null; logo = null; }
      const secs = Math.round((Date.now() - shownAt) / 1000);
      say(`<b>WELCOME BACK.</b> Doom guarded this dashboard for ${secs} second${secs === 1 ? '' : 's'}. Nothing was touched. Doom checked twice.`, 5200);
    };
    const bounce = () => {
      let x = rnd(0, Math.max(0, innerWidth - 88)), y = rnd(0, Math.max(0, innerHeight - 88));
      let vx = (Math.random() < 0.5 ? -1 : 1) * 120, vy = (Math.random() < 0.5 ? -1 : 1) * 95, last = 0, hitX = -1e9, hitY = -1e9, lastCorner = -1e9;
      const step = t => {
        if (!saverOn || !logo) return;
        const dt = last ? Math.min(0.05, (t - last) / 1000) : 0; last = t;
        const mx = Math.max(0, innerWidth - 88), my = Math.max(0, innerHeight - 88);
        x += vx * dt; y += vy * dt;
        if (x <= 0 || x >= mx) { x = Math.min(Math.max(x, 0), mx); vx = -vx; hitX = t; }
        if (y <= 0 || y >= my) { y = Math.min(Math.max(y, 0), my); vy = -vy; hitY = t; }
        if (Math.abs(hitX - hitY) < 120 && t - lastCorner > 2000 && hitX > 0) {
          lastCorner = t; hitX = -1e9; hitY = -2e9; // reset so the same corner is not celebrated twice
          logo.classList.add('doombot-corner'); setTimeout(() => logo && logo.classList.remove('doombot-corner'), 900);
          say('<b>IT HIT THE CORNER.</b> Doom foresaw this. Doom foresees everything.', 4500);
        }
        logo.style.transform = `translate(${Math.round(x)}px,${Math.round(y)}px)`;
        raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    };
    const startSaver = () => {
      if (saverOn) return;
      if (doc.hidden) return arm(); // nobody is watching, so Doom will wait
      saverOn = true; shownAt = Date.now();
      let i = Math.floor(Math.random() * lines.length);
      saver = doc.createElement('div');
      saver.className = 'doombot-saver';
      saver.setAttribute('role', 'status'); saver.setAttribute('aria-label', 'DOOMBOT-7 screensaver (parody prank). Any input dismisses it.');
      saver.innerHTML = `<div class="doombot-saver-logo" aria-hidden="true">${CREST}</div><div class="doombot-saver-card"><span class="doombot-saver-k">DOOMBOT-7 SCREENSAVER</span><p>${hx(lines[i])}</p><small>Move, scroll or press any key and Doom will pretend this never happened.</small></div>`;
      doc.body.appendChild(saver);
      logo = saver.querySelector('.doombot-saver-logo');
      const p = saver.querySelector('p');
      rot = setInterval(() => {
        if (!p) return;
        p.classList.add('out');
        setTimeout(() => { i = (i + 1) % lines.length; p.textContent = lines[i]; p.classList.remove('out'); }, still.matches ? 0 : 400);
      }, 6500);
      if (still.matches) logo.style.transform = 'translate(24px,24px)';
      else bounce();
    };
    const arm = () => { clearTimeout(idleTimer); idleTimer = setTimeout(startSaver, IDLE_MS); };
    const wake = () => {
      if (saverOn) stopSaver();
      // re-arming on every mousemove is wasteful; coalesce to at most once per 500ms
      if (!rearmTimer) rearmTimer = setTimeout(() => { rearmTimer = 0; arm(); }, 500);
    };
    ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll'].forEach(t => addEventListener(t, wake, {passive: true, capture: true}));
    arm();
  }

  /* ---------------------------------------------------------------------------------------------
     DOOMBOT prank 3: "Doom approves?" Hovering a hero card (roster) or leaderboard row occasionally
     makes Doom comment on that hero by name. About 1 in 6 hovers (1 in 2 during the broadcast),
     at most once every 15s. The name is read from the DOM.
     --------------------------------------------------------------------------------------------- */
  {
    const quips = [
      [/doom/i, 'DOOM APPROVES.', 'Finally, a name on this page worth reading.'],
      [/\bthor\b/i, 'DOOM HAS NOTES.', 'Thor. Doom has met thunder before. Thunder blinked first.'],
      [/\bloki\b/i, 'DOOM IS SUSPICIOUS.', 'Loki is on your team. Bold. Doom will simply wait.'],
      [/shuri|panther/i, 'DOOM CONCEDES (SLIGHTLY).', 'Shuri. A worthy engineer. Doom would offer her a lab, then lock it.'],
      [/sam wilson|captain/i, 'DOOM IS UNMOVED.', 'Another shield. Doom has a castle.'],
      [/bucky|barnes/i, 'DOOM HAS NOTES.', 'A metal arm. Doom is entirely metal. Amateur.'],
      [/scott|lang|ant-man/i, 'DOOM DOES NOT APPROVE.', 'Doom has stepped on bigger threats. Possibly this one.'],
      [/reed|richards|fantastic/i, 'DOOM DOES NOT APPROVE.', 'Richards. Doom will not elaborate. Doom will never elaborate.'],
      [/sue|invisible/i, 'DOOM APPROVES (QUIETLY).', 'Invisible Woman. Doom respects anyone who can leave a meeting unseen.'],
      [/johnny|torch/i, 'DOOM IS UNIMPRESSED.', 'Human Torch. Doom has a thermostat for that.'],
      [/ben grimm|thing/i, 'DOOM HAS NOTES.', 'Grimm. A man of stone, on a page about stones. Cute.'],
      [/namor/i, 'DOOM ACKNOWLEDGES.', 'Namor. One monarch to another: your kingdom is damp.'],
      [/m.baku/i, 'DOOM ACKNOWLEDGES.', 'M’Baku. Loud. Doom prefers decrees, but noted.'],
      [/sentry|reynolds/i, 'DOOM IS CONCERNED. (NOT REALLY.)', 'The Sentry. A power level of 10. Doom is an 11 and does not round.'],
      [/yelena/i, 'DOOM HAS NOTES.', 'Yelena. Doom has read her file. Doom laughed. Once.'],
      [/shang/i, 'DOOM IS UNMOVED.', 'Ten rings. Doom has gauntlets. Two. Sufficient.'],
      [/stark|tony/i, 'DOOM SCOFFS.', 'Stark built armour in a cave. Doom built it in a castle. Context matters.'],
    ];
    const generic = [
      ['DOOM APPROVES?', '{n}. Doom has filed {n} under “minor inconveniences”.'],
      ['DOOM DOES NOT APPROVE.', '{n}? Doom had to look that one up.'],
      ['DOOM HAS NOTES.', '{n} has potential. Doom has more.'],
      ['DOOM APPROVES.', '{n} would make an excellent Doombot. Regrettably, {n} is organic.'],
    ];
    let lastQuip = 0;
    const onHover = e => {
      const card = e.target && e.target.closest ? e.target.closest('#team .hero-card, #leaders .row.lead') : null;
      if (!card || (e.relatedTarget && card.contains(e.relatedTarget))) return;
      const now = Date.now();
      if (saverOn || now - lastQuip < 15000 || Math.random() > (broadcast() ? 0.5 : 0.17)) return;
      const nameEl = card.querySelector('.nm') || card.querySelector('b');
      const name = ((nameEl && nameEl.textContent) || '').trim();
      if (!name) return;
      lastQuip = now;
      const hit = quips.find(([re]) => re.test(name));
      const [head, line] = hit ? [hit[1], hit[2]] : pickOf(generic);
      say(`<b>${hx(head)}</b> ${hx(line.split('{n}').join(name))}`, 5200);
    };
    ['team', 'leaders'].forEach(id => { const el = byId(id); if (el) el.addEventListener('pointerover', onHover); });
  }

  /* ---------------------------------------------------------------------------------------------
     DOOMBOT prank 4: countdown sabotage. For 5 seconds the seconds counter counts UP (past 59 if it
     likes), then "Doom has been corrected by S.H.I.E.L.D.". Purely visual: the real #cd-s is only
     hidden and keeps ticking; a decoy <b> sits next to it and is removed afterwards.
     First run 45-90s after load, then every 3-5 min. Double-click the countdown to trigger it.
     --------------------------------------------------------------------------------------------- */
  {
    let sabotaging = false, lastRun = 0;
    const sabotage = () => {
      const real = byId('cd-s'), clock = byId('clock');
      if (sabotaging || !real || !clock || saverOn || doc.hidden || Date.now() - lastRun < 8000) return;
      sabotaging = true; lastRun = Date.now();
      let n = parseInt(real.textContent, 10);
      if (!Number.isFinite(n)) n = 0;
      const fake = doc.createElement('b');
      fake.className = 'doombot-sab'; fake.setAttribute('aria-hidden', 'true');
      fake.textContent = String(n).padStart(2, '0');
      real.after(fake); clock.classList.add('doombot-sabotage');
      let steps = 0;
      const iv = setInterval(() => {
        n += 1; fake.textContent = String(n).padStart(2, '0');
        if (++steps < 5) return;
        clearInterval(iv);
        setTimeout(() => {
          fake.remove(); clock.classList.remove('doombot-sabotage'); sabotaging = false;
          say('<b>DOOM HAS BEEN CORRECTED BY S.H.I.E.L.D.</b> Time flows forward again. The real countdown never stopped; Doom merely painted over it.', 5600);
        }, 900);
      }, 1000);
    };
    const clock = byId('clock');
    if (clock) clock.addEventListener('dblclick', sabotage);
    const loop = () => { sabotage(); setTimeout(loop, rnd(180e3, 300e3)); };
    setTimeout(loop, rnd(45e3, 90e3));
  }

  /* ---------------------------------------------------------------------------------------------
     DOOMBOT prank 5 (counter-code): type "latveria" and the whole page leans 1.6 degrees toward Doom,
     then S.H.I.E.L.D. straightens it (~2.6s). Reduced motion: no tilt, just the toast.
     --------------------------------------------------------------------------------------------- */
  {
    let kb = '';
    const tilt = () => {
      if (tilting) return;
      if (still.matches) return say('<b>LATVERIA ACKNOWLEDGED.</b> Doom would tilt the world toward Latveria, but you asked for reduced motion. Doom is merciful. Today.', 5200);
      tilting = true;
      const body = doc.body;
      body.style.transformOrigin = `50% ${Math.round(scrollY + innerHeight / 2)}px`; // pivot on what you are looking at
      root.classList.add('doombot-tilt');
      // fixed elements (the toast) follow a transformed body, so the toast waits until the page is straight again
      setTimeout(() => {
        root.classList.remove('doombot-tilt'); body.style.transformOrigin = ''; tilting = false;
        say('<b>LATVERIA ACKNOWLEDGED.</b> The world leaned 1.6° toward Doom. S.H.I.E.L.D. has straightened it. For now.', 5200);
      }, 2700);
    };
    addEventListener('keydown', e => {
      if (typing(e) || !e.key || e.key.length !== 1) return;
      kb = (kb + e.key.toLowerCase()).slice(-8);
      if (kb === 'latveria') { kb = ''; tilt(); }
    });
  }
}
