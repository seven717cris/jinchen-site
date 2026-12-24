/**
 * Every scroll-linked scene reads the actual document position. The wheel
 * controller below moves the real scrollbar, never a transformed page wrapper.
 */
export const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
export const unit = (x: number) => Math.min(1, Math.max(0, x));
export const smooth = (x: number) => {
  const s = unit(x);
  return s * s * (3 - 2 * s);
};

type Paint = (box: DOMRect, viewport: number) => void;
export function track(root: HTMLElement, paint: Paint) {
  let frame = 0;
  let near = false;
  const draw = () => {
    frame = 0;
    paint(root.getBoundingClientRect(), window.innerHeight);
  };
  const schedule = () => {
    if (!frame) frame = requestAnimationFrame(draw);
  };
  const update = () => {
    if (near && !reduce.matches) window.addEventListener('scroll', schedule, { passive: true });
    else window.removeEventListener('scroll', schedule);
    if (near || reduce.matches) schedule();
  };

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(([entry]) => {
      near = entry.isIntersecting;
      update();
    }, { rootMargin: '200px' });
    observer.observe(root);
  } else {
    near = true;
    update();
  }
  window.addEventListener('resize', update, { passive: true });
  window.addEventListener('pageshow', update);
  reduce.addEventListener('change', update);
}

/**
 * Ease discrete mouse wheel notches with a critically damped spring. Preserve
 * native precision gestures, inner scrolling, zoom, keyboard and touch input.
 * All distances are CSS pixels. Time steps are independent of display refresh.
 */
export function enableWheelDamping() {
  const mouse = matchMedia('(any-pointer: fine)');
  let frame = 0;
  let previous = 0;
  let lastWrite = 0;
  let position = 0;
  let target = 0;
  let velocity = 0;
  let precisionUntil = 0;

  function stop() {
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    velocity = 0;
  }

  function advance(now: number) {
    // A scrollbar drag, history restoration or an anchor must take precedence.
    if (Math.abs(scrollY - lastWrite) > 1 || document.hidden) return stop();
    const dt = Math.max(0, Math.min(64, now - previous));
    previous = now;
    const omega = .021;
    const decay = Math.exp(-omega * dt);
    const offset = position - target;
    const v = velocity + omega * offset;
    position = target + (offset + v * dt) * decay;
    velocity = (velocity - omega * v * dt) * decay;
    const done = Math.abs(position - target) < .55;
    if (done) position = target;
    lastWrite = position;
    window.scrollTo({ top: position, behavior: 'instant' });
    frame = done ? 0 : requestAnimationFrame(advance);
  }

  function usesNativeScroll(event: WheelEvent) {
    for (const el of event.composedPath()) {
      if (el === document.body || el === document.documentElement) break;
      if (!(el instanceof HTMLElement)) continue;
      if (el.matches('dialog, select, textarea, input[type=number], [contenteditable=true]')) return true;
      if (el.scrollHeight > el.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(el).overflowY)) return true;
    }
    return false;
  }

  function wheel(event: WheelEvent) {
    if (!event.cancelable || event.defaultPrevented || event.ctrlKey || event.metaKey ||
        event.altKey || event.shiftKey || !event.deltaY || Math.abs(event.deltaX) >= Math.abs(event.deltaY) ||
        document.querySelector('dialog[open]') || usesNativeScroll(event)) return stop();

    const now = performance.now();
    const mode = event.deltaMode;
    // Leave high-resolution, two-axis trackpad sequences to the platform.
    if (mode === WheelEvent.DOM_DELTA_PIXEL) {
      if (Math.abs(event.deltaY) < 26 || event.deltaX) precisionUntil = now + 150;
      if (now < precisionUntil) return stop();
    }
    const unit = mode === WheelEvent.DOM_DELTA_LINE ? 32 : mode === WheelEvent.DOM_DELTA_PAGE ? innerHeight : 1;
    const delta = event.deltaY * unit;
    const y = scrollY;
    const limit = Math.max(0, document.documentElement.scrollHeight - innerHeight);
    if (!limit || (y <= 0 && delta < 0) || (y >= limit && delta > 0)) return stop();

    // Reversing cancels the previous tail immediately. Consecutive notches
    // in one direction keep the velocity and accumulate their full distance.
    if (frame && ((target - position) * delta < 0 || Math.abs(y - lastWrite) > 1)) stop();
    if (!frame) {
      position = target = lastWrite = y;
      previous = now;
      velocity = 0;
      frame = requestAnimationFrame(advance);
    }
    event.preventDefault();
    target = Math.min(limit, Math.max(0, target + delta));
  }

  function syncPreference() {
    stop();
    window.removeEventListener('wheel', wheel);
    if (!reduce.matches && mouse.matches) window.addEventListener('wheel', wheel, { passive: false });
  }

  for (const name of ['pointerdown', 'keydown', 'pagehide', 'popstate', 'hashchange', 'resize', 'blur']) {
    window.addEventListener(name, stop, { passive: true });
  }
  document.addEventListener('visibilitychange', stop);
  reduce.addEventListener('change', syncPreference);
  mouse.addEventListener('change', syncPreference);
  syncPreference();
}
