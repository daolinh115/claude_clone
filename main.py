import asyncio
from pathlib import Path
import sys
import click

from agent.agent import Agent
from agent.events import AgentStreamEventType
from config.config import Config
from config.loader import load_config
from ui.tui import TUI, get_console

console = get_console()


class CLI:
    def __init__(self, config: Config):
        self.agent: Agent | None = None
        self.config = config
        self.tui = TUI(config, console)

    async def run_single(self, message: str) -> str | None:
        async with Agent(self.config) as agent:
            self.agent = agent
            return await self._process_message(message)

    async def run_interactive(self, message: str) -> str | None:
        self.tui.print_welcome(
            "AI Agent",
            lines=[
                f"model: {self.config.model_name}",
                f"cwd: {self.config.cwd}",
                "command: /help /config /approval /model /exit",
            ],
        )
        async with Agent(self.config) as agent:
            self.agent = agent
            while True:
                try:
                    user_input = console.input("\n[user]>[/user] ").strip()
                    if not user_input:
                        continue
                    await self._process_message(user_input)
                except KeyboardInterrupt:
                    console.print("\n[dim]Use /exit to quit[/dim]")
                except EOFError:
                    break
        console.print("\n[dim]Goodbye![/dim]")

    def tool_kind(self, tool_name: str) -> str | None:
        tool_kind = None
        tool = self.agent.tool_registry.get(tool_name)
        if not tool:
            tool_kind = None
        tool_kind = tool.kind.value
        return tool_kind

    async def _process_message(self, message: str) -> str | None:
        if not self.agent:
            return None
        assistance_streaming = False
        final_response: str | None = None

        async for event in self.agent.run(message):
            if event.type == AgentStreamEventType.TEXT_DELTA:
                content = event.data.get("content", "")
                if not assistance_streaming:
                    self.tui.begin_assistance()
                    assistance_streaming = True
                self.tui._stream_assistance_delta(content)
            elif event.type == AgentStreamEventType.TEXT_COMPLETE:
                final_response = event.data.get("content")
                if assistance_streaming:
                    self.tui.end_assistance()
                    assistance_streaming = False
            elif event.type == AgentStreamEventType.AGENT_ERROR:
                error = event.data.get("error", "Unknown error")
                console.print(f"\n[error]Error: {error}[/error]")

            elif event.type == AgentStreamEventType.TOOL_CALL_START:
                tool_name = event.data.get("name", "unknown")
                tool_kind = self.tool_kind(tool_name)
                self.tui.tool_call_start(
                    event.data.get("call_id", ""),
                    tool_kind,
                    tool_name,
                    event.data.get("arguments", {}),
                )
            elif event.type == AgentStreamEventType.TOOL_CALL_COMPLETE:
                tool_name = event.data.get("name", "unknown")
                tool_kind = self.tool_kind(tool_name)
                self.tui.tool_call_complete(
                    call_id=event.data.get("call_id", ""),
                    tool_kind=tool_kind,
                    name=tool_name,
                    success=event.data.get("success", False),
                    output=event.data.get("output", ""),
                    error=event.data.get("error"),
                    diff=event.data.get("diff"),
                    metadata=event.data.get("metadata"),
                    truncated=event.data.get("truncated", False),
                    exit_code=event.data.get("exit_code"),
                )

        return final_response


@click.command()
@click.argument("prompt", required=False)
@click.option(
    "--cwd",
    "-c",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="Current working directory",
)
def main(
    prompt: str | None,
    cwd: Path | None,
):
    # message = [{"role": "user", "content": prompt}]
    try:
        config = load_config(cwd=cwd)
    except Exception as e:
        console.print(f"[error]Configuration Error: {e}[/error]")

    errors = config.validate()

    if errors:
        for error in errors:
            console.print(f"[error]{error}[/error]")

        sys.exit(1)

    cli = CLI(config)
    if prompt:
        result = asyncio.run(cli.run_single(prompt))
        if result is None:
            sys.exit(1)
    else:
        asyncio.run(cli.run_interactive())


if __name__ == "__main__":
    main()
