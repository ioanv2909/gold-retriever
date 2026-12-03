# GoldRetriever

Self-hosted Streamlit portfolio analyzer (Trading 212 API, XTB xlsx import, yfinance/justETF).
Multi-user, any display currency, RO/EN UI. Runs in Docker (service/container `gold-retriever`,
port 8501, uid 1000). Public repo: ioanv2909/gold-retriever, branch main.

## Working rules
- Commit messages in English. No Co-Authored-By or Claude-Session lines. A hook adds the version prefix.
- Show only changed lines/diffs, not whole files, to save tokens.
- The user speaks Romanian; reply in Romanian unless asked otherwise.
- Never read, print or edit `data/` (user data, passwords, API keys, SMTP settings).
- Never paste tokens or secrets in output. Ask the user to set them via UI or env.
- Default dicts must be copied with `copy.deepcopy`, never `dict(...)` (past cross-user leak bug).
- Score values are displayed as `X/100`.
- New UI strings go in `i18n.py` with both RO and EN entries.
- CHANGELOG: never leave an "Unreleased" section (Settings > About shows the file as is). Put the entry under
  `## X.Y.Z — date` for the version the commit will get: last `v*` tag patch + commits since the tag + 1.
- Run tests before committing: `.venv/bin/python -m pytest -q` (515 tests, also run in CI).
- Commit, `git push` and `./tools/deploy.sh` are pre-approved once the tests pass: do them without asking,
  then report the result (version, health check, log errors). Still ask before anything that deletes or
  changes data (`rm`, `data/`, git history rewrites) and before other `docker` commands.

## Deploy
`./tools/deploy.sh` rebuilds and restarts the container and writes `build_info.json`
(version = last `v*` tag patch + commits since the tag; the 0.4 series starts at tag `v0.4.0`, put on the
commit with message `v0.4.0: ...`; a new minor series is started the same way).
The container is hardened (read-only filesystem, no capabilities, pids/memory limits): the app may write only
in `data/` or `/tmp` (tmpfs, 64 MB, also HOME). New code that writes elsewhere fails in production.

## Layout
- `app.py` entry point (language, login, routing); `main_view.py` main page; `history_ui.py` value/profit charts; `cash_ui.py` cash button; `positions_data.py` position columns (no UI); `positions_table_ui.py` positions table; `watchlist_ui.py` Watchlist tab; `navigation.py` open position from table/URL; `updates_ui.py`, `xtb_import_ui.py` Settings > Updates / XTB import; `lang_prefs.py` saved language; `detail_view.py` per-position page; `settings_page.py` settings;
  `core.py` shared logic and `CHART_PERIODS`; `xtb.py`, `xtb_prices.py` XTB import;
  `notify.py`, `notify_ui.py`, `alerts.py` email notifications; `logwatch.py` log watchdog (also keeps the last 5000 log lines in memory); `joblog.py` start/finish log lines for background jobs (`joblog.wrap`; new background jobs should use it); `logstore.py` log on disk (`data/logs/`, one file per day, gzip archive, hourly space check); `log_ui.py` Settings > Log tab (admin); `health.py`, `health_ui.py` status page; `backup_ui.py` Settings > Backup tab (admin: on-demand backup via a request file + root cron, restore steps); `uptime.py` + `tools/uptime_check.py` host watchdog (cron of user ioanv, every 5 min); `events.py`, `events_ui.py` events calendar; `market_hours.py`, `market_hours_ui.py` Markets tab + value chart bands (trading hours of the exchanges with positions, by Yahoo suffix; holidays/half days from `exchange_calendars`); `journal.py`, `journal_ui.py` Journal tab (account operations by type, account and period); `weekly_report.py`, `weekly_report_ui.py` weekly email report (per user, Settings > Notifications > Weekly report; Calendar and Alerts settings are sub-tabs there too); `position_alerts.py`, `position_alerts_ui.py` price/score/concentration alerts; `background.py` refresh loop;
  `auth.py`, `users.py`, `userctx.py` multi-user; `server.py` entry point (`st.App` around `app.py`, started by the Dockerfile); `tsauth.py`, `tsauth_ui.py` sign-in through Tailscale (ASGI middleware, secret path, linked logins); `presence.py`, `presence_ui.py` online users (admin) and forced sign-out; `known_devices.py` new device alert at sign-in; `twofa.py`, `twofa_ui.py` two-step sign-in (TOTP, recovery codes, admin policy; storage in `users.py`); `session_policy.py`, `session_policy_ui.py` session expiry (idle/absolute limits, admin setting, activity registry); `checklist.py` quality/risk scoring; `dividend_score.py` dividend score; `analysts.py`, `analysts_ui.py` analyst data; `peaks.py` peak value + date of the portfolio (value history) and of each position (daily rebuild); `strategies.py`, `strategies_ui.py` strategy lenses (Strategies tab + section on the position page); `signals.py` sentiment/event data (ratings, insiders, news keywords, earnings, SEC EDGAR 8-K, market context); `exposure.py`, `exposure_ui.py` sector/country/currency exposure; `rotation.py`, `factors.py`, `portfolio_lenses_ui.py` sector rotation (RRG) and factor exposure, views of the Exposure tab; `compare.py`, `compare_ui.py` ticker comparison; `symbol_resolver.py` automatic fix of Yahoo symbols with no data (search by base symbol, then ISIN; shared `yahoo_auto_map.json`); `mobile.py` phone version (compact mode); `chart_window.py` longer load + initial window for draggable charts; `privacy.py` hidden amounts; `autorefresh.py` page reload on new data (per-user switch); `upload_guard.py` checks on uploaded files (size, xlsx structure, zip bomb); `eu_sentiment.py` estimated European Fear & Greed (CNN recipe, 6 public inputs for the Euro Stoxx 50, percentile over 252 days; background job every 6 h, shared `data/eu_fear_greed.json`); `market_sentiment.py` CNN Fear & Greed, European Fear & Greed, VIX and VSTOXX gauges on the home page (click opens `?page=fear_greed`, the full daily history chart; CNN graph data from 2020-09 with the GitHub CSV archive as fallback; S&P 500 on a right axis; VSTOXX from the official STOXX daily file and VIX from Yahoo on the 0-100 axis); `fear_episodes.py` extreme-fear episodes (length, day of the market low, the episode in progress) and the three-tranche buying rule test, shown on the Fear & Greed history page with the zone forward-return tables (1/2/3-year horizon); `market_sentiment.render_fear_alerts` home page notice during fear / extreme fear (US/EU, hidden per episode and level with the ui pref `fg_alert_seen_<region>_<level>`); `plan_backtest.py` tests behind the guidance on the Fear & Greed page (monthly investing vs a 20% reserve used in fear; a bonus invested at once vs spread over 3/6/12 months), recomputed from the data; `sentiment_alerts.py` the same notices by email (event `sentiment`, once per episode and level, per-user state `sentiment_alert_state.json`, user switch ui pref `fg_alert_email`); `market_events.py` reasons for big Fear & Greed drops (hand-checked `EVENTS` with sources for CNN/US and `EVENTS_EU` for the European index, add new ones there; unexplained drops found by `detect_drops` get Google News headlines); `notice.py` notice cards (use `notice.card`, never the yellow `st.warning`); `appearance.py` hidden Streamlit top bar, theme (Settings), print (user menu); `i18n.py` strings; `url_tabs.py` tabs bound to `?tab=` (main page and settings); `html_table.py` plain HTML tables with cell tooltips, logos and ?detail= links (st.dataframe has no cell tooltips; used by Strategies, Calendar, Watchlist); `flags.py` country/currency flag images (`assets/flags/`, flagcdn.com PNGs; emoji flags do not render on Windows); `pension_statement.py` pillar III fund statement CSV (BT Pensii export: units, unit value, XIRR); `quick_search.py` quick position search above the tabs (Ctrl+K); `summary_ui.py` Summary section (investments of all portfolios + pillar balances; state pension shown apart); `pension.py`, `pension_ui.py` pension (form in Settings → Pensions `render_pension_settings`, results in the main page Pension tab `render_pension_tab`; per-user `pension.json`: points so far, contribution years, points per year, retirement age, VPR, pillars II/III; projection in today's money, stability points of law 360/2023); `logos.py` position logos (Financial Modeling Prep logo by Yahoo symbol first, chosen by the user; then company website icon via the Yahoo `website` field, ETF issuer site from the `ISSUERS` list; cache `data/logos/`, background download, initials badge fallback).
- Per-user data: `data/users/<name>/`; shared files in `data/`.
- Docs: `docs/` (architecture, data-flow, data-files, backup-and-notifications). `CHANGELOG.md`.
- Backup: `tools/backup-goldretriever.sh` (cron, Synology share), status in `data/backup_status.json`.
- Restore: `RESTORE-CASAOS.local.md` (private, git-ignored: full restore of this server); `tools/nas_copy.py` (cron of ioanv, 04:00)
  copies it to the share as `RESTORE-CASAOS.md` with the code bundle and the git-ignored config. Update it when the setup changes.
- Docs privacy: tracked `*.md` stay generic (placeholders such as `NAS_IP`, `<tailnet>`); anything specific to this network (LAN IPs, NAS paths and users, tailnet name, local domain) goes only in `*.local.md` (git-ignored). `tools/git-hooks/pre-commit` blocks `.md` commits that add such details (personal patterns in `.git/info/private-patterns`, not tracked; bypass only on purpose with `--no-verify`).

## Done (v0.2.6 – v0.2.25, see CHANGELOG.md)
Events calendar with email digest, dividend score, position alerts (price/score/concentration), analyst data,
exposure by sector/country/currency (ETF look-through via Yahoo and justETF), ticker comparison, URL-bound
tabs, log watchdog, admin status page, Yahoo 401 retry, host uptime watchdog (cron).
Later: position logos in the holdings table (v0.4.55).

## Planned work
1. Strategy lenses (stage 1 done in v0.2.26: value, growth, DDM, dividend growth; stage 2 done in v0.2.28:
   sentiment, event-driven, event alerts; stage 3 done in v0.2.29: sector rotation, factor exposure; stage 4 done
   in v0.2.30: trend & momentum lens, per-user investor profile for convergence).
   Decisions taken with the user:
   DDM required return by CAPM (overridable later), SEC EDGAR allowed (User-Agent with the admin email),
   news sentiment by keywords only (no LLM), no combined score: show convergence (N positive / M negative).
2. New broker connector. Waiting for the user: which broker, API or file export, a sample export.
3. Journal: filter the journal to a single holding (requested 2026-11-17), e.g. a holding selector above the
   journal and/or a link from the holding row that opens the journal already filtered.

## Notes for future work
- `tests/main_page_driver.py` runs the whole `app.py` (AppTest) in a temporary folder with symlinked code, its own `data/` and no network; `tests/test_main_page_sources.py` shows how to use it for end-to-end checks of the main page.
- Tests must never write into `data/`: modules that persist state get an autouse fixture in
  `tests/conftest.py` pointing them to `tmp_path` (see `health`).
- `rm` on `data/` is blocked by the Claude Code permission settings even when the user approves; do not
  work around it (no Python `os.remove`), ask the user to run it on the host.
- External HTTP calls need a timeout (the justETF library has none; `exposure._TimeoutSession` adds it).

- Container log to syslog: the git-ignored `docker-compose.override.yml` may set `logging: driver: syslog` (syslog-address, `tag: gold-retriever`); it replaces the json-file driver from `docker-compose.yml`. `docker logs` keeps working (Docker dual logging); the full daily log is still `data/logs/`.
