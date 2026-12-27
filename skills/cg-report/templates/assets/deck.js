(() => {
  const slides = Array.from(document.querySelectorAll('.slide'));
  const deck = document.getElementById('deck');
  const counter = document.getElementById('hudCounter');
  let current = 0;

  function fitStage() {
    if (document.body.classList.contains('overview-mode')) return;
    const pad = 40;
    const scaleX = (window.innerWidth - pad) / 1280;
    const scaleY = (window.innerHeight - pad - 48) / 720;
    const scale = Math.max(0.2, Math.min(scaleX, scaleY, 1.35));
    deck.style.transform = `scale(${scale})`;
  }

  function show(idx) {
    current = Math.max(0, Math.min(slides.length - 1, idx));
    slides.forEach((s, i) => s.classList.toggle('active', i === current));
    counter.textContent = `${String(current + 1).padStart(2, '0')} / ${String(slides.length).padStart(2, '0')}`;
  }

  function toggleOverview() {
    document.body.classList.toggle('overview-mode');
    if (!document.body.classList.contains('overview-mode')) {
      fitStage();
    }
  }

  function toggleTheme() {
    const htmlEl = document.documentElement;
    htmlEl.dataset.theme = htmlEl.dataset.theme === 'dark' ? 'light' : 'dark';
  }

  function toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
  }

  slides.forEach((s, i) => {
    s.addEventListener('click', () => {
      if (document.body.classList.contains('overview-mode')) {
        show(i);
        toggleOverview();
      }
    });
  });

  document.getElementById('btnPrev').addEventListener('click', () => show(current - 1));
  document.getElementById('btnNext').addEventListener('click', () => show(current + 1));
  document.getElementById('btnGrid').addEventListener('click', toggleOverview);
  document.getElementById('btnTheme').addEventListener('click', toggleTheme);
  document.getElementById('btnFull').addEventListener('click', toggleFullscreen);
  document.getElementById('btnPdf').addEventListener('click', () => window.print());

  document.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
      e.preventDefault();
      show(current + 1);
    } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
      e.preventDefault();
      show(current - 1);
    } else if (e.key === 'Home') {
      show(0);
    } else if (e.key === 'End') {
      show(slides.length - 1);
    } else if (e.key === 'g' || e.key === 'G') {
      toggleOverview();
    } else if (e.key === 't' || e.key === 'T') {
      toggleTheme();
    } else if (e.key === 'f' || e.key === 'F') {
      toggleFullscreen();
    } else if (e.key === 'p' || e.key === 'P') {
      e.preventDefault();
      window.print();
    } else if (e.key === 'Escape' && document.body.classList.contains('overview-mode')) {
      toggleOverview();
    }
  });

  window.addEventListener('resize', fitStage);
  show(0);
  fitStage();
})();
