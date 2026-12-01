# Question-set tools

Two small Python scripts (standard library only) for keeping the practice questions honest.

| Script | What it does | Changes files? |
|---|---|---|
| `check_questions.py` | Reports the correct-answer letter spread, how often the correct option is the longest, and unbalanced `<details>` tags | No |
| `shuffle_answers.py` | Re-letters the options so correct answers are spread evenly across A–D, remaps every letter reference in the explanations, and verifies each correct answer's text is unchanged | Yes, in place |

```bash
# from the repo root
python3 -I tools/check_questions.py module-*.md practice-*.md
python3 -I tools/shuffle_answers.py practice-soa-c03.md   # then review: git diff
```

## Why these exist

In November 2026 a review found that 117 of the 124 questions Copilot had written had **A** as the answer, and the correct option was usually the longest one. The original drills leaned toward **B**. A learner picks up those patterns without meaning to, and they don't carry over to the real exam. Whoever writes the questions, human or AI, tends to put the right answer first and make it the most detailed, so the bias will come back whenever new questions are added.

## Alternatives considered

- **Re-letter by hand.** Workable for one question, error-prone for hundreds: every explanation bullet and "Correct:" line has to change with it. That's why the script checks that each correct answer's *text* is unchanged.
- **Randomize at study time** (a quiz app that shuffles options). Better for repeated practice, but the guide is plain Markdown read in an editor or on GitHub, and an app is more than it needs.
- **Leave it.** Rejected, because a predictable answer position undermines the point of the drills.

## How to use it when adding questions

1. Write the question in the existing format: options as `- **A.** …`, then a `<details>` block whose answer line is `**Correct: A.**` or `**A.**` and whose explanation bullets start with `- **B:**` or `- **B** —`.
2. Run `check_questions.py`. If the letters are skewed, run `shuffle_answers.py` on that file and review `git diff`.
3. The length check is manual: if the correct option is the longest well over a quarter of the time, trim it (put the reasoning in the explanation) or give a wrong option comparable detail. If it is almost never the longest, that is a giveaway too.

Shuffling is seeded by the file name, so it is repeatable. A re-run on an unchanged file keeps every correct-answer letter where it was, but it reorders the wrong options in **every** question. Adding a question shifts the sequence for the questions after it. Expect a larger diff than the questions you added, and check that each "Correct:" line still matches its option in `git diff`.

## When to revisit

- If the guide moves into a quiz app or flashcard tool that shuffles options itself, retire `shuffle_answers.py`.
- If the question format changes (new answer-line style, more than five options), update the regexes at the top of both scripts. Both scripts stop with an error rather than guessing when the option letters aren't contiguous.
