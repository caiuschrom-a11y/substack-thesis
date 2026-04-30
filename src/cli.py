"""substack-thesis CLI."""

from __future__ import annotations

import json

import click

from .analyze import analyze
from .transcript import fetch_8k_transcript


@click.group()
def cli() -> None:
    """Investment-thesis newsletter engine."""


@cli.command()
@click.argument("ticker")
def latest(ticker: str) -> None:
    """Pull the latest 8-K and produce a thesis."""
    t = fetch_8k_transcript(ticker)
    if not t:
        click.echo(f"could not fetch transcript for {ticker}")
        return

    th = analyze(ticker=ticker, transcript_text=t.text)
    click.echo(f"# {th.ticker} — {t.fiscal_period} ({t.call_date})")
    click.echo(f"\n{th.one_line_take}\n")
    click.echo("## Bull")
    for p in th.bull_points:
        click.echo(f"- {p}")
    click.echo("\n## Bear")
    for p in th.bear_points:
        click.echo(f"- {p}")
    if th.key_metrics:
        click.echo("\n## Metrics")
        for k, v in th.key_metrics.items():
            click.echo(f"- {k}: {v}")
    click.echo(f"\n_Confidence: {th.confidence}. Source: {t.source_url}_")


if __name__ == "__main__":
    cli()
