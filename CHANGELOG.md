## 0.4.121 — 2026-12-08

- The simulation chart uses calendar years and labels the exact years when contributions stop, withdrawals begin, and the projection ends. Hovering shows each visible scenario's remaining balance and the contributed amount for the selected year.

## 0.4.120 — 2026-12-08

- The retirement withdrawal mode is saved per user and display currency. Choose a fixed amount or calculate the withdrawal that leaves zero or inflation-adjusted contributions at the end of the realistic scenario. Calculated modes show the monthly amount and annual percentage and compare all scenarios using the same withdrawal.

## 0.4.119 — 2026-12-08

- Retirement projections now link an editable monthly withdrawal amount and annual percentage using the realistic scenario's opening retirement balance. Both fields are saved per user and display currency. Existing annual amounts carry over as their monthly equivalent, and the projection applies twelve monthly amounts at the start of each retirement year.

## 0.4.118 — 2026-12-08

- The annual retirement withdrawal field shows the amount calculated at the automatic 4% rate or the rate implied by an entered amount. Both use the opening retirement balance in the realistic scenario. An entered rate above 6% shows a reminder that funds may run out sooner.

## 0.4.117 — 2026-12-08

- The projection chart uses the full timeline through the final retirement year, with a single balance at the start of withdrawals. A dotted Contributed line shows total deposits, including the starting amount and optional inflation indexing, and stays flat after contributions end. Its visibility is enabled by default and saved per user.

## 0.4.116 — 2026-12-08

- Projection charts show yearly balances through retirement, including the year a scenario runs out of money. Each scenario has its own visibility checkbox, saved per user. The comparison table keeps all calculated scenarios.

## 0.4.115 — 2026-12-08

- Projection can include retirement withdrawals after the waiting period, with an editable annual amount, duration, and optional inflation indexing. The chart marks when withdrawals begin, and each scenario shows its final balance and the year funds run out, if applicable. An automatic first withdrawal uses 4% of the realistic scenario's opening retirement balance.
- Annual returns can be displayed as lines or grouped horizontal bars with the same four independent series controls. The chart type is saved per user.

## 0.4.114 — 2026-12-08

- Added Projection to the user menu and annual returns section. Start with the current portfolio value or a custom amount, compare editable returns during and after monthly contributions, and see nominal and inflation-adjusted results. Projection inputs are saved per user and display currency when submitted.
- The annual returns chart is now a line chart with four independently toggleable series (your TWR, your XIRR, S&P 500, FTSE All-World), enabled by default, with a 0% reference line and year/return tooltips.

## 0.4.113 — 2026-12-08

- The annual returns table below the history chart shows time-weighted and money-weighted (XIRR) returns, net contributions, and opening and closing values for the selected portfolios in the display currency. The table includes column tooltips. A grouped bar chart compares TWR, XIRR, S&P 500 and FTSE All-World (VWCE.DE) per year. Years with insufficient portfolio data are skipped.

## 0.4.112 — 2026-12-04

- Fear & Greed notices and emails now say the date of the value they quote ("40 on 03.12.2026"), so an old reading cannot pass for today's.
- When a market comes back from extreme fear but is still in fear, the notice says when extreme fear ended, the index low and how far the index has risen since; users who got the extreme fear email get one "out of extreme fear" email per episode.
- When a market leaves fear (back above 45), the home page shows an "out of fear" notice for 5 trading days (episode dates, length and index low; "Seen" hides it), and users who got the fear email get an "out of fear" email. A market whose data cannot be loaded keeps its state instead of counting as out of fear.

## 0.4.111 — 2026-12-03

- The container log can go to a network syslog server instead of the local json-file: set `logging: driver: syslog` (with `syslog-address` and `tag: gold-retriever`) in the git-ignored `docker-compose.override.yml`, so errors (failed jobs, tracebacks, API and network errors) show up next to the other devices' logs. `docker logs` still works through the local Docker cache; the full daily log stays in data/logs/. Documented in CLAUDE.md.

## 0.4.110 — 2026-12-03

- Dividends refresh: a network error (DNS, connection, timeout) on one position is retried twice (after 5 and 15 seconds) instead of failing at once, and a position that still fails keeps its dividends from the previous run instead of dropping out of the data. One short network glitch among dozens of requests used to mark the whole run as failed and, after three runs, send the "refresh failed" email.

## 0.4.109 — 2026-12-03

- Fear & Greed guidance rewritten after testing the whole plan as a strategy (`plan_backtest.py`): keeping a 20% reserve for fear came out slightly worse than plain monthly investing (about −0.3% over 2020–2026 for the US and Europe), so the page now recommends investing monthly in full, investing extra money (a bonus) at once (it beat spreading over 3–12 months in ~60–75% of cases), splitting extra money only in extreme fear for protection, and never selling in fear. Both tests are shown on the page and recomputed from the data. The home page notices and emails no longer mention a reserve.

## 0.4.108 — 2026-12-03

- Fear & Greed history: a "Proposed buying plan" section: keep investing monthly, set aside a reserve (e.g. 20% of the monthly amount) and use it in four 25% steps (first day of fear; first day of extreme fear; day 6 of extreme fear; day 16 or the exit from extreme fear), invest an unused reserve after 12 months, never sell in fear; each step with the reason from the analyses, plus where the US and European markets are in the plan right now. The home page notices and emails quote the same steps and percentages.

## 0.4.107 — 2026-12-03

- Fear & Greed notices and emails: "is in fear" instead of "has entered fear", since a notice can come many days into an episode (for example the first check after the update).

## 0.4.106 — 2026-12-03

- Fear & Greed notices also for entering fear (below 45), not only extreme fear: the fear notice gives the history of fear episodes (frequency, length, timing of the low, how close the first day was to it) without the tranche advice, which did not help in fear episodes.
- New email notification "Fear & Greed" (`sentiment_alerts.py`, event `sentiment`): one email when the US or European market enters fear and another if it reaches extreme fear, once per episode, to each user's own address; checked hourly by the scheduler. Each user can turn it off on the Fear & Greed history page; the admin can turn the event off in Settings > Notifications.

## 0.4.105 — 2026-12-03

- Fear & Greed history: the "What followed each zone" tables get a 1 / 2 / 3 year horizon selector.
- Home page: when the US (CNN) or European Fear & Greed index is in extreme fear (below 25), a notice says how many days the episode has lasted, what history shows about the timing of the low and the rebound, whether VIX / VSTOXX confirms it (above 30) and the next step of the three-tranche rule, with a link to the analysis. "Seen" hides it until the next episode.

## 0.4.104 — 2026-12-03

- Fear & Greed history: an "Extreme fear" section (`fear_episodes.py`) for the US and Europe: every extreme-fear episode (index below 25) with its length, the day the market hit its low, the drop to the low and the 3-month rebound, plus a test of a three-tranche buying rule (day 1, day 6, day 16 or the exit from extreme fear) against buying everything on day one. Result so far: the low usually comes in the first week or two and the rule is break-even on average (it helps in long episodes, costs a little in short ones).

## 0.4.103 — 2026-12-03

- Fear & Greed history: a "What followed each zone" section with two tables (US: CNN → S&P 500, Europe: estimated index → Euro Stoxx 50): for each zone, the number of days, the index's average return over the next year, how often it was positive and the worst case, recomputed from the app's data, with a caveat on the small sample.

## 0.4.102 — 2026-12-03

- Fear & Greed history: switches in the order Fear & Greed US, VIX, Fear & Greed Europe, VSTOXX, S&P 500.

## 0.4.101 — 2026-12-03

- Fear & Greed history: the "Major drops and their reasons" list showed a global reason twice when the European line was on (once per line); it is now listed once, marked "US and Europe".

## 0.4.100 — 2026-12-03

- Fear & Greed history: each switch takes the color of its line (colored text, a short line before it as in the legend, and the switch track when on).

## 0.4.99 — 2026-12-03

- Fear & Greed history: a switch for the US (CNN) line too; turning it off also hides its gray areas, reasons and period stats.

## 0.4.98 — 2026-12-03

- European Fear & Greed: checked reasons for its own big drops (`market_events.EVENTS_EU`): Europe's second COVID wave (2020), the fourth wave and Omicron (2021), the 2022 gas crisis, Germany's recession and weak China data (May 2023), China property and yields (Aug 2023), Macron's snap election (June 2024), ASML's warning (Oct 2024), Trump tariff fears for carmakers (Nov 2024), the Israel–Iran war (June 2025), France's confidence vote (Aug–Sept 2025) and the Iran war with US–EU tariff threats (Apr–May 2026). Drops with a global cause reuse the US reasons. On the chart these reasons sit on the European line (teal areas, "Reason (Europe)" in the popup); new unexplained European drops get European market headlines.

## 0.4.97 — 2026-12-03

- New: an estimated European Fear & Greed index (`eu_sentiment.py`). There is no official one, so it follows CNN's recipe with 6 public inputs for the Euro Stoxx 50 (momentum, 52-week highs vs lows of its 50 stocks, volume breadth, euro high-yield vs Bunds, VSTOXX vs its average, stocks vs Bunds), each scored as its percentile over the past year. The same method on US data tracks CNN with a 0.86 correlation (2020-09 – 2026-12). It is computed in the background every 6 hours into a shared file.
- Home page: four gauges in a 2×2 grid (Fear & Greed US and Europe, VIX and VSTOXX); the Fear & Greed history chart gets a "Fear & Greed Europe (estimated)" line with its own switch.

## 0.4.96 — 2026-12-03

- Home page: a VIX gauge (US volatility, same zones as VSTOXX) next to the Fear & Greed and VSTOXX gauges; the history page shows all three.
- Fear & Greed history: the legend stays visible when only one line is shown.

## 0.4.95 — 2026-12-03

- Fear & Greed history: the VIX (US volatility) is added on the 0–100 axis with its own switch; VSTOXX now has its own color and a solid line.
- Home page: a VSTOXX gauge (Europe's volatility, last close from STOXX) next to the Fear & Greed gauge, with zones from "very calm" to "panic"; a click opens the history chart.

## 0.4.94 — 2026-12-03

- Fear & Greed history: the VSTOXX (Europe's "VIX", expected volatility of the Euro Stoxx 50, daily from STOXX) is drawn on the same 0–100 axis as a dotted line, with a switch and an explanation; it usually rises when Fear & Greed falls.

## 0.4.93 — 2026-12-03

- Fear & Greed history: checked reasons for the May–June 2026 drop (hot inflation and jobs data, Fed hike bets, chip sell-off, US–Iran tensions) and the August–September 2026 drop (Iran war escalation with oil above $100, AI leaders calling for a slowdown); a reason can now cite a second source.

## 0.4.92 — 2026-12-03

- Fear & Greed history: major drops are shaded gray, and the chart popup explains each one (geopolitical, economic, rates, pandemic...). 26 drops since 2020 have a reason checked against the press, with a source link in the new "Major drops and their reasons" list; newer drops found automatically show Google News headlines from those days until a checked reason is added (`market_events.py`).

## 0.4.91 — 2026-12-03

- Fear & Greed history: the S&P 500 is drawn on the same chart, on its own right axis (in points) fitted to the chosen period; a switch hides it.

## 0.4.90 — 2026-12-03

- Fear & Greed: a click on the gauge on the home page opens a new page with every index value since September 2020 (one per day from CNN, plus the current value), with the same period buttons, crosshair, drag and zoom as the portfolio chart, colored zone bands and the low/high of the chosen period.

## 0.4.89 — 2026-11-27

- Loss-to-profit alert: show the current market value of the position instead of the keep-or-sell advice.

## 0.4.82 — 2026-11-19

- Main page chart: it now always opens with **current value** and **amount invested** selected; S&P 500 can still be added for the session.

## 0.4.88 — 2026-11-24

- Add a selectable FTSE All-World (VWCE) benchmark to the portfolio chart.

## 0.4.87 — 2026-11-24

- Show the portfolio low since the latest change in invested cost next to the peak.

## 0.4.86 — 2026-11-23

- Refresh the CNN Fear & Greed Index every minute and label the daily archive fallback.

## 0.4.85 — 2026-11-23

- Automatically refresh the portfolio chart after a new history point is saved.

## 0.4.84 — 2026-11-23

- Replaced the home page Fear & Greed text with a segmented gauge.

## 0.4.83 — 2026-11-22

- Added CNN’s Fear & Greed Index to the Investments home page.

## 0.4.81 — 2026-11-19

- Positions table: the same table as Strategies, Calendar and Watchlist — the **ticker appears next to the name** while the mouse is over the row, clicking the name opens the position, click a column title to sort and **⚙ Columns** hides or shows columns. Profit and returns keep their green / red colours. The row checkboxes are gone: the name link opens the position.

## 0.4.80 — 2026-11-19

- Strategies, Calendar and Watchlist: the ticker now appears **immediately** as a small label next to the name while the mouse is over the row (the browser tooltip appeared only after a delay, if at all).

## 0.4.79 — 2026-11-19

- Strategies, Calendar and Watchlist tables: **sorting** again — click a column title (▲/▼; numbers, scores and dates sort as values) — and a **⚙ Columns** button to hide or show columns. Both are remembered in the browser for each table.

## 0.4.78 — 2026-11-19

- Release notes: the changes of 0.4.77 are listed under one version.

## 0.4.77 — 2026-11-19

- Exposure: countries and currencies are shown as **flags** instead of names (the name stays in the tooltip when hovering the bar); groups such as Others or ETF keep their text. Flags are small bundled images (flagcdn.com), since flag emojis do not show on Windows.
- Strategies table: each position shows its **logo and full name**; the ticker column is gone — the ticker shows as a tooltip when hovering the name (or the logo), and clicking the name opens the position page. The table is now a plain HTML table (no column sorting) because the interactive table cannot show cell tooltips.
- Calendar: narrow date and days columns (the full date on hover), the company **logo and name** instead of the ticker (the ticker on hover; clicking the name opens the position), a **symbol for each event type** (📊 earnings, ✂️ ex-dividend, 💰 dividend payment, explained on hover) and a collapsible **legend** below the table.
- Watchlist: each instrument shows its **logo and name**; the symbol column is gone — the symbol shows when hovering the name or the logo, and clicking the name opens the instrument page.

## 0.4.76 — 2026-11-19

- Weekly e-mail report: the first report of each month adds a **monthly summary** — wealth (investments + pillars II/III), the net state pension and pillars at retirement, the investments at retirement with their 4% income, and the progress towards the wealth goal. A tick in Settings → Notifications → Weekly report turns it off; the preview shows it.

## 0.4.75 — 2026-11-19

- Settings → Pensions: **pillar III from the fund statement** — upload the “My contributions” CSV export (BT Pensii) to read units, unit value, balance, deposits, the monthly average and the money-weighted return, and apply them in one click; between statements, enter only the new unit value and the balance is recalculated. (The administrator's site blocks automatic downloads, so the unit value cannot be fetched by the app.)

## 0.4.74 — 2026-11-19

- Investments: a **quick search** field above the tabs (name or ticker; **Ctrl+K** jumps to it) that opens the position page directly.

## 0.4.72 — 2026-11-19

- Summary: **road to retirement** chart (investments + pillars II/III in today's money up to 67, with a ±2% return band and the retirement age marked), a **wealth goal** (amount and age: the monthly deposit needed and whether you are on track), the change **vs a month ago and since 1 January** (market gain without new deposits), the **income from investments** by the 4% rule at retirement and in the age table; on the phone only the big figures and the chart.
- Pension, Σ Total: columns with the investment income (4% rule) and the total including it.

## 0.4.71 — 2026-11-19

- Summary: **projection of the stock market investments** — today's value plus a monthly deposit (default: your pace so far) at an annual return (default: your return so far, estimated from deposits and today's value) and inflation, shown for retiring at 55, 60, 62, 65 or 67 (and the chosen age): value plus deposits, estimated value, gain, value in today's money. The settings are kept.

## 0.4.70 — 2026-11-19

- Pension: new **Σ Total** tab (first) with the monthly income from all three pillars by retirement age: pillar I net (with the early-retirement reduction), the pillar II monthly payment, pillar III, the monthly total while pillar II is paid and after it ends, and the pillar II lump sum.

## 0.4.69 — 2026-11-19

- Pension, pillar II: two selectors on the page — the lump sum at retirement (0–30%) and the years over which the rest is paid (at least 8), as in law 2/2026; the table by age shows the lump sum and the monthly payment instead of the rough monthly equivalent. The choice is remembered.

## 0.4.68 — 2026-11-19

- Pension, pillars II and III: a table with the estimated value if you retire at 55, 60, 62, 65 or 67 (plus the standard and the chosen age): balance plus contributions, estimated value, gain and a monthly equivalent; with when each pillar can be paid out.

## 0.4.67 — 2026-11-19

- Pension, pillar I: a **scenarios** table — the pension from the points earned so far if you stop working now, and if you keep the same salary until 55, 60 or 65: contribution years, points, the earliest (early) start with its reduction and the net pension, and the net pension at the standard age.

## 0.4.66 — 2026-11-19

- Main sections are now **📋 Summary | 📊 Investments | 🏖️ Pension**. Summary shows today's wealth (stock market investments of all portfolios + pillar II and III balances, real money only) and, separately, the net state pension and the pillars at retirement. Pension has a tab per pillar (I state, II, III); the state pension is no longer added to the pillars as one total. Investments (the portfolio) is still the start page.

## 0.4.65 — 2026-11-19

- Pension: the data form moved to **Settings → 🏖️ Pensions**; the results are a main section of the page: a **📊 Portfolio | 🏖️ Pension** switch under the top bar (Pension has its own address, ?page=pension), no longer a tab next to Positions; buttons lead from the results to the settings and back.

## 0.4.64 — 2026-11-19

- Pension tab: the table now shows the pension you would get if you retired at each age, with the early-retirement reduction before the standard age (new Reduction column, "not possible" when it is too early), the earliest and the chosen age (▶) included, so it matches the figures above.

## 0.4.63 — 2026-11-19

- Pension tab: **when you can retire** (date of the standard age and the earliest early-retirement date, or why it is not possible), a field for the age you want to retire at with the **early-retirement reduction** (law 360/2023 table: 0.40%–0.20% a month of anticipation), the full contribution period, **net values** (10% health contribution and 10% tax above 3,000 lei a month) next to the gross ones, the stability points shown in the explanation, and a **RON / EUR / USD** selector (today's rate).

## 0.4.62 — 2026-11-19

- New **🏖️ Pension** tab: enter the points accumulated so far (from the pension office decision), contribution years, points per year from now on, birth date, retirement age and the point value (VPR); optionally pillar II and III balances and contributions. It shows, in today's money: points and monthly pension at retirement (with the stability points of law 360/2023), the pension for today's points, the pension as wealth (at retirement and today) and pillars II and III at retirement, plus the points/pension every five years. Per user.

## 0.4.61 — 2026-11-19

- Position logos are downloaded in the background for every user's positions (hourly, only the missing ones), so they are ready before the page is opened, also for accounts that have not been opened since a new position appeared.

## 0.4.60 — 2026-11-18

- Position page: the position logo is shown large (64 px) next to the name in the page title, instead of the magnifier icon.

## 0.4.59 — 2026-11-18

- Position logos: positions left without a logo are retried right away after this update (logos already found are kept).

## 0.4.58 — 2026-11-18

- Position logos: when neither the fund symbol nor the issuer site gives a logo (e.g. WisdomTree funds outside London, the WisdomTree site blocks automatic downloads), funds use the logo of the listed parent company from the same database (`ISSUER_FMP` in `logos.py`: WisdomTree, BlackRock for iShares, State Street for SPDR, Invesco, Amundi, DWS and others).

## 0.4.57 — 2026-11-18

- Position logos: the Financial Modeling Prep logo database (public, no account; looked up by the Yahoo symbol, once per symbol) is now the first source, which covers most European stocks and ETFs; the company website and, for funds, the issuer site remain the fallbacks, then the initials badge. All cached logos are redone once, which also replaces wrong website icons.

## 0.4.56 — 2026-11-18

- Position logos: ETFs/ETCs show their issuer's logo (iShares, Vanguard, Xtrackers, SPDR, Amundi, Invesco, VanEck, HSBC, UBS, J.P. Morgan and other major issuers), recognised from the Yahoo fund family and the position name; the issuer site comes from a fixed list in `logos.py`. Each site is downloaded once and reused by all its positions. Positions left without a logo by the first version are retried right away.
- Fix: logos downloaded in quick succession could stay hidden until the next cache write (the logo index cache now refreshes on every write).

## 0.4.55 — 2026-11-18

- Holdings table: each position shows its logo before the name (new `logos.py`). The server takes the company website from Yahoo and downloads its icon (apple-touch-icon / icon / favicon.ico) from that site only, no third-party logo service; icons are resized to 64x64 PNG and cached in `data/logos/` (positions without a logo are retried after 14 days). Downloads run in the background, so the table never waits for the network; until a logo is found, a coloured badge with the initials is shown. Private or local addresses are refused.

## 0.4.51 — 2026-11-07

- Price and value charts (desktop): the vertical axis fits the visible data after each drag or zoom (script in the page, `chart_window.Y_AUTO_JS`); if it cannot run, the axis stays fixed over all loaded data.

## 0.4.50 — 2026-11-07

- Price and value charts (desktop): about three times the chosen period is loaded and the chart opens on the chosen period, so dragging shows the earlier data too (new `chart_window.py`); the vertical axis covers all loaded data.

## 0.4.49 — 2026-11-07

- Price and value charts: drag and zoom only horizontally (time axis); the price axis stays fixed.

## 0.4.48 — 2026-11-07

- Price chart (position page) and value chart (main page), on desktop: drag the chart to move it in time, the mouse wheel zooms, double-click returns to the chosen period. Phone unchanged (fixed charts, so the page scrolls).

## 0.4.47 — 2026-11-07

- Position peak value: shows the calculation (units held that day × price), so it is not mistaken for the price of one unit in the chart.

## 0.4.46 — 2026-11-07

- Peak value: under the market value on the main page, the highest value of the selected portfolios with its date (and how far below it the current value is); on the position page, the highest value of the position in each account, with its date (from the daily history rebuild, new `peaks.py`).

## 0.4.45 — 2026-11-06

- All yellow warning boxes (2FA/password prompts, expired session, ETF notes, chart/data errors, backup, notifications, XTB import, comparison, strategies, weekly report) are now turquoise cards in the style of the alert banners (new `notice.py`).

## 0.4.44 — 2026-11-06

- Value chart: the "no line selected" notice is now a turquoise card in the style of the alert banners instead of the yellow warning box.

## 0.4.43 — 2026-11-06

- Value chart: with no line selected (Market value, S&P 500, Invested) a warning asks to pick one, instead of an empty chart with a meaningless axis.

## 0.4.42 — 2026-11-06

- Monthly pace email: sent only when the pace falls below 95% of the target, so a pace that dips just under the target right before each deposit no longer sends an email every month; it is re-armed when the pace is back at 100%.

## 0.4.41 — 2026-11-06

- Settings > Goals: new switch "Email me when the pace drops below the target". Checked once an hour across all accounts; one email when the monthly pace falls below the target (with the amount to deposit to get back to it), the next one only after the pace is back at the target and falls again.
- Email settings (admin): new event "Monthly pace below target", on by default.

## 0.4.40 — 2026-11-06

- Settings > Goals (new tab): a target monthly pace (amount and currency, per user).
- Main page: the monthly pace badge under Total invested is colored by how much of the target it reaches: green from 100%, yellow 90–100%, orange 75–90%, red under 75%; its tooltip shows the target in the display currency and the percentage reached. Without a target the badge stays neutral.

## 0.4.39 — 2026-11-06

- Main page: in every alert banner the position's name is a link that opens its detail page.

## 0.4.38 — 2026-11-06

- Main page: every alert banner now starts with the date and time it was generated (YYYY.MM.DD HH.MM).
- Fix: "Seen" on one alert also marked as seen the other alerts generated in the same check (same timestamp); now only that alert is closed.

## 0.4.37 — 2026-11-06

- Position page, price chart: hovering shows a vertical line with the date (and time on the 1 day / 1 week periods) and the share price at that point, also for the "Bought here" star, so its exact date is visible.

## 0.4.36 — 2026-11-05

- Event alerts (SEC filings, rating downgrades, insider purchases) now have a "Details ↗" link that opens in a new tab: the SEC filing itself for 8-K reports, the Yahoo Finance analyst page for rating changes, the insider transactions page for insider trades and the news page otherwise. The link is shown in the banner on the main page, in the alert log in Settings > Notifications > Alerts and under each event in the alert email.

## 0.4.35 — 2026-11-05

- Main page: the "held for X days and now in profit" alert has the same colored card style as the other alerts, in green with a 📈 icon, instead of the yellow warning box.
- Main page: all alert banners are a bit narrower, with the "Seen" button on the same row, on the right.

## 0.4.34 — 2026-11-05

- Main page: the alert banners now have their whole background in the alert type's color (violet for filings and rating changes, blue for price, pink for score, orange for concentration), slightly transparent so the text stays readable in both themes, with the solid bar on the left kept.

## 0.4.33 — 2026-11-05

- Main page: the alert banners at the top are now neutral cards (grey, following the theme) with a colored bar on the left by alert type: violet for filings and rating changes, blue for price, pink for score and orange for concentration.

## 0.4.32 — 2026-11-05

- Main page: the alert banners at the top (new SEC filings, rating changes, price, score and concentration alerts) are now blue (info style) instead of the yellow-brown warning style.

## 0.4.31 — 2026-11-05

- Main page, monthly pace under "Total invested": the months are counted from the day the net deposits in the selected portfolios went above 50 EUR, so the early period with small test amounts no longer lowers the average. The tooltip shows that date.

## 0.4.30 — 2026-11-05

- Main page, "Total invested": the monthly pace now uses the net deposits (deposits minus withdrawals in the selected portfolios, converted at today's rate) divided by the months since the first deposit or purchase. The tooltip shows the net deposits and the start date.
- Value chart: new S&P 500 line, what the portfolio would be worth if the same amounts had gone into the S&P 500 (it starts at the market value at the beginning of the period; each change of the invested amount buys or sells the index at that moment's price, in the display currency, without dividends).
- Value chart: buttons above the chart turn the Market value, S&P 500 and Invested lines on and off; the choice is saved per user. The Invested line is no longer hidden on the 3H, 1D and 1W periods, and the Y axis fits the visible lines.

## 0.4.29 — 2026-11-05

- Main page, "Total invested": the monthly pace is shown under the amount, the total invested divided by the number of months since the first deposit or purchase in the selected portfolios (for example "≈ 512.30 / month · 18 months"). The tooltip shows the start date. The first date is read from the Journal operations (T212 and XTB), at most once an hour.

## 0.4.28 — 2026-11-05

- Charts: new periods 3M, 6M, 3Y and 5Y. The value chart on the main page now offers 3H, 1D, 1W, 1M, 3M, 6M, YTD, 1Y, 3Y, 5Y and Max (on the phone 1D, 1W, 1M, 3M, YTD, 1Y and Max, so the buttons fit on one row). The price chart on the position page and the ticker comparison get 6M (6L) and 3Y (3A) next to the existing 3M and 5Y. The period chosen on the main page is carried over to the other charts.

## 0.4.27 — 2026-11-04

- Exposure tab, country view: ETFs that Yahoo Finance lists as ordinary shares (often UCITS funds domiciled in Ireland or Luxembourg) were counted as "Ireland" instead of being split by country. Positions with an Irish or Luxembourg ISIN are now also checked on justETF; when justETF knows them as a fund, they are treated as ETFs and spread over the countries they hold. Real Irish companies (for example Accenture) keep "Ireland". Existing entries are corrected at the next exposure refresh.

## 0.4.26 — 2026-11-04

- Main page: the display currency no longer jumps back to the Trading 212 account currency (for example RON) when the page is reloaded. The chosen currency is saved per user and kept across reloads, portfolio changes and the position page; without a saved choice the page opens in EUR.

## 0.4.25 — 2026-11-04

- Market hours (value chart bands, 🕒 Markets tab) now know public holidays, half days and lunch breaks, from the `exchange_calendars` library: for example NYSE is closed on Thanksgiving (26.11) and closes at 20:00 Romanian time the day after, BVB is closed on 30.11 and 1.12. An exchange closed for a holiday gets its own grey bar marked "🎌 holiday", a half day is marked "⏱️ half day", also in the Status column of the tab. Frankfurt (.F) keeps its 08:00–22:00 hours and takes only the closed days from the calendar. If the calendar is not available, the regular hours are used as before.

## 0.4.24 — 2026-11-04

- Value chart on the main page: under the X axis, one thin band per group of exchanges with the same hours (in local time), aligned with the chart's time axis: grey = closed, green = trading hours, bright green = open right now. The right edge of the chart is "now", so a glance shows which exchanges are open. On periods longer than about a month (1Y, YTD, Max) the bands would be too dense; the chart then shows only the current state (🟢/⚪ per region) above it.
- The market-hours strip added in 0.4.23 moved from the main page to the top of the 🕒 Markets tab, next to the detailed view.

## 0.4.23 — 2026-11-04

- Main page: a compact market-hours strip between the summary and the open positions. One bar per group of exchanges with the same hours today in local time (for example Xetra, Euronext and London, all 10:00–18:30 in Romania), grey for closed and green for the trading interval (brighter while it is open), with a red "now" line and the number of positions. Hover a bar for the exchanges and hours. The 🕒 Markets tab stays for the full table.

## 0.4.22 — 2026-11-04

- Main page: new tab "🕒 Markets" with today's trading hours of the exchanges where you hold positions (selected portfolios), drawn as a timeline in local time with a "now" line. Open exchanges are green; the table below shows how many positions each exchange has and when it next opens or closes (weekends included, Tokyo/Hong Kong lunch breaks too). Regular hours only: public holidays and half days are not known. Positions on unknown exchanges are listed under the chart.

## 0.4.21 — 2026-11-03

- Value chart: on short periods part of the data was missing (on 3H only the last hour, on 1D two hours less). Since 0.3.18 (27.10) the history points are written in local time, but the chart still treated them as UTC and moved them two more hours ahead, past "now". Points written before 0.3.18 (UTC) and after it (local time) are now both placed correctly; the saved history is not changed.

## 0.4.20 — 2026-11-03

- Settings > Users > Tailscale: the extra "Copy the command" button is gone again; the copy icon of the code block is enough at the Tailscale (HTTPS) address, where it works. Over plain HTTP (`http://<server>:8501`) browsers block that icon; select the text there instead.

## 0.4.19 — 2026-11-03

- Settings > Users > Tailscale: "Generate a new secret" (after a confirmation), for when the secret path has been seen by someone else. The old `tailscale serve` route stops being trusted at once; the tab then shows the new command to run on the server.
- The Tailscale command has its own "Copy the command" button. The copy icon of Streamlit code blocks uses the browser clipboard API, which exists only over HTTPS or on localhost, so it did nothing at `http://<server>:8501`; the new button falls back to the older copy method there.

## 0.4.18 — 2026-11-03

- User menu (👤, top right) as in AstroLibrary: the signed-in name and role in small grey text at the top, then Settings, Phone/Full version, Print page and, after a separator line, Log out, as plain list entries (no button frames, a light background on hover) instead of buttons.

## 0.4.17 — 2026-11-03

- Header fixed at the top, as in AstroLibrary: on the main page (logo, title, language, user menu with Settings) and in Settings (Back, title, language and now the user menu too) the bar stays visible while scrolling, with a translucent, blurred background in the colors of the current theme and a thin line below; the title and logo shrink as the page scrolls. The position page's fixed bar now uses the theme colors too (it was dark in the light theme).

## 0.4.16 — 2026-11-03

- Settings > About: the constellation Canis Major (the Great Dog) in 3D, its 19 stars at their real sky positions and distances (Sirius in front). It sways by itself; drag to turn it, double-click for full screen; still picture with reduced motion. Made in the AstroLibrary session, which now shows Canis Minor instead.

## 0.4.15 — 2026-11-03

- Sign-in through Tailscale, as in AstroLibrary: at the server's Tailscale address (`https://casaos.<tailnet>.ts.net:8443`) a person whose Tailscale login is linked to an account gets in without a password or 2FA code. Set up once with the command shown in Settings > Users > Tailscale (`tailscale serve` on port 8443 to a secret path; the secret is in `data/ts_secret`). Accounts are linked by an admin (Settings > Users > Tailscale) or by the person (Settings > Security, after one password sign-in at the Tailscale address). Signing out there pauses the automatic sign-in on that browser until the next password sign-in. Direct access on port 8501 is unchanged; nobody on the network can claim a Tailscale identity there.
- The container now starts `server.py` (Streamlit `st.App` around `app.py` with the Tailscale middleware) instead of `app.py`.
- Settings > Users > Manage: rename a user. Data, role, password, 2FA, email and Tailscale link stay; the account's sessions end and the person signs in with the new name. The background jobs of the old name stop by themselves.
- The users list shows the linked Tailscale login.

## 0.4.14 — 2026-11-03

- CasaOS: `docker-compose.yml` now has the `x-casaos` metadata (title GoldRetriever, icon, category, port 8501 and link), so the app shows in the CasaOS dashboard with its name and icon and opens from there, instead of a gray icon without a link. The container is still started by `./tools/deploy.sh`.

## 0.4.13 — 2026-11-03

- New `tools/nas_copy.py` (host cron, every night at 04:00): copies to the GoldRetriever share on the NAS, next to the encrypted `data/` backups, a detailed restore procedure for this server (`RESTORE-CASAOS.md`, from the private git-ignored `RESTORE-CASAOS.local.md`), the whole code as a git bundle with the version tags, the git-ignored configuration (compose override, public backup key, backup tag) and `LAST_COPY.json`. The app can thus be restored from the NAS alone, without Kopia or GitHub.
- Settings > Status: new "NAS copy (procedure, code)" row (green, old after 26 hours, red after a failed run, gray when the cron job is not installed).

## 0.4.12 — 2026-11-03

- Settings > Log keeps the last 5000 lines in memory (was 1000) and can show all of them.
- The whole log is now also kept on disk, one file per day in `data/logs/`, so it survives restarts and deploys. New "Archive and disk space" section in Settings > Log (admin): size of the logs and archives, free disk space, the list of files with download, settings and manual actions. Files older than N days (default 7) are gzipped automatically, without losing data; archives older than N days can be deleted after a confirmation.
- Hourly space check: the admins get an email (at most one a day) when the logs exceed a size (default 200 MB) or the free disk space drops below a percentage (default 10%).
- The Docker log is rotated (at most 3 files of 20 MB) instead of growing without a limit.

## 0.4.11 — 2026-11-03

- Log: start/finish lines of jobs running at the same time no longer get mixed on one line, and the justETF job writes only when it had work to do.

## 0.4.10 — 2026-11-03

- Log: background jobs now write when they start and finish, with the user and duration ("[job] start t212_dividends user=…", "[job] done … 63.2s"). To keep the log small, the jobs that run every 15 minutes (T212 refresh, XTB prices, watchlist prices) write only the finish line, and the hourly jobs that skip fresh tickers (events, exposure, strategies, symbol check) write only when they had work to do. A job that fails writes "[job_failed] …", which the log watchdog reports like any other problem; start/finish lines are not reported as problems.

## 0.4.9 — 2026-11-03

- Journal: the operation type and account filters are now dropdown lists with a checkbox in front of each item (plus "All" / "None"); the button shows what is selected ("all", one name or "3 of 9").
- Journal: new "Download the T212 history now" button (shown when Trading 212 keys are set). It starts in the background the download of the account transactions (deposits, withdrawals, fees, interest) and of the executed orders with their fees, without waiting for the daily refresh.

## 0.4.8 — 2026-11-03

- Journal: Trading 212 fees and interest are now included. Account transactions keep every type from the API (fees, interest on free cash, share lending interest, transfers), not only deposits and withdrawals; the XIRR still uses only deposits and withdrawals. Executed orders now keep their fees (currency conversion fee, stamp duty, FINRA fee etc.), shown as "Fee" lines, and appear as purchases and sales. New "Fee" type in the filter. Both caches are downloaded again once, in the background, in the new format.

## 0.4.7 — 2026-11-03

- New "📒 Journal" tab on the main page: every account operation (deposits, withdrawals, dividends, withholding tax, interest, purchases, sales), filtered by operation type, account and period (last 30 days, 3 months, year to date, 12 months, all history or a custom range), with totals per type and currency and a CSV download. Sources: all cash operations from the imported XTB exports; for Trading 212, deposits/withdrawals and dividend payments (the dividend cache now keeps each payment with its date, filled at the next dividend update).

## 0.4.6 — 2026-11-02

- Settings > Notifications > Calendar: new "Send a test email now" button. It sends the events of the chosen window to the account's address, with [TEST] in the subject, and does not mark them as sent, so the automatic emails are unchanged.

## 0.4.5 — 2026-11-02

- Calendar email: company names with HTML-escaped characters are shown correctly ("Stanley Black & Decker", not "&amp;amp;"), and an event held both at Trading 212 and XTB is listed only once.

## 0.4.4 — 2026-11-02

- Calendar email: each event now shows the company name and its plain symbol (e.g. "Plată dividend - Mastercard Inc (MA)") instead of the internal Trading 212 code (`MA_US_EQ`). Without a known name, the plain Yahoo symbol is shown.

## 0.4.2 — 2026-10-27

- Settings: Calendar and Alerts moved into the Notifications tab too, so every email setting is in one place. Sub-tabs: Weekly report, Calendar, Alerts and, for admins, Email (SMTP). Only the open sub-tab is rendered. Old links (`?tab=calendar`, `?tab=alerts`) open Notifications on the matching sub-tab.

## 0.4.1 — 2026-10-27

- Settings: the weekly report moved into the Notifications tab (now 📬, so it no longer shares the 🔔 icon with Alerts). Every user sees Notifications with the "Weekly report" sub-tab; admins also get the "Email (SMTP)" sub-tab with the existing mail settings. Only the open sub-tab is rendered. The old link `?tab=weekly` opens Notifications on the weekly report.

## 0.4.0 — 2026-10-27

- Code: `app.py` (1,480 lines, one 700-line function for the main page) is split into modules: `main_view.py` (main page in small functions), `history_ui.py`, `cash_ui.py`, `positions_data.py`, `positions_table_ui.py`, `watchlist_ui.py`, `navigation.py`, `updates_ui.py`, `xtb_import_ui.py` and `lang_prefs.py`. `app.py` keeps only the language, the login and the routing (84 lines). Nothing changes on screen: the main page, the settings and the position page render the same as before in all checked cases. The position calculations (`positions_data.py`) now have their own tests.

## 0.3.32 — 2026-10-27

- Main page, profit change chart: hovering shows a vertical line with one label (date, hour and profit change), like the market value chart.

## 0.3.31 — 2026-10-27

- Main page, profit change chart: the time axis labels adapt to the spacing (hours, days, months or years), so "Max" no longer shows "01.01" twice; the hover shows the year; the "Profit" axis title sits further from the chart.

## 0.3.30 — 2026-10-27

- Main page: the profit change chart turns red (line and fill) wherever the profit falls below the start of the period and stays green above it. It now has a time axis and a money axis (in the display currency), with a zero line; with hidden amounts the money values are hidden.

## 0.3.29 — 2026-10-27

- Main page: a small chart next to "Profit change over period" shows how the profit moved since the start of the chosen period (green when up, red when down). With hidden amounts it shows only the shape, without values on hover.

## 0.3.28 — 2026-10-27

- Settings: Trading 212 and XTB import are now one "Brokers" tab (first tab), with a sub-tab per broker, so the settings menu is shorter. Only the open sub-tab is rendered. Old links (`?tab=t212`, `?tab=xtb`) open Brokers on the matching sub-tab.

## 0.3.27 — 2026-10-27

- Weekly report: the biggest gains/losses and the events list show the full instrument name (for example "Amazon") instead of the broker ticker (`AMZN_US_EQ`); without a name, the clean symbol is shown.

## 0.3.26 — 2026-10-27

- Weekly email report, per user, off by default (Settings > Weekly report: day and hour, default Saturday after 09:00). It contains the portfolio value now and 7 days ago (all portfolios, from the value history), the result of the week without deposits, net deposits, total unrealized P/L, the 3 biggest gains and losses over 7 days (all T212 and XTB positions, one Yahoo request), Trading 212 dividends received since the last report and the events of the next 7 days. The settings page can preview it and send a test report. It goes to the account's email address, in the user's language, at most once a week.
- Notifications: a notification type added after the admin saved the settings (here "Weekly report") is on by default instead of silently off; the admin can still turn it off.

## 0.3.25 — 2026-10-27

- Watchlist prices every 15 minutes. Between the daily full recalculation (name, scores, risk), a light job fetches only the last price of all watchlist symbols in one Yahoo request and writes it with its own time (`price_updated`); the date of the full recalculation stays unchanged, so scores are still recalculated once a day. It does not run while the full recalculation runs; new symbols keep the full calculation. The page reloads by itself when the prices change.
- Watchlist table: new "Price at" column (time of the last price, or its date if it is not from today) and English column names (they were shown in Romanian).

## 0.3.24 — 2026-10-27

- Automatic page reload now also reacts to new watchlist data (after the daily watchlist refresh, a manual refresh or an added symbol). The watchlist cache is rewritten after every symbol during a refresh, so the page reloads once, when the refresh has finished, not once per symbol.

## 0.3.23 — 2026-10-27

- Backup: the archive is built from a copy of `data/`, not from the live folder. The app keeps writing while the backup runs, and tar on the live folder warned "file changed as we read it" and could store a half-written file. The app replaces files by rename, so the copy reads every file whole; if a temporary file vanishes during the copy, the copy is retried (up to 3 times). Temporary files are left out and tar errors now fail the backup instead of being ignored. After updating, copy the script to `/usr/local/sbin/` again.

## 0.3.22 — 2026-10-27

- The main page no longer hides XTB when Trading 212 has no usable data. Before, three cases showed only a message and nothing from XTB (no sums, no table, no XTB position links): a user with only XTB imports ("no data in cache"), a Trading 212 account with no open positions ("No open positions"), and a first Trading 212 fetch that failed (only the error). Now the Trading 212 message stays on top and the page continues with the XTB positions; "Trading 212" is offered in the portfolio picker only when its data is usable (an account with cash and no positions keeps it). Without XTB accounts the behaviour is unchanged. The Trading 212 value history is not recorded while its data is missing, so the chart does not drop to zero.
- New end-to-end tests run the whole main page (AppTest) for each case in a separate process, with its own `data/` folder and no network.

## 0.3.21 — 2026-10-27

- English UI: texts built directly in the code were shown in Romanian (XTB prices caption, position weight, Yahoo query spinner, price-history corrections, watchlist messages, currency effect, "Multiple holdings", score thresholds and checklist tooltips, disk write error). They are now translated. The trend checklist tooltip was translated only in pieces ("from the highul"); it now has a full translation.
- Wrong Yahoo symbols are fixed automatically. When the symbol guessed from the broker ticker has no prices on Yahoo (for example `IITU` instead of `IITU.L`, or `DJGTEEX.DE` instead of `EXI2.DE`), the background job searches Yahoo by the base symbol and then by ISIN, keeps the first symbol that has prices and logs the change. Results are shared (`data/yahoo_auto_map.json`); each ticker is rechecked after a week. A manual mapping on the position page still wins.
- Less log noise: the user lookup no longer triggers Streamlit's "missing ScriptRunContext" warning outside a page run.

## 0.3.20 — 2026-10-27

- New Settings > Backup tab (admins only): last successful backup (time, encrypted or not, archive name), a "Back up now" button and the restore procedure (testing an encrypted archive, full restore, where the keys must live). The button writes a request into `data/backup_request.json`; a root cron line on the host (`backup-goldretriever.sh --if-requested`, every minute) runs the backup and reports `done` or `failed`, shown live on the page. If the request is not picked up within 3 minutes the page shows the missing cron line.
- Backup script: a lock prevents two backups at the same time; status files in `data/` are written as a new file and renamed, so root never follows a symlink left there. After updating, copy the script to `/usr/local/sbin/` again.

## 0.3.19 — 2026-10-27

- Backup: optional tag in the archive name, before the extension (`data-YYYY-MM-DD_HHMMSS-<tag>.tar.gz.gpg`), read from `BACKUP_TAG` or the git-ignored file `backup-tag` next to `backup-key.asc`. Only letters, digits, `_` and `-` (at most 32); an invalid tag fails the backup with an alert. After updating, copy the script to `/usr/local/sbin/` again.

## 0.3.18 — 2026-10-27

- Times were shown in UTC (for example "Positions/cash updated" two hours behind in Romania): the container had no time zone. `docker-compose.yml` now sets `TZ`, `Europe/Bucharest` by default; another zone can be set with `TZ=...` in `.env`. Affects the times on the page, in the log and in emails.

## 0.3.17 — 2026-10-27

- Automatic page reload: when the background refresh writes new data (Trading 212 portfolio, XTB prices, dividends), the open main page and the position page reload by themselves, so the sums are up to date without a click. A check runs every 30 seconds and reads a cache file only when its modification time changed; a reload happens only on a new `fetched_at`. On the position page the row is rebuilt from the fresh data without jumping to the top. Automatic reloads do not count as activity for session expiry. Per-user switch in Settings > Updates, on by default.

## 0.3.16 — 2026-10-26

- Fix (tests): the test suite read the real SMTP settings and could send real security emails (for example "2FA dezactivat" for the test account `ana`) and write `data/notify_state.json`. Tests now use temporary notification files, a real SMTP connection fails the test instead of sending, and any write into `data/` fails the test.

## 0.3.15 — 2026-10-26

- Sign-in throttling by IP, not only by account. 5 failures for the same account from the same IP lock that pair for 5 minutes, so the owner signing in from another IP is not locked out. 20 failures from one IP within 15 minutes, on any accounts, block that IP for 15 minutes. 50 failures on one account within an hour, from any IPs (distributed attack), lock the account for 15 minutes. Each block is logged as an `[auth]` line and sends a security email. Old failures are forgotten after 15 minutes and the counters are pruned, so memory stays bounded.
- The client IP is the address of the connection. `X-Forwarded-For` is sent by the client and can be forged, so it is used only when the connection comes from a trusted proxy listed in `GR_TRUSTED_PROXIES` (IPs or networks, comma-separated).
- `.streamlit/config.toml`: uncaught errors are no longer shown in the browser (traceback, paths, code); users see a generic message and the details stay in the log. Upload limit 10 MB, as in the XTB upload checks. XSRF protection and CORS stay on, no file watching, no usage statistics.
- Backup encryption: with a GPG public key in `backup-key.asc`, `tools/backup-goldretriever.sh` encrypts the archive (`data-*.tar.gz.gpg`) before it reaches the share; the private key stays off the server. The plain archive is built in a private temporary folder and removed. Without the key the archive stays unencrypted and Settings > Status shows the backup as "Not encrypted". Rotation keeps the last 14 archives of both kinds. Setup and restore in `docs/backup-and-notifications.md`.

## 0.3.14 — 2026-10-26

- Two-step sign-in (2FA) with codes from an authenticator app (TOTP, RFC 6238: 6 digits, 30 seconds, one step of clock drift allowed). Each user turns it on in Settings > 🔐 Security (the former Password tab): QR code generated on the server (segno) or the key by hand, confirmed with a code before it is saved, then 10 single-use recovery codes shown once, with a download. The code is asked only at sign-in with the password; a device that is already signed in keeps its cookie under the existing session rules.
- At sign-in, after a correct password, the app asks for the app code or a recovery code; the step expires after 5 minutes. Wrong codes count towards the same lockout as wrong passwords (5 failures, 5 minutes). A code cannot be used twice. Using a recovery code sends a security email with the number of codes left.
- Turning 2FA off and new recovery codes need the current password and a code. Turning 2FA on or off signs out the other open sessions of the account.
- Admins: a 2FA column in the users list, "Reset 2FA" for an account that lost its phone, and a policy in Users > Sessions: optional (default), required for administrators, or required for everyone (the demo account is exempt). An account that must have 2FA turns it on right after the password.
- Every 2FA event is written to the log as an `[auth]` line and sends a security email. Secrets and codes are never logged or emailed. New dependency: `segno` 1.6.6 (pure Python, BSD).

## 0.3.13 — 2026-10-26

- Settings > Log checks the admin role itself before showing anything, in addition to the tab being built only for admins.

## 0.3.12 — 2026-10-26

- Fix: Settings > About showed "CHANGELOG.md not found". The file was left out of the Docker image (`.dockerignore` excludes `*.md`); it is now copied, so the full release notes are shown again.
- The build is no longer labelled "uncommitted" because of untracked files; only changes to tracked files count.

## 0.3.11 — 2026-10-26

- Settings > Log shows the newest lines first by default, with a choice between newest first and oldest first. The download follows the chosen order.

## 0.3.10 — 2026-10-26

- Sign-in events are written to the log (Settings > Log) as `[auth]` lines with the account and the IP: sign-in by password, session resumed from the cookie, failed sign-in, account locked after 5 failures, sign-in refused while locked, cookie rejected (invalid, expired or idle), session ended (expired, signed out by an admin, account deleted), sign-out, password change and the first admin account. Passwords and tokens are never logged; a user name that does not look like an account name is logged as `<invalid>`, so a password typed in the wrong field does not reach the log. These lines are not reported as log problems.

## 0.3.9 — 2026-10-26

- New admin tab Settings > Log: the last 1000 lines the app wrote to the log (stdout/stderr), with a choice of 100, 300 or 1000 lines, a text search, an option to hide known noise and a download as .txt. The lines are kept in memory, so the list starts empty after each container restart.

## 0.3.8 — 2026-10-26

- Trading 212 API errors (cash, positions, instruments, orders, dividends, history) now show a clear message in Romanian or English based on the HTTP code: 401 (key or secret not accepted, or missing permissions), 403 (missing permissions), 429 (too many requests); other codes point to the container log.
- The container log gets one line per failed request with the user, the endpoint, the HTTP code and the first 200 characters of the response body. The API key, the secret and the Authorization header are removed from the log and from the messages shown in the app.

## 0.3.7 — 2026-10-26

- Fix: the portfolio chart jumped to about 3.3 times its value for single points. The Trading 212 account currency is cached; when the cache expired and the request to Trading 212 failed (rate limit of 1 request per 30 seconds, or network), the currency was unknown and the history point labelled the Trading 212 value as EUR instead of the account currency (RON). Now the last known currency is kept when the request fails, and no history point is written while the currency is unknown.
- The jumps confirmed with `tools/fix_history_rates.py --max-ratio 2` (three points on 2026-10-26) can be removed with `--apply`.

## 0.3.6 — 2026-10-26

- `tools/fix_history_rates.py`: older history points use RON as the base currency (RON=1.0), and the script marked them as made-up rates. A made-up rate is now a second currency at 1.0 next to the base one. For points with a jump (more than 1.5 times off the median) it also shows, per portfolio, the currency and the change from the previous point, without amounts.

## 0.3.5 — 2026-10-26

- Fix: when Yahoo did not answer, an exchange rate fell back to 1.0 and stayed cached (up to an hour, `fetch_fx_rate` had two `st.cache_data` layers). History points written meanwhile counted, for example, RON amounts as euro, so the portfolio chart jumped to several times its real value and the older history looked flat. This happened more often after container restarts, which empty the cache.
- A failed rate now falls back to the last good rate (at most 7 days old, kept in `data/fx_last_good.json` so it survives a restart). Without one, the 1.0 fallback is kept for display only, is cached for a minute instead of up to an hour, and no history point is written: a missing point instead of a wrong one.
- `tools/fix_history_rates.py`: shows, without amounts, the history points saved with a made-up rate (and their ratio to the median of the previous points); with `--apply` it removes them after a `.bak` copy, and with `--max-ratio X` also points more than X times off.

## 0.3.4 — 2026-10-26

- Tests: the check that `auth.py` no longer uses `components.html` looks for the import and the call, not for the name in a comment (it failed in 0.3.3; the app itself was not affected).

## 0.3.3 — 2026-10-26

- The sign-in cookie is written by a script run directly in the page (`st.html` with JavaScript, the same helper used for printing) instead of `st.components.v1.html`, which Streamlit deprecated and will remove. Sign-in, sign-out and session expiry behave as before.

## 0.3.2 — 2026-10-26

- Python 3.11 in the Docker image (`python:3.11-slim`) and in CI, needed by Streamlit 1.66 (it requires Python 3.11 or newer). In 0.3.1 the image build failed on Python 3.10 and the server kept running 0.3.0; the tests already ran on Python 3.11 locally.

## 0.3.1 — 2026-10-26

- Streamlit 1.66.1 (was 1.65.0) and Pillow 13.0.0 (was 12.3.0, installed by Streamlit), pinned in `requirements.txt`. This fixes the known Pillow vulnerabilities listed under 0.2.47; `pip-audit` now finds none, so the CI audit step blocks the workflow again on known vulnerabilities.
- The docker-compose override used on the server no longer mounts the project folder into the container, so the read-only filesystem from 0.3.0 also covers the app code; code changes reach the app only through `./tools/deploy.sh`.

## 0.3.0 — 2026-10-26

Security release: together with 0.2.47–0.2.50 (dependency scanning, upload limits and path checks, session expiry, new device alerts) it starts the 0.3 series.

- Container hardening in `docker-compose.yml` (the Dockerfile is unchanged): the image filesystem is read-only, the only writable places are `data/` (the existing volume) and a 64 MB tmpfs on `/tmp` (HOME and the yfinance cache); all Linux capabilities are dropped, `no-new-privileges` is set, at most 256 processes/threads and 1 GB of memory. `PYTHONDONTWRITEBYTECODE=1` stops Python from trying to write `__pycache__` into the image. Every file the app writes was checked: all go to `data/`; `build_info.json` is written on the host before the build; Streamlit caches and uploads stay in memory.

## 0.2.50 — 2026-10-26

- New device alert: at sign-in (password, or a session reopened from the cookie; once per browser session, not on every page run) the device is compared with the ones seen for that account. The device is the browser and system from the User-Agent ("Chrome / Windows"), without versions, so a browser update does not count as new; the IP is not part of it. A new device sends a security email to the admin with the device, time and a shortened IP (`192.168.x.x`, or the first three IPv6 groups), never passwords, tokens or cookies.
- The list is kept in `data/known_devices.json`: up to 10 devices per user (the one used least recently drops out), with only a hash, the short label and times, no full User-Agent and no IP. The first sign-in of an account, and of each existing account after this update, records the device without an alert. At most 3 alerts per user per hour.

## 0.2.49 — 2026-10-26

- Session expiry: a session ends after 8 hours without activity or 30 days after sign-in (the sign-in cookie lifetime). Both limits are defaults that an admin can change in Settings > 👥 Users > ⏱️ Sessions (1–720 hours, 1–365 days, with a "Restore defaults" button); a change sends a security email. A lower limit applies at once to every open session and every existing cookie; a higher maximum duration applies only to new sign-ins.
- Activity means a page run asked for by the user; the one-minute heartbeat and automatic reloads after background jobs do not count, so a tab left open expires too, within a minute of the limit. Activity is kept on the server in `data/session_activity.json`, keyed by a short hash of the cookie signature (no token, user name or IP), written at most every 5 minutes per cookie, and pruned after the maximum duration.
- On expiry the session is removed, the cookie is cleared and the sign-in page shows "Your session has expired" (RO/EN). Signing out also marks the cookie as revoked on the server, so a copy left in the browser cannot reopen the session.
- No one is signed out by the update: cookies issued before this version have no activity record and count as active from the first visit; their 30-day limit stays as issued.

## 0.2.48 — 2026-10-26

- XTB import: an uploaded report is checked in memory before it is parsed, and nothing is written before the check. Rejected with a clear RO/EN message: files over 10 MB (also refused by the uploader itself), files that are not zip archives, zip files without the xlsx structure (`[Content_Types].xml`, `xl/workbook.xml`), more than 2,000 internal parts, more than 100 MB once unpacked or a part compressed more than 200 times (zip bomb), and internal names that are absolute or contain `..`. The check reads only the zip directory and unpacks nothing. Limits are constants in `upload_guard.py`.
- File paths: a user name that reaches a path is no longer rewritten (`a.b` and `a_b` used to map to the same folder) but refused unless it is `[a-z0-9_-]`, 1–32 characters. Every per-user and shared data file, and the user folder removed or filled by the user admin, now goes through `userctx.contained_path`, which allows only plain file names and checks with `realpath` that the result stays inside `data/users/<name>/` or `data/`, symlinks included. Existing accounts already use valid names and keep their folders. Tickers, portfolio names and uploaded file names never reach a path.

## 0.2.47 — 2026-10-26

- Dependency scanning: `.github/dependabot.yml` checks pip (`requirements.txt`), the Docker base image and GitHub Actions every Monday; minor and patch updates come grouped in one PR per ecosystem, major ones separately. Python version bumps of the `python` base image are ignored (changed deliberately). `justetf-scraping` is installed from a GitHub zip URL and is not tracked by Dependabot; its commit hash is updated by hand.
- CI: new `pip-audit` step on the installed dependencies (from `pip freeze`, so indirect dependencies are included). `justetf-scraping` is not on PyPI and is left out of the audit; its own dependencies are still audited. Known vulnerabilities are listed as errors in the log; a report that cannot be produced (network error) only gives a warning.

### Known issues

- Pillow 12.3.0 (installed by Streamlit) has known vulnerabilities, fixed in 13.0.0. Streamlit 1.65.0 requires `pillow<13`; the upgrade to `streamlit==1.66.1` and `pillow>=13` is postponed until it is tested. Until then the `pip-audit` CI step is informational (`continue-on-error`) and does not block the workflow.

## 0.2.46 — 2026-10-26

- Settings > 👥 Users > 🟢 Online now (admins only): the users seen in the last 5 minutes, sorted by last activity, with role, first seen, device/browser, IP and the number of open sessions, plus a Refresh button. Each signed-in browser session gets a random id and a heartbeat every minute while the tab is open; the record is written to `data/presence.json` at most every 45 seconds per session, and entries older than 24 hours are removed. No passwords, tokens or cookies are stored.
- "Sign the user out" button in the same view: all sessions of that user end within a minute and their saved sign-in stops working. Cookies issued before this version stay valid until an admin uses the button. A security email is sent.

## 0.2.45 — 2026-10-26

- Settings > 🔐 Password: every user, not only admins, can change their own password (current password, new password, confirmation). The account always comes from the signed-in session. The rules are the same as for accounts created by an admin (minimum 8 characters), and wrong attempts count toward the same lockout as sign-in (5 attempts, 5 minutes). A successful change sends a security email (without the password) and signs out the other open sessions.
- A password set by an admin (new account or reset) must be changed at the next sign-in before the app opens.
- Security emails about accounts now say "De catre" (by) instead of "Admin", since the user can make the change themselves.

## 0.2.44 — 2026-10-24

- Position alerts (banner and email) show the instrument name instead of the symbol. When the broker gives only the symbol (often the case for XTB), the name comes from Yahoo Finance; the score refresh now keeps it, so every instrument is refreshed once.

## 0.2.43 — 2026-10-24

- GitHub Pages: Google Search Console verification tag in `docs/index.html`.

## 0.2.42 — 2026-10-24

- Static project page for GitHub Pages in `docs/` (`index.html` with no external libraries, title, description, Open Graph and structured data, light and dark theme), plus `robots.txt` and `sitemap.xml` for https://ioanv2909.github.io/gold-retriever/.

## 0.2.41 — 2026-10-24

- README: the first sentence now says what the app is (self-hosted portfolio tracker for Trading 212 and XTB, Interactive Brokers planned), features as a table, Docker Compose quick start with the compose file, placeholders for more screenshots, separate Support (Ko-fi) and License sections. The security note now says the container runs as uid 1000.

## 0.2.40 — 2026-10-22

- The Streamlit top bar (activity indicator and the three-dot menu) is gone on every page, including the login page; the page starts right at the top.
- Theme (same as system, light, dark) moved to Settings > 🎨 Appearance. It is kept in the browser, separately on each device, and the page reloads when it changes. On the phone, Settings opens with this section only.
- 🖨️ Print page moved to the user menu 👤 (it closes the menu, then opens the browser's print dialog).

## 0.2.39 — 2026-10-22

- The login page shows only "GoldRetriever" next to the logo, so it fits on one line on a phone.

## 0.2.38 — 2026-10-22

- The login page shows the app name (GoldRetriever — Portfolio Analyzer) next to the logo, above the sign-in form.

## 0.2.37 — 2026-10-22

- The language selector is a single 🌐 button with the language you switch to (🌐 EN in Romanian, 🌐 RO in English), on the main page and in Settings.
- The login page shows the logo above the title.
- Phone version: the main page header has no logo and no title, only the language button and the user menu.

## 0.2.36 — 2026-10-22

- Privacy mode: the "start the session with amounts hidden" setting is separate for the phone and the desktop (Settings > 🔒 Privacy). The old common setting applies to both until one is changed. Switching between the phone and full versions from the user menu applies that version's setting.

## 0.2.35 — 2026-10-22

- Privacy mode: Settings > 🔒 Privacy has an option to start the session with amounts hidden. Hidden amounts show as •••••: the summary totals (the market value then shows the return % instead of the P/L), the history chart's Y axis and hover, the profit change of the period, cash, the returns over period, the amount columns of the positions table (quantity, cost, value, P/L, dividends), the exposure amounts and, on the position page, quantity, value, cost, P/L, dividends and the XTB purchase tables. Percentages, prices and charts stay.
- A 👁 Show amounts / 🙈 Hide amounts button next to the Summary heading switches them for the rest of the session, with or without the setting.

## 0.2.34 — 2026-10-22

- Phone version: the price chart offers only 1M, 3M, 1Y, 5Y and Max, so the buttons fit on one row. A period not offered on the phone (1D, 1W, YTD) opens as the nearest one (1M or 1Y).

## 0.2.33 — 2026-10-22

- Phone version: the period choice of the price chart (position page) and of the portfolio history chart is a row of large buttons spanning the screen width instead of small radio dots. The price chart's Enlarge button and buy-marker note are hidden on the phone.

## 0.2.32 — 2026-10-22

- Phone version: touching and dragging a chart no longer selects a region and zooms; the page scrolls instead. Tapping a point still shows its values. The chart toolbar is hidden on the phone.

## 0.2.31 — 2026-10-22

- Phone version: on a phone (detected from the browser) the same app shows less. Main page: the positions table keeps only name, current value, P/L and return; the Strategies, Exposure and Compare tabs, the filters, the table notes and the history chart's captions and Enlarge button are hidden; the header and the summary metrics are laid out for a narrow screen. Position page: chart, holdings, scores, dividend score, analysts, signals and notes stay; orders, benchmark comparison, valuation, extra indicators, growth, ownership, technical, historical performance, strategy lenses and the buy checklist are hidden. Settings are not available on the phone.
- The user menu switches between the phone and full versions (`?view=compact` / `?view=full`, kept for the session).

## 0.2.30 — 2026-10-21

- New strategy lens "Trend & momentum" (the data-driven layer, from prices only): 12-1 momentum, 6-month return versus the S&P 500, distance from the 200-day average in standard deviations and RSI (14 days; 45–65 scores best, both extremes score low). A price more than 2.5 standard deviations above the 200-day average is flagged as stretched. It also applies to ETFs, which now show this lens on the position page and in the matrix.
- Investor profile (Strategies tab, saved per user): Balanced (all lenses), Value, Growth, Dividend income, Momentum or Custom (pick the lenses). Convergence counts only the profile's lenses; the other columns stay visible in grey and the position page shows the profile's cards first, marked with ★. Still no combined score.
- The lenses are recomputed once after the update (new metrics).

## 0.2.29 — 2026-10-21

- Exposure tab: a selector between Composition (the sector, country and currency charts), Sector rotation and Factors, kept in the URL (`?ex_view=`). The new views download prices only when opened.
- Sector rotation: a Relative Rotation Graph of the 11 SPDR sector ETFs versus SPY (weekly prices, 5-week tails), with the four phases (Leading, Weakening, Lagging, Improving), the share of your portfolio in each phase (ETFs split by sector), bigger dots for the sectors you hold, and a table of each sector's return versus the S&P 500 over 1, 3, 6 and 12 months.
- Factors: a regression of the current portfolio's weekly returns over two years on the market (SPY) and on factor ETFs minus the market (small caps IWM, value VLUE, momentum MTUM, quality QUAL, low volatility USMV, dividend SCHD). It shows the market beta, R², the coverage and the tilt on each factor, with statistically weak tilts faded.

## 0.2.28 — 2026-10-21

- Two new strategy lenses, in the Strategies tab and on the position page:
  - Sentiment: analyst upgrades minus downgrades and raised versus lowered targets (90 days), EPS revisions, mean recommendation, short interest and its change, insider buying minus selling as a share of market cap (6 months, open-market trades only), change in large institutions' holdings, and the tone of the last 30 days of news headlines (keywords);
  - Event-driven: how often earnings beat the estimate (last 8 quarters), the average surprise and the average price reaction the day after, and the balance of positive and negative events in the last 90 days. A 6-month timeline lists analyst rating changes, insider trades, earnings, SEC 8-K filings (US companies: acquisitions, management changes, restructurings, impairments, restatements, auditor changes, bankruptcy) and news classified by keywords (M&A, management, regulation, patents, dividends and buybacks, legal), with links. The next earnings date is shown as the next catalyst.
- Market context line (VIX and the S&P 500 versus its 200-day average) above the lenses; it does not enter the scores.
- SEC EDGAR requests carry the first admin's email as contact, as SEC requires; without an admin email EDGAR is not used. SEC is a new row on the Status page, with a "Test now" probe.
- Position alerts: new "Event alerts" rule (Settings, Alerts): an email and banner for each new 8-K of the types above, analyst downgrade or insider purchase on a held position. Events already present when the rule is turned on are not announced.
- Convergence now counts six lenses. The lenses are recomputed once after the update (new metrics).

## 0.2.27 — 2026-10-21

- Strategies tab: lens scores are shown as cells shaded in one green hue, darker for higher scores (steps at 35, 50, 65 and 80), instead of bars in the theme's red, which read as negative. Every column has a tooltip explaining what it measures and how to read it.

## 0.2.26 — 2026-10-21

- Strategy lenses: four views of every stock, each with a score X/100, a one-line verdict and the signals behind it (value, target, red flag, why it matters):
  - Value: P/E versus the company's own history, free cash flow yield, earnings yield versus the 10-year bond, Graham number, Piotroski F-score, EV/EBITDA; a cheap stock with a weak quality score is flagged as a possible value trap;
  - Growth: revenue and EPS growth (historical and estimated), EPS revisions over 90 days, PEG, Rule of 40;
  - DDM: two-stage dividend discount model, required return by CAPM (10-year bond + beta × 5% risk premium), growth = the lower of the 5-year dividend CAGR and ROE × (1 − payout); value, margin of safety and a sensitivity table (required return and growth ± 1 pp). Not applied to ETFs, yields under 1%, dividend histories under 5 years or dividends cut twice in 10 years;
  - Dividend growth: consecutive years of increases, dividend growth over 3, 5 and 10 years, Chowder rule, payout trend, and the yield on your purchase price.
- Convergence: how many lenses are positive and how many negative, instead of one combined score.
- New main tab "Strategies" (`?tab=strategies`): positions × lenses matrix, sorted by convergence, with a "mostly positive / mostly negative" filter; a click opens the position. The position page has a new "Strategies" section with the cards and the details of each lens.
- The lenses are recomputed daily in the background (`strategy_cache.json`, shared); the job is listed on the Status page.

## 0.2.25 — 2026-10-21

- Host watchdog: `tools/uptime_check.py`, run from cron every 5 minutes, checks the app's health endpoint and emails the admins when it fails twice in a row, and once more when it is back (new event "App not responding"). It covers what the in-app log watchdog cannot: the app being down. Its state is a row on the Status page.
- Status page: per-user background jobs (dividends, ratings, XTB prices, watchlist) are listed for every user, not only for the admin looking at the page.

## 0.2.24 — 2026-10-21

- Status page (Settings, Status; admins only) with a green / yellow / red / gray indicator and text on every row:
  - external services: Yahoo Finance, justETF, Trading 212 API and email (SMTP), measured on the app's real requests (last success, last error, requests and errors in the last hour, average time), plus the backup age;
  - background jobs: dividends, ratings, scores, market context, calendar, exposure, XTB prices and watchlist (running, up to date, stale or stuck);
  - the number of error patterns from the log watchdog.
  A "Test now" button makes one real request to each service (SMTP: connection and login only, no email).
- Tests no longer write service state into `data/`.

## 0.2.23 — 2026-10-21

- Log watchdog: errors written to the application log (module errors, Yahoo HTTP errors, Streamlit errors, uncaught exceptions in background threads) are grouped by pattern and listed in Settings, Notifications, "Recent problems in the log". A pattern not seen in the last 24 hours emails the admins (new event "New errors in the log", at most once every 30 minutes). Known harmless messages are ignored. It runs inside the app, so it cannot report the app itself being down.

## 0.2.22 — 2026-10-21

- Fix: when Yahoo answers HTTP 401 (invalid crumb, usually right after a start), requests are retried up to twice with a new crumb. Before, yfinance returned empty data that could be cached as "no data" for hours (calendar, ratings) or a week (exposure).

## 0.2.21 — 2026-10-21

- Fix: after a restart or deploy, background jobs (dividends, ratings, scores, calendar, exposure, prices, watchlist) no longer stay blocked for up to 30 minutes by an "in progress" state left by the previous process.

## 0.2.20 — 2026-10-21

- Fix: the exposure refresh could hang forever on a justETF request (the library sets no timeout), leaving the remaining ETFs in "ETF (no breakdown)". Requests now time out after 20 seconds and the queue moves on; a failed ETF is retried after a day.
- Exposure: stocks without a country on Yahoo take it from the ISIN prefix (issuer country), and instruments Yahoo does not classify are also looked up on justETF.

## 0.2.19 — 2026-10-21

- Exposure: ETFs are now split by country too, using the country breakdown from justETF (by ISIN), instead of a single "ETF (no breakdown)" bucket. Fetched weekly with the other exposure data; if justETF is unavailable, it is retried after a day. ETFs without country data on justETF keep the separate bucket.

## 0.2.18 — 2026-10-21

- Compare: the chosen instruments and period are kept in the address (`?tab=compare&cmp=AAPL&cmp=KO&cmp_period=1A`), so a refresh or a link reopens the same comparison; switching to another tab and back keeps them too.

## 0.2.17 — 2026-10-21

- Compare chart: end-of-line labels that would overlap are spread apart vertically (the point stays at the real value), and the axis makes room for them.
- Main page tabs have their own address too (`?tab=exposure`, `compare`, `calendar`, `watchlist`), so a refresh or a link reopens the same tab in either language; closing a position page returns to the tab you came from. Exposure, Compare and Calendar are rendered only when open.

## 0.2.16 — 2026-10-21

- Compare tab on the main page: up to five instruments (positions, watchlist or any Yahoo symbol) side by side. A chart of the return over the chosen period (YTD by default) with labels at the line ends, and a table with return, annualized volatility, max drawdown, quality, risk and dividend scores, P/E, forward P/E, dividend yield, analyst target upside, beta, market cap, sector, country and currency. Each instrument keeps its color while it stays selected.

## 0.2.15 — 2026-10-21

- Settings: language switch (RO/EN) in the page header, as on the main page; the open tab stays the same.

## 0.2.14 — 2026-10-21

- Settings keep the open tab in the address (`?page=settings&tab=alerts`), so a refresh or a shared link opens the same tab; only the open tab is rendered.

## 0.2.13 — 2026-10-21

- Settings have their own address (`?page=settings`), so a page refresh stays on Settings instead of going back to the main page.

## 0.2.12 — 2026-10-21

- Release notes: features from 0.2.7 to 0.2.11 are listed under their versions instead of "Unreleased".

## 0.2.11 — 2026-10-21

- Exposure tab on the main page: breakdown of the selected portfolios by sector, country and currency, in the display currency, as bar charts with tables. ETFs are split by their sector weights (look-through); Yahoo has no country breakdown for ETFs, so they show as a separate country bucket. Sector and country data come from Yahoo Finance and are refreshed weekly in the background.

## 0.2.10 — 2026-10-21

- Analysts section on the position page (Yahoo Finance): mean, median, low and high price targets with upside and a range chart, recommendation distribution over the last four months, EPS and revenue estimates (current/next quarter and year) with growth, EPS estimate revisions (vs 30 and 90 days ago, up/down revisions) and the latest rating changes by firm. Replaces the old single-line target block.
- New "Target %" column in the positions table: upside to the analysts' mean target, refreshed with the ratings every 12 hours.

## 0.2.9 — 2026-10-21

- Position alerts (Settings, Alerts), checked every 15 minutes in the background:
  - price alerts per position (rises to or above / falls to or below a price, in the instrument currency), firing once and re-armable; also addable from the position page;
  - score alerts when the quality, risk or dividend score falls below a threshold or drops by N points from its last peak;
  - concentration alert when a position exceeds a share of the whole portfolio (Trading 212 and XTB together).
  Fired alerts show as a banner on the main page and are emailed to the user if they have an address and an admin enabled "Position alerts" in Notifications.

## 0.2.8 — 2026-10-21

- Dividend score (X/100) for stocks, on four pillars: safety (payout from earnings and from free cash flow), growth (5-year dividend CAGR), consistency (consecutive years paid, cuts in 10 years) and yield (a yield above 8% lowers the score as a possible trap). Shown as a new "Div. score" column in the positions table and as a Dividend section on the position page, with pillar scores and indicator details.

## 0.2.7 — 2026-10-21

- Documentation: README, data flow and release notes cover the events calendar and admin notifications.

## 0.2.6 — 2026-10-21

- Calendar: new tab with upcoming earnings, ex-dividend and dividend payment dates for held positions (Yahoo Finance, refreshed every 12 hours), filterable by range and event type.
- Calendar emails: each user can opt in (Settings, Calendar) to a digest of new events N days ahead, sent to their own address; each event is emailed once.

## 0.2.1 – 0.2.5 — 2026-10-21

- Quality and risk scores are shown as `X/100` (Romanian and English).
- Version number is derived automatically from git tags (last `v*` tag plus commits since) and shown in Settings, About.
- Charts open on the YTD period by default, and the period chosen on the main chart carries over to position charts.
- Position chart period labels are translated in English (1D/1W/1M/3M/1Y/5Y).
- Unit tests for the quality/risk checklist; project notes for contributors (`CLAUDE.md`).

## 0.2.0 — 2026-10-20

- Notifications: email alerts to admins (SMTP) for failed backups, failed refreshes, XTB imports with problems and security events (Settings, Notifications).
- Backup: daily backup script for `data/` with retention, status file and failure alert; restore steps documented.
- Security: alert when an account is locked after failed logins and on every user change.
- Fix: importing an XTB report no longer shares default state between users in the same process.
- Container runs as a non-root user; dependency versions are pinned.
- Unit tests for XIRR, currency conversion, XTB parsing and import, and notifications; CI runs them.
- Documentation rewritten (architecture, data flow, data files, backup and notifications).

## 0.1.0 — 2026-10-20

First public version.

- **Accounts:** multiple users with separate data, admin page for creating and managing accounts, signed login cookie, lock after repeated failed attempts.
- **Sources:** Trading 212 (API) and XTB (xlsx report import, several accounts) in one view.
- **Currencies:** display in any currency, chosen per user.
- **Languages:** Romanian and English interface, language saved per user.
- **Returns:** market value over time, return summary with XIRR, comparison with the S&P 500 over the holding period.
- **Speed:** faster instrument detail page (cached justETF data, parallel Yahoo Finance requests).
- **Demo:** a fictional demo account (real tickers and prices, invented purchases) and scripts to create it.
- **Interface:** new name and logo, user menu at the top right, settings page (Trading 212 keys, users, about and release notes), filters moved next to the table.
- **Project:** README with screenshots, continuous integration (compile and import checks), MIT license.

