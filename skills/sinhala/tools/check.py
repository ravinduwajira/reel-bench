#!/usr/bin/env python3
"""Check (and fix) a Sinhala narration script before the user records it.

  python check.py <script.md | script.json | file.txt> [--fix] [--max-words 16] [--no-spell]
  (the spelling check loads in about 35 s the first time; --no-spell skips it)

Reads an explainroo script.md ("## <scene>" blocks), a Doc Bench script.json (beats[].si) or plain text.
Prints one line per problem, grouped by scene or beat:

  BROKEN   letters stored in a way that renders wrongly or breaks search and captions:
           split vowel signs (ෙ + ා instead of ො), a vowel sign with no letter before it, two vowel signs in a row,
           ්ර / ්ය without the zero-width joiner (shows as "ශ්රී" instead of "ශ්‍රී"), stray joiners.  --fix repairs these.
  LATIN    English letters in the narration (write the word in Sinhala script as people say it: ෆෝන් එක).
  DIGITS   numbers written as digits in the narration (write them as they are read: එක්දහස් නවසිය හතළිස් අට).
  LONG     a sentence over --max-words words (default 16): split it, the recording needs pauses.
  REPEAT   the same word twice in a row (often a typo).
  SPELL    (only when sinlib is installed: pip install sinlib) a word its dictionary does not know, with a suggestion.

--fix writes the repaired text back (a .bak copy is kept) and only changes BROKEN problems; the others need a person.
Exit code 1 when anything BROKEN is left, so other tools can stop on it.
"""
import json, re, sys, unicodedata
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ZWJ, ZWNJ, AL = '‍', '‌', '්'               # joiner, non-joiner, al-lakuna (virama)
CONS = '[ක-ෆ]'
VSIGN = '[ා-ෟෲෳ]'                        # dependent vowel signs (pili)
SIN = re.compile('[඀-෿]')


# ------------------------------------------------------------------ repairs

def repair(t):
    """returns (fixed text, list of what was changed)"""
    notes = []
    n = unicodedata.normalize('NFC', t)                     # ෙ+ා -> ො, ෙ+් -> ේ, ෙ+ෟ -> ෞ ...
    if n != t: notes.append('joined split vowel signs')
    t = n
    # rakaransaya / yansaya: consonant + ් + ර/ය needs ZWJ between ් and ර/ය (ශ්‍රී, ක්‍රි, ව්‍යාපාර).
    # Only when another consonant comes before the virama; ර්‍ය style (repaya) is left as written.
    t2 = re.sub(f'({CONS}){AL}(?!{ZWJ})([රය])', lambda m: m.group(1) + AL + ZWJ + m.group(2), t)
    t2 = re.sub(f'(ර){AL}{ZWJ}(ය)', r'\1' + AL + r'\2', t2)   # keep ර්ය (repaya + ya) without the joiner
    if t2 != t: notes.append('added the joiner in ්‍ර / ්‍ය')
    t = t2
    # a joiner belongs after the virama before a letter (්‍ර ්‍ය, touching letters), or in repaya (ර‍්); drop the rest
    t2 = re.sub(f'(?<!{AL}){ZWJ}(?!{AL})|(?<={AL}){ZWJ}(?!{CONS})', '', t)
    t2 = t2.replace(ZWNJ, '')
    if t2 != t: notes.append('removed stray joiners')
    return t2, notes


def broken(t):
    """problems that repair() can't fix by itself"""
    out = []
    for m in re.finditer(f'(^|[^඀-෿{ZWJ}]){VSIGN}', t):
        out.append(f'vowel sign with no letter before it: "{t[max(0, m.start()-6):m.end()+6].strip()}"')
    for m in re.finditer(f'{VSIGN}{VSIGN}', t):
        out.append(f'two vowel signs in a row: "{t[max(0, m.start()-6):m.end()+6].strip()}"')
    return out


# ------------------------------------------------------------------ reading the script

def blocks(path):
    """[(label, text)] from script.md, Doc Bench script.json or plain text"""
    p = Path(path)
    raw = p.read_text(encoding='utf-8-sig')
    if p.suffix == '.json':
        j = json.loads(raw)
        beats = j.get('beats', j if isinstance(j, list) else [])
        return [(f'beat {i+1}', b.get('si', '')) for i, b in enumerate(beats) if isinstance(b, dict) and b.get('si')]
    if re.search(r'^##\s', raw, re.M):
        out = []
        for m in re.finditer(r'^##\s+([^\n]*)\n(.*?)(?=^##\s|\Z)', raw, re.S | re.M):
            body = '\n'.join(l for l in m.group(2).splitlines() if not l.lstrip().startswith('>'))
            out.append((m.group(1).strip(), body))
        return out
    return [('text', raw)]


def spoken(t):
    t = re.sub(r'\{([^|{}]*)\|([^{}]*)\}', r'\2', t)        # {shown|spoken} -> spoken
    return re.sub(r'\[(#[^\]]*|pause[^\]]*)\]', ' ', t)


def sentences(t):
    return [s.strip() for s in re.split(r'(?<=[.?!।:;])\s+|\n+', t) if s.strip()]


def words(s):
    return [w for w in re.findall(f'[\\w඀-෿{ZWJ}]+', s) if SIN.search(w) or re.search('[A-Za-z0-9]', w)]


# ------------------------------------------------------------------ spelling (optional)

def speller():
    try:
        from sinlib.spellcheck import TypoDetector       # sinlib >= 0.3 (MIT)
        d = TypoDetector()
        def check(w):
            try:
                fix = d(w)
                return None if not fix or fix == w else fix
            except Exception:
                return None
        return check
    except Exception:
        return None


# ------------------------------------------------------------------ main

def main(a):
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    if not sys.flags.utf8_mode and '--no-spell' not in a:
        # sinlib reads its word lists in the Windows default encoding and crashes; run again in UTF-8 mode
        import subprocess
        return subprocess.call([sys.executable, '-X', 'utf8', __file__, *a])
    path, fix = a[0], '--fix' in a
    maxw = int(a[a.index('--max-words') + 1]) if '--max-words' in a else 16
    p = Path(path)

    if fix:
        raw = p.read_text(encoding='utf-8-sig')
        new, notes = repair(raw)
        if new != raw:
            p.with_name(p.name + '.bak').write_text(raw, encoding='utf-8')
            p.write_text(new, encoding='utf-8')
            print(f'FIXED  {", ".join(notes)} (old copy: {p.name}.bak)')
        else:
            print('nothing to fix')

    import warnings; warnings.filterwarnings('ignore')
    spell = None if '--no-spell' in a else speller()
    counts = {}
    total_words = 0

    def say(label, kind, msg):
        counts[kind] = counts.get(kind, 0) + 1
        print(f'{kind:<7}{label}: {msg}')

    for label, text in blocks(p):
        fixed, notes = repair(text)
        for n in notes: say(label, 'BROKEN', n + '  (run with --fix)')
        for n in broken(fixed): say(label, 'BROKEN', n)
        t = spoken(fixed)
        for s in sentences(t):
            ws = words(s)
            total_words += len(ws)
            if not SIN.search(s): continue                # a heading or note in English
            lat = sorted(set(re.findall(r'[A-Za-z][A-Za-z\'-]*', s)))
            if lat: say(label, 'LATIN', ', '.join(lat) + f'  in "{s[:60]}"')
            dig = re.findall(r'\d[\d,.]*', s)
            if dig: say(label, 'DIGITS', ', '.join(dig) + f'  in "{s[:60]}"')
            if len(ws) > maxw: say(label, 'LONG', f'{len(ws)} words: "{s[:70]}..."')
            for x, y in zip(ws, ws[1:]):
                if x == y and SIN.search(x): say(label, 'REPEAT', f'"{x} {y}"  (fine if meant, like හෙමින් හෙමින්)')
            if spell:
                for w in ws:
                    if SIN.search(w) and len(w) > 2:
                        sug = spell(w)
                        if sug: say(label, 'SPELL', f'{w} -> {sug}?  (a suggestion: borrowed words like හැකර් are often flagged)')

    print(f'\n{total_words} words.', ' '.join(f'{k}: {v}' for k, v in sorted(counts.items())) or 'No problems found.')
    if spell is None:
        print('(spelling not checked: pip install sinlib to add it)')
    return 1 if counts.get('BROKEN') and not fix else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
