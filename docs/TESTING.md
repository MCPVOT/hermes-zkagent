# Testing

Three gates plus a fourth for the failure paths. Each answers a different question, and
passing one is not evidence about the others.

## 1. Does it load?

```bash
hermes plugins validate . --install-deps
hermes plugins doctor .
```

`validate` is the catalog's own check: the manifest parses, `requires_hermes` parses,
`register()` runs in isolation, the declared `provides_tools` / `provides_hooks` match what
was registered, no tool name collides with a builtin, the security scan is clean, and no
core module is rebound. `doctor` repeats discovery and registration in a temporary
`HERMES_HOME`.

Neither runs a tool. A plugin can pass both and return nothing useful.

## 2. Does it behave?

```bash
ZKAGENT_BIN=~/work/zkagent/target/release/zkagent python3 tests/smoke.py
```

It runs under a throwaway `HERMES_HOME` (`tempfile.mkdtemp`), so it never clears or races a
live profile's ledger — a test that deletes `state.json` in the session it is measuring would
be measuring nothing.

What it asserts, in order:

```
config   plugin.yaml config_schema defaults == DEFAULT_COSTS (all 7 keys)
status   binary resolved, version/format/commit printed
hook     5 tool calls recorded -> pending == 5
attest   verdict accept, 5 actions, total 9, cap 20
verify   verdict accept
tamper   one hex character flipped in proof.json -> exit 1, public_input_mismatch
disclose slot 2 -> a disclosure file that exists and contains a digest
replay   verify(run_id) again -> ok false, verdict replay, "already accepted"
attest 2 a second batch -> accept, execution_id 1002, total 8
session  session.json lists both ids, total 17, root == merkle(receipt roots), roots == files
index    session.json total +1 -> verify(session) -> session_mismatch naming the total
session  verify(session) -> accept, both receipts accept, root + total match the index
session  verify(session) again -> replay, refused on the root
autofetch no binary on PATH, installer stub -> status.install.ok, binary re-resolved
autofetch installer missing -> status.install.ok false, error names the install attempt
```

The tamper cases are the ones that matter. An attestation that says `accept` proves the happy
path ran; a tampered proof that still says `accept` proves the plugin is lying, and a
`session.json` whose total no longer matches its receipts must fail rather than be reported as
a warning. The smoke test fails loudly in both cases.

The auto-fetch case stubs the installer (it copies the real binary into a temp dir) so the
test needs no network. It proves the plumbing — import by path, `--dir`, re-resolve, report —
not the download; the sha256 check lives in `scripts/install-zkagent.py` and is unchanged by
the plugin.

## 3. Does it refuse?

```bash
python3 tests/test_guards.py
```

Ten tests, no binary and no Hermes needed: the subprocess runner is stubbed so each test
chooses exactly which step fails, then asserts the consequence rather than the verdict text.
A rejected attestation must leave the ledger pending and unindexed, an exit 0 beside a
`reject` must not read as success, unparseable verifier output must not read as an accept, a
failed verifier that prints an accept body must not be recorded in `seen.json`, a row the hook
appends during compaction must survive, an over-cap request must keep the ledger, disclosure
indices outside the receipt must be refused, and the session Merkle root is checked against an
independent implementation written in the test.

These exist because `tests/smoke.py` stayed green with the guards deleted. Every one of them
fails against the pre-fix module, which is the only reason to trust them. `scripts/check.py`
runs this gate unconditionally, and CI runs both suites.

## 3b. Does the pane's backend hold up?

```bash
python3 tests/test_dashboard.py
```

Seven tests, no binary and no Hermes: `_run_verify` is the one subprocess, so it is replaced
by a counter. The verify memo must run the binary once over unchanged artifacts and again
when any input changes (a rewritten receipt, a new disclosure, a replaced binary); an
unavailable binary must NOT be cached, because the next poll has to retry; the cached result
must be handed out as a copy; and `/latest` must expose a paste-able verify command written
against `$HERMES_HOME` with no absolute path anywhere in the payload. The pane's own poll is
`refetchInterval: 30000`, `refetchIntervalInBackground: false` — a background window costs
nothing.

## 4. Does it work where a user will run it?

```bash
hermes plugins install MCPVOT/hermes-zkagent --ref <40-hex sha> --no-enable
hermes plugins enable zkagent-attest
hermes plugins doctor zkagent-attest
```

Then, in a **new** session (tools register at session start; hooks can go live on a gateway
reload):

```
zkagent_status
zkagent_attest {"max_amount": 20}
```

This is the only step that proves the model can actually see and call the tools.

## What the tests do not cover

- A forged ledger produced by a hostile agent (out of scope; see `SECURITY.md`).
- Windows and macOS. The code has no platform branch, and `plugin_data_dir()` resolves the
  host home, but the smoke run has only been executed on Linux.
- Long sessions: batching beyond 8 actions is exercised by the two-receipt aggregate, not by
  a 50-call session.
- The real download in the auto-fetch path. The smoke run stubs the installer; a release
  check runs `python3 scripts/install-zkagent.py --check`, which fetches and checks the sha256
  without installing.

## Not a gate: the hook's cost

The hook is on the user's critical path, so a change to it needs a number, not an opinion:

```bash
python3 scripts/bench.py --repeat 7      # ms/call at 200 B and 200 KB, and the bytes on disk
python3 scripts/bench.py --breakdown     # which step inside the hook pays for it
```

It writes to a throwaway `HERMES_HOME`, so it never touches a real session's ledger. Use
`--repeat` and quote the median: a loaded machine moves a single run by tens of percent.

## Reproducing a release

1. `tests/smoke.py` green against the binary version you intend to require.
2. `validate` and `doctor` green on the exact commit.
3. Bump `version` in `plugin.yaml` and the README capability table together.
4. Commit, push, pin the new 40-character SHA in the catalog entry.
