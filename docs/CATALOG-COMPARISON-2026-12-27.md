# Top-20 catalog comparison — where zkagent-attest sits (2026-12-27)

> **Note, later the same day.** This is a dated snapshot (plugin v0.7.8 at `fab60dc`).
> The pin bump it listed as owed has since landed in an open PR: the catalog entry is now
> 0.7.9 @ `e004a63` (`NousResearch/hermes-agent#176606`), and the repo is 0.7.9 (`e004a63`).

The owed comparison from the zkagent handoff: read the plugin catalog's most-starred
entries at their pinned commits and list the gaps against `zkagent-attest`.

## Method

- **Catalog:** `NousResearch/hermes-agent` `plugin-catalog/` (local clone at `704896596e`,
  3,336 entries after `removed.yaml`).
- **Stars:** the catalog's own `plugin-stars.json` feed, fetched 2026-12-27T06:18Z from
  `hermes-assets.nousresearch.com/api/plugin-stars.json` (3,150 repos; one GitHub probe
  per day). Stars are **per repository**, so the five `NVIDIA/skills` entries share 4,632
  and count once here: **top 20 distinct repos**, not top 20 entries (`nvidia-bionemo` is
  the first of the five in catalog order and stands for the repo).
- **Per repo, at the entry's pinned sha:** `plugin.yaml`, `README.md` and the git tree
  (workflows, CHANGELOG, tests) from raw.githubusercontent / `gh api`; the catalog entry
  fields from the catalog YAML; the pinned commit date from `gh api`.
- **Caveat:** a pinned sha is what the catalog reviewed, which can be older than repo
  HEAD (mem0's pin is 2026-09-24). "Pinned" below is the pin date, not the repo's
  latest commit.

## The top 20

`kind`: `plugin` = Hermes plugin with `plugin.yaml`; `agent-plugin` = portable
`plugin.json` + `mcp.json` + `skills/` bundle, no `plugin.yaml`.

| # | name | ★ | kind | tier | cat | pinned | wf | CHANGELOG | README | docs |
|---|---|---:|---|---|---|---|---:|---|---:|---|
| 1 | `hindsight` | 76,654 | plugin | community | memory | 2026-11-26 | 10 | yes | 45,553 B | site |
| 2 | `mem0` | 71,023 | plugin | community | memory | 2026-09-24 | 34 | — | 9,232 B | github |
| 3 | `obsidian` | 60,028 | agent-plugin | verified | tools | 2026-11-25 | 1 | — | 2,492 B | site |
| 4 | `openviking` | 44,132 | plugin | community | memory | 2026-12-14 | 42 | yes | 6,175 B | github |
| 5 | `cognee` | 34,202 | plugin | community | memory | 2026-12-16 | 71 | yes | 51,045 B | github |
| 6 | `agentmemory` | 31,137 | plugin | community | memory | 2026-12-13 | 6 | yes | 9,558 B | github |
| 7 | `anarlog` | 14,719 | agent-plugin | community | tools | 2026-12-10 | 35 | — | 3,759 B | site |
| 8 | `treg` | 11,316 | agent-plugin | community | tools | 2026-12-01 | 10 | yes | 1,635 B | site |
| 9 | `honcho` | 8,616 | plugin | community | memory | 2026-12-22 | 28 | yes | 8,174 B | site |
| 10 | `phone-harness` | 7,902 | plugin | community | tools | 2026-11-02 | 2 | — | 7,374 B | github |
| 11 | `omh` | 6,870 | plugin | community | tools | 2026-11-01 | 5 | yes | 0 B | github |
| 12 | `autorag` | 6,092 | agent-plugin | community | tools | 2026-12-20 | 11 | — | 15,146 B | github |
| 13 | `yogurt` | 5,393 | agent-plugin | community | tools | 2026-12-01 | 11 | — | 1,909 B | github |
| 14 | `nvidia-bionemo` | 4,632 | agent-plugin | verified | tools | 2026-12-03 | 13 | yes | 18,892 B | github |
| 15 | `reme` | 3,961 | plugin | community | memory | 2026-09-16 | 20 | — | 12,219 B | github |
| 16 | `mnemosyne` | 3,868 | plugin | community | memory | 2026-11-01 | 2 | yes | 2,382 B | github |
| 17 | `sem-weave` | 3,749 | agent-plugin | community | tools | 2026-10-11 | 8 | yes | 3,104 B | github |
| 18 | `memanto` | 2,542 | plugin | community | memory | 2026-12-02 | 7 | — | 3,680 B | github |
| 19 | `letsfg` | 2,351 | agent-plugin | community | tools | 2026-10-21 | 3 | — | 8,250 B | github |
| 20 | `deja-memory` | 2,015 | plugin | community | memory | 2026-11-25 | 14 | yes | 5,671 B | site |

## What the top 20 looks like

- **Two kinds, both admitted.** 12/20 are Hermes plugins with a `plugin.yaml`; **8/20 are
  portable Agent Plugins** (`plugin.json` + `mcp.json` + `skills/`, no `plugin.yaml`) —
  obsidian 60k, anarlog 14.7k, treg 11.3k, autorag 6.1k, yogurt 5.4k, nvidia-bionemo 4.6k,
  sem-weave 3.7k, letsfg 2.4k. Manifest-less bundles are concentrated among the
  highest-starred repos.
- **Manifests are minimal.** Among the 12 `plugin.yaml` manifests: `name`/`version`/
  `description` 12/12; `author`, `requires_hermes`, `provides_hooks`, `kind`,
  `pip_dependencies` 5 each; `provides_tools`, `hooks`, `requires_env`, `homepage` 3 each;
  `license`, `tags` 2; **`config_schema` 1**; the rest (`manifest_version`,
  `python_dependencies`, `provides_memory_provider`, …) 1 each.
- **READMEs** median **6,774 B** (range 0–51 KB, mean 10.8 KB). By heading: install 12/20,
  setup 5/20, config/options 8/20, requirements 5/20, troubleshooting 5/20, limitations
  4/20, licence 3/20, security/privacy 1/20; 5/20 carry an image; **0/20 a table of
  contents or an uninstall section**.
- **Changelog habit:** 11/20 (8/12 plugins, 3/8 agent plugins).
- **CI:** all 20 have ≥ 1 GitHub workflow; median 10.5 workflow files per repo, 16/20 have
  ≥ 5, 333 in total.
- **docs_url:** 6/20 a hosted docs site (hindsight, obsidian, anarlog, treg, honcho,
  deja-memory); 14/20 GitHub (README, tree, or blob permalink).
- **Catalog entry extras:** `title` 10/20, `image` 9/20, `known_issues` 6/20,
  `requires_hermes` 12/20, `screenshots` **0/20**. Tiers: 18 community, 2 verified
  (obsidian, nvidia-bionemo). Categories: 10 memory, 10 tools.
- **Stars** run 2,015–76,654; the top 10 are all ≥ 7,902.

## zkagent-attest vs the top 20 — gap table

Ours as the catalog entry stands: pin `01dcbde` (2026-12-19, **v0.6.0**); the repo is
**v0.7.8**. Repo facts read at HEAD `fab60dc`.

| Dimension | Top-20 norm | zkagent-attest | Gap |
|---|---|---|---|
| Manifest (`plugin.yaml`) | name/version/description 12/12; author 5; requires_hermes 5; provides_tools 3; config_schema 1 | all of those + `license`, `homepage`, `config_schema` (8 keys), `provides_tools` 4, `provides_hooks` 1 | **none — richer than 11/12** |
| README size | median 6.8 KB, p90 ≈ 19 KB | 18.7 KB, 22 `##` sections, 5 images | **none** — larger than 17/20 |
| README sections | install 12, config 8, requirements 5 | Install, Usage, Requirements, Config (cost table), Privacy, Limitations, Uninstall, Licence | **none** — has sections 0/20 have (Uninstall, table of contents) |
| CHANGELOG | 11/20 | `CHANGELOG.md` 11 KB | **none** |
| CI | all ≥ 1 workflow; median 10.5; 16/20 ≥ 5 | **1 workflow** (`check.yml`: install the pinned binary, run `scripts/check.py`) | **gap — single workflow vs median 10.5** (the sample's count includes release/docs matrices; still, ours has no matrix or release workflow) |
| Tests | 16/20 have tests | `tests/smoke.py`, `test_guards.py`, `test_dashboard.py` | none |
| docs_url | 14 GitHub, 6 hosted docs | GitHub `#readme` | none vs majority; behind the 6 with a docs site |
| Catalog `title` | 10/20 set it | unset (card shows `zkagent-attest`) | **minor** (cosmetic, default = name) |
| Catalog `image` / `screenshots` | 9/20 image, **0/20 screenshots** | image + 2 screenshots | **ahead** |
| `known_issues` | 6/20 | 3 | **ahead** |
| `requires_hermes` | 12/20 | `>=0.22.5` | none |
| Pin recency | pins dated 2026-09-16 … 2026-12-22, median ≈ 2026-12-01 | pin 2026-12-19 at **v0.6.0**; repo at v0.7.8 | **gap — the pin lags the repo by two minor releases** (the owed pin-bump PR) |
| Stars | 2.0k–76.7k | 0 | not comparable — new repo, no following yet |

## Read-out

1. **The pin is the real gap.** The catalog entry still points at 0.6.0 (`01dcbde`,
   2026-12-19) while the repo shipped 0.7.8 on 2026-12-26. The catalog comparison itself
   finds nothing behind the top 20 that matters: manifest, README, CHANGELOG, tests and
   entry extras are at or above the sample.
2. **CI is the one structural difference.** A single gate workflow is enough for
   admission (validate + doctor + smoke), but 16/20 run five or more workflows. If
   anything is added, a release/tag workflow for the plugin's own versions would match the
   sample; a multi-OS matrix is not needed (the workflow has no OS-specific code).
3. **Cosmetic, optional:** set `title` in the catalog entry (10/20 do) — e.g.
   `title: "zkagent attest"`.
4. **Nothing to copy from the top 20 in docs.** Their READMEs are smaller (median 6.8 KB)
   and fewer have limitations/privacy/uninstall sections than ours; the 6 with a docs site
   are the exception, not the norm.
