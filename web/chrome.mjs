const motion = matchMedia('(prefers-reduced-motion: reduce)');

export function flash(element) {
  if (!element || motion.matches) return;
  element.classList.remove('signal-flash');
  void element.offsetWidth;
  element.classList.add('signal-flash');
}

function setupVhs() {
  const toggle = document.getElementById('vhs');
  if (!toggle) return;
  const root = document.documentElement;
  const key = 'y-code:vhs';
  function apply(enabled) {
    root.dataset.vhs = enabled ? 'on' : 'off';
    toggle.setAttribute('aria-pressed', String(enabled));
  }
  try {
    apply(localStorage.getItem(key) === 'on');
  } catch {
    apply(false);
  }
  toggle.addEventListener('click', () => {
    apply(root.dataset.vhs !== 'on');
    try {
      localStorage.setItem(key, root.dataset.vhs);
    } catch {
      // File URLs and private windows may disallow persistent preferences.
    }
  });
}

function setupMenu() {
  const menu = document.getElementById('menu');
  const nav = document.getElementById('navigation');
  if (!menu || !nav) return;
  const close = () => menu.setAttribute('aria-expanded', 'false');
  menu.hidden = false;
  menu.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open));
    if (open) nav.querySelector('a').focus({ preventScroll: true });
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) close();
  });
  document.addEventListener('focusin', event => {
    if (!nav.contains(event.target) && event.target !== menu) close();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
      close();
      menu.focus();
    }
  });
}

function setupInstall() {
  const open = document.getElementById('install-open');
  if (!open || open.hidden) return;
  const dialog = document.getElementById('install-dialog');
  const install = document.getElementById('install-app');
  const status = document.getElementById('offline-status');
  let prompt;
  open.addEventListener('click', () => dialog.showModal());
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    prompt = event;
    install.hidden = false;
  });
  install.addEventListener('click', async () => {
    if (!prompt) return;
    const current = prompt;
    prompt = null;
    install.hidden = true;
    await current.prompt();
  });
  window.addEventListener('appinstalled', () => {
    prompt = null;
    install.hidden = true;
  });

  if (!('serviceWorker' in navigator)) return;
  status.textContent = 'Preparing offline access…';
  async function register() {
    try {
      const registration = await navigator.serviceWorker.register('./service-worker.js');
      const ready = () => { status.textContent = 'Ready to use offline.'; };
      const failed = () => { status.textContent = 'Offline setup failed. Reload while online to try again.'; };
      if (registration.active) ready();
      const track = () => {
        const installing = registration.installing;
        if (!installing) return;
        installing.addEventListener('statechange', () => {
          if (installing.state === 'activated') ready();
          if (!registration.active && installing.state === 'redundant') failed();
        });
      };
      registration.addEventListener('updatefound', track);
      track();
      await navigator.serviceWorker.ready;
      ready();
    } catch {
      status.textContent = 'Offline access needs HTTPS or a local launch.';
    }
  }
  if (document.readyState === 'complete') register();
  else window.addEventListener('load', register, { once: true });
}

export function setupChrome() {
  setupVhs();
  setupMenu();
  setupInstall();
}

export function rotateTip(directions, names) {
  const token = document.getElementById('movement-example');
  const label = document.getElementById('movement-direction');
  if (!token || !label) return;
  let step = directions.indexOf('ne');
  setInterval(() => {
    if (motion.matches || document.hidden || !token.getClientRects().length) return;
    step = (step + 1) % directions.length;
    token.textContent = `{${directions[step]}}`;
    label.textContent = names[step].toLowerCase();
    flash(token);
    flash(label);
  }, 3000);
}
