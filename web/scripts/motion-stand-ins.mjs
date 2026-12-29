/**
 * A clock, animations and elements that stand in for those of a browser, for the tests of what moves (opening.test.mjs, waiting-sign.test.mjs): timers, frames and animations move only when a
 * test says so, and what was asked of them can be read. Only the words of the browser that the two movements use are here. Not a test itself and never a part of the site.
 */

/**
 * A clock that moves when it is told to. Each step is one frame of `frameMs`: the timers that come due in it, each at its own time, then the animations that have ended, then the frames that
 * were asked for.
 */
export class Clock {
  now = 0;
  id = 0;
  timers = new Map();
  frames = new Map();
  moving = new Set();
  timer(f, ms, every) {
    this.timers.set(++this.id, { f, at: this.now + ms, every });
    return this.id;
  }
  to(t, frameMs = 16) {
    while (this.now < t) {
      const next = Math.min(t, this.now + frameMs);
      for (;;) {
        const [id, due] = [...this.timers].filter(([, x]) => x.at <= next).sort((a, b) => a[1].at - b[1].at)[0] ?? [];
        if (!due) break;
        this.now = Math.max(this.now, due.at);
        if (due.every) due.at += due.every;
        else this.timers.delete(id);
        due.f();
      }
      this.now = next;
      for (const a of this.moving) if (a.currentTime >= a.length) { this.moving.delete(a); a.onfinish?.(); }
      const asked = [...this.frames.values()];
      this.frames.clear();
      for (const f of asked) f(this.now);
    }
  }
}

/** An animation: its moment follows the clock, `finish()` puts it at its end, `play()` begins again one that has ended and `cancel()` takes it off its element. */
export class Anim {
  constructor(clock, frames, timing) {
    Object.assign(this, { clock, frames, timing, length: timing.delay + timing.duration, at: 0, from: clock.now, rate: 1, onfinish: null, plays: 1 });
    clock.moving.add(this);
  }
  get currentTime() {
    return Math.min(this.length, this.at + (this.clock.now - this.from) * this.rate);
  }
  set currentTime(t) {
    [this.at, this.from] = [t, this.clock.now];
  }
  get playState() {
    return this.off ? 'idle' : this.currentTime < this.length ? 'running' : 'finished';
  }
  set playbackRate(r) {
    [this.at, this.from, this.rate] = [this.currentTime, this.clock.now, r];
  }
  play() {
    if (this.currentTime < this.length) return;
    [this.at, this.from] = [0, this.clock.now];
    this.plays++;
    this.clock.moving.add(this);
  }
  finish() {
    this.at = this.length;
    this.clock.moving.delete(this);
  }
  cancel() {
    this.off = true;
    this.clock.moving.delete(this);
  }
}

export class Target {
  heard = [];
  addEventListener(type, fn, o) {
    this.heard.push({ type, fn, capture: o === true || !!o?.capture, passive: !!o?.passive });
  }
  removeEventListener(type, fn, o) {
    this.heard = this.heard.filter((h) => !(h.type === type && h.fn === fn && h.capture === (o === true || !!o?.capture)));
  }
  fire(type, more = {}) {
    for (const h of [...this.heard]) if (h.type === type) h.fn({ type, ...more });
  }
}

/** An element with a box, a style and the animations that were started on it; `parts` answers its selectors. */
export class El extends Target {
  constructor(clock, box, parts = {}) {
    super();
    Object.assign(this, { clock, box, parts, style: {}, dataset: {}, played: [], hidden: false });
  }
  querySelector(s) {
    return this.parts[s] ?? null;
  }
  getBoundingClientRect() {
    // the mark of the cover is moved to a whole pixel by `left` and `top` before its flight: the box is the one it has without them
    return this.box;
  }
  animate(frames, timing) {
    const a = new Anim(this.clock, frames, timing);
    this.played.push(a);
    return a;
  }
}
