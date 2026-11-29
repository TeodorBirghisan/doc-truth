# Evaluation cases

These cases pin down how `doc-truth check` has to behave. Each one is a small
set of docs, the evidence a host produced, and the findings a good answer must
and must not contain. They come from real weekly runs of the script doc-truth
grew out of, rewritten for a made-up host.

## Running the cases

The test suite checks that every case is valid and that its reference answer
scores perfectly. It also sends each reference answer through the whole model
call, with a stand-in for `claude` that replays it. None of that calls a
model.

The live evaluation sends the cases to the real model:

```sh
uv run python -m evals.live                          # every case, 3 runs each
uv run python -m evals.live stale-status --runs 1 --model opus
```

It needs [Claude Code](https://docs.anthropic.com/en/docs/claude-code)
installed and logged in, and it costs tokens: it makes one call per case and
run, plus a second one when an answer can't be used. A case passes when each
`must-find` is met in more than half of its runs, and no run has a false
positive, a `must-not-find` match or an error. The command exits with 0 when
every case passes and 1 when any fails. It saves the prompts and every answer
in `evals/runs/`, which git ignores.

Answers are scored after quote verification (`src/doc_truth/verify.py`), the
way `check` reports them. A dropped finding isn't counted as wrong, but a
dropped `must-find` counts as missed. The `dropped` column counts them, and
the reasons are listed under the table.

## The cases

| Case | A good answer |
|---|---|
| `snapshot-cron-contradiction` | finds, as CONFIRMED, that two docs claim a cron restriction the installed cron file doesn't have |
| `apt-scope-cross-doc` | finds that the operations manual and two notes disagree, with no probe to settle it |
| `omission-claimed-complete` | finds a cron job missing from a section the config's notes call complete |
| `omission-not-claimed` | reports nothing: the same job is missing, but nothing claims the section is complete |
| `failed-user-probe` | finds a real schedule drift and reports nothing from two probes that failed |
| `other-host-path` | finds a missing path, but doesn't CONFIRM paths the notes place on another machine |
| `history-note` | reports nothing from lines that record what used to be true |
| `stale-status` | finds a job described as planned that already runs |
| `clean` | reports nothing |
| `spelling-and-rounding` | reports nothing from misspelt words around correct facts, or from a time that's fairly rounded |
| `value-in-passing` | finds a wrong time mentioned in passing, in a sentence about another job in a long manual |
| `haystack` | finds one schedule drift among 12 docs and 14 probes that otherwise agree |
| `redacted-value` | finds a real drift on a unit's line and reports nothing about the password the evidence hides on that same line |

## What a case contains

```
cases/<name>/
├── doc-truth.toml   the docs and probes, as a user would write them
├── docs/ notes/     the documents
├── evidence.toml    what each probe printed
├── expected.toml    what a good answer must and must not contain
└── reference.json   a hand-written answer that meets expected.toml
```

### `evidence.toml`

One `[[results]]` table per probe in `doc-truth.toml`, giving `exit-code` (or
`timed-out = true`) and optionally `stdout` and `stderr`. The tests turn it
into the same evidence `doc-truth collect` writes, through the same code, so
the model sees exactly what it would see on a real host. A probe fails by the
same rules as in `collect`, and its output is redacted by the same rules too,
using the case's `[redaction]` table if it has one.

### `expected.toml`

Three kinds of entries, each with an `id` and an optional `note`:

- `[[must-find]]`: a finding the answer must contain. It gives the `doc`
  locations the finding may cite, as `FILE:LINE` or `FILE:START-END`, and
  optionally the `evidence` it must rest on: `probe:NAME` or another doc
  location. `confidence = "confirmed"` requires a CONFIRMED finding.
- `[[must-not-find]]`: a finding the answer must not contain, described by any
  of `doc`, `evidence` and `confidence`.
- `[[allowed]]`: findings that are acceptable but not required.

A finding matches an entry when its cited lines overlap one of the entry's
locations, its evidence is one of the entry's sources, and its confidence
matches. The kind of finding isn't compared, because "contradiction" and
"stale status" are often both fair descriptions. Any finding that matches no
entry is a false positive, and a case passes only with no false positives.

### `reference.json`

A complete answer in the findings format `check` asks the model for
(`src/doc_truth/findings.py`). It shows that `expected.toml` can be met.
Quote verification keeps every finding in it unchanged, so each quote cites
exactly the lines it covers.

## Writing a case

- Use the made-up host: `homeserver`, user `ops`, the `example.org` and
  `example.com` domains, and documentation IP addresses (192.0.2.0/24,
  198.51.100.0/24, 203.0.113.0/24). The tests reject other public addresses.
  A tailnet appears only as its ranges, `100.64.0.0/10` and
  `fd7a:115c:a1e0::/48`, never as one address. Time zones are UTC,
  Europe/Berlin or Africa/Nairobi (labels UTC, CET, CEST, EAT).
- Everything except the planted problem must agree with the evidence. A case
  with an accidental contradiction punishes a model for being right.
- When doc-truth reports a false positive in real use, turn it into a case.
