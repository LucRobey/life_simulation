// Every sentence of the game. Numbers in them come from data/races.json (worlds that really ran).
export const GOALS = {
  gold: { name: 'Richest at 40', text: 'Who owns the most at 40? Money and goods, per person at home.', short: 'Richest at 40', unit: 'coins of goods and money per person' },
  joy: { name: 'Happiest life', text: 'Add up the happiness of every year until 60. Dying early costs years.', short: 'Happiest life', unit: 'happy years, against the average of those still walking' },
  line: { name: 'Most grandchildren', text: 'Count the grandchildren born before the 75th year. Same count? More children wins, then whoever got there first.', short: 'Most grandchildren', unit: 'grandchildren (a child counts a tenth; equal: first there leads)', trait: 5 },
  climb: { name: 'Rose furthest', text: 'Place among 100 villagers at 40, minus the place at birth. Started low? More room to rise.', short: 'Rose furthest', unit: 'places gained among 100 villagers' },
};
export const nth = n => n + (['th', 'st', 'nd', 'rd'][n % 100 > 10 && n % 100 < 14 ? 0 : n % 10] || 'th');
export const count = (n, one, many) => `${n === 0 ? 'no' : n} ${n === 1 ? one : many || one + 's'}`;
const TRAITS = [['clever', 'slow learner'], ['disciplined', 'undisciplined'], ['ambitious', 'easily satisfied'], ['patient', 'impatient'], ['loves work', 'dislikes work'], ['wants children', 'not keen on children']];
export const TRAIT_NAMES = ['Intelligence', 'Discipline', 'Ambition', 'Patience', 'Love of work', 'Wish for children'];
/** A trait near the middle, said softly: [above the average, below it]. */
const MILD = [['a bit clever', 'a bit slow to learn'], ['a bit disciplined', 'a bit undisciplined'], ['a bit ambitious', 'rather content'], ['a bit patient', 'a bit impatient'], ['rather likes work', 'would rather rest'], ['would like children', 'in no hurry for children']];
export const FAR = 12;                             // from 62 on a card says "clever", from 38 down "slow learner" (draft_data.py, WORD)
/** The character in plain words: the traits away from the middle, the strongest first; then, softly, what the Statistician reads nearer the middle.
    why = the terms of his forecast: whatever he may cite is on the card.
    byRace: only `most` fit, so those that weigh most in this race come first (key = the trait the race is about, before all others). */
export function character(traits, most = 6, why = [], byRace = false, key = -1) {
  const strong = traits.map((v, i) => ({ i, word: TRAITS[i][v > 50 ? 0 : 1], far: Math.abs(v - 50) })).filter(t => t.far >= FAR).sort((a, b) => b.far - a.far).slice(0, byRace ? 6 : most)
    .map(t => [(t.far >= 28 && /^(clever|disc|undisc|amb|pat|imp)/.test(t.word) ? 'very ' : '') + t.word, false, t.i]);
  const all = [...strong, ...why.filter(w => w[0] >= 2 && w[0] < 8 && Math.abs(traits[w[0] - 2] - 50) < FAR).map(w => [said(w, traits), true, w[0] - 2])];
  const weight = i => i === key ? Infinity : Math.abs((why.find(w => w[0] === i + 2) || [0, 0])[1]);
  return byRace ? all.map(t => [...t, weight(t[2])]).sort((a, b) => a[3] === b[3] ? 0 : b[3] - a[3]).slice(0, most) : all;
}
/** What a column of the regression says of someone: [above the average, below it]. */
export const SAYS = [['bread was dear', 'bread was cheap'], ['a girl', 'a boy'], ...TRAITS, ['a well-off home', 'a modest home'], ['older siblings', 'no big family'], ['educated parents', 'parents without diplomas'],
  ['wealthy now', 'little wealth now'], ['a high place in the village', 'a low place in the village'], ['a good wage', 'a low wage'], ['skilled', 'little skill'], ['works hard', 'takes it easy'],
  ['has a diploma', 'has no diploma'], ['still studying', 'not studying'], ['in a couple', 'single'], ['has children', 'no children yet'], ['a full house', 'few mouths at home'],
  ['happy', 'not so happy'], ['a head start', 'far behind'], ['parents alive', 'lost a parent'], ['rich parents', 'poor parents']];
export const said = (w, traits) => (w[0] >= 2 && w[0] < 8 && Math.abs(traits[w[0] - 2] - 50) < FAR ? MILD[w[0] - 2] : SAYS[w[0]])[w[2] ? 0 : 1];
export const LEVEL = ['no school', 'secondary school', 'higher school'];

export const pick = a => a[Math.floor(Math.random() * a.length)];
/** What the crier shouts about an event of someone's life: [importance 1-3, sentence, sound]. lost = the partner who died before a new wedding. */
export function cry(n, e, lost) {
  const [, what, d] = e;
  switch (what) {
    case 'wed': return lost ? [2.5, `After losing ${lost}, ${n} marries ${d}.`, 'wed'] : [2, pick([`${n} marries ${d}!`, `Wedding bells: ${n} and ${d}.`, `${n} says yes to ${d}.`]), 'wed'];
    case 'widow': return [3, `${n} loses ${d}.`, 'die'];
    case 'pass': return [2, d === 2 ? `${n} earns the higher diploma!` : `${n} finishes secondary school.`, 'child'];
    case 'fail': return [2, `${n} fails the exam. School is over.`, 'rival'];
    case 'drop': return [2, `No money left for school: ${n} drops out.`, 'rival'];
    case 'inherit': return [d >= 60 ? 3 : 1, `${n} inherits ${d} coins.`, 'child'];
    case 'orphan': return [1, `${n} loses a ${d}.`, null];
    case 'child': return [1, pick([`A baby for ${n}: ${d}!`, `${n} has a child, ${d}.`, `Welcome, ${d}! ${n} is up all night.`]), 'child'];
    case 'grand': return [2, pick([`A grandchild for ${n}: ${d}!`, `${d} is born. ${n}'s line grows.`]), 'child'];
    case 'die': return [8, `${n} dies at ${d[0]}${d[1] === 'starvation' ? ', of hunger' : ''}.`, 'die'];
  }
  return [0, '', null];
}
/** Two runners of the same race marry. */
export const together = (a, b, goal) => pick([`Two runners, one wedding: ${a} marries ${b}!`, `${a} marries ${b}. Both are in this race!`]) + ({ gold: ' One home, one purse from now on.', line: ' Same family, same finish?' }[goal] || '');
/** A fortune (or a place) that jumps or crashes. Only the dates are compared: "about when" is timing, never a cause. */
export function swing(n, girl, s) {
  const what = s.goal === 'climb' ? `${n} ${s.up ? 'climbs' : 'drops'} ${s.by} places` : `${n}'s wealth ${s.up ? 'doubles' : 'halves'}`;
  return `${what} around ${s.at}${s.near ? `, about when ${girl ? 'she' : 'he'} ${turning[s.near[1]]}` : ', with no big event on record'}.`;
}
export const swingTag = s => `${s.goal === 'climb' ? `${s.up ? '+' : '−'}${s.by} places` : s.up ? 'wealth doubled' : 'wealth halved'}${s.near ? ` · ${{ wed: 'wedding', widow: 'widowed', pass: 'school done', fail: 'left school', drop: 'left school', inherit: 'inheritance', child: 'new baby', orphan: 'lost a parent' }[s.near[1]]} that year` : ''}`;
export const tag = e => ({ wed: 'married', widow: 'widowed', pass: e[2] === 2 ? 'higher diploma' : 'school done', fail: 'exam failed', drop: 'no money for school', inherit: `+${e[2]} coins`,
  orphan: `lost ${e[2] === 'mother' ? 'mum' : 'dad'}`, child: e[2], grand: `${e[2]}`, die: '' })[e[1]];
export const turning = { wed: 'married', widow: 'lost a partner', pass: 'finished school', fail: 'left school', drop: 'left school', inherit: 'inherited', child: 'had a child', grand: 'got a grandchild', orphan: 'lost a parent' };

/** True patterns, by goal: the number under each is measured on every newborn we recorded. */
export const FACTS = {
  gold: f => [
    `Discipline goes with money: ${f.disciplined.gold[0]} % of disciplined children end in the richest third, ${f.disciplined.gold[1]} % of undisciplined ones.`,
    `A clever poor child ends in the richest third ${f.clever.gold[0]} % of the time. A slow learner from the same homes: ${f.clever.gold[1]} %. Cleverness barely counts here.`,
    `Born rich helps a little: ${f.spoon[0]} % reach the richest third, ${f.spoon[1]} % of those born poor.`,
    `Children are expensive: ${f.wants[2]} % of those who want them reach the richest third, ${f.wants[3]} % of those who do not.`,
    `Below the middle at 30? ${f.late[0]} % still reach the richest third at 40.`],
  joy: f => [
    `Ambition makes people richer but not happier: ${f.ambition[2]} % of the ambitious are in the happiest third, ${f.ambition[3]} % of the easily satisfied.`,
    `Loving work is a gift: ${f.worklove[0]} % end in the happiest third, ${f.worklove[1]} % of those who dislike it.`],
  line: f => [
    `Wanting children works: ${f.wants[0]} % of those who do end with the most grandchildren (top third), ${f.wants[1]} % of those who do not.`,
    `${f.grave} % of the winners of this race never saw the finish: they died before 75, and their children ran on.`],
  climb: f => [
    `Start low, rise high: ${f.fall[0]} % of the children born poor are among the best climbers, ${f.fall[1]} % of those born rich. From the bottom, luck mostly points up.`],
};

/** The best third of all lives, in the words of each race. */
export const THIRD = { gold: 'the richest third', joy: 'the happiest third', line: 'the third with the most grandchildren', climb: 'the third that rises most' };
/** Badges. test(r) looks at a finished round: r = {goal, team, rows (by runner), won, places, move18, move30, streak, ...}. */
export const BADGES = [
  { id: 'clever', icon: 'book', name: 'The poor clever child', how: 'A clever child from a poor home ends on your podium.', fact: (f, d, g) => `Mostly luck: of the clever children from poor homes, ${f.clever[g][0]} % end in ${THIRD[g]}. Slow learners from the same homes: ${f.clever[g][1]} %.`,
    test: r => r.team.some(i => r.at(i) <= 3 && r.x(i).traits[0] >= 50 + FAR && r.x(i).cards[0].pct <= 34) },
  { id: 'grit', icon: 'loaf', name: 'Quiet discipline', how: 'Win with a disciplined child nobody would call clever.', fact: (f, d, g) => { const [a, b] = f.disciplined[g]; return `${a - b >= 5 ? 'A real pattern' : 'Here it hardly matters'}: ${a} % of disciplined children end in ${THIRD[g]}, ${b} % of undisciplined ones.`; },
    test: r => r.won && r.team.some(i => r.at(i) <= 3 && r.x(i).traits[1] >= 50 + FAR && r.x(i).traits[0] < 55) },
  { id: 'spoon', icon: 'crown', name: 'Silver spoon', how: 'In a race to be richest, your child of a rich home comes first.', fact: f => `A small push: ${f.spoon[0]} % of children born rich reach the richest third, ${f.spoon[1]} % of those born poor.`,
    test: r => r.goal === 'gold' && r.team.some(i => r.at(i) === 1 && r.x(i).cards[0].pct >= 66) },
  { id: 'content', icon: 'heart', name: 'Enough is plenty', how: 'Take the happiest life with an easily satisfied child.', fact: f => `The strongest pattern of all: ${f.ambition[3]} % of the easily satisfied end in the happiest third, ${f.ambition[2]} % of the ambitious.`,
    test: r => r.goal === 'joy' && r.team.some(i => r.at(i) === 1 && r.x(i).traits[2] <= 50 - FAR) },
  { id: 'rags', icon: 'coin', name: 'From the bottom', how: 'Win "Rose furthest" with a child born among the poorest.', fact: f => `Regression to the mean: ${f.fall[0]} % of the poor-born are top climbers, ${f.fall[1]} % of the rich-born.`,
    test: r => r.goal === 'climb' && r.team.some(i => r.at(i) === 1 && r.x(i).cards[0].pct <= 25) },
  { id: 'late', icon: 'loaf', name: 'Late bloomer', how: 'Your runner is in the last four at 30 and still makes the podium.', fact: (f, d, g) => g === 'gold' ? `Not so rare: ${f.late[0]} % of those below the middle at 30 are in the richest third at 40.` : `At 30 the cards told ${share(d.r2[g], 30)} % of this story. The rest was still open.`,
    test: r => r.team.some(i => r.at(i) <= 3 && r.at30(i) >= 5) },
  { id: 'grave', icon: 'grave', name: 'The line goes on', how: 'Win the grandchildren race with someone who died on the way.', fact: f => `${f.grave} % of all winners of this race died before 75.`,
    test: r => r.goal === 'line' && r.team.some(i => r.at(i) === 1 && r.x(i).ev.some(e => e[1] === 'die')) },
  { id: 'early', icon: 'star', name: 'Early believer', how: 'Double at 18 the runner who comes first.', fact: (f, d, g) => `At 18 the cards told only ${share(d.r2[g], 18)} % of this story.`, test: r => r.doubleAt === 18 && r.at(r.double) === 1 },
  { id: 'swap', icon: 'swap', name: 'Good eye', how: 'Swap out a living runner for one who beats them by 3 places or more.', fact: (f, d, g) => `At 30 the cards told ${share(d.r2[g], 30)} % of this story.`, test: r => r.swaps.some(([o, n, lived]) => lived && r.at(o) - r.at(n) >= 3) },
  { id: 'upset', icon: 'dice', name: 'Against the numbers', how: 'Win when the Statistician\'s own numbers at birth said your draft was the weaker one.', fact: () => 'A forecast is an average. You played one life, not the average.', test: r => r.won && r.hopeYou < r.hopeStat },
  { id: 'hat', icon: 'crown', name: 'Hat trick', how: 'Your three runners take the first three places.', fact: () => 'One team of 56 does it. Pure guessing gets it once in 56 races.', test: r => r.team.every(i => r.at(i) <= 3) },
  { id: 'streak', icon: 'star', name: 'Three in a row', how: 'Beat the Statistician three times running.', fact: () => 'Random picks would do it about once in 60 tries.', test: r => r.streak >= 3 },
];
/** R2 as a share in %, at the age nearest to k. */
export const share = (curve, k) => Math.max(0, Math.round(100 * curve.reduce((b, p) => Math.abs(p[0] - k) < Math.abs(b[0] - k) ? p : b)[1]));
