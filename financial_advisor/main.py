"""Interactive CLI for chatting with the financial advisor agent.

Usage:
    python main.py                  # uses DEFAULT_CUSTOMER_ID from .env
    python main.py --customer cust_001
"""

from __future__ import annotations

import asyncio
import os

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.prompt import Prompt

from advisor.agent import FinancialAdvisorAgent

app = typer.Typer(add_completion=False)
console = Console()


async def _run(customer_id: str) -> None:
    agent = FinancialAdvisorAgent(customer_id=customer_id)
    await agent.start()
    console.print(
        f"[bold green]Financial Advisor[/] ready for customer "
        f"[cyan]{customer_id}[/]. Type 'exit' to quit.\n"
    )
    try:
        while True:
            try:
                user = Prompt.ask("[bold cyan]you[/]")
            except (EOFError, KeyboardInterrupt):
                break
            if user.strip().lower() in {"exit", "quit", ":q"}:
                break
            if not user.strip():
                continue
            with console.status("[dim]thinking…[/]"):
                reply = await agent.chat(user)
            console.print("\n[bold magenta]advisor[/]:")
            console.print(Markdown(reply or "(no response)"))
            console.print()
    finally:
        await agent.stop()
        console.print("[dim]session ended.[/]")


@app.command()
def chat(
    customer: str = typer.Option(
        None, "--customer", "-c", help="Customer ID (group_id in Graphiti)."
    ),
) -> None:
    """Start an interactive advisor chat."""
    load_dotenv()
    customer_id = customer or os.getenv("DEFAULT_CUSTOMER_ID", "cust_001")
    asyncio.run(_run(customer_id))


if __name__ == "__main__":
    app()
