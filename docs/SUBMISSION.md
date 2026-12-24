# The submission, in one place

Everything about the hackathon entry, so nobody has to reconstruct it from chat.

## What was submitted

| item | where |
| --- | --- |
| plugin repo | https://github.com/MCPVOT/hermes-zkagent |
| library it drives | https://github.com/MCPVOT/zkagent |
| catalog entry | https://github.com/NousResearch/hermes-agent/pull/149603 |
| demo video | https://x.com/MCPVOT/status/2119241113760649642 |
| marketplace widget | https://github.com/MCPVOT/omarchy-zkagent |
| entry form | submitted, "Submission Received" (2026-11-08) |

## Where it stands

```
catalog PR   NousResearch/hermes-agent#149603 — MERGED 2026-11-30 (0.5.9, pinned by e67adfe)
pin bump     NousResearch/hermes-agent#173386 — CLOSED 2026-12-22 (0.6.0 merged via sweep #174902)
triaged      alt-glitch (Nous Research): comp/plugins, P3, type/docs, tool/mcp
review       2026-11-10  CHANGES_REQUESTED by teknium1 (two blockers, one recommendation)
reminder     2026-11-26  "no new commit or reply in 7 days and we close it"
answered     2026-11-27  both blockers fixed, re-pinned to e67adfe (0.5.9)
merged       2026-11-30  #149603 merged — zkagent-attest is in the catalog
live         2026-12-22  #174902 merged (49828c8) — catalog lists 0.6.0 at 01dcbde
```

Nothing is blocked on our side: the entry parses, every image resolves at the pinned commit, and the
plugin at that pin passes eleven gates.

## What the review asked for, and what changed

| ask | state |
| --- | --- |
| minimal environment for the `zkagent` child | done in 0.5.9, allowlist at both call sites |
| drop the private settings fallback | done in 0.5.9, `ctx.get_config` only |
| install under `ctx.plugin_data_dir()` (recommended) | done in 0.5.9, `<plugin-data>/bin` |
| auto-install as a plugin setting (recommended) | done in 0.5.9, `autoinstall: true` |

Full detail in `CHANGELOG.md` under 0.5.9 and in the reply on the PR.

## What is behind the pin

```
plugin       0.6.0, pinned by sha 01dcbde   (what the catalog entry installs today)
master       0.6.0 at 01dcbde              (tip)
zkagent      0.4.1+2026-11-08, format 3, 7,442 constraints, checksum-pinned release
gates        11/11: secrets, binaries, manifest, docs, artifact shapes, version, guards, dashboard, smoke, validate, doctor
tests        19 guard tests · 10 dashboard tests · 24 leaderboard tests · 156 library tests
```

## If a maintainer asks for a change

1. Read the comment on the PR.
2. Change the plugin repo, run `python3 scripts/check.py --binary ~/.local/bin/zkagent`.
3. Bump the version, add a changelog entry, push.
4. Move the pin in the entry: re-read the file at the PR head, replace `sha:` and `version:`, PUT it
   back to the fork branch.
5. Confirm every image URL still resolves at the new sha.

That sequence is in `VERSIONING.md` in the library repo and in the skill
`hermes-plugin-publishing/references/catalog-pin-and-local-sync.md`.

## What is not claimed

- the ledger is agent-authored, so a receipt is not a complete account of what an agent did
- the trusted setup is single-party, development grade
- replay protection is local to one installation
