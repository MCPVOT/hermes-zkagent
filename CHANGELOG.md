# Changelog

## 0.7.9

### Session checks go through `zkagent verify-session` when the binary has it

- `zkagent_verify` now runs `zkagent verify-session --index session.json --json` when the
  binary answers that subcommand (zkagent >= 0.5.1) and takes its verdict as the session
  check; the plugin's Python `_session_report` stays the fallback for older binaries
  (0.4.1 exits 2, "unrecognized subcommand") and still supplies the per-receipt entries.
  The two exist to agree: a disagreement between them is a `session_mismatch`, never an
  accept.
- Guard tests: three new cases in `tests/test_guards.py` (23 -> 26) — a capable binary is
  checked by the Rust command, its reject verdict wins even when Python would accept, and
  an old binary falls back without calling `--index`.
- smoke.py passes end to end against the pinned 0.6.0 binary through the new path.

## 0.7.8

### Pinned binary: zkagent 0.6.0+2026-12-26, and two more platforms

- `scripts/install-zkagent.py` pins **v0.6.0+2026-12-26** with that release's SHA256SUMS
  (was v0.5.2+2026-12-25) and now knows all five assets the release publishes: adds
  `linux-aarch64` and `macos-x86_64`, which used to hit "no pinned asset for
  linux/aarch64" (most cheap servers) or macOS x86_64.
- README badge, install lines, DEMO.md, DIAGRAMS.md, SUBMISSION.md and CATALOG-PR.md follow
  the pin; the platforms line lists Linux x86_64, Linux aarch64, macOS aarch64, macOS x86_64,
  Windows x86_64.

## 0.7.7

### Pinned binary: zkagent 0.5.2+2026-12-25

- `scripts/install-zkagent.py` now pins **v0.5.2+2026-12-25** with that release's
  SHA256SUMS (was v0.4.1+2026-11-08): the binary carries `verify-session`, the
  `zkagent ceremony` commands, the `future_receipt` reason code and the checked
  session totals. README badge, install lines, DEMO.md, DIAGRAMS.md, SUBMISSION.md and
  CATALOG-PR.md follow the pin.
- smoke.py passes end to end against the pinned 0.5.2 linux binary (record, attest,
  verify, tamper reject, disclose, replay, session accept/refuse, autofetch).

## 0.7.6

### The Omarchy bar, and Uninstall

- `zkagent_verify` now also writes `~/.local/state/zkagent/last-verdict.json` (mode 0600,
  atomic rename; `ZKAGENT_VERDICT_FILE` overrides): the document `zkagent verify --json`
  prints, which the Omarchy bar widget `mcpvot.attest` reads. `accept` stays `accept`;
  `reject`, `replay`, `session_mismatch` and `no_session` become `reject` with the reason
  code; anything without a verdict becomes `error`, never an accept. The write is
  best-effort and never changes the tool result.
- `plugin.yaml` declares `homepage:`, so the catalog page and the host settings card have a
  link back to the repository.
- README: added "The Omarchy bar" and "Uninstall" sections, and the guard-test count (23).

## 0.7.5

### Security hardening

- the plugin's own files are now written `0600` (state, session index, replay guard, pending
  ledger) instead of inheriting the umask — a sibling user on a shared machine could
  previously read the ledger. The directory and `ledger.lock` were already `0600`.

## 0.7.4

### Faster polling, honest docs

- `/latest` memoises its two file reads (`state.json`, `pending.jsonl`) on `(mtime_ns, size)`:
  a poll is two `stat`s until an attestation or the hook writes a line. Measured with a
  5,000-line pending log: 0.41 → 0.13 ms per call (≈3.2×). The signature moves on every
  append, so the pending count is never stale.
- README: removed the duplicated "One picture" block (a second full-width `<img>` and a
  repeated paragraph), corrected the receipt size (199 B, said 254), the guard-test count
  (19, said 10) and the pinned zkagent version (0.4.1, said 0.4.0) in the badge and both
  install lines; same version fix in `docs/DEMO.md` and `docs/CATALOG-PR.md`.

## 0.7.3

### The mark

- redrew the **ZK** monogram at 24 braille columns (DejaVu Sans Bold): even stroke weight,
  centred under the emblem, and inked in `--ui-accent-secondary` so the emblem and the
  monogram read as two steps of the same palette.

## 0.7.2

### Fine tuning

- the pane is 320px wide, and the seal carries a small `zkagent attest` caption under its rule.
- the meter draws a hairline tick at 75% — the point where it turns amber — so the threshold is
  visible before it fires.

## 0.7.1

### The seal

- the braille seal now carries the **ZK** monogram under the emblem (20 columns of braille,
  DejaVu Sans Bold, centred), so the pane reads as the zkagent mark, not only the Subomnia one.

## 0.7.0

### The pane, redrawn

- the Desktop pane now carries the Subomnia receipt strip: a braille seal (the same mark the
  Omarchy screensaver shows) drawn in the theme accent, monospace figures, and theme-token
  colour only — it reskins with every theme and hardcodes no colour.
- the verdict is a headline row: a dot in the verdict's ink, the word, the age — with the
  reason, the live re-check and the pending badge stacked beneath.
- the spend is the pane's hero figure: `total` in large tabular numerals next to the cap,
  the percentage on the right, and the meter beneath it (accent, amber from 75%, red over).
- the trace root and the `zkagent verify …` recipe now sit in framed copy blocks.
- the receipt's DSL shows a `Policy expires` row when the policy has an expiry.
- the slot picker is a fixed 8-column grid; disclosed slots carry a dot, the selected slot an
  accent ring.

## 0.6.0

### Performance

- the Desktop backend no longer spawns `zkagent verify` on every poll. `_verify` is memoised
  on the artifacts' signature (binary path + receipt/proof/policy + keys dir, by mtime and
  size): a run's files are written once, so the ~11 ms check is paid once per run instead of
  once per `/latest` (the pane polls on a timer, and every slot click re-asked for the same
  immutable disclosure). A changed input, a new disclosure or a replaced binary misses the
  memo; an unavailable binary or a failed spawn is never cached, so the next poll retries.
- the pane polls every 30 s instead of 15 s, never in the background
  (`refetchIntervalInBackground: false`), and a disclosure is re-asked at most every 15 s
  instead of 2 s.

### Added

- the pane shows total against the cap as a meter (amber from 75%, red over the cap), the
  verdict's relative age, and a badge when newer actions have landed after the receipt.
- **Verify it yourself**: `/latest` now returns `verify_command` — the `zkagent verify …`
  line for that run, written against `$HERMES_HOME/plugin-data/zkagent-attest/…` so no
  absolute path leaves the module — with a copy button beside the trace root.
- `tests/test_dashboard.py` (7 tests): the memo runs once, misses on every changed input,
  never caches an unavailable binary, hands out copies; `/latest` leaks no absolute path.
  Wired into `scripts/check.py` as the `dashboard tests` gate.

### Fixed

- README said the plugin's own auto-fetch installs into `~/.local/bin`; since 0.5.9 it
  installs into `<plugin-data>/bin` (the installer run by hand still defaults to
  `~/.local/bin`). The two are now described apart.

## 0.5.9

### Security

- the `zkagent` child process now gets an explicit allowlisted environment (`PATH`, `HOME`,
  `LANG`, `LC_ALL`, `TMPDIR`, plus `SYSTEMROOT`/`USERPROFILE`/`TEMP`/`TMP` on Windows) instead of
  the inherited one. Before, a subprocess the plugin started could read every provider key in the
  Hermes environment; zkagent needs no credential, so it now gets none. Applies to both call sites:
  the tool path and the Desktop pane's verify route.

### Changed

- the plugin no longer reads host settings through the private core helper
  `hermes_cli.plugins_state._plugin_settings_entry`. `ctx.get_config` is the only route, as the
  plugin contract intends. A host without the settings API now simply has no host costs.
- the fetched binary installs to `<plugin-data>/bin` instead of `~/.local/bin`, so it cannot shadow
  or overwrite a binary the user put on their PATH, and uninstalling the plugin takes it along. The
  Desktop pane looks there too.
- auto-install is a plugin setting (`autoinstall`, default on) rather than only the
  `ZKAGENT_AUTOINSTALL` environment variable. The variable still works as a hard off for tests and
  CI.

## 0.5.8

### Added

- `docs/assets/card.png`, a 2:1 marketplace card (1200x600), and screenshots declared in the catalog
  entry so the plugin page shows the demo instead of an empty gallery.
- `docs_url` and `platforms` in the catalog entry: both optional, both worth stating.

## 0.5.7

### Added

- `docs/ARTIFACTS.md`: every on-disk file the plugin writes, with its keys, and the note that
  `actions.json` is the witness and must never ship beside a receipt.
- `scripts/check_artifacts.py`: runs one attestation and one verification in a throwaway home, then
  compares the real keys with the documented ones. Wired into the gates, so a field added in code and
  not in the doc fails the build.

## 0.5.6

### Changed

- the installer pins `zkagent v0.4.1+2026-11-08`. No functional change in the binary: 0.4.1 exists
  because the 0.4.0 tag pointed at a commit that master never contained after a squash merge, so
  `git describe` lied about which version the tree was. Moving the pin keeps one version across the
  ecosystem instead of two that differ only by a tag.

### Added

- `CHANGELOG.md` covering 0.5.0 through 0.5.6, and a gate that fails when `plugin.yaml`, the README
  badge and this file disagree.

Format: `semver`, newest first. The plugin version is a plugin concern; the `zkagent` binary it
drives is versioned separately with `semver + date` in
[MCPVOT/zkagent](https://github.com/MCPVOT/zkagent/blob/master/VERSIONING.md).

## 0.5.5

### Added

- `examples/verify-it-yourself/`: a real policy, receipt, proof, public `vk.bin`, and a tampered
  copy, plus a script that downloads the pinned release, checks its sha256, and shows accept then
  reject. A reviewer no longer has to trust the plugin to check a receipt.

### Changed

- the demo scripts read the plugin version from `plugin.yaml` instead of printing a hardcoded one.

## 0.5.4

### Fixed

- **a deleted replay ledger was invisible.** `seen.json` could be removed and every acceptance
  forgotten. `state.json` now carries a guard header (accepted count, high-water id, digest) and
  `verify` refuses a ledger that shrank or was edited, with `reason: replay_guard_lost`.
- **an unreadable `state.json` was read as an empty session**, which silently started a new
  execution-id range and dropped the guard. Now `reason: state_unreadable`. An absent file is still
  a fresh profile.

## 0.5.3

### Fixed

- **widening the cap after a refusal was accepted.** A batch refused at a cap could be attested
  again with a larger one, so the cap was advisory. Refusals are recorded per batch, a wider cap is
  refused with `reason: cap_widened_after_refusal`, and a deliberate widening requires
  `allow_cap_increase: true` and is recorded on the run as `cap_relaxed`.

## 0.5.2

### Fixed

- **the same evidence could be accepted in both modes.** A receipt accepted on its own did not
  block the aggregate containing it, and the reverse order was open too. One ledger namespace now
  answers both: `execution_already_accepted` and `already_accepted_in_session`.

### Changed

- the installer pins `zkagent v0.4.0+2026-11-08`, the release whose prover samples blinding through
  `OsRng` per proof instead of a fixed seed.

## 0.5.1

### Added

- selective disclosure: `zkagent_disclose` reveals one action with its Merkle path.
- session aggregate verification (`session: true`) cross-checks the index against the receipts.

## 0.5.0

### Added

- first release: four tools (`status`, `attest`, `verify`, `disclose`) and a `post_tool_call` hook.
- ledger with a per-call cost table, a signed policy cap, and receipts that publish totals only.
