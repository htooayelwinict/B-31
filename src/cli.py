#!/usr/bin/env python3
"""Interactive CLI for ContractorAgent with verbose output.

Ported from Froq's ``DockerAgent`` CLI pattern — provides:
- Cyber-themed Rich terminal with animated banner
- ``VerboseCallbackHandler`` with loop detection & trajectory tracking
- Styled tool-call panels with timing, JSON colouring, error tracking
- Interactive shell: help / tools / skills / history / verbose / thinking
- Single-query mode (``deepagent -q "…"``)
"""

import sys
import os
import json
import re
import signal
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich.text import Text
from rich.theme import Theme
from rich.prompt import Prompt
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.align import Align
from rich.rule import Rule
from rich import box

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage

from src.agents.contractor_agent import ContractorAgent


# ═══════════════════════════════════════════════════════════════════════
# Theme — cyber-styled colour palette  (adapted from Froq's FROQ_THEME)
# ═══════════════════════════════════════════════════════════════════════

B31_THEME = Theme({
    # Primary
    "text": "white",
    "text.dim": "grey70",
    "text.muted": "grey50",

    # Accent — blue/cyan for DeepAgent identity
    "primary": "dodger_blue2",
    "secondary": "bright_cyan",
    "tertiary": "dark_cyan",

    # Status
    "status.success": "bright_green",
    "status.error": "red",
    "status.warning": "yellow",
    "status.info": "cyan",

    # UI chrome
    "border": "grey37",
    "border.active": "dodger_blue2",
    "panel.title": "bold bright_cyan",

    # Tool display
    "tool.name": "bold bright_cyan",
    "tool.number": "dark_cyan",
    "tool.key": "cyan",
    "tool.value": "white",
    "tool.bracket": "grey50",
    "tool.result": "bright_green",
    "tool.time": "grey50",
    "tool.time.slow": "yellow",
    "tool.time.very_slow": "red",

    # Agent / User
    "user": "bold white",
    "assistant": "bright_green",

    # Thinking
    "thinking": "cyan italic",
    "spinner": "bright_cyan",

    # Compat
    "info": "cyan",
    "warning": "yellow",
    "error": "red bold",
    "success": "bright_green",
    "command": "bold bright_cyan",
    "description": "grey70",
    "dim_text": "grey50",
})

console = Console(theme=B31_THEME, force_terminal=True)


# ═══════════════════════════════════════════════════════════════════════
# Loop Detection
# ═══════════════════════════════════════════════════════════════════════

MAX_DUPLICATE_TOOL_CALLS = 3   # Same exact call repeated
MAX_TOOL_ERRORS = 5            # Same tool failing repeatedly


class ToolCallLoopError(Exception):
    """Raised when a tool-call loop is detected."""


# ═══════════════════════════════════════════════════════════════════════
# VerboseCallbackHandler  (ported from Froq)
# ═══════════════════════════════════════════════════════════════════════

class VerboseCallbackHandler(BaseCallbackHandler):
    """LangChain callback that renders tool calls in styled Rich panels
    and detects runaway loops.
    """

    def __init__(self, console: Console, show_thinking: bool = True):
        self.console = console
        self.show_thinking = show_thinking
        self.current_tool: str | None = None
        self.tool_start_time: datetime | None = None

        # Loop detection
        self.tool_call_history: list[str] = []
        self.total_tool_calls = 0
        self.loop_detected = False
        self.loop_error_message = ""

        # Trajectory
        self.trajectory: list[dict] = []

        # Error tracking (semantic loop)
        self.tool_error_counts: dict[str, int] = {}

    def reset(self):
        """Reset state for a new query."""
        self.tool_call_history.clear()
        self.total_tool_calls = 0
        self.loop_detected = False
        self.loop_error_message = ""
        self.trajectory.clear()
        self.tool_error_counts.clear()

    # ── LLM events ──────────────────────────────────────────────────

    def on_llm_start(self, serialized: dict, prompts: list[str], **kw) -> None:
        if self.show_thinking:
            t = Text()
            t.append("  ⠿ ", style="bright_cyan")
            t.append("Thinking", style="cyan italic")
            t.append("...", style="dark_cyan")
            self._thinking = self.console.status(t, spinner="dots", spinner_style="bright_cyan")
            self._thinking.start()

    def on_llm_end(self, response, **kw) -> None:
        if hasattr(self, "_thinking") and self._thinking:
            self._thinking.stop()
            self._thinking = None

    # ── Tool events ─────────────────────────────────────────────────

    def on_tool_start(self, serialized: dict, input_str: str, **kw) -> None:
        tool_name = serialized.get("name", "unknown")
        self.current_tool = tool_name
        self.tool_start_time = datetime.now()
        self.total_tool_calls += 1

        sig = f"{tool_name}:{input_str}"
        recent = self.tool_call_history[-10:]
        dup = recent.count(sig)

        if dup >= MAX_DUPLICATE_TOOL_CALLS:
            self.console.print(
                f"\n[error]⚠️  Loop detected: {tool_name} called {dup + 1}× "
                f"with identical args[/error]"
            )
            self.loop_detected = True
            self.loop_error_message = (
                f"Tool {tool_name} called too many times with identical arguments"
            )
            return

        self.tool_call_history.append(sig)
        self.trajectory.append({"tool": tool_name, "args": input_str, "result": None})

        # Parse args for display
        try:
            args = json.loads(input_str) if isinstance(input_str, str) else input_str
            args_display = json.dumps(args, indent=2)
        except (json.JSONDecodeError, TypeError):
            args_display = str(input_str)

        header = Text()
        header.append("⚡ ", style="bright_cyan")
        header.append(tool_name, style="bold bright_cyan")
        header.append(f"  #{self.total_tool_calls}", style="dark_cyan")

        self.console.print()
        self.console.print(Panel(
            self._style_json(args_display),
            title=header,
            title_align="left",
            border_style="dark_cyan",
            box=box.ROUNDED,
            padding=(0, 1),
        ))

    def on_tool_end(self, output: str, **kw) -> None:
        elapsed = ""
        elapsed_style = "dark_cyan"
        if self.tool_start_time:
            secs = (datetime.now() - self.tool_start_time).total_seconds()
            elapsed = f" ({secs:.1f}s)"
            if secs > 2:
                elapsed_style = "yellow"
            if secs > 5:
                elapsed_style = "red"

        output_str = str(output)

        result_text = Text()
        result_text.append("  → ", style="bright_green")
        result_text.append("Result", style="bright_green")
        result_text.append(elapsed, style=elapsed_style)
        result_text.append(": ", style="grey50")
        result_text.append(output_str, style="white")
        self.console.print(result_text)

        if self.trajectory:
            self.trajectory[-1]["result"] = output_str

        # Semantic loop detection
        tool_name = self.current_tool or "unknown"
        err_pat = re.search(r'"error"\s*:\s*"([^"]+)"', output_str.lower())
        is_error = err_pat is not None and len(err_pat.group(1)) > 0

        if is_error:
            cnt = self.tool_error_counts.get(tool_name, 0) + 1
            self.tool_error_counts[tool_name] = cnt
            if cnt >= MAX_TOOL_ERRORS:
                self.console.print(
                    f"\n[error]⚠️  Semantic loop: {tool_name} failed {cnt}×[/error]"
                )
                self.loop_detected = True
                self.loop_error_message = (
                    f"Tool {tool_name} failed {cnt} times — likely stuck"
                )
        else:
            self.tool_error_counts.pop(tool_name, None)

        self.current_tool = None
        self.tool_start_time = None

    def on_tool_error(self, error: BaseException, **kw) -> None:
        self.console.print(f"[error]   ↳ Error: {error}[/error]")
        self.current_tool = None
        self.tool_start_time = None

    # ── Helpers ──────────────────────────────────────────────────────

    def _style_json(self, json_str: str) -> Text:
        """Colour-code JSON: cyan keys, white values."""
        styled = Text()
        for line in json_str.split("\n"):
            m = re.match(r'^(\s*)"([^"]+)"(:\s*)(.*)', line)
            if m:
                indent, key, colon, value = m.groups()
                styled.append(indent)
                styled.append('"', style="grey50")
                styled.append(key, style="cyan")
                styled.append('"', style="grey50")
                styled.append(colon, style="grey50")
                v = value.strip()
                if v.startswith('"'):
                    styled.append(v, style="white")
                elif v in ("true", "false", "null"):
                    styled.append(v, style="bright_cyan")
                elif v.replace(".", "").replace("-", "").isdigit():
                    styled.append(v, style="bright_green")
                else:
                    styled.append(v, style="white")
                styled.append("\n")
            elif line.strip() in ("{", "}", "[", "]", "{,", "},", "[,", "],"):
                styled.append(line, style="grey50")
                styled.append("\n")
            else:
                styled.append(line, style="white")
                styled.append("\n")
        return styled


# ═══════════════════════════════════════════════════════════════════════
# Banner
# ═══════════════════════════════════════════════════════════════════════

def print_banner():
    """Animated ASCII-art banner (Froq-style)."""
    logo = [
        r"  ██████╗ ██████╗  ██╗",
        r"  ██╔══██╗╚════██╗███║",
        r"  ██████╔╝ █████╔╝╚██║",
        r"  ██╔══██╗ ╚═══██╗ ██║",
        r"  ██████╔╝██████╔╝ ██║",
        r"  ╚═════╝ ╚═════╝  ╚═╝",
    ]
    gradient = [
        "grey50", "dodger_blue2", "bright_cyan",
        "dodger_blue2", "grey50", "grey37",
    ]

    console.print()
    for i, line in enumerate(logo):
        console.print(Align.center(Text(line, style=gradient[i % len(gradient)])))
        time.sleep(0.02)

    console.print()

    subtitle = Text()
    subtitle.append("🛠  ", style="bright_green")
    subtitle.append("ContractorAgent", style="bold bright_cyan")
    subtitle.append(" — ", style="dark_cyan")
    subtitle.append("AI-Powered Development", style="cyan italic")
    console.print(Align.center(subtitle))
    console.print()

    # Status bar
    items = [
        ("●", "Connected", "bright_green"),
        ("●", "AI Ready", "bright_cyan"),
        ("●", "Workspace Active", "cyan"),
    ]
    parts: list[Text] = []
    for icon, label, sty in items:
        t = Text()
        t.append(f"{icon} ", style=sty)
        t.append(label, style="white")
        t.append("  ", style="")
        parts.append(t)

    console.print(Panel(
        Align.center(Text.assemble(*parts)),
        border_style="dark_cyan",
        box=box.ROUNDED,
        padding=(0, 2),
    ))

    tips = Text()
    tips.append("Commands: ", style="dark_cyan")
    tips.append("help", style="bright_cyan underline")
    tips.append(" • ", style="dark_cyan")
    tips.append("exit", style="bright_cyan underline")
    tips.append(" • ", style="dark_cyan")
    tips.append("↑↓", style="cyan")
    tips.append(" history", style="dark_cyan")
    console.print(Align.center(tips))
    console.print()
    console.print(Rule(style="dark_cyan"))


# ═══════════════════════════════════════════════════════════════════════
# Shell helpers
# ═══════════════════════════════════════════════════════════════════════

def print_help():
    """Command reference panel."""
    console.print()
    header = Text("Command Reference", style="bold white")
    console.print(Panel(Align.center(header), border_style="grey37", box=box.ROUNDED))

    table = Table(
        show_header=True, header_style="bold white",
        border_style="grey37", box=box.ROUNDED,
        padding=(0, 1), expand=True,
    )
    table.add_column("Command", style="white", no_wrap=True)
    table.add_column("Description", style="grey70")

    for cmd, desc in [
        ("help", "Show this help message"),
        ("exit / quit / q", "Exit the shell"),
        ("clear", "Clear the screen"),
        ("verbose on/off", "Toggle verbose output"),
        ("thinking on/off", "Toggle thinking display"),
        ("tools", "List available tools"),
        ("skills", "Show loaded skills"),
        ("history", "Show conversation history"),
        ("status", "Show workspace status"),
        ("<any text>", "Send a message to ContractorAgent"),
    ]:
        table.add_row(f"  {cmd}", desc)
    console.print(table)

    # Examples
    examples = Text()
    for ex in [
        "List all files in the workspace",
        "Create a Python hello-world script",
        "Run my test suite",
        "Show git diff",
        "Analyse code quality",
    ]:
        examples.append("\n  • ", style="grey50")
        examples.append(ex, style="grey70 italic")

    console.print(Panel(
        examples,
        title="[grey70]Examples[/grey70]",
        title_align="left",
        border_style="grey37",
        box=box.ROUNDED,
        padding=(0, 1),
    ))
    console.print()


def print_tools(agent: ContractorAgent):
    """Available tools panel."""
    console.print()
    header = Text("Available Tools", style="bold white")
    console.print(Panel(Align.center(header), border_style="grey37", box=box.ROUNDED))

    table = Table(
        show_header=True, header_style="bold white",
        border_style="grey37", box=box.ROUNDED,
        padding=(0, 1), expand=True,
    )
    table.add_column("#", style="grey50", width=4, justify="right")
    table.add_column("Tool", style="white")
    table.add_column("Description", style="grey70")

    for i, tool in enumerate(agent.tools, 1):
        name = tool.__name__ if hasattr(tool, "__name__") else str(tool)
        doc = (getattr(tool, "__doc__", "") or "").split("\n")[0][:60]
        table.add_row(str(i), f"  {name}", doc)
    console.print(table)
    console.print()


def print_skills(agent: ContractorAgent):
    """Loaded skills panel."""
    console.print()
    if not agent._skill_files:
        console.print(Panel(
            Align.center(Text("No skills loaded", style="grey50 italic")),
            border_style="grey37", box=box.ROUNDED,
        ))
        return

    header = Text("Loaded Skills", style="bold white")
    console.print(Panel(Align.center(header), border_style="grey37", box=box.ROUNDED))

    table = Table(
        show_header=True, header_style="bold white",
        border_style="grey37", box=box.ROUNDED,
        padding=(0, 1), expand=True,
    )
    table.add_column("Path", style="white")
    table.add_column("Lines", style="grey70", justify="center")

    for path, data in agent._skill_files.items():
        lines = len(data.get("content", []))
        table.add_row(f"  {path}", str(lines))
    console.print(table)
    console.print()


def print_status():
    """Workspace status panel."""
    from src.tools.filesystem import list_dir, WORKSPACE_ROOT
    from src.tools.git import git_status

    console.print()
    files = list_dir()
    git = git_status()
    console.print(Panel(
        f"[bold]Workspace:[/bold] {WORKSPACE_ROOT}\n"
        f"[bold]Files:[/bold] {files or '(empty)'}\n"
        f"[bold]Git:[/bold] {git}",
        title="[bold white]Status[/bold white]",
        border_style="grey37", box=box.ROUNDED,
    ))
    console.print()


# ═══════════════════════════════════════════════════════════════════════
# Agent invocation helpers
# ═══════════════════════════════════════════════════════════════════════

def invoke_with_verbose(
    agent: ContractorAgent,
    message: str,
    callback: VerboseCallbackHandler,
    thread_id: str,
    max_retries: int = 1,
) -> str:
    """Invoke agent using streaming so the callback can detect loops."""
    current_message = message
    retry_count = 0

    while retry_count <= max_retries:
        callback.reset()

        config = {
            "configurable": {"thread_id": thread_id},
            "callbacks": [callback],
        }
        input_data: dict[str, Any] = {
            "messages": [{"role": "user", "content": current_message}],
        }
        if agent._skill_files:
            input_data["files"] = agent._skill_files

        console.print()
        try:
            last_ai: str | None = None
            for event in agent.agent.stream(input_data, config=config):
                if callback.loop_detected:
                    raise ToolCallLoopError(callback.loop_error_message)

                if "model" in event:
                    md = event["model"]
                    if isinstance(md, dict) and "messages" in md:
                        for msg in md["messages"]:
                            if isinstance(msg, AIMessage) and msg.content:
                                last_ai = msg.content

            if last_ai:
                console.print("[assistant]ContractorAgent:[/assistant]")
                console.print(Markdown(last_ai))
                return last_ai
            return "[No response]"

        except ToolCallLoopError:
            if retry_count < max_retries:
                summary = _build_trajectory_summary(callback.trajectory)
                reflection = (
                    f"LOOP DETECTED — REFLECTION REQUIRED\n\n"
                    f"## Previous Trajectory\n{summary}\n\n"
                    f"## Original Task\n{message}\n\n"
                    f"Try a DIFFERENT approach. Use write_todos to plan first."
                )
                console.print(
                    f"\n[info]🔄 Retrying with reflection "
                    f"(attempt {retry_count + 1}/{max_retries})…[/info]"
                )
                current_message = reflection
                retry_count += 1
            else:
                console.print(
                    "[error]Loop persisted after retries. "
                    "Simplify your query or break it into smaller tasks.[/error]"
                )
                return "[Loop detected after retries]"

        except KeyboardInterrupt:
            console.print("\n[warning]Interrupted[/warning]")
            return "[Interrupted by user]"
        except Exception as e:
            console.print(f"[error]Error: {e}[/error]")
            return f"[Error: {e}]"

    return "[Max retries exceeded]"


def _build_trajectory_summary(trajectory: list[dict]) -> str:
    lines: list[str] = []
    for i, step in enumerate(trajectory[:15], 1):
        tool = step.get("tool", "unknown")
        args = step.get("args", "{}")
        result = step.get("result", "")
        if len(args) > 100:
            args = args[:100] + "…"
        if result and len(result) > 150:
            result = result[:150] + "…"
        lines.append(f"{i}. **{tool}**({args})")
        if result:
            lines.append(f"   → {result}")
    if len(trajectory) > 15:
        lines.append(f"… and {len(trajectory) - 15} more calls")
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════
# Interactive Shell
# ═══════════════════════════════════════════════════════════════════════

def interactive_shell():
    """Run the full interactive REPL."""
    print_banner()
    console.print()

    # ── Initialise agent ──
    with Progress(
        SpinnerColumn("dots", style="dodger_blue2"),
        TextColumn("[grey70]Initialising ContractorAgent…[/grey70]"),
        BarColumn(style="grey37", complete_style="dodger_blue2"),
        console=console, transient=True,
    ) as prog:
        task = prog.add_task("init", total=100)
        try:
            prog.update(task, advance=30)
            agent = ContractorAgent()
            prog.update(task, advance=70)
        except Exception as e:
            prog.stop()
            console.print(Panel(
                Text(f"Failed to initialise: {e}", style="red"),
                border_style="red", box=box.ROUNDED,
            ))
            sys.exit(1)

    status = Text()
    status.append("  ✓ ", style="green")
    status.append("Agent ready ", style="white")
    status.append(f"({len(agent.tools)} tools)", style="grey50")
    if agent._skill_files:
        status.append(f"  •  {len(agent._skill_files)} skills", style="grey50")
    console.print(status)
    console.print()

    # ── State ──
    verbose = True
    show_thinking = True
    thread_id = f"cli-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    history: list[tuple[str, str]] = []
    callback = VerboseCallbackHandler(console, show_thinking=show_thinking)

    def _sigint(sig, frame):
        console.print("\n[info]Use 'exit' to quit[/info]")
    signal.signal(signal.SIGINT, _sigint)

    # ── Main loop ──
    while True:
        try:
            console.print()
            prompt = Text()
            prompt.append("b31", style="white")
            prompt.append(" › ", style="dodger_blue2")
            user_input = Prompt.ask(prompt).strip()

            if not user_input:
                continue

            cmd = user_input.lower()

            # ── Commands ──
            if cmd in ("exit", "quit", "q"):
                console.print(Panel(
                    Text("\n  Goodbye!\n", style="grey70"),
                    border_style="grey37", box=box.ROUNDED,
                ))
                break

            if cmd == "help":
                print_help(); continue
            if cmd == "clear":
                console.clear(); print_banner(); continue
            if cmd == "tools":
                print_tools(agent); continue
            if cmd == "skills":
                print_skills(agent); continue
            if cmd == "status":
                print_status(); continue

            if cmd == "history":
                console.print()
                if not history:
                    console.print(Panel(
                        Align.center(Text("No history yet", style="grey50 italic")),
                        border_style="grey37", box=box.ROUNDED,
                    ))
                else:
                    console.print(Panel(
                        Align.center(Text("Conversation History", style="bold white")),
                        border_style="grey37", box=box.ROUNDED,
                    ))
                    for i, (q, a) in enumerate(history, 1):
                        u = Text()
                        u.append(f"  {i}. ", style="grey50")
                        u.append("You: ", style="white")
                        u.append(q, style="grey70")
                        console.print(u)
                        preview = a[:100] + "…" if len(a) > 100 else a
                        at = Text()
                        at.append("     Agent: ", style="grey70")
                        at.append(preview, style="grey50 italic")
                        console.print(at)
                        console.print()
                continue

            if cmd == "verbose on":
                verbose = True
                console.print("  [green]✓ Verbose mode enabled[/green]")
                continue
            if cmd == "verbose off":
                verbose = False
                console.print("  [grey70]Verbose mode disabled[/grey70]")
                continue
            if cmd == "thinking on":
                show_thinking = True; callback.show_thinking = True
                console.print("  [green]✓ Thinking display enabled[/green]")
                continue
            if cmd == "thinking off":
                show_thinking = False; callback.show_thinking = False
                console.print("  [grey70]Thinking display disabled[/grey70]")
                continue

            # ── Send to agent ──
            console.print(Panel(
                Text(user_input, style="white"),
                title="[bold white]You[/bold white]",
                title_align="left",
                border_style="grey37", box=box.ROUNDED,
                padding=(0, 1),
            ))

            if verbose:
                response = invoke_with_verbose(agent, user_input, callback, thread_id)
            else:
                response = agent.invoke(user_input, thread_id=thread_id)
                console.print(Panel(
                    Markdown(response),
                    title="[bold white]ContractorAgent[/bold white]",
                    title_align="left",
                    border_style="dodger_blue2", box=box.ROUNDED,
                    padding=(0, 1),
                ))

            history.append((user_input, response))

        except EOFError:
            console.print(Panel(
                Text("\n  Goodbye!\n", style="grey70"),
                border_style="grey37", box=box.ROUNDED,
            ))
            break
        except KeyboardInterrupt:
            continue
        except Exception as e:
            console.print(f"[error]Error: {e}[/error]")


# ═══════════════════════════════════════════════════════════════════════
# Entry-point
# ═══════════════════════════════════════════════════════════════════════

def main():
    """Main entry-point — mirrors Froq's ``main()``."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Interactive CLI for ContractorAgent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  deepagent                        Start interactive shell
  deepagent --no-verbose           Start without verbose output
  deepagent -q "list workspace"    Run single query and exit
        """,
    )
    parser.add_argument("-q", "--query", type=str, help="Run a single query and exit")
    parser.add_argument("--no-verbose", action="store_true", help="Disable verbose output")
    parser.add_argument("--no-thinking", action="store_true", help="Hide thinking display")
    parser.add_argument("-v", "--version", action="store_true", help="Show version")
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    os.chdir(project_root)

    if args.version:
        console.print("deepagent-contractor v0.1.0")
        sys.exit(0)

    if args.query:
        try:
            agent = ContractorAgent()
            callback = VerboseCallbackHandler(console, show_thinking=not args.no_thinking)
            console.print(f"[user]Query:[/user] {args.query}")
            if args.no_verbose:
                response = agent.invoke(args.query)
                console.print(Markdown(response))
            else:
                invoke_with_verbose(agent, args.query, callback, "cli-single")
        except Exception as e:
            console.print(f"[error]Error: {e}[/error]")
            sys.exit(1)
    else:
        interactive_shell()


if __name__ == "__main__":
    main()
