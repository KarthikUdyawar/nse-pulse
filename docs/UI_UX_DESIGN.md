# NSE Pulse: UI/UX Design

Status: **Proposed.** No dashboard pages are built yet (`app/dashboard/pages/` is empty). This document sets the direction for Sprint 5 (PRD Slice 5) and should be revised once the first page exists.

## Principles

1. **Research tool, not a trading screen.** No buy/sell colors, no price tickers, no "signal" language (PRD §18.8).
2. **Facts before interpretation.** Show the original announcement title and link before any AI summary. Label AI output as AI output.
3. **Preserve uncertainty.** Show "uncertain" as its own sentiment, never as neutral (PRD FR-06).
4. **Show data freshness.** Every page shows when the data was last collected. Stale data must be visible, not silent.
5. **Degrade visibly.** If Ollama is unavailable, AI fields show "pending" or "unavailable", not an empty box.

## Platform

- Streamlit (PRD §4.1). Single user, local machine (PRD §3).
- Desktop-first. Must remain readable at 1280px width. Mobile is out of scope for the MVP.
- Light theme by default. Respect Streamlit's theme setting; do not hard-code colors that break dark mode.

## Visual language

| Element      | Rule                                                                                              |
| ------------ | ------------------------------------------------------------------------------------------------- |
| Sentiment    | Positive, negative, neutral, uncertain. Use text labels plus an icon. Do not rely on color alone. |
| Color        | Reserve red and green for sentiment only. Never use them for price direction.                     |
| Category     | Text label only. Same category, same label everywhere.                                            |
| Symbols      | NSE symbol in monospace. Company name next to it.                                                 |
| Timestamps   | Show in IST (user timezone is Asia/Kolkata), stored in UTC. Include the zone in the label.        |
| Empty states | Say why it's empty and what to do next.                                                           |

## Shared components (planned)

- **Announcement row:** time, symbol, title (links to original), category, sentiment, source feed.
- **Freshness bar:** last successful fetch per feed, with a warning past 2 polling intervals.
- **AI badge:** "AI summary" or "Rule-based" so the source of each field is clear.
- **Filter bar:** search text, symbol, category, sentiment, date range. Shared state across Explorer and Corporate Actions.

## Pages

Per PRD FR-10. Each page lists its primary question so the layout serves one purpose.

| Page                    | Question it answers                   | Key elements                                                                                   |
| ----------------------- | ------------------------------------- | ---------------------------------------------------------------------------------------------- |
| 1. Market Overview      | What happened today?                  | Counts by sentiment, top companies, latest announcements, latest briefing                      |
| 2. News Explorer        | Find a specific announcement          | Filter bar, paginated list, original link                                                      |
| 3. Company Intelligence | What is the history for this company? | Header (name, symbol, sector), announcements, sentiment and category mix, recent AI summaries  |
| 4. Sector Intelligence  | Where is activity concentrated?       | Count and sentiment by sector, top companies per sector                                        |
| 5. Corporate Actions    | What corporate actions are pending?   | Dividends, splits, bonuses, buybacks, board meetings, results                                  |
| 6. System Monitoring    | Is collection working?                | Feed status, last fetch, duration, counts, failures, pending and failed AI work, Ollama status |

## Accessibility

- Contrast meets WCAG AA for all text.
- Sentiment and category never rely on color alone.
- All charts have a text table alternative.
- Keyboard navigation works through the filter bar and tables (Streamlit defaults; verify).

## Open questions (unverified)

- **Data source:** whether the dashboard reads through the API (`API_BASE_URL`) or directly from SQLite (`DATABASE_URL`). `compose.yaml` sets both. Pick one and document it before building Page 1.
- **Charts:** Plotly (PRD §4) is the stated choice. Confirm no page needs a chart that a table would serve better.
