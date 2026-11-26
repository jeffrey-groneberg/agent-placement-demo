#!/usr/bin/env python3
"""Same agent, local then cloud: placement is a session option, not a rewrite.

One program, one prompt, one agent. The only difference between the local and
the cloud run is the ``cloud=`` argument of ``create_session``.

    python placement.py local            # runs on this machine (in-process runtime)
    python placement.py local --share    # same, plus a read-only Mission Control link
    python placement.py cloud            # runs on GitHub-hosted compute
    python placement.py cloud --prepare  # fallback prep: create a cloud session, print its ID
    python placement.py cloud --resume <session-id>   # fallback: send the prompt to it

Exit codes: 0 ok, 1 error, 2 usage, 3 cloud sandbox did not start in time,
4 cloud not allowed (entitlement or policy), 5 not signed in, 6 no answer in time,
7 cloud create rejected by the runtime (known SDK issue), 130 interrupted.
"""

import time

T0 = time.perf_counter()  # the phase clock includes loading the SDK

import argparse
import asyncio
import logging
import os
import re
import sys
from collections import Counter
from datetime import datetime
from importlib.metadata import version

from copilot import CloudSessionOptions, CloudSessionRepository, CopilotClient, RemoteSessionMode
from copilot.rpc import PermissionDecisionApproveOnce, PermissionDecisionReject, RemoteEnableRequest
from copilot.session_events import (
    AssistantMessageData,
    AssistantMessageDeltaData,
    SessionErrorData,
    SessionInfoData,
    SessionStartData,
    ToolExecutionCompleteData,
    ToolExecutionStartData,
)

logging.getLogger("copilot").addHandler(logging.NullHandler())  # errors print as one line below

PROMPT = (
    "Run the tests in sample/ (use: hostname -s && pwd && python3 -B -m unittest discover -s sample -v), "
    "find the bug, and propose a one-line fix. Answer in plain text without Markdown, "
    "at most 6 short lines. Do not modify files, do not commit, push or open a pull request. "
    "Finish with one line: RAN ON <output of hostname -s> IN <output of pwd>"
)
TURN_TIMEOUT = 300  # seconds from prompt to finished answer
WIDTH = 78
PAD = " " * 9

# The one shell command that is not read-only but needed: the unit-test run.
TEST_RUN = re.compile(r"python3? (-B )?-m unittest( |$)")

USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def paint(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text


def brief(tool: str, args) -> str:
    """One short line for a tool call: the command, path or pattern it uses."""
    if not isinstance(args, dict):
        return ""
    for key in ("command", "path", "pattern", "intent", "query", "url"):
        if args.get(key):
            return " ".join(str(args[key]).split())
    return ""


def shell_allowed(request) -> bool:
    """Read-only commands (as the runtime classifies them) and the unit-test run, nothing else."""
    read_only: dict[str, bool] = {}
    for command in request.commands:
        read_only[command.identifier] = read_only.get(command.identifier, True) and command.read_only
    segments = request.command_segments or []
    return (bool(segments) and not request.has_write_file_redirection
            and all(read_only.get(s.identifier) or TEST_RUN.match(s.full_command_text)
                    for s in segments))


class LiveView:
    """Prints a compact, projector-friendly view of one run and keeps its numbers."""

    def __init__(self) -> None:
        self.marks: dict[str, float] = {}
        self.permissions: Counter[str] = Counter()
        self.url: str | None = None
        self.runtime: str | None = None
        self._streaming = False  # inside a block of streamed answer text
        self._column = 0
        self._partial = ""  # streamed text after the last whitespace

    def end_text(self) -> None:
        if self._streaming:
            self._flush()
            print(flush=True)
            self._streaming = False

    def line(self, text: str = "") -> None:
        self.end_text()
        print(text, flush=True)

    def stream(self, text: str) -> None:
        """Print streamed answer text, word-wrapped and indented for the projector."""
        if not self._streaming:
            print(PAD, end="")
            self._column, self._streaming = len(PAD), True
        *parts, self._partial = re.split(r"(\s)", self._partial + text)
        for part in parts:
            if part == "\n":
                print("\n" + PAD, end="")
                self._column = len(PAD)
            elif part and not part.isspace():
                self._word(part)
        sys.stdout.flush()

    def _word(self, word: str) -> None:
        if self._column > len(PAD):
            if self._column + 1 + len(word) > WIDTH:
                print("\n" + PAD, end="")
                self._column = len(PAD)
            else:
                print(" ", end="")
                self._column += 1
        print(word, end="")
        self._column += len(word)

    def _flush(self) -> None:
        if self._partial:
            self._word(self._partial)
            self._partial = ""

    def mark(self, phase: str) -> None:
        now = time.perf_counter() - T0
        previous = max(self.marks.values(), default=0.0)
        self.marks[phase] = now
        self.line(paint(f"{now:6.1f} s  {phase:<17}", "1") + paint(f"+{now - previous:.1f} s", "2"))

    def first_output(self) -> None:
        if "first output" not in self.marks:
            self.mark("first output")

    # Permission requests from the runtime reach this program here.
    def on_permission(self, request, invocation):
        kind = getattr(request, "kind", type(request).__name__)
        detail = (getattr(request, "full_command_text", None) or getattr(request, "path", None)
                  or getattr(request, "file_name", None) or getattr(request, "intention", ""))
        if kind == "read":
            approved = True
        elif kind == "shell":
            approved = shell_allowed(request)
        else:  # write, url, mcp, memory, custom-tool, ...: this demo only reads and runs tests
            approved = False
        self.permissions[f"{kind} {'approved' if approved else 'denied'}"] += 1
        sign, color = ("✓", "32") if approved else ("✗", "31")
        text = f"{PAD}{sign} permission {kind}: {' '.join(str(detail).split())}"
        self.line(paint(text[:WIDTH], color))
        if approved:
            return PermissionDecisionApproveOnce()
        return PermissionDecisionReject(
            feedback="Read-only demo: do not change files, commit, push or open pull requests.")

    def on_event(self, event) -> None:
        match event.data:
            case SessionStartData(copilot_version=runtime_version, producer=producer):
                self.runtime = f"{producer} {runtime_version}"
            case SessionInfoData(info_type="remote", url=str() as url) if url != self.url:
                self.url = url
                self.line(paint(f"{PAD}Mission Control  {url}", "33"))
            case ToolExecutionStartData(tool_name=name, arguments=args):
                self.first_output()
                self.line(paint(f"{PAD}▸ {name}  {brief(name, args)}"[:WIDTH], "36"))
            case ToolExecutionCompleteData(success=False, error=error):
                message = error.message if error else "no details"
                self.line(paint(f"{PAD}  tool failed: {' '.join(message.split())}"[:WIDTH], "31"))
            case AssistantMessageDeltaData(delta_content=text) if text:
                self.first_output()
                self.stream(text.replace("`", ""))
            case AssistantMessageData():
                self.end_text()  # message complete: close its text block
            case SessionErrorData(message=message):
                self.line(paint(f"✗ session error: {message}", "31"))

    def summary(self, answer: str, mode: str, session_id: str) -> None:
        m = self.marks
        before_first = m.get("session shared", m.get("session ready", 0.0))
        phases = [
            ("client", m.get("client started")),
            ("session", m["session ready"] - m["client started"] if "client started" in m else None),
            ("first output", m["first output"] - before_first if "first output" in m else None),
            ("answer", m["answer complete"] - m.get("first output", before_first)
             if "answer complete" in m else None),
            ("total", m.get("answer complete")),
        ]
        clean = re.sub(r"[`*]", "", answer)
        ran_on = next((ln.strip() for ln in reversed(clean.splitlines())
                       if ln.strip().startswith("RAN ON")), None)
        self.line(paint("─" * WIDTH, "2"))
        self.line(paint(ran_on or "RAN ON line missing from the answer", "1"))
        self.line("time     " + " · ".join(f"{n} {s:.1f} s" for n, s in phases if s is not None))
        received = sum(self.permissions.values())
        kinds = ", ".join(f"{k} ×{n}" for k, n in sorted(self.permissions.items()))
        self.line(f"perms    {received} request(s) reached this program" + (f": {kinds}" if kinds else ""))
        self.line(f"session  {session_id}" + (f"  ({self.runtime})" if self.runtime else ""))
        if mode == "cloud" or self.url:
            url = self.url or f"https://github.com/copilot/tasks/{session_id}  (from session ID)"
            self.line(paint(f"link     {url}", "33"))


class DemoError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def explain(error: BaseException) -> DemoError:
    """Turn SDK and runtime errors into one clear line and an exit code."""
    text = " ".join(str(error).split()) or type(error).__name__
    if isinstance(error, DemoError):
        return error
    if "remote sandbox to start" in text:
        return DemoError(3, f"cloud sandbox did not start within 60 s: {text} "
                            "Retry once, then use --resume <session-id> (see README).")
    if "Unhandled method session.create" in text:
        return DemoError(7, f"the runtime rejected the cloud session request: {text} "
                            "(known issue microsoft/copilot-sdk#2888, see README)")
    if re.search(r"not enabled|polic|entitle|administrator|forbidden|\b403\b|not permitted", text, re.I):
        return DemoError(4, f"cloud session not allowed for this account or organization: {text}")
    if re.search(r"not authenticated|not signed in|sign in|log ?in|unauthori[sz]ed|\b401\b", text, re.I):
        return DemoError(5, f"not signed in to GitHub: {text}")
    if isinstance(error, TimeoutError):
        return DemoError(6, f"no answer within {TURN_TIMEOUT} s: {text}")
    return DemoError(1, text)


async def run(args: argparse.Namespace, view: LiveView) -> None:
    owner, _, name = args.repo.partition("/")
    where = CloudSessionOptions(  # <- the one option that moves the agent
        repository=CloudSessionRepository(owner=owner, name=name, branch=args.branch)
    ) if args.mode == "cloud" else None

    client = CopilotClient(mode="coding-agent")  # in-process runtime, the SDK 2.0 default
    await client.start()
    view.mark("client started")
    try:
        status, auth = await asyncio.gather(client.get_status(), client.get_auth_status())
        if not auth.is_authenticated:
            raise DemoError(5, f"not signed in to GitHub: {auth.status_message or 'no identity found'}")
        view.line(paint(f"{PAD}SDK {version('microsoft-copilot-sdk')} · runtime {status.version} · "
                        f"signed in as {auth.login} ({auth.auth_type})", "2"))

        # Same options in both modes: one prompt, one permission policy, one live view,
        # and no personal or repository custom instructions on either side.
        # Known issue: with SDK 2.0.2 (runtime 1.0.115) the permission callback makes cloud
        # session.create fail with -32601 (microsoft/copilot-sdk#2888); see README.
        options = dict(
            permissions={"on_request": view.on_permission},
            events={"streaming": True, "on_event": view.on_event},
            instructions={"skip_custom_instructions": True},
        )
        if args.resume:
            session = await client.resume_session(args.resume, **options)  # no cloud= on resume
        else:
            session = await client.create_session(**options, cloud=where)
        view.mark("session ready")
        view.line(paint(f"{PAD}session {session.session_id}", "2"))

        if args.prepare:
            view.line(paint(f"{PAD}prepared; at the talk run: python placement.py cloud "
                            f"--resume {session.session_id}", "1"))
            if view.url:
                view.line(paint(f"{PAD}link {view.url}", "33"))
            await session.disconnect()
            return

        if args.share:
            shared = await session.rpc.remote.enable(RemoteEnableRequest(mode=RemoteSessionMode.EXPORT))
            view.mark("session shared")
            if shared.url != view.url or shared.warning:  # the session.info event may print it first
                view.line(paint(f"{PAD}Mission Control  {shared.url or 'no URL returned'}"
                                + (f"  ({shared.warning})" if shared.warning else ""), "33"))
            view.url = shared.url or view.url

        view.line(paint(f"{PAD}prompt sent, waiting for the agent …", "2"))
        reply = await session.send_and_wait(PROMPT, timeout=TURN_TIMEOUT)
        view.mark("answer complete")
        answer = reply.data.content if reply and isinstance(reply.data, AssistantMessageData) else ""
        view.summary(answer, args.mode, session.session_id)
        await session.disconnect()
    finally:
        await client.stop()


def main() -> int:
    parser = argparse.ArgumentParser(description="Same agent, local then cloud.")
    parser.add_argument("mode", choices=["local", "cloud"])
    parser.add_argument("--share", action="store_true",
                        help="local only: export the session to Mission Control (experimental API)")
    parser.add_argument("--resume", metavar="SESSION_ID",
                        help="send the prompt to an existing session instead of creating one")
    parser.add_argument("--prepare", action="store_true",
                        help="cloud only: create a session, print its ID and exit without a prompt")
    parser.add_argument("--repo", default="jeffrey-groneberg/agent-placement-demo",
                        help="OWNER/NAME of the repository the cloud session works on")
    parser.add_argument("--branch", default="main")
    args = parser.parse_args()
    if args.share and args.mode != "local":
        parser.error("--share is for local mode; cloud sessions get their Mission Control link anyway")
    if args.prepare and (args.mode != "cloud" or args.resume):
        parser.error("--prepare creates a new cloud session: use it with cloud mode and without --resume")
    if "/" not in args.repo:
        parser.error("--repo must look like OWNER/NAME")

    placement = (f"cloud=CloudSessionOptions({args.repo}@{args.branch})" if args.mode == "cloud"
                 else "cloud=None   (this machine, in-process runtime)")
    if args.resume:
        placement = f"resume_session({args.resume})"
    view = LiveView()
    view.line(paint("━" * WIDTH, "2"))
    view.line(paint(f" SAME AGENT · {args.mode.upper()}", "1")
              + paint(f"   {datetime.now().astimezone():%Y-%m-%d %H:%M %Z}", "2"))
    view.line(paint(f" {placement}", "1"))
    view.line(paint(" task: run the tests in sample/, find the bug, propose a one-line fix", "2"))
    view.line(paint("━" * WIDTH, "2"))
    try:
        asyncio.run(run(args, view))
        return 0
    except KeyboardInterrupt:
        view.line(paint("✗ interrupted", "31"))
        return 130
    except Exception as error:  # one clear line instead of a stack trace on the projector
        failure = explain(error)
        view.line(paint(f"✗ {time.perf_counter() - T0:.1f} s  {failure}", "31"))
        return failure.code


if __name__ == "__main__":
    sys.exit(main())
