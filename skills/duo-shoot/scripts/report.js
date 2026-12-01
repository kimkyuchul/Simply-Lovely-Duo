const root = document.documentElement;
function setLang(code) {
  root.dataset.lang = code;
  root.lang = code;
  try { localStorage.setItem('duo-lang', code); } catch (_) {}
  document.querySelectorAll('.lang button').forEach(b => {
    b.setAttribute('aria-pressed', String(b.dataset.lang === code));
  });
  const all = document.querySelector('#pick option[data-en]');
  if (all) all.textContent = code === 'ko' ? all.dataset.ko : all.dataset.en;
}
document.querySelector('.lang').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (b) setLang(b.dataset.lang);
});
setLang(root.dataset.lang || 'en');

document.addEventListener('click', e => {
  const b = e.target.closest('.copy');
  if (!b) return;
  navigator.clipboard.writeText(b.dataset.copy).then(() => {
    b.dataset.done = '1';
    setTimeout(() => delete b.dataset.done, 1400);
  });
});
const pick = document.querySelector('#pick');
if (pick) {
  pick.addEventListener('change', e => {
    const want = e.target.value;
    document.querySelectorAll('section').forEach(s => {
      s.hidden = want && s.dataset.group !== want;
    });
  });
}

// Opening the shot in place rather than a new tab, because the comparison is the point and a
// new tab loses the row it came from. Arrow keys walk the poses of the same screen for the
// same reason. <dialog> brings Escape, the backdrop and focus restoration with it.
const zoom = document.querySelector('#zoom');
const big = zoom.querySelector('img');
let strip = [], at = 0;

function show(i) {
  at = (i + strip.length) % strip.length;
  const shot = strip[at];
  const fig = shot.closest('figure');
  big.src = shot.querySelector('img').src;
  big.alt = shot.querySelector('img').alt;
  zoom.querySelector('.who').textContent =
    fig.closest('.row').querySelector('h3').textContent;
  // innerText and not textContent: every label carries both languages and the hidden one
  // would come along, which is how the caption read "Trailing오른쪽".
  zoom.querySelector('.what').textContent =
    [...fig.querySelectorAll('figcaption b, figcaption > span, dd')]
      .map(n => n.innerText.trim())
      .filter(Boolean)
      .join('   ');
}

document.querySelector('.print').addEventListener('click', () => window.print());

document.addEventListener('click', e => {
  const shot = e.target.closest('.shot');
  if (shot) {
    strip = [...shot.closest('.strip').querySelectorAll('.shot')];
    show(strip.indexOf(shot));
    zoom.showModal();
    return;
  }
  // The backdrop is the dialog's own box; a click landing on it and not on the picture closes.
  if (e.target === zoom || e.target.closest('.shut')) zoom.close();
});

zoom.addEventListener('keydown', e => {
  if (e.key === 'ArrowRight') { e.preventDefault(); show(at + 1); }
  if (e.key === 'ArrowLeft') { e.preventDefault(); show(at - 1); }
});
