# NSE Pulse: User Flows

Describes how the single local user moves through the product. Flows reference PRD requirements. Steps marked **planned** are not built yet.

## Who

One researcher or retail investor, running the app on their own machine (PRD §3).

## Flow 1: First run

```mermaid
flowchart TD
    A[Clone repo, make install] --> B[cp .env.example .env]
    B --> C[make seed]
    C --> D{Ollama running?}
    D -->|yes| E[Start all four processes]
    D -->|no| E
    E --> F[Open dashboard :8501]
    F --> G[Overview shows data within one poll interval]
```

Steps:

1. Install dependencies and seed companies and default feeds.
2. Start the API, RSS worker, and dashboard. Start the AI worker only if Ollama is running.
3. Wait one poll interval (default 15 min) for the first announcements.
4. Without Ollama, the overview still shows announcements, with AI fields marked unavailable.

**Gap:** every default feed ships disabled, and the URLs are placeholders until verified (see ROADMAP, D-036). A first run shows no data until a feed is enabled.

## Flow 2: Daily check (Market Overview)

```mermaid
flowchart LR
    A[Open Overview] --> B[Check freshness bar]
    B -->|stale| C[Go to System Monitoring]
    B -->|fresh| D[Read today's counts]
    D --> E[Scan latest announcements]
    E --> F[Open an announcement]
    E --> G[Read the daily briefing]
```

## Flow 3: Find an announcement (News Explorer)

```mermaid
flowchart TD
    A[Open Explorer] --> B{Known company?}
    B -->|yes| C[Filter by symbol]
    B -->|no| D[Search title text]
    C --> E[Narrow by category, sentiment, date]
    D --> E
    E --> F[Open original link]
```

## Flow 4: Research a company

1. Search or pick the company (Company Intelligence).
2. Review announcement history and the sentiment and category mix.
3. Read recent AI summaries. Check the AI badge; rule-based fields are labeled.
4. Open original announcements to verify before drawing conclusions.

## Flow 5: Track a sector

1. Open Sector Intelligence.
2. Compare counts and sentiment across sectors.
3. Drill into a sector's top companies, then Flow 4.

## Flow 6: Corporate actions

1. Open Corporate Actions.
2. Filter by type (dividend, split, bonus, buyback, board meeting, results).
3. Open each announcement for the official details.

## Flow 7: Diagnose missing data (System Monitoring)

```mermaid
flowchart TD
    A[Data looks stale or missing] --> B[Open System Monitoring]
    B --> C{Feed status}
    C -->|error| D[Check last_status and error message]
    C -->|ok but no new items| E[Feed may be quiet; check last successful fetch]
    C -->|ok| F{AI pending or failed high?}
    F -->|yes| G[Check Ollama availability]
    F -->|no| H[Check dashboard data source]
```

Manual retry of a feed (**planned**: `POST /feeds/{id}/fetch`) is the fix for a single failed feed.

## Flow 8: Read the daily briefing

1. Open Market Overview and read the latest briefing.
2. Check the model name and generation date shown with it (**planned** label).
3. Use the key developments to decide which announcements to open.

## Out of flow (by design)

- No alerts, email, Telegram, or WhatsApp (PRD §2.2).
- No login or multiple users (PRD §2.2).
- No trading actions of any kind.

## Open flow questions

- **Briefing timing:** the AI worker generates the briefing only when no articles are pending (`ai_worker.py`). Users may expect a fixed time. Decide before Sprint 6.
- **Feed errors:** no UI yet shows which feed failed and why. Needed by Flow 7.
