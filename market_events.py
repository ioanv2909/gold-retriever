"""Motivele scaderilor mari ale CNN Fear & Greed (fara UI).

EVENTS: explicatii scrise de mana si verificate in presa (sursa la fiecare), pentru scaderile importante
ale CNN Fear & Greed (SUA) din septembrie 2020 incoace; EVENTS_EU: la fel, pentru indicele european estimat. Fereastra (start, end) acopera scaderea, de la varful dinainte pana la minim.
detect_drops: gaseste automat scaderile mari din istoric. Cele fara explicatie in EVENTS primesc titluri de
stiri din zilele respective (Google News, in engleza), pana se adauga o explicatie verificata aici."""
import textwrap
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta

import requests
import streamlit as st

KINDS = {
    "geo": {"RO": "Geopolitic", "EN": "Geopolitical"},
    "trade": {"RO": "Comerț / tarife", "EN": "Trade / tariffs"},
    "econ": {"RO": "Economic", "EN": "Economic"},
    "fed": {"RO": "Dobânzi / Fed", "EN": "Rates / Fed"},
    "fin": {"RO": "Financiar", "EN": "Financial"},
    "health": {"RO": "Pandemie", "EN": "Pandemic"},
    "tech": {"RO": "Tehnologie / AI", "EN": "Tech / AI"},
    "market": {"RO": "Piață", "EN": "Market"},
    "politics": {"RO": "Politic", "EN": "Political"},
    "energy": {"RO": "Energie", "EN": "Energy"},
}
REGION_LABEL = {"eu": {"RO": "Europa", "EN": "Europe"}}


def _e(start, end, kinds, ro, en, src, src2=None, region="us"):
    return {"start": date.fromisoformat(start), "end": date.fromisoformat(end), "kinds": kinds,
            "RO": ro, "EN": en, "src": src, "src2": src2, "region": region}


def _eu(*args, **kw):
    return _e(*args, region="eu", **kw)


EVENTS = [
    _e("2020-09-02", "2020-09-08", ["market"],
       "Corecție la acțiunile tech după un raliu record: Nasdaq −5% pe 3 septembrie. Analiștii au pus-o pe seama "
       "luării profitului și a evaluărilor prea mari, fără un declanșator clar.",
       "Tech correction after a record rally: Nasdaq −5% on September 3. Analysts blamed profit-taking and "
       "stretched valuations, with no clear trigger.",
       "https://www.axios.com/2020/09/04/stocks-down-nasdaq-tech-markets"),
    _e("2020-10-05", "2020-10-30", ["health", "geo"],
       "Val nou de COVID-19 (spitalizări în creștere, teama de noi restricții), lipsa pachetului de stimulente și "
       "incertitudinea alegerilor din SUA; S&P 500 −3,5% pe 28 octombrie.",
       "New COVID-19 wave (rising hospitalizations, fear of new lockdowns), no stimulus bill and US election "
       "uncertainty; S&P 500 −3.5% on October 28.",
       "https://www.pbs.org/newshour/economy/sp-500-sinks-3-5-percent-as-surging-virus-cases-threaten-shutdowns"),
    _e("2021-01-25", "2021-01-29", ["market", "fed"],
       "Episodul GameStop/AMC: fondurile care pariau pe scădere au vândut alte acțiuni ca să-și acopere pierderile, "
       "iar Fed a semnalat prudență; cea mai mare scădere zilnică din ultimele trei luni (27 ianuarie).",
       "The GameStop/AMC squeeze: funds betting on declines sold other stocks to cover losses, and the Fed sounded "
       "cautious; the biggest daily drop in three months (January 27).",
       "https://fortune.com/2021/01/27/gamestop-gme-price-stock-market-short-squeeze-reddit-sp-500-spx-dow-jones-djia/"),
    _e("2021-04-29", "2021-05-13", ["econ", "fed"],
       "Inflația din aprilie a ieșit 4,2% față de 3,6% așteptat; teama că Fed va crește dobânzile mai devreme. "
       "S&P 500 −2,1% pe 12 mai.",
       "April inflation came in at 4.2% vs 3.6% expected; fear that the Fed would raise rates sooner. "
       "S&P 500 −2.1% on May 12.",
       "https://www.cbsnews.com/news/stocks-down-inflation-investors-2021-05-12"),
    _e("2021-06-25", "2021-07-20", ["health"],
       "Varianta Delta: cazurile de COVID-19 cresc din nou în SUA; Dow −726 de puncte pe 19 iulie, cea mai proastă "
       "zi a anului până atunci.",
       "The Delta variant: COVID-19 cases rise again in the US; Dow −726 points on July 19, the worst day of the "
       "year so far.",
       "https://www.nbcnews.com/business/business-news/dow-drops-700-points-fears-covid-rebound-n1274356"),
    _e("2021-08-13", "2021-08-20", ["fed"],
       "Minutele Fed arată că banca centrală se pregătește să reducă achizițiile de obligațiuni (tapering) chiar din "
       "2021; teama unei repetări a „taper tantrum” din 2013.",
       "Fed minutes show the central bank preparing to taper bond purchases as soon as 2021; fear of a repeat of "
       "the 2013 taper tantrum.",
       "https://www.kiplinger.com/investing/stocks/603305/stock-market-today-081821-fed-signals-pare-back-stimulus-2021"),
    _e("2021-08-30", "2021-09-21", ["geo", "fin", "fed"],
       "Criza Evergrande (China): teama de falimentul dezvoltatorului imobiliar și de contagiune, plus disputa "
       "plafonului datoriei SUA și retragerea stimulentelor Fed; Dow −614 puncte pe 20 septembrie.",
       "The Evergrande crisis (China): fear of the property developer's default and contagion, plus the US debt "
       "ceiling fight and the Fed's stimulus wind-down; Dow −614 points on September 20.",
       "https://www.npr.org/2021/09/20/1038944385/china-evergrande-wall-street-stocks-selloff"),
    _e("2021-11-09", "2021-12-01", ["health"],
       "Varianta Omicron, numită de OMS „foarte transmisibilă”: zboruri suspendate, petrolul −10 $/baril; "
       "Dow −905 puncte pe 26 noiembrie.",
       "The Omicron variant, called \"highly transmissible\" by the WHO: flights suspended, oil −$10/barrel; "
       "Dow −905 points on November 26.",
       "https://www.pbs.org/newshour/economy/stocks-sink-on-new-covid-variant-dow-loses-905-points"),
    _e("2022-01-03", "2022-01-28", ["fed", "geo"],
       "Fed anunță prima creștere de dobândă pentru martie și o înăsprire mai rapidă; acțiunile tech scad, iar "
       "tensiunile Rusia–Ucraina țin piețele în alertă. Cel mai prost ianuarie pentru S&P 500 din 2009.",
       "The Fed points to a first rate hike in March and faster tightening; tech stocks fall and Russia–Ukraine "
       "tensions keep markets on edge. The S&P 500's worst January since 2009.",
       "https://www.zacks.com/stock/news/1858177/stock-market-news-for-jan-27-2022"),
    _e("2022-02-14", "2022-03-08", ["geo"],
       "Invazia Rusiei în Ucraina (24 februarie): Nasdaq intră dimineața în bear market, apoi revine după anunțul "
       "sancțiunilor occidentale; bursa de la Moscova pierde până la 50% într-o zi.",
       "Russia invades Ukraine (February 24): the Nasdaq enters a bear market in the morning, then recovers after "
       "Western sanctions are announced; the Moscow exchange loses up to 50% in a day.",
       "https://www.npr.org/2022/02/24/1075861943/stocks-sink-nasdaq-bear-market-russia-ukraine-invasion"),
    _e("2022-04-04", "2022-04-29", ["fed", "econ"],
       "Teama de recesiune din cauza creșterilor agresive de dobândă ale Fed și rezultate slabe la tech; "
       "Nasdaq −4% pe 26 aprilie și cea mai proastă lună din 2008 încoace.",
       "Recession fears from aggressive Fed rate hikes and weak tech results; Nasdaq −4% on April 26 and its "
       "worst month since 2008.",
       "https://www.npr.org/2022/04/26/1094908953/shares-sinkfears-economy-earnings-wall-street"),
    _e("2022-05-03", "2022-05-13", ["econ", "fed", "fin"],
       "Inflația rămâne peste 8% (aprilie: 8,3%) și crește teama că Fed va provoca o recesiune; prăbușirea "
       "stablecoin-ului TerraUSD/Luna trage în jos criptomonedele. Bursa ajunge la minimul din martie 2021.",
       "Inflation stays above 8% (April: 8.3%) and fear grows that the Fed will cause a recession; the "
       "TerraUSD/Luna stablecoin collapse drags crypto down. Stocks hit their lowest since March 2021.",
       "https://www.npr.org/2022/05/09/1097716439/stocks-sink-selloff-wall-street-inflation-recession"),
    _e("2022-06-08", "2022-06-17", ["econ", "fed"],
       "Inflația din mai: 8,6%, maximul ultimelor patru decenii; piața anticipează o creștere a dobânzii cu "
       "0,75 pp (Fed o decide pe 15 iunie). S&P 500 intră în bear market pe 13 iunie.",
       "May inflation at 8.6%, a four-decade high; markets price a 0.75 pp rate hike (the Fed delivers it on "
       "June 15). The S&P 500 enters a bear market on June 13.",
       "https://www.npr.org/2022/06/13/1104552530/stocks-sink-s-p-500-bear-market"),
    _e("2022-09-12", "2022-09-30", ["econ", "fed"],
       "Inflația din august (8,3%) peste așteptări; Fed crește dobânda cu 0,75 pp, la 3–3,25%. S&P 500 −9,3% "
       "în septembrie.",
       "August inflation (8.3%) above expectations; the Fed raises rates by 0.75 pp to 3–3.25%. S&P 500 −9.3% in "
       "September.",
       "https://rothschildandco.com/en/newsroom/insights/2022/10/wealth-management-monthly-market-summary-september-2022"),
    _e("2023-03-03", "2023-03-16", ["fin"],
       "Criza bancară: prăbușirea Silicon Valley Bank și Signature Bank, apoi problemele Credit Suisse "
       "(15 martie) reaprind teama de contagiune.",
       "Banking crisis: the collapse of Silicon Valley Bank and Signature Bank, then Credit Suisse's troubles "
       "(March 15) revive contagion fears.",
       "https://www.cbsnews.com/news/credit-suisse-stocks-down-banks-2023-03-15"),
    _e("2023-09-05", "2023-09-27", ["fed"],
       "Fed menține dobânda, dar semnalează „mai sus pentru mai mult timp” și mai puține reduceri în 2024; "
       "randamentul la 10 ani urcă la 4,57%, plus riscul de shutdown și petrolul scump.",
       "The Fed holds rates but signals \"higher for longer\" and fewer cuts in 2024; the 10-year yield climbs to "
       "4.57%, plus shutdown risk and pricier oil.",
       "https://www.bnnbloomberg.ca/asia-stocks-face-headwinds-from-wall-street-slide-markets-wrap-1.1974207"),
    _e("2024-04-04", "2024-04-22", ["econ", "geo"],
       "Inflația peste așteptări pentru a treia lună amână reducerile de dobândă (randament la 10 ani peste 4,5%), "
       "iar atacul direct al Iranului asupra Israelului (13 aprilie) adaugă tensiune.",
       "Inflation above expectations for a third month pushes back rate cuts (10-year yield above 4.5%), and "
       "Iran's direct attack on Israel (April 13) adds tension.",
       "https://www.nbcnews.com/business/markets/dow-tumbles-475-points-sp-500-suffers-worst-day-january-inflation-woes-rcna147647"),
    _e("2024-07-15", "2024-08-08", ["fin", "econ"],
       "Lichidarea pozițiilor „carry trade” finanțate în yeni, după creșterea dobânzii în Japonia, plus teama de "
       "recesiune după un șomaj de 4,3% în SUA; Nikkei −12% pe 5 august.",
       "Unwinding of yen-funded carry trades after Japan's rate hike, plus recession fears after US unemployment "
       "rose to 4.3%; Nikkei −12% on August 5.",
       "https://fortune.com/2024/08/05/5-reasons-stocks-down-global-stock-market-rout/"),
    _e("2024-11-26", "2024-12-20", ["fed"],
       "Fed taie dobânda, dar anunță doar două reduceri în 2025 (față de patru); randamentele cresc, Dow −1.123 "
       "de puncte pe 18 decembrie, a zecea zi la rând de scădere.",
       "The Fed cuts rates but projects only two cuts in 2025 (down from four); yields rise, Dow −1,123 points on "
       "December 18, its tenth straight losing day.",
       "https://www.pbs.org/newshour/economy/stocks-fall-sharply-after-federal-reserve-signals-fewer-rate-cuts-than-expected-for-2025"),
    _e("2025-02-19", "2025-03-03", ["trade", "econ", "tech"],
       "Tarifele SUA (25% pentru Mexic și Canada, confirmate de la 4 martie), încrederea consumatorilor la minimul "
       "din 2021 și rezultate Nvidia sub așteptările pieței; Nasdaq −2,8% pe 27 februarie.",
       "US tariffs (25% on Mexico and Canada, confirmed from March 4), consumer confidence at its lowest since "
       "2021 and Nvidia results below market hopes; Nasdaq −2.8% on February 27.",
       "https://www.nasdaq.com/articles/chip-stock-weakness-and-tariff-angst-sink-stocks"),
    _e("2025-03-25", "2025-04-09", ["trade", "geo"],
       "Tarifele „Liberation Day” (2 aprilie): S&P 500 −4,8% pe 3 aprilie și circa −10,5% în două zile, cea mai "
       "mare scădere din 2020. Pe 9 aprilie, pauza de 90 de zile la tarife aduce o revenire de 9,5%.",
       "The \"Liberation Day\" tariffs (April 2): S&P 500 −4.8% on April 3 and about −10.5% in two days, the "
       "biggest drop since 2020. On April 9 a 90-day tariff pause brings a 9.5% rebound.",
       "https://www.pbs.org/newshour/economy/u-s-stock-market-tumbles-the-day-after-trumps-major-tariff-announcement"),
    _e("2025-10-08", "2025-10-20", ["trade", "geo"],
       "Trump anunță tarife de 100% pentru China după restricțiile Beijingului la exportul de pământuri rare "
       "(10 octombrie); acțiunile de cipuri −6%, cea mai proastă zi din aprilie încoace.",
       "Trump announces 100% tariffs on China after Beijing restricts rare earth exports (October 10); chip "
       "stocks −6%, the worst day since April.",
       "https://www.pbs.org/newshour/economy/wall-street-tumbles-in-its-worst-day-since-april-after-trump-threatens-more-tariffs-on-china"),
    _e("2025-10-29", "2025-11-21", ["tech", "fed"],
       "Teama de o bulă AI (evaluări comparate cu bula dot-com), îndoieli privind reducerea dobânzii Fed în "
       "decembrie și prăbușirea criptomonedelor; nici rezultatele bune ale Nvidia nu au oprit scăderea.",
       "AI bubble fears (valuations compared with the dot-com bubble), doubts about a December Fed cut and a crypto "
       "crash; even Nvidia's strong results did not stop the slide.",
       "https://fortune.com/2025/11/18/u-s-stocks-follow-asia-europe-down-on-fear-that-nvidia-other-superstars-are-overvalued/"),
    _e("2026-01-28", "2026-02-06", ["tech"],
       "Teama că inteligența artificială va afecta afacerile firmelor de software și de cipuri: vânzări masive în "
       "tech, volatilitatea (VIX) urcă peste 22.",
       "Fear that AI will disrupt software and chip companies' businesses: heavy tech selling, volatility (VIX) "
       "rises above 22.",
       "https://www.cnbc.com/2026/02/04/stock-market-today-live-updates.html"),
    _e("2026-02-25", "2026-03-31", ["geo", "econ"],
       "Conflictul SUA–Iran: petrol scump și amenințări la transportul prin strâmtoarea Ormuz, randamente în "
       "creștere de teama inflației; cea mai proastă lună pentru bursele globale din ultimii ani.",
       "The US–Iran conflict: expensive oil and threats to shipping through the Strait of Hormuz, rising yields on "
       "inflation fears; the worst month for global stocks in years.",
       "https://www.janushenderson.com/en-gb/institutional/article/market-moves-themes-that-mattered-march-2026/"),
    _e("2026-05-14", "2026-06-12", ["econ", "fed", "geo", "tech"],
       "Inflația din aprilie peste așteptări (energia scumpă din războiul cu Iranul) și randamente în creștere; pe "
       "5 iunie, raportul locurilor de muncă din mai, mult peste așteptări, alimentează pariurile pe o creștere a "
       "dobânzii Fed, iar acțiunile de cipuri și AI (Nvidia) conduc scăderea, pe fondul tensiunilor SUA–Iran.",
       "April inflation above expectations (expensive energy from the Iran war) and rising yields; on June 5 a May "
       "jobs report far above expectations fuels bets on a Fed rate hike, and chip and AI stocks (Nvidia) lead the "
       "fall amid US–Iran tensions.",
       "https://finance.yahoo.com/markets/stocks/articles/stocks-drop-ai-rally-pauses-013941709.html"),
    _e("2026-08-24", "2026-09-17", ["geo", "tech", "fed"],
       "Escaladarea războiului SUA–Iran duce petrolul Brent peste 100 $/baril (9 septembrie); pe 14 septembrie, "
       "șefii Anthropic, OpenAI și SpaceX cer încetinirea dezvoltării AI, iar acțiunile de cipuri pierd aproape 6%; "
       "în plus, piața se teme de o creștere a dobânzii Fed.",
       "The US–Iran war escalates and Brent oil tops $100 a barrel (September 9); on September 14 the heads of "
       "Anthropic, OpenAI and SpaceX call for slowing AI development and chip stocks lose almost 6%; markets also "
       "fear a Fed rate hike.",
       "https://www.bnnbloomberg.ca/markets/2026/09/09/us-stocks-fall-on-wall-street-as-oil-prices-jump-above-us100-a-barrel-after-us-and-iran-war-escalates/",
       "https://www.cnbc.com/2026/09/14/ai-stocks-slowdown-amodei-altman.html"),
    _e("2026-10-06", "2026-10-31", ["tech", "econ"],
       "Îngrijorări că investițiile uriașe în AI nu aduc încă profit (ex. fluxul de numerar negativ al Alphabet), "
       "plus petrol scump, dobânzi și inflație persistente; Nasdaq −5,3% în octombrie.",
       "Worries that huge AI spending is not yet paying off (e.g. Alphabet's negative free cash flow), plus "
       "expensive oil, rates and sticky inflation; Nasdaq −5.3% in October.",
       "https://www.nbcnews.com/business/markets/anthropic-shares-markets-selloff-nasdaq-rcna610394"),
    _e("2026-11-03", "2026-11-24", ["geo", "tech", "fed"],
       "După alegerile de la jumătatea mandatului din SUA, teama că noul Congres va încetini construcția de centre "
       "de date AI (S&P 500 −4,4% pe 5 noiembrie); apoi listarea Anthropic, scăderea Nvidia și inflația care nu "
       "cedează duc S&P 500 în corecție (20 noiembrie).",
       "After the US midterm elections, fear that the new Congress will slow AI data-center construction (S&P 500 "
       "−4.4% on November 5); then the Anthropic IPO, Nvidia's slump and stubborn inflation push the S&P 500 into "
       "a correction (November 20).",
       "https://www.cnbc.com/2026/11/20/sp-500-correction-market-sell-off.html"),
]


# Scaderile indicelui Fear & Greed European (eu_sentiment) cu motiv propriu: cele fara corespondent in SUA sau cu alt
# motiv decat in SUA. Pentru celelalte, indicele european foloseste explicatiile din EVENTS (cauza a fost globala).
EVENTS_EU = [
    _eu("2020-09-01", "2020-09-28", ["health"],
        "Al doilea val de COVID în Europa și teama de noi carantine (Marea Britanie ia în calcul o a doua carantină "
        "națională): STOXX 600 −3,2% pe 21 septembrie, cea mai mare scădere din iunie; turismul și băncile conduc "
        "scăderea.",
        "Europe's second COVID wave and fear of new lockdowns (the UK weighs a second national lockdown): STOXX 600 "
        "−3.2% on September 21, the biggest drop since June; travel and banks lead the fall.",
        "https://uk.finance.yahoo.com/news/lockdown-worries-knock-european-stocks-073850261.html"),
    _eu("2021-11-04", "2021-12-03", ["health"],
        "Al patrulea val de COVID și carantina din Austria (19 noiembrie), apoi varianta Omicron: STOXX 600 −3,7% pe "
        "26 noiembrie, cea mai proastă zi din iunie 2020; turismul −8,8%, băncile −6,9%.",
        "The fourth COVID wave and Austria's lockdown (November 19), then the Omicron variant: STOXX 600 −3.7% on "
        "November 26, its worst day since June 2020; travel −8.8%, banks −6.9%.",
        "https://www.investing.com/news/stock-market-news/european-shares-tumble-on-fears-over-new-virus-variant-2690654",
        "https://www.irishtimes.com/business/markets/austrian-covid-lockdown-hits-european-stocks-1.4733508"),
    _eu("2022-06-20", "2022-07-06", ["energy", "econ", "geo"],
        "Criza gazului: livrările rusești reduse și grevele de pe câmpurile de gaze din Norvegia amenință "
        "aprovizionarea, crește teama de recesiune în zona euro; pe 5 iulie euro coboară la minimul din 2002.",
        "The gas crisis: reduced Russian supplies and strikes at Norwegian gas fields threaten supply, and euro area "
        "recession fears grow; on July 5 the euro falls to its lowest since 2002.",
        "https://uk.news.yahoo.com/european-stock-markets-tumble-rising-144747906.html",
        "https://www.malaymail.com/news/money/2022/07/12/european-shares-slip-on-fears-of-energy-supply-shortage/17037"),
    _eu("2023-05-05", "2023-06-01", ["econ"],
        "Germania intră în recesiune tehnică (contracție în primul trimestru), iar datele slabe din China lovesc "
        "acțiunile de lux și auto; plus disputa plafonului datoriei SUA. STOXX 600 are cea mai mare scădere lunară a "
        "anului (mai).",
        "Germany slips into a technical recession (Q1 contraction) and weak Chinese data hit luxury and car stocks; "
        "plus the US debt ceiling fight. The STOXX 600 posts its biggest monthly drop of the year (May).",
        "https://sg.finance.yahoo.com/news/european-shares-touch-two-month-072430913.html"),
    _eu("2023-07-27", "2023-08-21", ["econ", "fin"],
        "Criza imobiliară din China (Country Garden) și randamentele în creștere ale obligațiunilor: STOXX 600 la "
        "minimul ultimelor șase săptămâni, a treia săptămână la rând de scădere (18 august).",
        "China's property crisis (Country Garden) and rising bond yields: STOXX 600 at a six-week low, a third "
        "straight weekly loss (August 18).",
        "https://investing.com/news/economy/european-shares-open-lower-as-rate-jitters-china-woes-loom-large-3157093"),
    _eu("2024-06-05", "2024-06-18", ["politics"],
        "Macron dizolvă Adunarea Națională după alegerile europene (9 iunie): teama unui guvern de extremă dreaptă; "
        "CAC 40 −6,2% într-o săptămână, cea mai mare scădere din martie 2022, băncile franceze −13–16%.",
        "Macron dissolves the National Assembly after the EU elections (June 9): fear of a far-right government; "
        "CAC 40 −6.2% in a week, the biggest drop since March 2022, French banks −13–16%.",
        "https://bnnbloomberg.ca/macron-election-call-sends-french-markets-to-worst-week-in-years-1.2085269"),
    _eu("2024-10-11", "2024-11-05", ["tech"],
        "ASML raportează comenzi la jumătate din așteptări și își reduce prognozele (15 octombrie): acțiunea −16%, "
        "cea mai mare scădere din 1998, tech −6,5%; a doua zi dezamăgesc și rezultatele LVMH (lux).",
        "ASML reports orders at half of expectations and cuts its outlook (October 15): shares −16%, the biggest drop "
        "since 1998, tech −6.5%; the next day LVMH's results (luxury) disappoint too.",
        "https://www.kitco.com/news/off-the-wire/2024-10-15/tech-stocks-hurt-stoxx-600-asml-logs-biggest-one-day-drop-26-years"),
    _eu("2024-11-06", "2024-11-28", ["trade"],
        "După victoria lui Trump, teama de tarife pentru exportatorii europeni: producătorii auto conduc scăderile "
        "(Stellantis −4,8%, Volkswagen −2,4% pe 26 noiembrie) după amenințările cu tarife pentru China, Mexic și Canada.",
        "After Trump's win, fear of tariffs on European exporters: carmakers lead the losses (Stellantis −4.8%, "
        "Volkswagen −2.4% on November 26) after tariff threats against China, Mexico and Canada.",
        "https://investing.com/news/stock-market-news/auto-stocks-lead-losses-in-europe-on-trumps-tariff-risk-3741457"),
    _eu("2025-06-12", "2025-06-24", ["geo", "energy"],
        "Războiul Israel–Iran: loviturile israeliene asupra instalațiilor nucleare iraniene (13 iunie), apoi intrarea "
        "SUA în conflict (22 iunie); petrolul crește, STOXX 600 la minimul ultimelor șapte săptămâni.",
        "The Israel–Iran war: Israeli strikes on Iran's nuclear sites (June 13), then the US joins the conflict "
        "(June 22); oil rises and the STOXX 600 hits a seven-week low.",
        "https://www.hl.co.uk/shares/stock-market-news/market-reports/europe-close-stoxx-600-hits-one-month-low-after-israeli-airstrikes-on-iran",
        "https://www.hl.co.uk/shares/stock-market-news/market-reports/archive/europe-close-stocks-hit-seven-week-low-as-us-enters-middle-east-conflict"),
    _eu("2025-08-18", "2025-09-09", ["politics"],
        "Criza politică din Franța: premierul Bayrou cere vot de încredere pentru planul de reduceri bugetare "
        "(25 august) și îl pierde pe 8 septembrie; băncile franceze −6%, randamentul la 10 ani al Franței la maximul "
        "din martie.",
        "France's political crisis: PM Bayrou calls a confidence vote on his budget-cut plan (August 25) and loses it "
        "on September 8; French banks −6%, France's 10-year yield at its highest since March.",
        "https://www.ig.com/uk/news-and-trade-ideas/french-markets-tumble-as-political-crisis-deepens-250826"),
    _eu("2026-04-16", "2026-05-13", ["geo", "trade", "econ"],
        "Războiul SUA–Iran amenință armistițiul (o navă iraniană lovită pe 20 aprilie), Germania își înjumătățește "
        "prognoza de creștere din cauza conflictului (22 aprilie), iar pe 4 mai revin amenințările cu tarife între SUA "
        "și UE (STOXX 600 −1%).",
        "The US–Iran war threatens the ceasefire (an Iranian ship disabled on April 20), Germany halves its growth "
        "forecast because of the conflict (April 22), and on May 4 US–EU tariff threats return (STOXX 600 −1%).",
        "https://www.cnbc.com/2026/04/22/european-markets-stoxx-600-ftse-dax-iran-latest-news-oil-price.html",
        "https://www.cnbc.com/2026/05/04/european-markets-stoxx-600-ftse-dax-cac-iran-latest-news.html"),
]


def event_for(day, region="us"):
    """Explicatia verificata care acopera ziua (date sau datetime); None daca nu exista.
    region="eu": intai motivele europene (EVENTS_EU), apoi cele globale/americane (EVENTS)."""
    d = day.date() if isinstance(day, datetime) else day
    for ev in (EVENTS_EU + EVENTS) if region == "eu" else EVENTS:
        if ev["start"] <= d <= ev["end"]:
            return ev
    return None


def detect_drops(points, min_drop=25, max_trough=35, max_days=15):
    """Scaderile mari: de la un varf, cel putin min_drop puncte in cel mult max_days puncte (zile), pana la un
    minim de cel mult max_trough. Intoarce [(varf_dt, varf, minim_dt, minim)], cele mai vechi primele."""
    out, i, n = [], 0, len(points)
    while i < n:
        best = None
        for j in range(i + 1, min(n, i + max_days + 1)):
            if points[i][1] - points[j][1] >= min_drop and (best is None or points[j][1] < points[best][1]):
                best = j
        if best is None:
            i += 1
            continue
        k = best  # scaderea poate continua cateva zile dupa prag
        while k + 1 < n and points[k + 1][1] <= points[k][1] + 1 and (points[k + 1][0] - points[best][0]).days < 10:
            k += 1
        low = min(range(best, k + 1), key=lambda x: points[x][1])
        high = max(range(i, best + 1), key=lambda x: points[x][1])
        if points[low][1] <= max_trough:
            out.append((points[high][0], points[high][1], points[low][0], points[low][1]))
        i = low + 1
    return out


_NEWS = "https://news.google.com/rss/search"
# titluri care spun explicit ca bursa scade (testat: "Wall Street" singur aducea articole fara legatura)
_NEWS_QUERY = 'stocks (fall OR falls OR tumble OR slide OR selloff OR "sell-off" OR plunge OR drop)'


_NEWS_QUERY_EU = '("European stocks" OR "European shares" OR "STOXX 600") (fall OR falls OR slide OR tumble OR drop OR slump)'


@st.cache_data(ttl=7 * 86400, show_spinner=False)
def news_headlines(start, end, limit=4, region="us"):
    """Titluri de stiri despre bursa din intervalul [start, end] (date), de la Google News; [] la eroare.
    region="eu": titluri despre bursele europene."""
    query = _NEWS_QUERY_EU if region == "eu" else _NEWS_QUERY
    q = f"{query} after:{start - timedelta(days=1):%Y-%m-%d} before:{end + timedelta(days=1):%Y-%m-%d}"
    try:
        r = requests.get(_NEWS, params={"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}, timeout=8)
        r.raise_for_status()
        root = ET.fromstring(r.content)
    except (requests.RequestException, ET.ParseError):
        return []
    out = []
    for item in root.iter("item"):
        title, link = (item.findtext("title") or "").strip(), (item.findtext("link") or "").strip()
        if title and title not in (o[0] for o in out):
            out.append((title, link))
        if len(out) >= limit:
            break
    return out


def kinds_label(ev, lang):
    kinds = " · ".join(KINDS[k][lang] for k in ev["kinds"])
    region = REGION_LABEL.get(ev.get("region"))
    return f"{region[lang]}: {kinds}" if region else kinds


def hover_text(ev, lang, width=62):
    """Textul din popup-ul graficului: tipul si motivul, rupt pe randuri (Plotly nu rupe singur)."""
    body = "<br>".join(textwrap.wrap(ev[lang], width))
    return f"<b>{kinds_label(ev, lang)}</b><br>{body}"
