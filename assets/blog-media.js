// One scroll listener for every scene. Seeking is silent and never calls play().
(() => {
  const motion = matchMedia('(prefers-reduced-motion: no-preference) and (min-height: 480px)');
  const scenes = Array.from(document.querySelectorAll('[data-ll-scene]'), scene => ({
    scene, box: scene.querySelector('[data-ll-window]'),
    logo: scene.querySelector('[data-ll-logo]'), clip: scene.querySelector('video[data-ll-scrub]')
  })).filter(item => item.box);
  // The document width excludes the scrollbar. Never add horizontal travel.
  if (document.querySelector('[data-ll-section]')) {
    function fitSections() {
      document.documentElement.style.setProperty('--ll-page-width', document.documentElement.clientWidth + 'px');
    }
    fitSections();
    addEventListener('resize', fitSections);
    addEventListener('load', fitSections);
  }
  const bars = Array.from(document.querySelectorAll('[data-ll-bars]'));
  const clamp = n => Math.max(0, Math.min(1, n));
  let frame = 0;
  function queue() {
    if (!frame && motion.matches) frame = requestAnimationFrame(draw);
  }
  function draw() {
    frame = 0;
    if (!motion.matches) return;
    for (const {scene, box, logo, clip} of scenes) {
      // Use only the distance the photo naturally travels through the viewport.
      // The caption and article stay in normal flow, including with JS disabled.
      const rect = box.getBoundingClientRect();
      const start = Math.min(rect.top + scrollY, innerHeight * .6);
      const end = Math.min(88, start * .2);
      const p = clamp((start - rect.top) / Math.max(1, start - end));
      // Hold the first and last frames, with a short rest at the midpoint.
      const t = p < .5 ? .5 * clamp((p - .05) / .4) : .5 + .5 * clamp((p - .55) / .4);
      scene.style.setProperty('--progress', p);
      scene.style.setProperty('--zoom', 1.1 + t * .1);
      scene.style.setProperty('--drift', (scene.dataset.llScene === 'zoom' ? 0 : 4 - 8*t) + '%');
      // data-ll-logo="still" keeps the logo small in its corner.
      if (logo && logo.dataset.llLogo !== 'still') {
        const dx = box.clientWidth * .46 - logo.offsetWidth / 2;
        const dy = box.clientHeight * .45 - logo.offsetHeight / 2;
        logo.style.transform = 'translate(' + dx*t + 'px,' + -dy*t + 'px) scale(' + (1 + t) + ')';
      }
      if (!clip || rect.top > innerHeight * 1.5 || rect.bottom < -innerHeight/2 || clip.error) continue;
      if (!clip.hasAttribute('src')) {
        clip.muted = true;
        clip.src = clip.dataset.llScrub;
        clip.load();
      }
      if (Number.isFinite(clip.duration) && !clip.seeking) {
        const target = Math.max(0, clip.duration - .04) * t;
        if (Math.abs(target - clip.currentTime) > .015) clip.currentTime = target;
      }
    }
    for (const chart of bars) {
      const p = (innerHeight * .9 - chart.getBoundingClientRect().top) / (innerHeight * .45);
      const fills = chart.querySelectorAll('[data-ll-fill]');
      fills.forEach((el, i) => el.style.setProperty('--fill', clamp(1.25*p - .25*i/fills.length)));
    }
  }
  function updateMotion() {
    for (const {clip,logo} of scenes) {
      if (!motion.matches && logo) logo.style.removeProperty('transform');
      if (!motion.matches && clip?.hasAttribute('src')) {
        clip.removeAttribute('data-frame');
        clip.removeAttribute('src');
        clip.load();
      }
    }
    if (!motion.matches) bars.forEach(chart => chart.querySelectorAll('[data-ll-fill]')
      .forEach(el => el.style.removeProperty('--fill')));
    queue();
  }
  scenes.forEach(({clip}) => {
    if (!clip) return;
    clip.addEventListener('loadedmetadata', queue);
    clip.addEventListener('loadeddata', () => clip.toggleAttribute('data-frame', motion.matches));
    clip.addEventListener('seeked', queue);
    clip.addEventListener('error', () => clip.removeAttribute('data-frame'));
  });
  motion.addEventListener('change', updateMotion);
  addEventListener('scroll', queue, {passive:true});
  addEventListener('resize', queue);
  addEventListener('load', queue);
  updateMotion();
})();
