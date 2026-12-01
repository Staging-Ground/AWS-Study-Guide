"""Shuffle multiple-choice answer letters in the study-guide Markdown files.

For each question: options are lines `- **X.** text`; the following <details>
block holds the answer line (`**Correct: X.**`, `**X.**`, `**X and Y.**`) and
explanation bullets (`- **X:**`, `- **X** —`). The script permutes letters so
correct answers are balanced across positions, rewrites every bold letter token
inside the details block, re-sorts the option and explanation lines, and
verifies the correct option texts are unchanged.

Usage (from the repo root):
    python3 -I tools/shuffle_answers.py module-*.md practice-*.md

Edits files in place, so commit or stash first and review `git diff` after.
See tools/README.md for why this exists.
"""
import random
import re
import sys

OPT = re.compile(r'^- \*\*([A-E])\.\*\* (.*)$')
ANS = re.compile(r'^\*\*(Correct: )?([A-E](?:(?:, | and )[A-E])*)\.\*\*')
LETTERS = 'ABCDE'


def parse_letters(spec):
    return re.findall(r'[A-E]', spec)


def fmt_letters(letters):
    letters = sorted(letters)
    if len(letters) == 1:
        return letters[0]
    if len(letters) == 2:
        return f'{letters[0]} and {letters[1]}'
    return ', '.join(letters[:-1]) + ' and ' + letters[-1]


def remap_details(lines, m):
    out = []
    for ln in lines:
        mm = ANS.match(ln)
        if mm:
            new = fmt_letters([m[x] for x in parse_letters(mm.group(2))])
            ln = '**' + (mm.group(1) or '') + new + '.**' + ln[mm.end():]
        else:
            # **X**, **X:**, **X.** and **X and Y** tokens
            ln = re.sub(r'\*\*([A-E])((?: and [A-E])*)([:.]?)\*\*',
                        lambda g: '**' + fmt_letters([m[x] for x in parse_letters(g.group(1) + g.group(2))]) + g.group(3) + '**'
                        if g.group(2) else '**' + m[g.group(1)] + g.group(3) + '**', ln)
        out.append(ln)
    # re-sort contiguous explanation bullets by their first letter
    res, i = [], 0
    bullet = re.compile(r'^- \*\*([A-E])')
    while i < len(out):
        if bullet.match(out[i]):
            j = i
            while j < len(out) and bullet.match(out[j]):
                j += 1
            res.extend(sorted(out[i:j], key=lambda x: bullet.match(x).group(1)))
            i = j
        else:
            res.append(out[i]); i += 1
    return res


def process(path, rng):
    lines = open(path, encoding='utf-8').read().split('\n')
    i, n_q, dist = 0, 0, {}
    cycle = []
    prev = []
    while i < len(lines):
        if not OPT.match(lines[i]):
            i += 1; continue
        s = i
        while i < len(lines) and OPT.match(lines[i]):
            i += 1
        opts = [OPT.match(l).groups() for l in lines[s:i]]
        letters = [o[0] for o in opts]
        if letters != list(LETTERS[:len(letters)]):
            raise SystemExit(f'{path}:{s+1}: option letters not contiguous: {letters}')
        d0 = next(k for k in range(i, len(lines)) if lines[k].startswith('<details>'))
        d1 = next(k for k in range(d0, len(lines)) if lines[k].startswith('</details>'))
        ans_line = next(lines[k] for k in range(d0, d1) if ANS.match(lines[k]))
        correct = parse_letters(ANS.match(ans_line).group(2))
        before = sorted(t for (l, t) in opts if l in correct)
        k = len(opts)
        # choose new positions for the correct answers
        if len(correct) == 1 and k == 4:
            if not cycle:
                cycle = list('ABCD'); rng.shuffle(cycle)
                while len(prev) >= 1 and cycle[0] == prev[-1]:
                    rng.shuffle(cycle)
            target = [cycle.pop(0)]
        else:
            target = sorted(rng.sample(LETTERS[:k], len(correct)))
        others_new = [x for x in LETTERS[:k] if x not in target]
        rng.shuffle(others_new)
        m = {}
        for old, new in zip(sorted(correct), target):
            m[old] = new
        for old in [x for x in LETTERS[:k] if x not in correct]:
            m[old] = others_new.pop(0)
        new_opts = sorted(((m[l], t) for (l, t) in opts), key=lambda x: x[0])
        lines[s:i] = [f'- **{l}.** {t}' for (l, t) in new_opts]
        lines[d0:d1] = remap_details(lines[d0:d1], m)
        # verify
        ans_line = next(lines[x] for x in range(d0, d1) if ANS.match(lines[x]))
        now = parse_letters(ANS.match(ans_line).group(2))
        after = sorted(t for (l, t) in new_opts if l in now)
        if before != after:
            raise SystemExit(f'{path}:{s+1}: correct text changed')
        key = fmt_letters(now)
        dist[key] = dist.get(key, 0) + 1
        prev.append(key)
        n_q += 1
        i = d1 + 1
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'{path}: {n_q} questions, answers {dict(sorted(dist.items()))}')


if __name__ == '__main__':
    for p in sys.argv[1:]:
        process(p, random.Random('study-guide:' + p.rsplit('/', 1)[-1]))
