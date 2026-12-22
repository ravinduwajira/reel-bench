// The race: the hero runs a dark road to a neon SUCCESS sign; critics, doubt and pressure try to stop them;
// life knocks them down and they crawl over the line.
STORY = {
  mode: 'journey', world: 'road',
  hook: 'How far #will #you #go?',
  hero: { label: 'YOU' },
  accent: '#ff7a1a',
  enemyColor: '#ff3b3b',
  goal: { kind: 'sign', label: 'SUCCESS' },
  music: { mood: 'tension', seed: 7 },
  beats: [
    { do: 'run', dur: 2.0 },
    { do: 'grab', dur: 4, enemy: 'LAZINESS' },
    { do: 'weight', dur: 4.5, enemy: 'PRESSURE' },
    { do: 'words', dur: 3.5, words: ['YOU CAN\'T DO IT', 'JUST QUIT', 'IT\'S OVER', 'LOL'] },
    { do: 'throw', dur: 4, enemy: 'CRITICISM', words: ['LOSER', 'NEVER', 'STOP'] },
    { do: 'fall', dur: 3.5, enemy: 'LIFE' },
    { do: 'goal', dur: 6, say: 'Life can break my legs. #Not #my #will.' },
  ],
  endLine: 'What\'s stopping #you?',
};
