"""Report answer-pattern giveaways in the study-guide question sets (read-only).

For each file, prints:
  - how often each letter is the correct answer (should be roughly even)
  - how often the correct option is strictly the longest one
    (about 25% for four-option questions is the chance level; much higher
    teaches "pick the longest", much lower teaches "never pick the longest")
  - whether <details> tags are balanced

Usage (from the repo root):
    python3 -I tools/check_questions.py module-*.md practice-*.md
"""
import re
import sys

OPT = re.compile(r'^- \*\*([A-E])\.\*\* (.*)$', re.M)
ANS = re.compile(r'^\*\*(?:Correct: )?([A-E](?:(?:, | and )[A-E])*)\.\*\*', re.M)


def check(path):
    text = open(path, encoding='utf-8').read()
    blocks = text.split('<details>')
    letters, longest, single = {}, 0, 0
    for i, before in enumerate(blocks[:-1]):
        opts = OPT.findall(before.split('</details>')[-1])
        ans = ANS.search(blocks[i + 1])
        if not opts or not ans:
            continue
        correct = re.findall(r'[A-E]', ans.group(1))
        key = ' and '.join(correct)
        letters[key] = letters.get(key, 0) + 1
        if len(correct) == 1 and len(opts) >= 4:
            single += 1
            lengths = {k: len(v) for k, v in opts}
            c = correct[0]
            if lengths[c] > max(v for k, v in lengths.items() if k != c):
                longest += 1
    balanced = text.count('<details>') == text.count('</details>')
    total = sum(letters.values())
    pct = f'{100 * longest / single:.0f}%' if single else 'n/a'
    print(f'{path}: {total} questions | answers {dict(sorted(letters.items()))} | '
          f'correct is longest {longest}/{single} ({pct})'
          + ('' if balanced else ' | UNBALANCED <details> tags'))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        check(p)
