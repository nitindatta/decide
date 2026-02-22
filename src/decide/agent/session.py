"""Agent session using claude_code_sdk -- no API key required, uses Claude Code auth."""

from __future__ import annotations

import sys
from pathlib import Path

import anyio
from claude_code_sdk import ClaudeCodeOptions, ClaudeSDKClient, query
from claude_code_sdk.types import (
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
)
from rich.console import Console
from rich.markdown import Markdown
from rich.rule import Rule

from .prompt import SYSTEM_PROMPT

console = Console()


def run_session(goal: str | None = None) -> None:
    """Run an interactive agent session (sync entry point)."""
    anyio.run(_interactive_session, goal)


def explain_results_session(results_path: str) -> None:
    """One-shot session: agent reads results and explains them (sync entry point)."""
    anyio.run(_explain_session, results_path)


# ── Interactive session ────────────────────────────────────────────────────────

MODEL = "claude-sonnet-4-6"


async def _interactive_session(goal: str | None) -> None:
    options = ClaudeCodeOptions(
        model=MODEL,
        system_prompt=SYSTEM_PROMPT,
        cwd=str(Path.cwd()),
        allowed_tools=["Bash", "Write", "Edit", "Read"],
        permission_mode="acceptEdits",
    )

    console.print()
    console.print(Rule("[bold]DECIDE Agent[/bold]"))
    console.print("Type your decision question. Type 'exit' to quit.")
    console.print()

    async with ClaudeSDKClient(options=options) as client:
        # Send initial goal if provided
        if goal:
            console.print(f"[dim]Goal: {goal}[/dim]")
            console.print()
            await client.query(goal)
            await _print_response(client)

        # Interactive loop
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

            await client.query(user_input)
            await _print_response(client)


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

    options = ClaudeCodeOptions(
        model=MODEL,
        system_prompt=SYSTEM_PROMPT,
        cwd=str(Path.cwd()),
        allowed_tools=["Read"],
    )

    try:
        async for message in query(prompt=prompt, options=options):
            _print_message(message)
    except Exception as e:
        if "Unknown message type" not in str(e):
            raise


# ── Message printing ───────────────────────────────────────────────────────────

async def _print_response(client: ClaudeSDKClient) -> None:
    """Receive and print messages until ResultMessage.

    Silently ignores MessageParseError for unknown message types (e.g.
    rate_limit_event) which the SDK does not yet handle.
    """
    try:
        async for message in client.receive_response():
            _print_message(message)
    except Exception as e:
        if "Unknown message type" not in str(e):
            raise


def _print_message(message: object) -> None:
    if isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, ToolUseBlock):
                # Show what the agent is doing while it works
                _print_tool_use(block)
            elif isinstance(block, TextBlock) and block.text.strip():
                console.print()
                console.print("[bold green]DECIDE:[/bold green]")
                console.print(Markdown(block.text.strip()))
                console.print()
    elif isinstance(message, ResultMessage):
        if message.total_cost_usd is not None:
            console.print(f"[dim]session cost: ${message.total_cost_usd:.4f} (Claude Code usage, covered by your plan)[/dim]")


def _print_tool_use(block: ToolUseBlock) -> None:
    """Print a status line when the agent invokes a tool."""
    name = block.name
    inp = block.input or {}

    if name == "Bash":
        cmd = inp.get("command", "")
        # Truncate long commands for display
        display = cmd if len(cmd) <= 80 else cmd[:77] + "..."
        console.print(f"  [dim]running:[/dim] [cyan]{display}[/cyan]")
    elif name in ("Write", "Edit"):
        path = inp.get("file_path", inp.get("path", ""))
        console.print(f"  [dim]writing:[/dim] [cyan]{path}[/cyan]")
    elif name == "Read":
        path = inp.get("file_path", inp.get("path", ""))
        console.print(f"  [dim]reading:[/dim] [cyan]{path}[/cyan]")
    else:
        console.print(f"  [dim]tool:[/dim] [cyan]{name}[/cyan]")
