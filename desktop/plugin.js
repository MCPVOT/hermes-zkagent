/**
 * zkagent-attest — the Desktop pane: the last attestation, read-only.
 *
 * The look follows the Subomnia receipt strip: a small braille seal, monospace figures and
 * theme-token colour only (`var(--ui-*)`), so it reskins with every Hermes theme. Nothing
 * outside the SDK is imported, no colours are hardcoded, and no DOM globals are touched.
 *
 * What it shows is the public statement the receipt already publishes: verdict, action count,
 * total against the cap, execution id, the trace root (copyable). Below that, a slot picker
 * reveals one action's digest and whether its inclusion path still reaches that root.
 *
 * Where the data comes from: `ctx.rest` → this package's own `dashboard/plugin_api.py`, which
 * runs in the gateway beside the tools that wrote `plugin-data/zkagent-attest/`. The SDK's file
 * door (`ctx.files`) cannot be used here — it is scoped to the folder the app owns for this
 * plugin and refuses Hermes' own data, so the runs are unreachable from the renderer by design.
 *
 * Plain ESM, loaded uncompiled: `jsx()` calls, and only `@hermes/plugin-sdk`, `react` and
 * `react/jsx-runtime` resolve. No DOM queries, no timers, no direct filesystem access.
 */

import {
  Badge,
  Button,
  CopyButton,
  EmptyState,
  fmtDateTime,
  GlyphSpinner,
  host,
  icons,
  relativeTime,
  Tip,
  cn,
  usePluginI18n,
  useQuery,
  useValue
} from '@hermes/plugin-sdk'
import { useState } from 'react'
import { jsx, jsxs } from 'react/jsx-runtime'

const ID = 'zkagent-attest'
const MONO = { fontFamily: 'var(--font-mono, monospace)' }

// The Subomnia mark, 44 columns of braille — the same art the Omarchy screensaver shows.
const SEAL = [
  '     ⣀⣀⣀⣠⣤⣤⣤⣤⣀⣀⣀⡀⠛⠓⠒⠒⢲⡶⠖⠒⠒⠒⢒⣒⣀⣀⣠⣤⣤⣤⣄⣀⣀⣀',
  '⢀⣤⣶⣿⣿⡿⠿⠛⠛⠛⠛⠛⠛⠛⠻⠿⣿⣿⣶⣦⣄ ⣀⣤⣴⣶⣿⣿⠿⠟⠛⠛⠛⠛⠛⠛⠛⠻⢿⣿⣿⣶⣤⡀',
  '⣿⣿⣿⣿⡇⠠⠤⠤⠤⠤⠒   ⠈  ⠈⢉⣩⣷⣾⣿⡿⠟⣋⠉ ⢀⣀⣀⣀⣀⡠⠤⠤⠤⠤⠄⠈⣿⣿⣿⣿',
  '⠈⠻⢿⣿⣿⣦⣤⣤⣀⣀⣀⣀⣀⣀⣤⣤⣶⣿⣿⡿⠟⠋⠁⠘⠿⣿⣿⣷⣦⣤⣄⣀⣀⣀⣀⣀⣠⣤⣴⣾⣿⡿⠟⠋',
  '    ⠉⠉⠛⠛⠛⠛⠛⠛⠛⠛⠛⠉⠉⠁   ⡆⢠⡀   ⠉⠉⠛⠛⠛⠛⠛⠛⠛⠛⠛⠉⠉',
  '               ⠸⡇     ⠈⠓⠒⠒⢒⣦',
]

// The ZK monogram under the emblem — 24 columns of braille, centred on the seal.
const SEAL_ZK = [
  '          ⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿  ⢸⣿⣿⡇  ⣠⣾⣿⣿⠟⠁',
  '           ⠉⠉⠉⠉⠉⣩⣿⣿⡿⠋  ⢸⣿⣿⡇⣠⣾⣿⣿⠟⠁',
  '               ⢀⣼⣿⣿⠟    ⢸⣿⣿⣿⣿⣿⠟⠁',
  '              ⣰⣿⣿⡿⠁     ⢸⣿⣿⡿⣿⣿⣷⣄',
  '           ⢠⣾⣿⣿⣋⣀⣀⣀⣀⣀⡀ ⢸⣿⣿⡇⠈⠻⣿⣿⣷⣄',
  '          ⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡇ ⢸⣿⣿⡇  ⠈⠻⣿⣿⣷⣄',
]

function Label({ children }) {
  return jsx('div', { className: 'text-[0.625rem] font-semibold uppercase tracking-[0.16em] text-(--ui-text-quaternary)', children })
}

function Row({ label, title, mono, children }) {
  return jsxs('div', {
    className: 'flex items-baseline justify-between gap-3',
    children: [
      jsx('span', { className: 'shrink-0 text-[0.6875rem] text-(--ui-text-tertiary)', children: label }),
      jsx('span', {
        className: cn('min-w-0 truncate text-right text-[0.6875rem] tabular-nums text-(--ui-text-primary)', mono && 'font-mono'),
        style: mono ? MONO : undefined,
        title,
        children
      })
    ]
  })
}

/** The receipt's seal: a braille mark in the accent ink, quiet and static. */
function Seal({ t }) {
  return jsxs('div', { className: 'flex flex-col items-center gap-2 pt-1', children: [
    jsx('pre', {
      'aria-hidden': true,
      className: 'm-0 select-none whitespace-pre text-center text-(--ui-accent)',
      style: { ...MONO, fontSize: '8px', lineHeight: '1.04', letterSpacing: 0, textShadow: '0 0 14px var(--ui-accent)' },
      children: SEAL.join('\n')
    }),
    jsx('pre', {
      'aria-hidden': true,
      className: 'm-0 select-none whitespace-pre text-center text-(--ui-accent-secondary)',
      style: { ...MONO, fontSize: '8px', lineHeight: '1.04', letterSpacing: 0 },
      children: SEAL_ZK.join('\n')
    }),
    jsx('div', { className: 'h-px w-16 bg-(--ui-accent)' }),
    t && jsx('div', { className: 'text-[0.5625rem] font-semibold uppercase tracking-[0.3em] text-(--ui-text-quaternary)', children: t('sealCaption') })
  ] })
}

/** Total against the cap as the pane's headline figure: one number, one bar, no guesswork.
 *  Amber from 75% of the cap, red once over it — the number stays the source of truth. */
function Meter({ total, cap, t }) {
  const value = Number(total) || 0
  const limit = Number(cap) || 0
  const ratio = limit > 0 ? Math.max(0, Math.min(1, value / limit)) : 0
  const pct = limit > 0 ? Math.round((value / limit) * 100) : null
  const over = limit > 0 && value > limit
  const ink = over ? 'var(--ui-red)' : ratio >= 0.75 ? 'var(--ui-yellow)' : 'var(--ui-accent)'

  return jsxs('div', { className: 'flex flex-col gap-2 rounded-md border border-(--ui-stroke-secondary) px-2.5 py-2', children: [
    jsxs('div', { className: 'flex items-end justify-between gap-2', children: [
      jsxs('div', { className: 'flex items-baseline gap-1.5', children: [
        jsx('span', { className: 'text-[1.75rem] font-semibold leading-none tabular-nums text-(--ui-text-primary)', children: value }),
        jsx('span', { className: 'text-[0.6875rem] text-(--ui-text-tertiary)', children: t('capOf', limit) })
      ] }),
      jsx('span', {
        className: 'mb-0.5 text-[0.6875rem] tabular-nums',
        style: { color: ink },
        children: over ? t('overCap', pct) : pct === null ? '—' : `${pct}%`
      })
    ] }),
    jsxs('div', {
      className: 'relative h-1.5 w-full overflow-hidden rounded-sm bg-(--ui-bg-quaternary)',
      role: 'progressbar',
      'aria-label': t('spentLabel'),
      'aria-valuemin': 0,
      'aria-valuemax': limit,
      'aria-valuenow': value,
      children: [
        jsx('div', {
          className: 'h-full rounded-sm transition-[width] duration-300',
          style: { width: `${Math.round(ratio * 100)}%`, backgroundColor: ink }
        }),
        // the 75% mark: where the meter turns amber, so the warning is visible before it fires
        jsx('div', {
          'aria-hidden': true,
          className: 'pointer-events-none absolute inset-y-0 w-px bg-(--ui-bg-editor)',
          style: { left: '75%' }
        })
      ]
    })
  ] })
}

function shortRoot(root) {
  return typeof root === 'string' && root.length > 24 ? `${root.slice(0, 12)}…${root.slice(-8)}` : root
}

/** A block with a label and a copy button, used for the trace root and the verify recipe. */
function Block({ label, value, title, copy, copyLabel, t }) {
  return jsxs('div', { className: 'flex flex-col gap-1', children: [
    jsx(Label, { children: label }),
    jsxs('div', { className: 'flex items-center gap-1 rounded-md border border-(--ui-stroke-secondary) bg-(--ui-bg-quaternary) px-2 py-1', children: [
      jsx('span', {
        className: 'min-w-0 flex-1 truncate text-[0.6875rem] text-(--ui-text-secondary)',
        style: MONO,
        title,
        children: value
      }),
      copy && jsx(CopyButton, { appearance: 'icon', buttonSize: 'icon-xs', text: copy, label: copyLabel, side: 'left' })
    ] })
  ] })
}

function VerdictBadge({ verdict, size = 'xs' }) {
  if (verdict !== 'accept' && verdict !== 'reject') {
    return jsx(Badge, { variant: 'muted', size, children: '—' })
  }

  return jsx(Badge, { variant: verdict === 'accept' ? 'success' : 'destructive', size, children: verdict.toUpperCase() })
}

function Recheck({ recheck, t }) {
  if (!recheck) return null

  if (recheck.available === false) {
    return jsx('div', { className: 'text-[0.6875rem] text-(--ui-text-quaternary)', children: t('recheckUnavailable', recheck.error || '') })
  }

  const verdict = recheck.verdict === 'accept' || recheck.verdict === 'reject' ? recheck.verdict : null
  // The stored header keeps the verdict text; only a live run of the binary can name the
  // machine-readable code, and a receipt that has outlived its policy re-checks as REJECT.
  const code = recheck.reason_code || recheck.reason || ''

  return jsxs('div', { className: 'flex items-center gap-1.5 text-[0.6875rem] text-(--ui-text-quaternary)', children: [
    jsx('span', { children: t('rechecked') }),
    jsx(VerdictBadge, { verdict }),
    code && jsx('span', { className: 'min-w-0 truncate', children: `· ${code}` })
  ] })
}

/** The verdict as the pane's headline: a dot in the verdict's ink, the word, and its age. */
function Verdict({ run, recheck, pending, t }) {
  const verdict = run.verdict === 'accept' || run.verdict === 'reject' ? run.verdict : null
  const ink = verdict === null ? 'var(--ui-text-tertiary)' : verdict === 'accept' ? 'var(--ui-green)' : 'var(--ui-red)'

  return jsxs('div', { className: 'flex flex-col gap-1.5 rounded-md border border-(--ui-stroke-secondary) px-2.5 py-2', children: [
    jsxs('div', { className: 'flex items-center justify-between gap-2', children: [
      jsxs('div', { className: 'flex items-center gap-2', children: [
        jsx('span', { 'aria-hidden': true, className: 'inline-block size-2 rounded-full', style: { backgroundColor: ink } }),
        jsx('span', { className: 'text-sm font-semibold uppercase tracking-[0.08em]', style: { color: ink }, children: verdict || '—' })
      ] }),
      run.at ? jsx('span', { className: 'text-[0.6875rem] text-(--ui-text-quaternary)', children: relativeTime(run.at * 1000) }) : null
    ] }),
    run.reason && jsx('div', { className: 'text-[0.6875rem] text-(--ui-text-secondary)', children: run.reason }),
    jsx(Recheck, { recheck, t }),
    pending > 0 && jsx('div', { className: 'pt-0.5', children: jsx(Badge, { variant: 'warn', size: 'xs', children: t('pendingBadge', pending) }) })
  ] })
}

function Slots({ actions, disclosed, slot, onSelect, t }) {
  const buttons = []
  for (let index = 0; index < actions; index += 1) {
    const selected = slot === index
    const hasDisclosure = disclosed.includes(index)
    buttons.push(jsxs('button', {
      type: 'button',
      'aria-pressed': selected,
      'aria-label': t('slotLabel', index, hasDisclosure),
      title: t('slotLabel', index, hasDisclosure),
      onClick: () => onSelect(selected ? null : index),
      className: cn(
        'relative flex h-7 items-center justify-center rounded-[3px] text-[0.6875rem] tabular-nums transition-colors',
        'bg-(--ui-bg-quaternary) text-(--ui-text-secondary) hover:bg-(--ui-control-hover-background)',
        selected && 'text-(--ui-accent) shadow-[inset_0_0_0_1px_var(--ui-accent)]'
      ),
      children: [
        String(index),
        hasDisclosure && jsx('span', {
          'aria-hidden': true,
          className: 'absolute right-1 top-1 size-1 rounded-full bg-(--ui-accent)'
        })
      ]
    }, index))
  }

  return jsx('div', { className: 'grid grid-cols-8 gap-1', role: 'group', 'aria-label': t('slotsLabel'), children: buttons })
}

function Disclosure({ ctx, run, scope, slot, t }) {
  const result = useQuery({
    queryKey: [ID, 'disclosure', scope, run.execution_id, slot],
    queryFn: () => ctx.rest(`/disclosure?index=${slot}`),
    enabled: slot !== null,
    retry: 0,
    // A disclosure artifact is written once; the backend memoises the verify, so this only
    // decides how often the pane asks again about a file that cannot have changed.
    staleTime: 15000,
    refetchOnWindowFocus: false
  })

  if (slot === null) {
    return jsx('div', { className: 'text-[0.6875rem] text-(--ui-text-quaternary)', children: t('pickSlot') })
  }

  if (result.isPending) {
    return jsx('div', { className: 'flex items-center gap-2 text-[0.6875rem] text-(--ui-text-tertiary)', children: [
      jsx(GlyphSpinner, { ariaLabel: t('checking') }),
      jsx('span', { children: t('checking') })
    ] })
  }

  if (result.isError || !result.data?.ok) {
    const message = result.data?.message || result.error?.message || t('checkFailed')
    return jsxs('div', { className: 'flex flex-col gap-1', children: [
      jsx('div', { className: 'text-[0.6875rem] text-(--ui-text-secondary)', children: message }),
      result.isError && jsx(Button, { variant: 'link', size: 'micro', onClick: () => void result.refetch(), children: t('retry') })
    ] })
  }

  const data = result.data
  return jsxs('div', { className: 'flex flex-col gap-1.5 rounded-md border border-(--ui-stroke-secondary) bg-(--ui-bg-quaternary) p-2', children: [
    jsxs('div', { className: 'flex items-center gap-1.5', children: [
      jsx('span', { className: 'text-[0.6875rem] text-(--ui-text-tertiary)', children: t('slot', data.index) }),
      jsx('span', {
        className: 'min-w-0 flex-1 truncate text-[0.6875rem] text-(--ui-text-primary)',
        style: MONO,
        title: data.digest,
        children: data.digest
      }),
      jsx(CopyButton, { appearance: 'icon', buttonSize: 'icon-xs', text: data.digest, label: t('copyDigest'), side: 'left' })
    ] }),
    jsxs('div', { className: 'flex items-center gap-1.5', children: [
      data.verified === true && jsx(VerdictBadge, { verdict: 'accept' }),
      data.verified === false && jsx(VerdictBadge, { verdict: 'reject' }),
      data.verified === null && jsx(Badge, { variant: 'muted', size: 'xs', children: t('notChecked') }),
      jsx('span', { className: 'min-w-0 flex-1 truncate text-[0.6875rem] text-(--ui-text-tertiary)', title: data.detail, children: data.detail || t('pathChecked') })
    ] })
  ] })
}

function Attestation({ ctx, data, scope, t }) {
  const run = data.run
  const [slot, setSlot] = useState(null)
  const actions = Number(run.actions) || 0
  const activeSlot = slot !== null && slot < actions ? slot : null
  const disclosed = Array.isArray(data.disclosed) ? data.disclosed : []
  const pending = Number(data.pending_actions) || 0
  const policy = data.policy && typeof data.policy === 'object' ? data.policy : null
  const expires = policy && Number(policy.expires_at) > 0 ? Number(policy.expires_at) : null

  return jsxs('div', { className: 'flex flex-col gap-3', children: [
    jsx(Seal, { t }),
    jsx(Verdict, { run, recheck: data.recheck, pending, t }),

    jsxs('div', { className: 'flex flex-col gap-1.5', children: [
      jsx(Label, { children: t('spendSection') }),
      jsx(Meter, { total: run.total, cap: run.cap, t })
    ] }),

    jsxs('div', { className: 'flex flex-col gap-1', children: [
      jsx(Row, { label: t('actionsLabel'), children: t('actions', actions, data.slots) }),
      jsx(Row, { label: t('executionLabel'), mono: true, children: run.execution_id != null ? `#${run.execution_id}` : '—' }),
      jsx(Row, {
        label: t('whenLabel'),
        title: run.at ? fmtDateTime.format(new Date(run.at * 1000)) : undefined,
        children: run.at ? relativeTime(run.at * 1000) : '—'
      }),
      expires && jsx(Row, {
        label: t('expiresLabel'),
        title: fmtDateTime.format(new Date(expires * 1000)),
        children: relativeTime(expires * 1000)
      })
    ] }),

    jsx(Block, {
      label: t('traceRoot'),
      value: shortRoot(run.trace_root) || '—',
      title: run.trace_root || '',
      copy: run.trace_root || undefined,
      copyLabel: t('copyRoot'),
      t
    }),

    data.verify_command && jsx(Block, {
      label: t('verifyYourself'),
      value: data.verify_command,
      title: data.verify_command,
      copy: data.verify_command,
      copyLabel: t('copyCommand'),
      t
    }),

    jsx('div', { className: 'h-px bg-(--ui-stroke-secondary)' }),

    jsxs('div', { className: 'flex flex-col gap-2', children: [
      jsxs('div', { className: 'flex items-center justify-between gap-2', children: [
        jsx(Label, { children: t('discloseTitle') }),
        jsx('span', { className: 'text-[0.6875rem] text-(--ui-text-quaternary)', children: t('discloseNote') })
      ] }),
      jsx(Slots, { actions: Math.min(actions, Number(data.slots) || actions), disclosed, slot: activeSlot, onSelect: setSlot, t }),
      jsx(Disclosure, { ctx, run, scope, slot: activeSlot, t })
    ] })
  ] })
}

function ZkagentPane({ ctx }) {
  const t = usePluginI18n(ID)
  // ctx.rest is profile-scoped by construction, so the cache key has to be too: a profile
  // switch must not show another profile's receipt while the new one loads.
  const scope = useValue(host.state.profile)
  const latest = useQuery({
    queryKey: [ID, 'latest', scope],
    queryFn: () => ctx.rest('/latest'),
    // A receipt changes only when an attestation runs. The backend memoises the verify on
    // the artifacts' signature, so a poll is a JSON read until something really changed;
    // 30s keeps the pane honest without asking at all while the window is in the background.
    refetchInterval: 30000,
    refetchIntervalInBackground: false,
    staleTime: 15000,
    retry: 1
  })

  const busy = latest.isFetching
  const header = jsxs('div', { className: 'flex items-center justify-between gap-2', children: [
    jsx('span', { className: 'text-[0.625rem] font-semibold uppercase tracking-[0.18em] text-(--ui-text-tertiary)', children: t('title') }),
    jsx(Tip, { label: t('refresh'), side: 'left', children: jsx(Button, {
      variant: 'ghost',
      size: 'icon-xs',
      'aria-label': t('refresh'),
      onClick: () => void latest.refetch(),
      children: jsx(icons.RefreshCw, { className: busy ? 'animate-spin' : undefined })
    }) })
  ] })

  let body
  if (latest.isPending) {
    body = jsx('div', { className: 'flex items-center gap-2 text-[0.6875rem] text-(--ui-text-tertiary)', children: [
      jsx(GlyphSpinner, { ariaLabel: t('loading') }),
      jsx('span', { children: t('loading') })
    ] })
  } else if (latest.isError) {
    body = jsxs('div', { className: 'flex flex-col items-start gap-1.5', children: [
      jsx('div', { className: 'text-[0.6875rem] font-medium text-(--ui-text-primary)', children: t('unreachable') }),
      jsx('div', { className: 'text-[0.6875rem] text-(--ui-text-tertiary)', children: latest.error?.message || '' }),
      jsx('div', { className: 'text-[0.6875rem] text-(--ui-text-quaternary)', children: t('backendHint') }),
      jsx(Button, { variant: 'link', size: 'micro', onClick: () => void latest.refetch(), children: t('retry') })
    ] })
  } else if (!latest.data?.attested) {
    body = jsxs('div', { className: 'flex flex-col gap-3', children: [
      jsx(Seal, { t }),
      jsx(EmptyState, {
        title: t('emptyTitle'),
        description: jsx('span', { children: t('emptyBody', latest.data?.pending_actions ?? 0) }),
        className: 'min-h-32'
      })
    ] })
  } else {
    body = jsx(Attestation, { ctx, data: latest.data, scope, t })
  }

  return jsxs('div', { className: 'flex h-full min-h-0 flex-col gap-3 overflow-y-auto p-3', children: [header, body] })
}

export default {
  id: ID,
  name: 'zkagent receipt',
  register(ctx) {
    ctx.i18n.register({
      en: {
        title: 'zkagent receipt',
        sealCaption: 'zkagent attest',
        refresh: 'Re-read the latest attestation',
        loading: 'Reading the latest receipt',
        unreachable: 'The receipt backend did not answer',
        backendHint: 'The pane reads through this package\'s plugin_api.py — enable the plugin and restart the gateway if it stays silent.',
        retry: 'Try again',
        emptyTitle: 'No attestation yet',
        emptyBody: pending => `${pending} action(s) recorded. Run zkagent_attest to sign a policy and prove this session.`,
        actionsLabel: 'Actions',
        actions: (n, slots) => `${n} of ${slots} slots`,
        spendSection: 'Spent against the cap',
        spentLabel: 'Total',
        capOf: limit => `of ${limit} units cap`,
        overCap: pct => `over cap · ${pct}%`,
        executionLabel: 'Execution',
        whenLabel: 'Completed',
        expiresLabel: 'Policy expires',
        traceRoot: 'Trace root',
        copyRoot: 'Copy the trace root',
        pendingBadge: n => `${n} new action(s) since this receipt`,
        verifyYourself: 'Verify it yourself',
        copyCommand: 'Copy the verify command',
        copyDigest: 'Copy the disclosed digest',
        rechecked: 're-checked now:',
        recheckUnavailable: error => `live re-check unavailable — ${error}`,
        discloseTitle: 'Disclose one action',
        discloseNote: 'one action per receipt',
        slotsLabel: 'Action slots',
        slotLabel: (index, disclosed) => `Slot ${index}${disclosed ? ' (already disclosed)' : ''}`,
        pickSlot: 'Pick a slot to see whether its inclusion path still verifies.',
        slot: index => `slot ${index}`,
        checking: 'Verifying the inclusion path',
        checkFailed: 'The disclosure could not be read',
        notChecked: 'NOT CHECKED',
        pathChecked: 'path reaches the trace root'
      }
    })

    ctx.register({
      id: 'attestation',
      area: 'panes',
      title: 'zkagent receipt',
      data: { placement: 'right', width: '320px' },
      render: () => jsx(ZkagentPane, { ctx })
    })
  }
}
