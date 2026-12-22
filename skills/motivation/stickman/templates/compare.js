// The comparison: figures labelled as approaches do the same task over 100 days, with counters.
// One quits with an excuse, one goes slow, the obsessed one wins. task: 'pullup' or 'stack'.
STORY = {
  mode: 'compare', task: 'pullup', dur: 15, days: 100,
  hook: 'Don\'t just be disciplined. #Be #obsessed.',
  lanes: [
    { label: 'MOTIVATION', color: '#ffd23d', rate: 1, quit: { day: 8, say: "I'll start | Monday." } },
    { label: 'DISCIPLINE', color: '#ffffff', rate: 40 },
    { label: 'OBSESSION', color: '#ff4b3a', rate: 180, fire: true },
  ],
  lines: [ { at: 10.5, text: 'Motivation #fades. Obsession #stays.', dur: 3 } ],
  goal: { label: 'SUCCESS' },
  music: { mood: 'triumph', seed: 3 },
};
