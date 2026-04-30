# substack-thesis

Investment-thesis newsletter engine. Pulls SEC 8-K earnings filings,
generates structured bull/bear thesis via Claude, publishes to
Substack/Beehiiv.

## Pricing

- **Operator-as-owner** (run it yourself, sell subscriptions): $0
  to start; $29/mo Substack subscription tier
- **DFY operation** (we run it for a fund/family-office): $2,000/mo
- **Sponsorships**: at 5K subscribers, $400-1500/issue ad slots

## Niche picks
| Niche | Tickers covered | Vibe |
|-------|------------------|------|
| Mid-cap industrials | 50-100 | classic value |
| Biotech catalysts | 30-50 | event-driven |
| Bank earnings tracker | 30-40 | Q-by-Q deltas |
| SaaS "Rule of 40" tracker | 40-60 | growth + profit |
| Energy transition | 50 | policy-aware |

## Architecture

```
ticker
   │
   ▼
transcript.py  fetch SEC 8-K via EDGAR
   │
   ▼
analyze.py     Claude → structured bull/bear thesis
   │
   ▼
(your Beehiiv publisher OR newsletter-engine integration)
```

## Run

```powershell
cd C:\openclaw-products\substack-thesis
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .
$env:ANTHROPIC_API_KEY="sk-ant-..."

thesis latest AAPL
thesis latest TSLA
```

## Roadmap
- [ ] Pull full transcripts (paid earningscall.biz API)
- [ ] Track historical theses → grade accuracy quarterly
- [ ] Ticker-list watcher: cron through 50 tickers nightly, pick interesting deltas
- [ ] Substack publishing API (or Beehiiv)
- [ ] Audio version via ElevenLabs (5-min daily podcast)
