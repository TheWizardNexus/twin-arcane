/* Subtle Arcane OS celestial starfield with reduced-motion respect and pause toggle */
(() => {
  const canvas = document.getElementById('space-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let paused = prefersReduced;
  let stars = [];
  let rafId = 0;

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.floor(window.innerWidth * dpr);
    canvas.height = Math.floor(window.innerHeight * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const count = Math.min(180, Math.max(70, Math.floor((window.innerWidth * window.innerHeight) / 11000)));
    stars = Array.from({ length: count }, (_, i) => ({
      x: ((i * 7919) % 1000) / 1000 * window.innerWidth,
      y: ((i * 6271) % 1000) / 1000 * window.innerHeight,
      r: (i % 7 === 0) ? 1.6 : 0.8 + (i % 3) * 0.35,
      v: 0.04 + (i % 5) * 0.025,
      tint: (i % 9 === 0) ? '242,199,130' : ((i % 4 === 0) ? '183,148,255' : '185,212,255'),
      a: 0.25 + ((i * 31) % 60) / 100,
    }));
  }

  function draw() {
    ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);
    for (const s of stars) {
      if (!paused) {
        s.y -= s.v;
        if (s.y < -4) s.y = window.innerHeight + 4;
      }
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${s.tint},${s.a})`;
      ctx.fill();
    }
    if (!paused) rafId = requestAnimationFrame(draw);
  }

  resize();
  draw();
  window.addEventListener('resize', () => { resize(); if (paused) draw(); });

  const toggle = document.querySelector('[data-motion-toggle]');
  if (toggle) {
    toggle.textContent = paused ? 'Resume starfield' : 'Pause starfield';
    toggle.addEventListener('click', () => {
      paused = !paused;
      toggle.textContent = paused ? 'Resume starfield' : 'Pause starfield';
      cancelAnimationFrame(rafId);
      draw();
    });
  }
})();
