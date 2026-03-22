"""Agent session using claude_code_sdk -- no API key required, uses Claude Code auth."""

from __future__ import annotations

import datetime
import re as _re
import time
from pathlib import Path

import anyio
from claude_code_sdk import ClaudeCodeOptions, ClaudeSDKClient, query
from claude_code_sdk.types import (
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)
from rich.console import Console
from rich.markdown import Markdown
from rich.rule import Rule

from .prompt import SYSTEM_PROMPT

console = Console()


def run_session(goal: str | None = None, log_path: Path | None = None) -> None:
    """Run an interactive agent session (sync entry point)."""
    anyio.run(_interactive_session, goal, log_path)


def explain_results_session(results_path: str) -> None:
    """One-shot session: agent reads results and explains them (sync entry point)."""
    anyio.run(_explain_session, results_path)


# ── Session logger ─────────────────────────────────────────────────────────────

class _Logger:
    """Writes a plain-text session log to a file, flushing after each event."""

    def __init__(self, path: Path, goal: str | None) -> None:
        self.path = path
        self._start = time.monotonic()
        self._lines: list[str] = []
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._append(f"# DECIDE session — {ts}")
        if goal:
            self._append(f"Goal: {goal}")
        self._append("")

    def user(self, text: str) -> None:
        self._append(f"[{self._t()}] You: {text}\n")

    def tool(self, label: str, detail: str) -> None:
        self._append(f"[{self._t()}]   {label}: {detail}")

    def agent(self, text: str) -> None:
        self._append(f"\n[{self._t()}] DECIDE:\n{text}\n")

    def subagent_prompt(self, label: str, prompt: str) -> None:
        self._append(f"\n[{self._t()}] → {label} prompt:\n{prompt}\n")

    def stage(self, label: str) -> None:
        self._append(f"\n{'─' * 60}")
        self._append(f"  STAGE: {label}")
        self._append(f"{'─' * 60}\n")

    def subagent_result(self, label: str, result: str) -> None:
        result = _clean_subagent_result(result)
        self._append(f"\n[{self._t()}] ← {label} result:\n{result}\n")

    def thinking(self, text: str) -> None:
        self._append(f"\n[{self._t()}] <thinking>\n{text}\n</thinking>\n")

    def cost(self, usd: float) -> None:
        self._append(f"[{self._t()}] cost: ${usd:.4f}")

    def _t(self) -> str:
        return f"{time.monotonic() - self._start:6.1f}s"

    def _append(self, line: str) -> None:
        self._lines.append(line)
        self.path.write_text("\n".join(self._lines) + "\n")


# ── Interactive session ────────────────────────────────────────────────────────

MODEL = "claude-sonnet-4-6"
ALLOWED_TOOLS = ["Bash", "Write", "Edit", "Read", "Task"]


async def _interactive_session(goal: str | None, log_path: Path | None) -> None:
    options = ClaudeCodeOptions(
        model=MODEL,
        system_prompt=SYSTEM_PROMPT,
        cwd=str(Path.cwd()),
        allowed_tools=ALLOWED_TOOLS,
        permission_mode="acceptEdits",
        max_turns=30,
    )

    console.print()
    console.print(Rule("[bold]DECIDE Agent[/bold]"))
    console.print("Type your decision question. Type 'exit' to quit.")
    if log_path:
        console.print(f"[dim]Logging to: {log_path}[/dim]")
    console.print()

    logger = _Logger(log_path, goal) if log_path else None

    async with ClaudeSDKClient(options=options) as client:
        if goal:
            console.print(f"[dim]Goal: {goal}[/dim]")
            console.print()
            await client.query(goal)
            await _receive_full_turn(client, logger)

        while True:
            try:
                user_input = await anyio.to_thread.run_sync(
                    lambda: console.input("[bold cyan]You:[/bold cyan] ").strip()
                )
            except (KeyboardInterrupt, EOFError):
                console.print("\nGoodbye.")
                break

            if user_input.lower() in ("exit", "quit", "q", ""):
                if user_input.lower() in ("exit", "quit", "q"):
                    console.print("Goodbye.")
                    break
                continue

            if logger:
                logger.user(user_input)
            await client.query(user_input)
            await _receive_full_turn(client, logger)


# ── One-shot explain session ───────────────────────────────────────────────────

async def _explain_session(results_path: str) -> None:
    path = Path(results_path)
    if not path.exists():
        console.print(f"[red]Error:[/red] File not found: {results_path}")
        return

    prompt = (
        f"Read the simulation results file at: {results_path}\n"
        "Then explain the key findings in plain language:\n"
        "- What is the median (P50) outcome?\n"
        "- What is the uncertainty range (P10 to P90)?\n"
        "- Which assumptions drive the result most (sensitivity ranking)?\n"
        "- Are any constraints being violated?\n"
        "Be concise and specific. Use the actual numbers."
    )

    console.print()
    console.print(Rule("[bold]DECIDE: Explaining Results[/bold]"))
    console.print()

    opts = ClaudeCodeOptions(
        model=MODEL,
        system_prompt=SYSTEM_PROMPT,
        cwd=str(Path.cwd()),
        allowed_tools=["Read"],
    )
    stream = query(prompt=prompt, options=opts).__aiter__()
    while True:
        try:
            message = await stream.__anext__()
        except StopAsyncIteration:
            break
        except Exception as e:
            if "Unknown message type" not in str(e):
                raise
            continue
        _print_message(message, logger=None)


# ── Turn receiving ─────────────────────────────────────────────────────────────

async def _receive_full_turn(client: ClaudeSDKClient, logger: _Logger | None) -> None:
    """Receive messages until ResultMessage.

    The Task tool causes the subprocess to close its stream after each
    subagent completes (delivering a UserMessage with the result) rather
    than continuing the agentic loop. We detect this and automatically
    send a silent continuation signal so the model can proceed to the
    next step (e.g. modeler after decomposer).
    """
    start = time.monotonic()
    status = console.status("[bold magenta]✻[/bold magenta] Thinking...", spinner="dots")
    status.start()
    try:
        for _ in range(15):  # cap continuations
            got_result, got_task_result = await _receive_batch(client, status, start, logger)
            if got_result:
                break
            if not got_task_result:
                break
            await client.query("continue")
    finally:
        status.stop()
        elapsed = time.monotonic() - start
        console.print(f"[bold magenta]✻[/bold magenta] Brewed for [bold]{elapsed:.1f}s[/bold]")


async def _receive_batch(
    client: ClaudeSDKClient,
    status,
    start: float,
    logger: _Logger | None,
) -> tuple[bool, bool]:
    """Drain one receive_response() stream."""
    got_result = False
    got_task_result = False

    stream = client.receive_response().__aiter__()
    while True:
        try:
            message = await stream.__anext__()
        except StopAsyncIteration:
            break
        except Exception as e:
            if "Unknown message type" not in str(e):
                raise
            continue

        status.stop()

        if isinstance(message, ResultMessage):
            got_result = True
            _print_message(message, logger)
            break

        if isinstance(message, UserMessage):
            got_task_result = True
            if logger:
                _log_user_message(message, logger)
        else:
            _print_message(message, logger)

        elapsed = time.monotonic() - start
        status.update(
            f"[bold magenta]✻[/bold magenta] Thinking... [dim]{elapsed:.0f}s[/dim]"
        )
        status.start()

    return got_result, got_task_result


# ── Message printing ───────────────────────────────────────────────────────────

_METADATA_PATTERNS = _re.compile(
    r"agentId:[^\n]*\n?"
    r"|<usage>[^<]*</usage>\n?"
    r"|<system-reminder>.*?</system-reminder>\n?",
    _re.DOTALL,
)

_MAX_RESULT_CHARS = 4_000  # truncate large raw content beyond this


def _clean_subagent_result(text: str) -> str:
    """Strip SDK metadata noise and truncate excessively long content."""
    text = _METADATA_PATTERNS.sub("", text).strip()
    if len(text) > _MAX_RESULT_CHARS:
        kept = text[:_MAX_RESULT_CHARS]
        dropped = len(text) - _MAX_RESULT_CHARS
        text = f"{kept}\n[... {dropped} chars truncated ...]"
    return text


def _log_user_message(message: UserMessage, logger: _Logger) -> None:
    """Extract and log subagent results from a UserMessage."""
    import json as _json

    content = message.content
    if isinstance(content, str):
        if content.strip():
            logger.subagent_result("subagent", content.strip())
        return

    for block in content:
        if not isinstance(block, ToolResultBlock):
            continue
        raw = block.content
        if raw is None:
            continue
        if isinstance(raw, str):
            text = raw
        elif isinstance(raw, list):
            # list[dict] — each dict typically has {"type": "text", "text": "..."}
            parts: list[str] = []
            for item in raw:
                if isinstance(item, dict):
                    if item.get("type") == "text":
                        parts.append(item.get("text", ""))
                    else:
                        parts.append(_json.dumps(item, default=str))
                else:
                    parts.append(str(item))
            text = "\n".join(parts)
        else:
            text = str(raw)

        if text.strip():
            logger.subagent_result("subagent", text.strip())
        else:
            # Nothing extracted -- log raw so we can see what arrived
            logger.subagent_result("subagent", f"[empty or unrecognised content]\n{_json.dumps({'is_error': block.is_error, 'raw_type': type(raw).__name__, 'raw': str(raw)[:500]}, default=str)}")


def _print_message(message: object, logger: _Logger | None) -> None:
    if isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, ThinkingBlock):
                # Internal reasoning: log only, don't show in terminal
                if logger and block.thinking.strip():
                    logger.thinking(block.thinking.strip())
            elif isinstance(block, ToolUseBlock):
                _print_tool_use(block, logger)
            elif isinstance(block, TextBlock) and block.text.strip():
                console.print()
                console.print("[bold green]DECIDE:[/bold green]")
                console.print(Markdown(block.text.strip()))
                console.print()
                if logger:
                    logger.agent(block.text.strip())
    elif isinstance(message, ResultMessage):
        if message.total_cost_usd is not None:
            console.print(
                f"[dim]session cost: ${message.total_cost_usd:.4f}"
                " (Claude Code usage, covered by your plan)[/dim]"
            )
            if logger:
                logger.cost(message.total_cost_usd)


_SUBAGENT_LABELS = {
    "decomposer": "Decomposing problem",
    "modeler": "Building simulation",
    "narrator": "Explaining results",
}


def _print_tool_use(block: ToolUseBlock, logger: _Logger | None) -> None:
    """Print a status line when the agent invokes a tool."""
    name = block.name
    inp = block.input or {}

    if name == "Task":
        desc = inp.get("description", "")
        subagent = inp.get("subagent_type", "")
        label = _SUBAGENT_LABELS.get(subagent, desc or subagent or "subagent")
        console.print(f"  [dim]agent:[/dim] [magenta]{label}[/magenta]")
        if logger:
            logger.stage(label)
            logger.tool("agent", label)
            # Log everything the orchestrator passed to the subagent
            prompt = inp.get("prompt", "")
            if prompt:
                logger.subagent_prompt(label, prompt)
            else:
                # Log all input fields so we can see what was actually passed
                import json as _json
                logger.subagent_prompt(label, f"[raw input]\n{_json.dumps(inp, indent=2, default=str)}")
    elif name == "Bash":
        cmd = inp.get("command", "")
        display = cmd if len(cmd) <= 80 else cmd[:77] + "..."
        console.print(f"  [dim]running:[/dim] [cyan]{display}[/cyan]")
        if logger:
            logger.tool("running", cmd)  # full command in log
    elif name in ("Write", "Edit"):
        path = inp.get("file_path", inp.get("path", ""))
        console.print(f"  [dim]writing:[/dim] [cyan]{path}[/cyan]")
        if logger:
            logger.tool("writing", path)
    elif name == "Read":
        path = inp.get("file_path", inp.get("path", ""))
        console.print(f"  [dim]reading:[/dim] [cyan]{path}[/cyan]")
        if logger:
            logger.tool("reading", path)
    else:
        console.print(f"  [dim]tool:[/dim] [cyan]{name}[/cyan]")
        if logger:
            logger.tool("tool", name)
