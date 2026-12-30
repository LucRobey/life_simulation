// Soft wooden sounds made on the spot (WebAudio), off until the player asks for them.
let ctx = null, on = false;
export const isOn = () => on;
export function toggle() { on = !on; if (on) { ctx = ctx || new AudioContext(); ctx.resume(); play('pick'); } return on; }
function note(freq, at, long, loud, type = 'sine') {
  const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + at;
  o.type = type; o.frequency.setValueAtTime(freq, t); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(loud, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + long);
  o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + long + 0.05);
}
const TUNES = {                                    // [frequency, when, how long, how loud, wave]
  pick: [[330, 0, .12, .12, 'triangle'], [495, .05, .14, .08, 'triangle']],
  rival: [[220, 0, .14, .12, 'triangle'], [196, .06, .16, .08, 'triangle']],
  step: [[262, 0, .06, .03, 'triangle']],
  lead: [[523, 0, .16, .07], [659, .08, .2, .07]],
  wed: [[659, 0, .3, .05], [784, .1, .3, .05], [988, .2, .4, .04]],
  child: [[880, 0, .14, .05], [1175, .07, .18, .04]],
  die: [[147, 0, .7, .1], [110, .12, .9, .08]],
  stop: [[392, 0, .3, .07], [523, .14, .4, .07]],
  win: [[523, 0, .2, .08], [659, .12, .2, .08], [784, .24, .2, .08], [1047, .36, .6, .08]],
  lose: [[392, 0, .25, .07], [330, .16, .3, .07], [262, .34, .5, .07]],
  badge: [[988, 0, .15, .05], [1319, .08, .35, .05]],
};
export function play(name) { if (on && ctx && TUNES[name]) for (const n of TUNES[name]) note(...n); }
