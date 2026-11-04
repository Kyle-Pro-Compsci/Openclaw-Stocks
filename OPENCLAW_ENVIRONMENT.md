# OPENCLAW_ENVIRONMENT.md — what the live install on this workstation actually is

Written 2026-11-04 by a Claude Code session running **on the OpenClaw workstation itself**
(`C:\Users\user\.openclaw` is both the git checkout and the live root here). It exists to close
the *Unverified OpenClaw behavior* section of `CLAUDE.md` with facts rather than assumptions.

**How things were verified.** Three sources, named per claim below:

- **config** — `~/.openclaw/openclaw.json` and sibling state files.
- **docs** — the doc set shipped inside the installed package at
  `~/AppData/Roaming/npm/node_modules/openclaw/docs/` (~400 markdown files). This is the doc
  mirror `CLAUDE.md` says is missing; it is present, and it matches the installed version rather
  than whatever is current on docs.openclaw.ai.
- **code** — the compiled `dist/*.js` of the installed package, read when docs were silent or when
  a default value mattered.
- **live** — output of `openclaw status`, `openclaw doctor`, `openclaw skills list`,
  `openclaw models list`, run locally.

Anything not confirmed by one of those is marked **unverified**.

---

## 1. The two things to fix before anything else

**The gateway is not running.** `openclaw status` reports
`ws://127.0.0.1:18789 … unreachable (ECONNREFUSED)`. The Windows Scheduled Task "OpenClaw Gateway"
is *installed and registered* but its state reads `unknown`. Cron runs inside the gateway process
(docs, `automation/cron-jobs.md`), so **no scheduled job can fire while this is down**. Nothing
about the morning run works until the gateway is up and stays up across reboots.

**The install is ~5 months behind.** Installed `2026.5.22` (package.json, gateway.cmd);
`openclaw status` reports `2026.10.10` available. `update-check.json` last wrote `2026.6.9` on
2026-11-03, so even the updater's own view is stale. Every behavioral claim in this document
describes **2026.5.22**. Decide whether to update *before* building on these details — a jump that
size will move defaults.

---

## 2. Agents, routing, identity

From config:

| | Supervisor | Researcher |
|---|---|---|
| Agent id | `main` | **`researcher`** |
| Display name | (default) | `Researcher` 📊 |
| Workspace | `…\.openclaw\workspace` | `…\.openclaw\workspace-researcher` |
| Model | `moonshot/kimi-k2.6` | `moonshot/kimi-k2.6` |
| Feishu account | `main` ("Primary bot") | `researcher` ("research bot") |
| Heartbeat (live) | 30m | disabled |

**`researcher` is the agent id a cron job must target** (`openclaw cron add … --agent researcher`).
That closes the `CLAUDE.md` open question.

Routing is by `bindings`: Feishu account `main` → agent `main`, Feishu account `researcher` →
agent `researcher`. Group policy is `allowlist` with exactly one group admitted
(`oc_0467…`, a `chat_id`), and `requireMention: true`.

One oddity worth knowing before debugging delivery: the researcher's only existing session
(`agents/researcher/sessions/sessions.json`) is keyed
`agent:researcher:feishu:group:oc_0467…` but carries `route.accountId: "main"` and
`origin.provider: "webchat"`. So the researcher agent has historically been reached through the
**main** bot's group, not its own account. Don't assume the researcher bot account has ever
delivered a message.

---

## 3. Model and provider — single point of failure

`openclaw models list` returns exactly one model: `moonshot/kimi-k2.6`, 256k context, text+image,
`default, configured`. Provider `moonshot` at `api.moonshot.cn/v1`, `openai-completions` API,
`reasoning: false`.

There is **no fallback chain configured**. If Moonshot is unavailable at 07:30, the run fails
outright; there is no second provider to degrade into. Cron has retry/backoff, but retrying one
dead provider three times still ends in a missed pre-open window.

Live session accounting shows the 262,144-token window in use, with existing sessions at 5–6%
and 47–86% cache hit rates.

---

## 4. Tools the agent actually has — and the one it doesn't

`tools.profile` is **`coding`**, set globally; there is no per-agent `tools` override and no
`tools.allow` / `tools.deny`. Resolving that profile (docs `gateway/config-tools.md`, confirmed
against the profile table in `dist/tool-catalog-*.js`):

**Available:** `read`, `write`, `edit`, `apply_patch` · `exec`, `process`, `code_execution` ·
`web_search`, `web_fetch`, `x_search` · `memory_search`, `memory_get` · `sessions_list`,
`sessions_history`, `sessions_send`, `sessions_spawn`, `sessions_yield`, `subagents`,
`session_status` · `cron` · `update_plan` · `image`, `image_generate`, `video_generate`.

**Not available:** `message`, `browser`, `canvas`, `nodes`, `gateway`, `heartbeat_respond`,
`agents_list`.

### The two-report design is currently blocked

`message` carries `profiles: ["messaging"]` in the tool catalog — the `coding` profile does not
include it. `openclaw doctor` raises this unprompted for **both** agents:

> Agent "researcher" is routed from channel "feishu", but the message tool is unavailable for that
> agent; explicit channel actions such as sendAttachment, upload-file, thread-reply, or reply can
> fail. Add "message" to the agent tool allowlist, add "group:messaging", or switch the agent to a
> profile that includes messaging tools.

This is the answer to *"whether a cron run can send a message mid-run"*: the mechanism exists —
docs confirm an isolated cron run may call `message` whenever a chat route is available, even under
`--no-deliver` — but **this install has the tool switched off**. The morning design's
research-report-then-analysis-report split cannot work until that changes.

Fix (config, then restart the gateway):

```json5
{ "tools": { "profile": "coding", "allow": ["group:messaging"] } }
```

Replying to an inbound Feishu message does *not* need `message` — that reply is the turn's output.
Only proactive and mid-run sends do. So the existing chat behaviour is unaffected; only the
scheduled two-report flow is.

---

## 5. File reads are paginated — the unbounded-log worry is smaller than feared

The `read` tool takes an **`offset`** parameter and caps each call by bytes, appending a literal
continuation hint (`dist/openclaw-tools-*.js`):

```
[Read output capped at <N> for this call. Use offset=<N> to continue.]
[Showing lines …  Use offset=<N> to continue.]
```

So partial reads are native, and an append-only JSONL that grows for months will **not** silently
blow up a single `read`. Two caveats before relying on it:

- Pagination is offset-from-the-top. There is no "read the last N lines" argument, so reaching the
  newest entries in a long log means either walking offsets or using `exec`.
- `exec` is available and unsandboxed (§8), so `tail -n 50 <log>` is the cheap answer and the
  `morning_research.md` Phase 0 "recent entries" step should just use it. Log rotation can stay
  deferred; this removes the urgency, not the eventual need.

`web_fetch` defaults (docs `tools/web-fetch.md`): `maxChars: 50000`, `maxCharsCap: 50000`,
`maxResponseBytes: 2000000`. **50k characters per fetch is the real context risk** — roughly
15–20k tokens each. Four or five full-size fetches is a meaningful slice of a 262k window. Pass a
smaller `maxChars` explicitly in the research program rather than taking the default.

---

## 6. ⚠ `workspace-researcher/AGENTS.md` is being truncated right now

Bootstrap files are injected per-file-capped at `bootstrapMaxChars` **12,000** and in total at
`bootstrapTotalMaxChars` **60,000** (`DEFAULT_BOOTSTRAP_MAX_CHARS = 12e3` in
`dist/pi-embedded-helpers-*.js`; docs agree).

Measured:

| File | chars |
|---|---|
| **AGENTS.md** | **12,189** ← over by 189 |
| SOUL.md | 1,798 |
| TOOLS.md | 911 |
| USER.md | 646 |
| IDENTITY.md | 674 |
| HEARTBEAT.md | 226 |
| total | 16,444 (fine) |

Crossing the limit does **not** shave 189 characters off the end. `AGENTS.md` has a dedicated
truncation path (`trimAgentsBootstrapContent`) that rebuilds the file as
head + marker + *policy digest* + tail, at ratios `0.45 / 0.35 / 0.15`. At a 12,000 cap that is:

- first **5,400** chars kept verbatim,
- the middle **~5,000 chars discarded** and replaced by a ≤4,200-char "policy digest" — lines
  selected heuristically by a regex preferring `must`, `never`, `do not`, `required`, `security`,
  `credential`, etc.,
- last **1,800** chars kept verbatim.

So the read-check token at the bottom survives, but **the middle of the researcher's operating
instructions is being silently paraphrased into a bullet list** on every single run. Any rule in
that middle band that doesn't match the digest regex is simply gone.

Two fixes, either is fine:

- cut ~250 characters from `AGENTS.md` to drop under 12,000, or
- set `agents.defaults.bootstrapMaxChars` to e.g. `20000`.

The first is better — it keeps the file inside a budget someone already chose. Also note this
mechanism makes "AGENTS.md keeps growing" a hard cliff rather than a gradual cost, so it is worth a
line in `CLAUDE.md`.

Related: a missing bootstrap file is not an error — OpenClaw injects a `[MISSING]` marker and
continues. `workspace-researcher/` has no `BOOTSTRAP.md` (the main workspace does), which is why
`openclaw status` says "1 bootstrap file present". Harmless; `BOOTSTRAP.md` is the first-run
identity ritual and the researcher doesn't need one.

---

## 7. Compaction, memory, and where the agent might write unexpectedly

- **Auto-compaction is on by default** and triggers near the context limit or on a provider
  context-overflow error (docs `concepts/compaction.md`). No `agents.defaults.compaction` block
  exists in config, so every default applies: compaction uses the session's own model (Kimi),
  `identifierPolicy: "strict"`, no `truncateAfterCompaction`, no byte guard.
- **The pre-compaction memory flush is real and active.** Docs: *"Before compacting, OpenClaw
  automatically reminds the agent to save important notes to memory files."* This is the
  "unplanned write location" `CLAUDE.md` worried about. It is a *prompt* to the agent, not an
  automatic file write — so what lands where depends on what the agent decides to do. The
  `run notes` file design already mitigates this, but the researcher's `AGENTS.md` should say
  explicitly where to flush to, or it will invent a path.
- **`compaction-notifier` and `session-memory` hooks are both enabled** (config, `hooks.internal`).
- **`session-memory` writes to `<workspace>/memory/YYYY-MM-DD-<slug>.md`** — i.e.
  `workspace-researcher/memory/`, which is inside a **git-tracked** path. It fires only on `/new`
  or `/reset` (`dist/bundled/session-memory/handler.js`), not on compaction, so a cron run won't
  trigger it. Still worth a `.gitignore` entry before someone runs `/reset`.
- **Memory backend** is the `memory-core` plugin, indexed into `~/.openclaw/memory/*.sqlite`
  (one per agent). Neither workspace has a `MEMORY.md` or a `memory/` directory yet.
- **`MEMORY.md` is loaded only in a main private session**, explicitly not in shared/group
  contexts (docs `concepts/agent-workspace.md`). So **the `CLAUDE.md` assumption was right**: a
  cron run does not get `MEMORY.md`, and putting research lessons in
  `shared_files/learned_research_lessons.md` is the correct call for the stated reason.
- **Session pruning is off** — docs `concepts/session-pruning.md` confirm it defaults off for
  non-Anthropic providers, and Moonshot is non-Anthropic.

---

## 8. exec, sandboxing, and whether a market-data skill can run scripts

**Sandboxing is off.** There is no `agents.defaults.sandbox` key, and docs state sandboxing is
opt-in; with it off, tools run directly on the Windows host.

**exec approvals are wide open.** `exec-approvals.json` has empty `defaults: {}` and `agents: {}`.
Per docs `tools/exec-approvals.md`, unconfigured host behaviour is effectively YOLO
(`security: full`, `ask: off`). Combined with sandboxing being off, **the agent can run arbitrary
commands on this machine with no prompt**. That is what makes the `tail` suggestion in §5 viable,
and it is also the single largest blast-radius item in this install. Worth a deliberate decision
rather than leaving it at default.

Host runtimes available: **Python 3.14.3** (as `python` / `py`; `python3` is *not* on PATH — it
hits the Microsoft Store shim), **Node v24.14.1**, **git 2.54.0**.

Installed Python packages relevant to market data: **only `requests`**. No `akshare`, no `tushare`,
no `pandas`, no `yfinance`. So the market-data skill from `research_design.md` Open Review Item 13
is **feasible** — exec works, Python exists — but needs its dependencies installed first.

**Skills:** 19 of 62 are ready; 27 are explicitly disabled in config. The ready set is
`browser-automation, canvas, clawhub, diagram-maker, feishu-doc, feishu-drive, feishu-perm,
feishu-wiki, healthcheck, meme-maker, node-connect, node-inspect-debugger, notion, python-debugpy,
skill-creator, spike, taskflow, taskflow-inbox-triage, weather`. **None is finance- or
market-data-related.** 65 plugins loaded, 0 errors.

Note that the full skill list is injected into **every** session as a `skillsSnapshot` prompt block
(visible verbatim in `agents/researcher/sessions/sessions.json`) — roughly 3–4k characters of
fixed overhead per run, most of it irrelevant to research (`meme-maker`, `weather`, `canvas`).
Disabling unused skills is a cheap context win.

---

## 9. Paths, timezone, cron mechanics

- **`~` resolves correctly on Windows.** The fs tools route paths through `expandTildeToOsHome` /
  `resolveUserPath`, backed by `os.homedir()` → `C:\Users\user` (`dist/openclaw-tools-*.js`,
  `dist/config-utils-*.js`). So every `~/.openclaw/shared_files/…` entry in `paths.json` is fine as
  written. Config itself uses absolute Windows paths, which also work. *Worth one live read to
  confirm end-to-end once the gateway is up — code inspection is strong but not a test.*
- **Host timezone is China Standard Time (GMT+8)**, clock verified at `+08:00`. A cron expression
  without `--tz` uses the gateway host timezone, so it would already be Shanghai time — but pass
  `--tz Asia/Shanghai` explicitly anyway, so the schedule doesn't silently move if the host does.
- **Cron storage:** `~/.openclaw/cron/jobs.json` + `jobs-state.json`. **Neither exists** — the
  `cron/` directory has never been created, confirming no job has ever been defined. Both sit
  outside the git allowlist, so cron definitions will not sync between machines; recreate them on
  each workstation or add `jobs.json` (never `jobs-state.json`) to the allowlist deliberately.
- **An isolated cron run gets a fresh session id each run** and does not inherit channel routing,
  elevation, or origin from previous runs (docs). It *does* get workspace bootstrap files unless
  `--light-context` is passed — do **not** pass it, or the researcher loses `AGENTS.md`.
- **Cron does not infer output language** from channel or history. The morning prompt must state
  the language explicitly, or output will drift.
- **Timestamps without a timezone are treated as UTC**, and recurring top-of-hour schedules are
  auto-staggered by up to 5 minutes unless `--exact` is passed. For a 07:30 pre-open run the
  stagger is irrelevant, but it matters if anything is ever pinned to 09:00.

A working shape for the morning job, once `message` is enabled and the gateway is up:

```bash
openclaw cron add --name "Morning research" --cron "30 7 * * 1-5" --tz "Asia/Shanghai" \
  --agent researcher --session isolated --message "<the morning prompt from CLAUDE.md>" \
  --announce --channel feishu --to "oc_0467a6d5f3356469102504b423b31aa8"
```

Untested — the gateway was down, so this is assembled from the docs, not run.

---

## 10. Security notes (relevant to the deploy story)

`openclaw doctor` flags that `openclaw.json` holds **plaintext secrets**: the gateway auth token,
the Moonshot web-search API key, and both Feishu app secrets. Two consequences:

1. Since sandboxing is off and `read` is unrestricted, **the agent can read its own credentials**.
2. `openclaw.json` is correctly gitignored — keep it that way. This document deliberately contains
   no secret values.

`openclaw doctor` also wants to migrate `channels.feishu` single-account top-level values into
`channels.feishu.accounts.default`. Cosmetic, but `doctor --fix` will rewrite the config, so run it
at a moment when a config rewrite is acceptable.

Gateway binds loopback-only, Tailscale off, `controlUi.allowInsecureAuth: true` (acceptable on
loopback). Node denylist blocks camera/screen/contacts/calendar/reminders/SMS commands.

---

## 11. `CLAUDE.md` "Unverified OpenClaw behavior" — resolved

| Question | Answer |
|---|---|
| Are `standing_orders.md`-style files auto-injected? | **No such mechanism.** Injection is the fixed bootstrap set: `AGENTS.md`, `SOUL.md`, `TOOLS.md`, `IDENTITY.md`, `USER.md`, `HEARTBEAT.md`, plus `MEMORY.md` in main sessions only. Moving constraints into `AGENTS.md` was the right call. |
| Researcher agent name/id for cron | **`researcher`** |
| File-read primitives — partial reads? shell? | **Both.** `read` takes `offset` and caps per call; `exec` is available and unsandboxed. Log growth is manageable; use `tail` via exec. |
| Does a cron run get `MEMORY.md`? | **No** — main private sessions only. Assumption confirmed, reasoning intact. |
| Cron syntax / delivery / fresh session | All confirmed — see §9. Croner 5/6-field; day-of-month and day-of-week use **OR** logic. |
| Does the runtime expand `~` on Windows? | **Yes** (code-verified; worth one live read to confirm). |
| Compaction settings | Auto-compaction **on**, defaults throughout, memory-flush reminder **on**, pruning **off**, context window 262,144. See §7. |
| Does `web_fetch` cap page size? | **Yes** — 50,000 chars / 2 MB default. Still large; set it lower explicitly. |
| Can a cron run send a message mid-run? | **Mechanism yes, this install no** — the `message` tool is excluded by the `coding` profile. Blocker for the two-report design. See §4. |
| Can skills run scripts? | **Yes** — exec enabled, unsandboxed, Python 3.14.3 present. But **no data libraries installed** and no finance skill exists. |

---

## 12. Recommended order of work

1. **Get the gateway running** and confirm it survives a reboot. Nothing scheduled works otherwise.
2. **Decide on the version jump** (`2026.5.22` → `2026.10.10`) *before* tuning anything, so the
   tuning isn't done twice.
3. **Enable the `message` tool** (`tools.allow: ["group:messaging"]`) — unblocks the two-report run
   and clears a `doctor` warning on both agents.
4. **Get `AGENTS.md` under 12,000 chars.** It is losing ~5,000 characters of its middle today.
5. **Add fallback coverage for Moonshot**, or accept that provider downtime means a missed window.
6. Lower `web_fetch` `maxChars` in the research program; switch Phase 0 log reads to `exec` + `tail`.
7. Decide on exec approvals — full unsandboxed host access is the current default, not a choice.
8. `.gitignore` `workspace-researcher/memory/` before anyone runs `/reset`.
9. Disable unused skills to reclaim per-run prompt budget.
10. **Then** do the supervised manual run from the `CLAUDE.md` first-run checklist.

One correction to `CLAUDE.md` while you're in there: it says the doc mirror is unavailable and that
`reference/` holds it. On this machine `reference/` does not exist, but the **complete doc set ships
inside the installed npm package** at `~/AppData/Roaming/npm/node_modules/openclaw/docs/`. Future
sessions should read it there rather than treating runtime behaviour as unknowable — and should
prefer it over docs.openclaw.ai, since it matches the installed version.
