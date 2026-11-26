# Agent placement demo: same agent, local then cloud

Placement is a session option, not a rewrite. The same agent gets the same task, the same
prompt and the same repository twice: first on the presenter's Mac, then in a GitHub cloud
sandbox. With GitHub Copilot CLI, one flag moves the work: `copilot --cloud` starts a new session in the sandbox.

| | Command | Where the agent runs |
| --- | --- | --- |
| Local | `copilot` | On your machine |
| Cloud | `copilot --cloud` | In a GitHub cloud sandbox |

Both halves were rehearsed and recorded on November 26, 2026. Results, timings and RAN ON
lines: [rehearsal/summary.md](rehearsal/summary.md).

## What the demo shows

- **Problem.** Teams often choose where an agent runs by habit: the laptop for development, the
  cloud for production. Moving an agent later should not mean a second setup or a second code
  base.
- **Technique.** Keep the task, the prompt, the repository and the agent the same, and treat
  placement (where the agent loop and its tools execute) as an option of the session.
- **Product.** GitHub Copilot CLI runs a session on your machine by default. `copilot --cloud`
  starts a new interactive session in a cloud sandbox that GitHub hosts: "The commands
  that Copilot runs execute in the cloud sandbox, not on your local machine"
  ([GitHub Docs: About cloud sandboxes](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/about-cloud-sandboxes)).

The task is small on purpose: `sample/` holds an invoice module with one failing unit test
(each line is rounded before summing, so the total is off by 0.01). The agent runs the tests,
finds the bug and proposes a one-line fix. It must not change files, commit, push or open a
pull request. [`prompt.txt`](prompt.txt) holds the one prompt for both halves.

What the audience sees:

1. **Where the agent ran.** The answer ends with `RAN ON <output of hostname -s> IN <output of
   pwd>`, produced by the agent's own shell command. The status line shows
   `~/agent-placement-demo [⎇ main]` locally (with `Run on: This computer` until the first
   prompt), and `remote /root/copilot-worktrees/agent-placement-demo/<name>` in the cloud.
2. **How long each phase took.** Local: chat view after about 7 s. Cloud: the CLI shows
   "Provisioning cloud environment", "Cloning repository" and "Repository ready" (about 16 s),
   then the chat view (27 to 33 s). Then the time from the prompt to the first agent output
   and to the RAN ON line.
3. **What changed.** Execution moves from the Mac into a GitHub cloud sandbox. Locally the CLI
   asks the presenter before each command (footer: Manual Approval); in the cloud no request
   reaches the terminal (footer: Assisted Permissions). GitHub also lists the cloud session in
   Mission Control.

## Files

| Path | What it is |
| --- | --- |
| `prompt.txt` | The one task prompt for both halves (one line, to paste) |
| `sample/` | Invoice totals with one failing test; standard library only |
| `rehearsal/local.rec`, `rehearsal/cloud.rec` | Terminal recordings of both halves with timing (macOS `script -r`), for offline playback |
| `rehearsal/record.exp` | The expect script that drove and recorded the rehearsal; use it to record again |
| `rehearsal/` | Transcripts of every rehearsal run (`cli-*` for the CLI, `sdk-*` for `placement.py`) and `summary.md` |
| `placement.py`, `requirements.txt` | The SDK path, work in progress (see the [last section](#sdk-path-work-in-progress)) |

## Prerequisites (live demo)

- macOS (the recordings use macOS `script`; rehearsed on macOS 27.2.1).
- GitHub Copilot CLI, signed in. Rehearsed with 1.0.116. `--cloud` works but is not listed in
  `copilot --help`. The CLI updates itself, so check the version the day before.
- Cloud sandboxes allowed for your account. With Copilot from an organization or enterprise,
  the "Copilot in the cloud" policy controls this; it is enabled by default. Cloud sandbox
  usage is billed (since November 23, 2026 it draws from the included GitHub Actions
  entitlement); each cloud rehearsal run took about 80 seconds from start to exit.
- A clone of this repository. `copilot --cloud` uses the GitHub repository of the current
  folder: the sandbox clones it from GitHub, so it sees what is pushed, not local changes.
- Network access to GitHub in both halves: the model runs in the GitHub Copilot service even
  when the agent runs locally.

```bash
git clone https://github.com/jeffrey-groneberg/agent-placement-demo ~/agent-placement-demo
cd ~/agent-placement-demo
python3 -m unittest discover -s sample    # one test fails on purpose
```

A short clone path keeps the `RAN ON` line on one row of the projector.

## Runbook for the talk (live demo)

### The day before

1. `cd ~/agent-placement-demo && git pull`
2. `copilot --version`. The rehearsal used 1.0.116. If the version changed, do the dry run
   (step 3) and record both halves again:
   ```bash
   expect rehearsal/record.exp local rehearsal/local.rec
   expect rehearsal/record.exp cloud rehearsal/cloud.rec
   ```
   The new local recording shows the model name in the footer; keep it on your Mac.
3. Dry run in Terminal: the steps of [On stage](#on-stage-about-4-minutes). This also
   checks that the CLI can read its saved sign-in; if macOS asks for keychain access, allow it.
4. Check which model the local footer shows. If it isn't a public model the audience can use,
   choose a public model your settings allow, or play `rehearsal/local.rec` for the local half.
5. December 1: check [microsoft/copilot-sdk#2888](https://github.com/microsoft/copilot-sdk/issues/2888).
   If an SDK release fixes it, you can show the [SDK path](#sdk-path-work-in-progress) after
   the CLI demo; otherwise leave it out.
6. Pack a phone hotspot.

### 60 minutes before

1. Terminal with a large font, resized to 100 columns by 30 rows (the size of the recordings):
   `printf '\e[8;30;100t'`
2. Prepare the terminal:
   ```bash
   cd ~/agent-placement-demo
   export COPILOT_PLUGIN_DIR_ONLY=true   # no personal plugins: no extension prompt at startup
   pbcopy < prompt.txt                   # the prompt is on the clipboard
   ```
   `COPILOT_PLUGIN_DIR_ONLY=true` applies to this terminal only. On the presenter's Mac,
   installed plugins otherwise open an "Extension … wants elevated permissions" prompt at
   startup. The cloud sandbox has no personal plugins either.
3. Warm up the cloud start: `copilot --cloud`, wait for the chat view, then `/exit` and
   `clear`. The first cloud start of the rehearsal day froze; the later ones did not.
4. Do not keep a demo session open to reconnect to later: reconnecting failed for sessions that
   were idle for 7 and 17 minutes (see [Recovery](#recovery)).
5. A second terminal tab, same folder and size, for the playback.

### On stage, about 4 minutes

| Step | Do | Watch for | Expected, from the rehearsal |
| --- | --- | --- | --- |
| 1. Local, 60 s | `copilot`. When the chat view is up: Cmd+V, Enter. Approve each command with Enter on `1. Yes`. Then `/exit` | `Run on: This computer` until the prompt; footer `Manual Approval`; two command requests (the test run, then an in-memory check of the fix); `RAN ON <my-mac> IN ~/agent-placement-demo`; exit summary `Changes +0 -0` | Chat view after 7.2 to 7.6 s; first output 4.7 to 7.6 s after Enter; RAN ON 17.3 to 26.8 s after Enter |
| 2. Cloud, 90 s | `copilot --cloud`. When the chat view is up: Cmd+V, Enter. Then `/exit` | The sandbox steps on screen; status line `remote /root/copilot-worktrees/agent-placement-demo/<name>`; footer `Assisted Permissions`; no command request; `RAN ON adc-sandbox IN /root/copilot-worktrees/agent-placement-demo/<name>` | Repository ready after about 16 s; chat view after 26.8 to 32.6 s; first output 8.2 to 13.9 s after Enter; RAN ON 32.4 to 35.3 s after Enter |

The one change between steps 1 and 2 is the flag: `copilot` versus `copilot --cloud`. The
prompt is the same in both halves; its last line asks for `RAN ON <hostname -s> IN <pwd>`.

At startup the local half shows a "Discover Copilot Fusion" panel with a time-limited offer:
don't read it out; offers and pricing are out of scope for the talk. Also on screen, and
harmless: the notice "Run /login again to use Connectors …"; in the cloud, "Managed plugin
policy could not be applied …", "Failed to load skills", and the commands marked
`! Run … · outcome unavailable` (they did run: the answer reports the test results and the
RAN ON line names the sandbox host).

### Recovery

No retry on stage. If a half does not work, play its recording.

| Situation | What you see | What to do |
| --- | --- | --- |
| Cloud start stalls | No change after "Starting Copilot session", or the chat view is not up 45 s after `copilot --cloud` (the rehearsal's frozen start also ignored Ctrl+C) | In the second tab: `script -p rehearsal/cloud.rec` (84 s) |
| Venue network slow or blocked | Long pauses or errors in either half | Hotspot, or play both recordings: `script -p rehearsal/local.rec`, then `script -p rehearsal/cloud.rec` |
| A prompt before the chat view | Folder trust, or "Extension … wants elevated permissions" | Folder trust: trust the folder for this session only. Extension: Esc (No), and check that `COPILOT_PLUGIN_DIR_ONLY=true` is set |
| `copilot --connect <task-id>` to a session started earlier | | Not a fallback: it reconnected to a session idle for 2 minutes (15.5 s), but not to sessions idle for 7 and 17 minutes ("environment waking from idle") |

Playback: `script -p <file>` plays a recording in real time; add `-d` to play it without the
pauses. The recordings are 100 x 30; resize the window first (`printf '\e[8;30;100t'`). They
show the real rehearsal runs of November 26, 2026; the model name in the local footer is
masked as `[model]`, and the offer in the startup panel as `[offer]`.

## After the talk: try it yourself

1. Fork this repository, clone your fork, and run the failing test:
   `python3 -m unittest discover -s sample`
2. In the clone, start `copilot` and paste the prompt from [`prompt.txt`](prompt.txt).
3. Run the same prompt in a cloud sandbox: `copilot --cloud` (see
   [Prerequisites](#prerequisites-live-demo)).
4. Your sessions are listed at [github.com/copilot](https://github.com/copilot), under "Pick up
   where you left off" ([GitHub Docs: Managing agent sessions](https://docs.github.com/en/copilot/how-tos/copilot-on-github/use-copilot-agents/manage-and-track-agents)).

## Local runs are not sandboxed

In the local half the agent runs commands on your machine, as your user. GitHub Copilot CLI
asks before it runs a command (Manual Approval), and it can run shell commands in an
operating-system sandbox (`copilot --sandbox` for one session, or `/sandbox`). This demo does
not use it. The cloud half runs in a GitHub cloud sandbox, isolated from the Mac.

## SDK path (work in progress)

The same switch in code: with the Microsoft Copilot SDK (formerly GitHub Copilot SDK),
[`placement.py`](placement.py) runs the same agent with the same prompt, locally or in a GitHub
cloud sandbox. The only difference is one argument, `create_session(cloud=...)`:

```python
where = CloudSessionOptions(  # <- the one option that moves the agent
    repository=CloudSessionRepository(owner=owner, name=name, branch=args.branch)
) if args.mode == "cloud" else None
session = await client.create_session(**options, cloud=where)
```

Local mode works. With SDK 2.0.2, cloud sessions don't start yet; this is tracked in
[microsoft/copilot-sdk#2888](https://github.com/microsoft/copilot-sdk/issues/2888). Details from
the rehearsal: [rehearsal/sdk-cloud-diagnostics.txt](rehearsal/sdk-cloud-diagnostics.txt).

To run it (Python 3.12 or later; the program prints the GitHub account it signs in with):

```bash
cd ~/agent-placement-demo
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python placement.py local            # about 10 s
.venv/bin/python placement.py local --share    # also prints a Mission Control link (experimental API)
.venv/bin/python placement.py cloud            # does not start yet with SDK 2.0.2
```

`.venv/bin/python placement.py --help` lists the other options. The SDK's in-process runtime is
not a sandbox either; the SDK has an experimental `permissions.sandbox` option.

## License

MIT, see [LICENSE](LICENSE).
