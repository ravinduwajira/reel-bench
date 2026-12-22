// The climb: the hero walks up an endless staircase; each obstacle tries to stop them; a door of light at the top.
STORY = {
  mode: 'journey', world: 'stairs',
  hook: 'Discipline #doesn\'t #negotiate',
  hero: { label: 'DISCIPLINE' },
  accent: '#ff9a2e',
  goal: { kind: 'door', label: 'SUCCESS' },
  music: { mood: 'tension', seed: 4 },
  beats: [
    { do: 'climb', dur: 2.2, say: 'Every day, #one #more #step.' },
    { do: 'tempt', dur: 4.5, enemy: 'DISTRACTION', item: 'phone', say: 'It offers you #comfort.' },
    { do: 'grab', dur: 4.5, enemy: 'LAZINESS', say: 'It pulls you #back.' },
    { do: 'throw', dur: 4.5, enemy: 'DOUBT', words: ['NOT GOOD ENOUGH', 'GIVE UP', 'WHY TRY?'] },
    { do: 'block', dur: 4.5, enemy: 'FEAR', say: 'It stands in your #way.' },
    { do: 'climb', dur: 1.5 },
    { do: 'goal', dur: 5, say: 'Discipline #keeps #climbing.' },
  ],
  endLine: 'Which one stops #you?',
};
