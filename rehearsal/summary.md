# Rehearsal summary

Recorded on November 26, 2026 on the presenter's Mac (macOS 27.2.1, arm64), signed in as
`jeffrey-groneberg`.

- **Live demo: GitHub Copilot CLI**, `copilot`, then `copilot --cloud`. Both halves worked,
  twice each. The first cloud start of the day froze in the local CLI; see
  [cli-diagnostics.txt](cli-diagnostics.txt).
- **SDK path: `placement.py`** (Microsoft Copilot SDK, `create_session(cloud=...)`). Local
  mode and `--share` work; cloud mode is blocked by
  [microsoft/copilot-sdk#2888](https://github.com/microsoft/copilot-sdk/issues/2888). Not the
  live demo; see [SDK path](#sdk-path-placementpy-not-the-live-demo).

## Live demo: GitHub Copilot CLI

Setup: GitHub Copilot CLI 1.0.116 (it updated itself from 1.0.115-7 at its first start of the
rehearsal; `--cloud` works but is not listed in `copilot --help`), clone in
`~/agent-placement-demo`, prompt from [`../prompt.txt`](../prompt.txt), terminal 100 x 30,
`COPILOT_PLUGIN_DIR_ONLY=true` (turns off this Mac's personal plugins, which otherwise add an
extension permission prompt at startup). Each run was driven by [`record.exp`](record.exp)
(expect) and recorded with `script -r`; the timings come from replaying the recordings on a
virtual 100 x 30 screen.

### Timings

Seconds, minimum / maximum over two runs per column.

| Phase | Local: `copilot` | Cloud: `copilot --cloud` | Prompt mode: `copilot -p` |
| --- | --- | --- | --- |
| CLI start to "Repository ready" (sandbox up, repository cloned) | n/a | 15.9 / 16.3 | n/a |
| CLI start to chat view ready | 7.2 / 7.6 | 26.8 / 32.6 | n/a |
| Prompt sent to first agent output | 4.7 / 7.6 | 8.2 / 13.9 | 11.3 / 11.9 from CLI start |
| Prompt sent to RAN ON line | 17.3 / 26.8 | 32.4 / 35.3 | 23.3 / 23.8 from CLI start |
| CLI start to RAN ON line | 27.7 / 36.8 | 62.0 / 70.6 | 23.3 / 23.8 |
| Command requests shown to the presenter | 2 / 2 | 0 / 0 | none (allowed by `--allow-tool`) |
| AI credits (CLI exit summary) | 4.47 / 4.51 | 3.7 / 6.01 | 3.31 / 5.9 |

"First agent output" is the first tool call or command request on screen. A third cloud start,
without a prompt, reached the chat view after 24.7 s.

### RAN ON lines

| Run | Line |
| --- | --- |
| cli-local-1, cli-local-2, cli-prompt-mode-1, cli-prompt-mode-2 | `RAN ON <my-mac> IN ~/agent-placement-demo` |
| cli-cloud-1 | `RAN ON adc-sandbox IN /root/copilot-worktrees/agent-placement-demo/solid-spoon` |
| cli-cloud-2 | `RAN ON adc-sandbox IN /root/copilot-worktrees/agent-placement-demo/potential-carnival` |

`hostname -s` prints the host name without the domain. In the cloud, each session works in its
own worktree under `/root/copilot-worktrees/agent-placement-demo/`. In this summary and the
transcripts, the presenter's host name is shown as `<my-mac>` and the home folder as `~`; the
recording `local.rec` masks them the same way.

### What changes between the two halves

| On screen | Local: `copilot` | Cloud: `copilot --cloud` |
| --- | --- | --- |
| Startup | Chat view after about 7 s | Provisioning cloud environment, Cloning repository, Repository ready (about 16 s), Starting Copilot session, chat view after 27 to 33 s |
| Status line | `~/agent-placement-demo [⎇ main]`, with `Run on: This computer` until the first prompt | `remote /root/copilot-worktrees/agent-placement-demo/<name>` |
| Permission mode (footer) | Manual Approval: two command requests, each approved with Enter on `1. Yes` (the test run, then an in-memory check of the fix) | Assisted Permissions: no request reached the terminal; the commands show as `! Run … · outcome unavailable` |
| Model (footer) | Set by the organization's managed settings (masked as `[model]` in the recordings) | Not shown |
| Exit summary | `Changes +0 -0` | `Changes +0 -0` |
| Mission Control | Listed through history sync, no cloud environment, "cancelled" after the session ends | Listed as "Invoice total rounding bug" (GitHub names the session after the first prompt), environment managed-sandbox, "idle" after exit |

In prompt mode (`-p`) no request can be asked; the run used
`--allow-tool 'shell(python3)' --allow-tool 'shell(hostname)' --allow-tool 'shell(pwd)'`.

### Link

The CLI prints no Mission Control link. In the cloud session, `/remote show` prints "Remote
control is managed in the CLI that owns this session, not an attached AHP client." According to
GitHub Docs, the session is listed at [github.com/copilot](https://github.com/copilot) under
"Pick up where you left off" (not opened in a browser during this rehearsal). The task URL has
the form
`https://github.com/jeffrey-groneberg/agent-placement-demo/tasks/<task-id>`, for example
cli-cloud-2: https://github.com/jeffrey-groneberg/agent-placement-demo/tasks/51bab620-f3cf-490a-9956-2d798bf6e2ca
(the form the runtime itself returned for the SDK `--share` runs).

### Recordings

| File | Run | Recorded | `script -p` playback |
| --- | --- | --- | --- |
| [local.rec](local.rec) | cli-local-1 | 36.0 s | 37.5 s, exit code 0 |
| [cloud.rec](cloud.rec) | cli-cloud-2 | 80.8 s | 84.4 s, exit code 0 |

Both were recorded at 100 x 30; play them back in a terminal of that size. `script -p -d`
(without waiting) writes exactly the recorded output. The model name in the local footer is
replaced by `[model]` plus spaces, so the layout is unchanged.

### Recovery checks

- `copilot --connect <task-id>`: a session idle for about 2 minutes came back after 15.5 s with
  its earlier answer and RAN ON line (0 AI credits). Sessions idle for about 7 and 17 minutes
  did not reach the chat view within 60 to 90 s and 240 s ("environment waking from idle").
  So it is not a fallback for a session started before the talk.
- The first `copilot --cloud` of the day stopped updating after "Starting Copilot session"
  and ignored `/exit`, Ctrl+C and SIGTERM, although its sandbox session started on GitHub.
  The next three cloud starts worked. On stage, do not wait: play back `cloud.rec`.

### Side effects

- Repository: branches `main` only, no pull requests; no session pushed or opened anything.
- Mission Control keeps the rehearsal tasks (nothing deleted); see
  [cli-diagnostics.txt](cli-diagnostics.txt), item 11.
- GitHub Copilot CLI: updated itself from 1.0.115-7 to 1.0.116 (its default auto-update). No
  setting changed: no folder trust, tool approval or model choice was saved.

### Transcripts

| File | Command | Result |
| --- | --- | --- |
| [cli-local-1.txt](cli-local-1.txt) | `copilot` (recording `local.rec`) | RAN ON after 17.3 s |
| [cli-local-2.txt](cli-local-2.txt) | `copilot` | RAN ON after 26.8 s |
| [cli-cloud-1.txt](cli-cloud-1.txt) | `copilot --cloud` | RAN ON after 32.4 s |
| [cli-cloud-2.txt](cli-cloud-2.txt) | `copilot --cloud` (recording `cloud.rec`) | RAN ON after 35.3 s |
| [cli-prompt-mode-1.txt](cli-prompt-mode-1.txt) | `copilot -p "$(cat prompt.txt)" --allow-tool ...` | exit code 0 after 25.3 s |
| [cli-prompt-mode-2.txt](cli-prompt-mode-2.txt) | `copilot -p "$(cat prompt.txt)" --allow-tool ...` | exit code 0 after 26.3 s |
| [cli-diagnostics.txt](cli-diagnostics.txt) | checks, problems, side effects | n/a |

## SDK path: placement.py (not the live demo)

Microsoft Copilot SDK 2.0.2 for Python (`microsoft-copilot-sdk`), which loads the GitHub
Copilot CLI runtime 1.0.115 in-process; Python 3.14.7; signed in through GH_TOKEN.

Cloud mode fails on this SDK version because of
[microsoft/copilot-sdk#2888](https://github.com/microsoft/copilot-sdk/issues/2888): with the
permission handler, the runtime answers `JSON-RPC Error -32601: Unhandled method
session.create`; without it, no sandbox starts and the create call times out after 60 s.
Go or no-go for this path on December 1, 2026: if a fixed SDK release is out, raise the pin in
`requirements.txt` and run `python placement.py cloud` again. Details:
[sdk-cloud-diagnostics.txt](sdk-cloud-diagnostics.txt).

| Mode | Runs | Client start | Session ready | First output | Answer complete | Total |
| --- | --- | --- | --- | --- | --- | --- |
| local | sdk-local-1, -2, -3 | 0.8 / 1.0 | 0.1 / 0.3 | 4.8 / 5.3 | 3.7 / 3.9 | 9.8 / 10.1 |
| local `--share` | sdk-share-0, -1 | 0.8 / 0.8 | 0.1 / 0.1, then 1.9 / 2.0 to share | 4.6 / 4.6 | 4.0 / 4.1 | 11.6 / 11.6 |
| cloud | sdk-cloud-1, -2 | 0.8 / 0.9 | failed: -32601 at 1.8 / 1.9 s total | none | none | none |

The SDK program measures client start, session ready (`create_session` returned), first output
(prompt to the first tool call or text), answer complete (first output to the finished
answer) and total. These runs ran in the kit's working folder, so their RAN ON line is
`RAN ON <my-mac> IN ~/.copilot/chats/2026-11-26/reimagined-fishstick-e2931483/demo-kit/agent-placement-demo`.
One permission request reached the program per local run: `shell`, approved (the test
command). `--share` returned Mission Control links such as
https://github.com/jeffrey-groneberg/agent-placement-demo/tasks/2822ba83-e590-49ba-b477-7c13c9298ddc.

| File | Command | Exit code |
| --- | --- | --- |
| [sdk-local-1.txt](sdk-local-1.txt) | `python placement.py local` | 0 |
| [sdk-local-2.txt](sdk-local-2.txt) | `python placement.py local` | 0 |
| [sdk-local-3.txt](sdk-local-3.txt) | `python placement.py local` (final code) | 0 |
| [sdk-share-0.txt](sdk-share-0.txt) | `python placement.py local --share` (before a display fix) | 0 |
| [sdk-share-1.txt](sdk-share-1.txt) | `python placement.py local --share` | 0 |
| [sdk-cloud-1.txt](sdk-cloud-1.txt) | `python placement.py cloud` | 7 |
| [sdk-cloud-2.txt](sdk-cloud-2.txt) | `python placement.py cloud` | 7 |
| [sdk-cloud-prepare.txt](sdk-cloud-prepare.txt) | `python placement.py cloud --prepare` | 7 |
| [sdk-cloud-resume.txt](sdk-cloud-resume.txt) | `python placement.py cloud --resume <task ID>` | 1 |
| [sdk-cloud-diagnostics.txt](sdk-cloud-diagnostics.txt) | cloud create without the callback fields, and the other checks | n/a |
