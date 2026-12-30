# Conventions

## Sentences

`data/sentences.tsv` has one sentence per line: `id`, `set`, `topic`, `text`, `say`.

- The text is what the developer wants to **see on screen**, not how it sounds.
- Every English word is marked: `[commit]`. Other kinds are named: `[README.md|file]`,
  `[npm run build|command]`, `[get_user_data|name]`. Common words such as `file` and `email` are
  marked too, so there is no judgement about which words "count".
- `say` is a reading hint, filled in only when the written form is not obvious.
- 76 sentences contain English terms. 24 are plain Vietnamese, to measure harm. Several of those
  use words that sound like programming terms (*tết*/test, *phai*/file, *cơm, mít*/commit).
- `set` is `tune` (20 sentences) or `test` (80). See "Splits".

The sentences were drafted for this project with the help of an AI assistant (Claude). They are not
quotes from real users and contain no private project details. They are read aloud from a script, so
they are cleaner than real dictation: no hesitation, no restarts.

## What counts as the same text

Reference and model output go through the same function, `canonical()` in `devspeech/text.py`:

| Written | Also accepted | Rule |
|---|---|---|
| `Commit` | `commit` | Case and punctuation are ignored |
| `config.yaml` | `config chấm yaml`, `config dot yaml` | A dot inside a name is a spoken word |
| `get_user_data` | `get user data` | `_`, `-` and `/` are not spoken; if they are, they are dropped |
| `8080` | `tám không tám không`, `tám nghìn không trăm tám mươi` | Numbers become digits |
| `xóa` | `xoá` | Both tone placements are the same word |

Known limits: `kỹ`/`kĩ` count as different words. `một nghìn hai` is read as 1002, although people
often mean 1200. Command flags such as `--watch` are not in version one, because speakers read them
in too many ways.

## Scores

- **Word error rate (WER)**: wrong, missing and extra words, divided by reference words.
- **Term recall**: of the marked terms, how many appear in the output, in the exact canonical form.
  A term said twice must appear twice.
- **Term recall, spaces ignored**: also accepts `type script` for `TypeScript`.
- **Intervals**: 95% bootstrap, 2,000 samples, resampling speakers *and* sentences. With one speaker
  they only describe the choice of sentences.

"Written instead" in the reports comes from a word alignment (`written_instead()` in
`devspeech/score.py`). It is approximate and does not change any score.

Term recall checks that a term appears somewhere in the sentence, not that it is in the right place.

## Splits

A split belongs to a **speaker** and to a **sentence**. Tuning uses only tuning speakers reading
tuning sentences. Reports use only test speakers reading test sentences. The code enforces this, so
neither a voice nor a sentence can leak from tuning into the results.

## Term correction

`data/glossary.tsv` stands for what one user would write: terms, plus forms they have seen the
recogniser produce. It was written before any model was run and was not changed after looking at
model output. Some benchmark terms are missing from it on purpose, and some of its terms never occur
in the benchmark. Reports show recall for listed and unlisted terms separately.

The glossary refuses a one-syllable form that could be a Vietnamese word (`tết` for `test`),
because replacing it everywhere would damage normal sentences.

The sound threshold was set in advance, then checked on the synthetic tuning voice and on ordinary
Vietnamese text, never on test clips. The numbers are in [synthetic-run.md](synthetic-run.md).
