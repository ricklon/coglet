// The route through the project, in the order to work through it. Every page is plain HTML;
// this only adds the stage bar and the Back/Next links, so the pages still read without it.
const PAGES = [
  { href: 'index.html',     label: 'Overview',  title: 'Project overview' },
  { href: 'parts.html',     label: 'Parts',     title: 'Parts and tools' },
  { href: 'flash.html',     label: 'Flash',     title: 'Flash the firmware' },
  { href: 'carrier.html',   label: 'Solder',    title: 'Build the carrier board' },
  { href: 'wiring.html',    label: 'Wire',      title: 'Wire it with jumper leads' },
  { href: 'console.html',   label: 'Check',     title: 'Check the board' },
  { href: 'hub.html',       label: 'Connect',   title: 'Connect to agent-hub' },
  { href: 'build.html',     label: 'Build',     title: 'Build the mechanism' },
  { href: 'calibrate.html', label: 'Calibrate', title: 'Calibrate the servos' },
];
(function () {
  // The Coachable Robots header (logo, Day/Night key, racing stripe) and footer, from the brand kit.
  const top = document.createElement('header');
  top.className = 'cr-top';
  top.innerHTML = '<div class="cr-wrap"><a class="cr-logo" href="https://coachablerobots.org/"><i aria-hidden="true"></i>' +
    '<span>Coachable Robots<small>Coglet</small></span></a>' +
    '<nav aria-label="Site"><a href="index.html">Overview</a><a href="flash.html">Flash</a>' +
    '<a href="https://github.com/ricklon/coglet">GitHub</a></nav>' +
    '<button class="cr-mode" id="cr-mode" type="button">Night</button></div><div class="cr-stripe"></div>';
  document.body.insertBefore(top, document.body.firstChild);
  const foot = document.createElement('footer');
  foot.className = 'cr-foot';
  foot.innerHTML = '<div class="cr-stripe"></div><div class="cr-row"><span>Coglet is designed by ' +
    '<a href="https://github.com/will-cogley/Coglet">Will Cogley / NMRobotics</a>. This is the ' +
    '<a href="https://coachablerobots.org/">Coachable Robots</a> build for agent-hub, not an official Coglet site.</span><nav aria-label="Elsewhere">' +
    '<a href="https://admin.coachablerobots.org/">Hub dashboard</a><a href="https://smartcar.coachablerobots.org/">SmartCar guide</a>' +
    '<a href="https://github.com/ricklon/coglet">GitHub</a></nav></div>';
  document.body.appendChild(foot);

  const here = (location.pathname.split('/').pop() || 'index.html');
  const i = PAGES.findIndex(p => p.href === here);
  if (i < 0) return;
  const nav = document.createElement('nav');
  nav.className = 'site-nav'; nav.setAttribute('aria-label', 'Project stages');
  PAGES.forEach((p, k) => {
    const a = document.createElement('a'); a.href = p.href;
    a.innerHTML = (k ? `<span class="n">${k}</span>` : '') + p.label;
    if (k === i) a.setAttribute('aria-current', 'page');
    nav.appendChild(a);
  });
  top.after(nav);
  const pager = document.createElement('div'); pager.className = 'site-pager';
  const link = (p, cls, dir) => { const a = document.createElement('a'); a.href = p.href; a.className = cls;
    a.innerHTML = `<small>${dir}</small>${p.title}`; return a; };
  pager.appendChild(i > 0 ? link(PAGES[i - 1], 'prev', 'Back') : Object.assign(document.createElement('span'), { className: 'spacer' }));
  pager.appendChild(i < PAGES.length - 1 ? link(PAGES[i + 1], 'next', 'Next') : Object.assign(document.createElement('span'), { className: 'spacer' }));
  foot.before(pager);
})();
