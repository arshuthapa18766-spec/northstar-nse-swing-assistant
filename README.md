# Northstar — NSE Swing Assistant

A public, static market dashboard with a read-only NSE data snapshot. It does not place orders.

## Data source

The site reads NSE India’s public CM Market MCP service. The source provides delayed market data (about 1–3 minutes) and can be stale outside market hours. GitHub Actions refreshes the cached JSON snapshot approximately every five minutes during NSE market hours. Scheduled GitHub Actions can be delayed, and the site polls the published snapshot once per minute.

NSE states that its MCP data is for informational and educational use, not for real-time trading, investment advice, or commercial products. The dashboard is not investment advice and must not be used as a trading feed.

## Deployment

GitHub Pages serves this repository’s `main` branch from the root. The `Refresh NSE public snapshot` workflow writes the public `live.json` file to the `market-data` branch. No API key or broker credential is needed. GitHub Actions standard runners are free for public repositories.

The workflow must be enabled in the repository’s Actions tab. Scheduled workflows run only while GitHub keeps the public-repository schedule active; GitHub may disable scheduled workflows after 60 days without repository activity.
