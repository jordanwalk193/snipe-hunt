# Changelog

Snipe Hunt follows [semantic versioning](https://semver.org). The API snapshot
(`"api": 1`) is the contract with the Home Assistant integration: new keys may
appear in any release; renaming or removing one needs a new API version.

## Unreleased

### Fixed
- **A listing that is still up has not just sold.** eBay's sold count on a Buy It
  Now is for the listing's whole life, so a listing up for years with copies left
  was recorded as a fresh sale at today's asking price, and cheap copies of the
  card then looked like steals. A listing still in stock is now a sale only when
  its count rises between two looks (`seen.sold_qty`; the first look only
  remembers it), and it stays watched. `python -m snipehunt.sales standing`
  re-reads the Buy It Now sales already on record and takes back the ones whose
  listing is still up.
- **Ledger jackpots need the card number.** The no-Claude jackpot lane priced a
  listing from any sales its title words matched. It now uses only sales that
  print the same card number as the listing (none, or a mistyped one, prices
  nothing), never the listing's own sale, and the lower sale when there are two.
- **Slabs from smaller graders are slabs.** GMA, PGI, TAG, HGA, CSG, AGS, ISA and
  KSA grades were missed, so those slabs counted as raw cards and priced the raw
  card at several times its going rate. Each is now its own grade
  (`sales.OTHER_GRADE`), only with a grade number after the name, so "price tag"
  is not a slab.
- **A title that names no card prices nothing.** A sale titled only with the
  player, team and "RC Rookie Refractor" (no year, card number or set) was a
  ledger card any other vague Refractor could price from. Such sales
  (`sales.identifiable`) are still kept and listed, but are never a ledger card,
  a comp, a "last sold", a price history or a missed steal.
- **Chrome-only inserts are one card again, whether the title says Chrome or not.**
  The paper-vs-Chrome fix below counted every title without "chrome" as paper, so
  "2022 Bowman #HIFI-15 Hi-Fi Futures" and "... Hi-Fi Futures Chrome #HIFI-15"
  became two cards. Now a bare title counts as paper only when its card number is
  one paper and Chrome both print (plain numbers, BD-, PD-:
  `sales.SHARED_PREFIXES`); a prefix only one print uses (HIFI, BTP, BCP, US...)
  already says which card it is. Sapphire, Optic and 1st Edition must still agree,
  and a title saying "paper" never matches one saying "Chrome". `history` buckets
  by the other print marks and checks Chrome against paper per group.
- **Paper cards no longer price from Chrome sales.** A PSA 10 paper Bowman Draft
  slab could be valued at a PSA 10 Chrome sale of the same card: the titles
  shared enough words, and the same-number-and-year shortcut never looked at
  them. Chrome, paper, Sapphire, Optic and 1st Edition are now separate prints
  (`sales.product`, `sales.different_product`, one list in
  `sales.PRODUCT_WORDS`), checked by every matcher: `ledger._alike` (ledger
  cards and `ledger.find`), `sales._same` (history, last sold, alert grouping,
  overvalued marks), `sales._closeness` before its shortcut (comps and
  `ledger_comps`), `find_missed` and `ledger.match_row`. A title that says
  neither "chrome" nor "paper" counts as paper, unless it has a Chrome-only
  finish (Refractor, X-fractor, Mojo, Atomic, Lava, RayWave, Sapphire): then it
  counts as Chrome. A named Chrome insert in the inventory still matches sale
  titles that drop "Chrome" when its card number matches.

### Changed
- **Aftermarket autographs are never jackpots.** A listing that says auto now gets
  one eBay item read (`autocheck.py`, 25 a run, once per listing) so its
  description can say whether the signature is the maker's. Signed in person or
  by mail ("aftermarket", "IP", "TTM", "no COA", ...) means it is priced as the
  base card plus a little (at most $10 without IP sales), capped at yellow, and
  never a jackpot, bid-now, steal or alert. **Jackpots and bid-nows on an
  autograph now need proof it is certified** (the description, an auto card code,
  or the maker as authenticator); an auto nothing proves, under a quarter of its
  value, is capped at yellow (`auto_unverified`). A print run only the scorer's
  card name claims is `serial_unconfirmed`: no jackpot and no "hidden" edge.
  A JSA, PSA/DNA or BAS signature counts as aftermarket; "certified" alone is
  not proof. A seller's "no IP autos here" doesn't flag a listing. A listing
  that says auto waits one run for its description when the 25 reads are used
  up, and stored picks take a read that came after them. The mid-tier lane
  never alerts a doubted auto, and the print-run check applies to autographs only.

### Added
- **Pictures of the cards you own.** `card_art.py` gives each inventory row with
  an eBay item number the photo from the listing it was bought from: the ledger's
  picture when it has one, otherwise an eBay item read (25 a run, in its own
  `art` lane, the first cut when the day's cap runs low; misses are retried
  weekly). A card with no listing falls back to a sale of the same card. The
  snapshot's `cards` gain `i` (picture), `if` (`own` or `same`), `e` (item
  number) and `h` (the ledger's last 12 sales of the card: date, total, item).
  The dashboard uses them for its binder wall, card sheet and crown jewels.
- **`arrived` action.** Cards in the mail you have in hand move to Delivered, or
  straight to In binder with `"binder": true`: cheap cards often ship untracked,
  so no delivery email ever moves them on.
- **More detail for the dashboard.** `record.recent_losses` gain `item_id`,
  `sold` (what it went for, from the ledger), `image` and `my_max`; Hall of Fame
  rows, `collection.priciest` rows and `pipeline.unpaid` groups carry inventory
  ids (`id` / `ids`) so the dashboard can show their pictures.

### Changed
- **The ledger is much faster, with the same answers.** Title words, card keys
  and numbers are kept per title, and the price history, ledger cards, `last_sold`
  and `ledger_comps` compare a title only with the sales that could be the same
  card. On a 2,000-sale ledger a dashboard snapshot went from 26 s to about 1 s
  (price history alone 19 s to 0.3 s), and the jackpot ledger pass, the snipe
  checker, lowball and offers spend a fraction of the time they did.
- **A card is worth the median of its newest three sales** (`ledger.value`), in
  the collection's worth, the binder, the Hall of Fame and Big money. The newest
  sale alone let one mis-titled sale make a $2 card look like a $25 one.

- **Ledger jackpots, a mega tier, a critical alert and a Home Assistant event.**
  `jackpot.scan` prices every live listing from the ledger alone (two or more
  fresh sales of exactly the card, a sure match for the player or team, no
  lots), `verify` reads each candidate on eBay before anything is sent (one
  fresh item read each, eight a run), and `ledger_run` keeps the live ones in
  kv `ledger_jackpots`. It runs after each hourly run's alerts and in the fast
  lane, with no Claude call. A card already in the inventory
  (`snipecheck.owned_copy`) is flagged `owned` ("grab it to flip or trade").
  `jackpot.level` is "mega" for a $40+ card at 10% of its value or less:
  title "🚨🚨 HOLY SH*T", sent with `notify.send(critical=True)` (an iOS
  critical alert, Android's alarm channel; urgent on ntfy as before). Every
  jackpot alert fires a Home Assistant event, `snipe_hunt_jackpot`
  (`notify.fire_event`). The snapshot's `jackpots` include the ledger ones, and
  picks carry `jackpot_level`, `ledger_only`, `owned` and `comps` when set.
- **What a pick costs now, as a share of its value.** Each snapshot pick has
  `share_now` (paying now, an auction at its current bid, shipping counted,
  over the value), and the snapshot has `fold_share`, a new setting (0.40,
  0.2 to 1.0) for where the dashboard folds picks away as close to market.
  Display only: nothing about scoring or alerts changes.
- **Long shots.** A new setting, `long_shot_value`: an auction of a card worth
  more than it almost never goes for the bot's max (on the bot this came from,
  1 snipe in 32 over $50 won in five weeks), so `score.apply_caps` caps it at
  yellow and marks it `long_shot` (in the snapshot too). Want-list cards and
  Buy It Nows keep their tier; the max and jackpots are unchanged. Off (0) in
  player mode; steals mode starts it at $50 (`[steals] long_shot_value`), and
  Home Assistant can set it (0 to 1000).
- **A warning before the Claude login lapses.** A Claude CLI signed in with
  `claude auth login` stops working after a few weeks, and every job fails
  until someone signs in again. `snipehunt/authcheck.py` reads `claude auth
  status`: the daily job sends one phone alert a day from five days before
  the login ends (or once it has lapsed), with what to do, and the hourly job
  keeps the reading for the dashboard (`status.claude_login`). With
  `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`, a new optional secret)
  or `ANTHROPIC_API_KEY` set there is nothing to check.
- **What each Claude call took.** Every `claude -p` call logs one line (what
  it was for, cost, turns, web searches, tokens in and out with the cached
  part, seconds), keeps the last 400 in the state database (kv `claude_log`),
  and counts turns, web searches and tokens per job per day. The weekly
  self-review adds Claude calls, cost per call, web searches per call and
  listings skipped by the ledger.
- **Steals mode: the ledger screens listings before Claude does.** In steals
  mode a pick must cost less than its going rate, so a listing already asking
  more than its recorded sales say the card is worth (shipping counted the
  same way) can never be one. `score.priced_out` marks such listings scored
  with no pick and no Claude call; autographs, graded cards and print runs of
  99 or fewer are always sent. Player mode sends every listing, as before.
- **The scoring prompt is sent in two halves, so most of it is cached.** The
  rules, preferences, want list and inventory are the same on every call: they
  now go in the system prompt (`score.prompt_halves`, `system_for_scoring`),
  which the API serves from its cache for a while after each call, at a tenth
  of the price. The batch (lookup budget, sold prices, what was learned, the
  listings and the reply format) is the message. The words are the same as
  before (`build_prompt` still returns them in one piece); a test checks the
  two halves hold exactly its lines. `ask_json` and `ask_claude` take
  `system=`. In team mode the inventory is cut to each batch, so less is cached.
- **Keeping the cache warm between hourly runs (optional).** The cache lasts
  about an hour and the runs are an hour apart. `python -m snipehunt.jobs
  warm` makes one tiny call with the same system prompt and tools, and
  `deploy/snipe-hunt-warm.service` and `.timer` run it at half past each hour
  for a setup without Docker (about $0.03 a call). Player mode only.
- **A pick leaves the board once its very card is bought.** A pick is scored
  once, but the inventory moves on: `snipecheck.bought` finds the inventory row
  that is the same card (`owned_copy`: same year, number, parallel, print run,
  graded or raw, and now the same autograph status) bought after the pick was
  scored, and `snapshot.live_picks` and `notify.deliver` drop such picks. A
  better copy, another colour, or a pick Claude made knowing the card was owned
  all stay. Team names are no longer read as colour parallels ("Red Sox" is not
  a Red), in `owned_copy` and so in the lowball and missed-steal checks too.
- **Vague titles are identified from eBay's item specifics.** A listing whose
  title names no year or set ("PRIZM Rookie Draft Picks Power Surge RC") is one
  nobody finds and Claude can't price: on one collector's record, 94% of such
  auctions closed with one bid or none. `snipehunt/specifics.py` makes one
  read-only item call per vague, affordable listing (table `specifics`, at most
  12 a run, eBay's `item` lane), and appends the card's identity to the title
  in square brackets, so the scoring prompt, the sales ledger, the inventory
  match and the dashboard all see the card. Its picks carry `labels:
  ["VAGUE"]` (the dashboard's 🕵️ pill, v2.27.1). Picks now also keep the
  search `queries` that found them.
- **Lowball snipes follow the ending hour.** Once a three-hour ending block has
  12 endings on record, `lowball.level_for` snipes at that block's own level
  (overnight and daytime endings close far cheaper than evening ones); each
  target carries its `level`.
- **Case hits and priority cards.** An optional `data/casehits.md` lists the
  cards to hunt first (case hits, SSPs, variations, autos, grails, event cards)
  with an eBay search, a kind and a ceiling each. `snipehunt/priority.py`
  searches "case hit" and "ssp" every hourly run plus three rows round-robin
  (lane `priority`, cut at 85% of the daily cap), lifts steals mode's ceiling
  to the row's own for a matching listing (its `skip_words` still apply),
  tells Claude the ceilings, marks the picks `labels: ["PRIORITY"]` for the
  dashboard's 🎯 pill, and sends one alert per new copy listed at or under
  its ceiling (setting `priority_alerts`); a row's first search is silent.
  `Hype` rows, cards titled "SSP" or "case hit" that sell like commons, never
  alert and show as a warning. Snapshot key `priority` (the Home Assistant
  integration's Case hits & priority cards panel, v2.27.0).

### Changed
- **The self-review counts snipes on older picks apart.** In `snipes.by_tier`
  and `by_band`, `sniped` is now the snipes on the stretch's own picks (so it
  matches `sniped_pct`) and the new `sniped_earlier` those on picks made
  before it; snipe_log has one row per auction, so they were never revisions.
- **Sold-price lookups search, they don't fetch pages.** A fetched page is
  tens of thousands of tokens, sent again on every later turn of the call,
  and was most of what a scoring call cost on the bot this came from. Scoring
  and appraisals now get WebSearch only; the new setting `lookup_fetch` (off)
  gives them WebFetch back. Golden `player_settings.json` gains the key.
- **Appraisals search the web only where it matters.** `snipecheck.appraise`
  (Gixen snipes, offers and lowball targets nothing else can price) now gives
  Claude web lookups only for listings whose max, or current bid, is $8 or
  more, and four at most a call; the rest are priced without a search.

### Fixed
- **A card is priced from sales of its own parallel.** The same card number and
  year let Refractor and Sapphire sales price a base card (and the other way
  round). `sales.ledger_comps` now keeps to comps with the listing's parallel
  words; when none sold, the others still price it but at a guess's stars. On
  one collector's 45 days of sales, confident values at 2x or more the real
  price fell by almost half. Missed steals use the same rule and respect
  `max_share`.
- **Held Buy It Now alerts no longer vanish overnight.** A Buy It Now held for
  quiet hours was dropped as "probably sold" once it had been out of a run's
  results for 2 hours, but the deep sweep visits each price band only now and
  then, so live listings it found were often missing for hours. Up to 15 a run
  are now looked up by item number (`notify.looker`) and dropped only when eBay
  says they sold, ended or are out of stock; one that can't be looked up is
  kept up to 2 days.
- **The Google Sheet keeps up with your collection.** It was refreshed only by
  the hourly run, so a win the email sync added could take up to an hour to
  appear. `sheets.after_inventory_change` now pushes as soon as the sync or
  "filed in binder" changes `inventory.csv`, and pushes take a lock so two never
  interleave.
- **A glitch in Claude's JSON no longer costs an hour.** `score.extract_json`
  mends a stray quote inside a title (an 8" x 10" photo), a trailing comma and
  a `//` remark before giving up, and `score.ask_json` asks once more when a
  reply still can't be read (an outage is not retried). One such reply had
  dropped a whole scoring batch, another the lowball refresh.

### Gaps and big money
- **The collection against every card that has sold.** `gaps.py` treats the
  ledger's cards as the market's checklist and matches each inventory row to
  its card by year, number, parallel, print run, autograph and grade
  (`ledger.match_row`, which also splits parallels the word-overlap match used
  to lump together); what is left is a gap, by product family, sized as easy
  fills (usually $6 or less delivered, sold at least twice) and big fish, with
  a live Buy It Now where there is one. Snapshot key `gaps`.
- **Where the big money goes.** `whales.py` puts every sale on a ladder by kind
  (plain, numbered, relic, slab, autograph, 1 of 1), lists the biggest sales
  and the product families that drive prices, calls out sales at three times a
  card's usual price as overpays, measures how much of the money sits in the
  top 5% of sales, and shows which of your cards sit in the money tiers.
  Snapshot key `whales`. The binder list carries each card's ledger value.
  Both are on the Stats tab of the Home Assistant dashboard from v2.26.0.

### The market sweep, and a Hall of Fame
- **The standing market is read, not just the newest page.** `deep.py` pages
  every live auction past the first page each run (so an auction is seen
  within an hour of going live, not in its last half day) and `deep_pages`
  (6) pages of the standing Buy It Nows in price bands, picking up where the
  last run stopped; a full pass takes a day or two. Swept-in listings are
  remembered like any other (price drops on old Buy It Nows show), but only a
  Buy It Now the ledger prices as a steal, or one worth a look by itself, goes
  to Claude, fifteen a run. The lane stops at 80% of the day's eBay calls, and
  `status.deep` says where it is.
- **`brag.hall`: the ten best steals of all time** from the whole collection,
  each card against the ledger's newest sale of the same card (or the bot's
  value for a pick the ledger can't price), with the priced cards' cost against
  their worth, a bot-pick tally and a share-safe text card; the top three are
  in the weekly report.

### Buttons on the alert, and win odds from the ledger
- A single-pick alert now carries ✓ Added to Gixen (auctions), Skip and Open
  buttons (`notify.pick_actions`, Home Assistant `data.actions`); the
  ha-snipe-hunt integration (2.23) turns a tap into the bot's action.
- An auction's max comes from the ledger when it has three or more fresh
  closes of the exact card: the 25th-percentile close less shipping, on odd
  cents, never above Claude's number (`max_ledger`). Every pick with comps
  says its win odds (`win_odds`: how many recorded sales closed at or under
  what you would pay), in the alert and on the dashboard.

### The ledger does more as it grows
- **Lookups only for what the ledger can't price.** Each scoring batch counts
  the listings with recorded sales of the exact card and gives Claude web
  lookups only for the rest (none at all when the ledger covers the batch).
  With three or more comps, the fresh ones (last 180 days) set the price.
- **Trends.** A card sold three or more times in 120 days is compared, its
  last 30 days against the sales before; a 10% move tags its picks (`trend`)
  and the snapshot's `trends` lists the biggest movers up and down.
- **What the collection is worth.** `worth`: every card in the inventory at
  the ledger's newest sale of the same card (what you paid when there is
  none), the week's movers against last week, and the top cards; also in the
  weekly report.
- **Best time by card type.** The ending-hour table is kept per card type
  (base, insert, numbered, auto, graded) and used when it has enough of that
  kind; a pick's `closes.ending_type` says which.
- **Sell-through by seller.** How often a seller's closed auctions sold at
  all; a seller at 50% or under is named in `closes.slow`, on the pick
  (`sells_pct`) and in the alert line.

### Sold prices are kept for good
- The one-year cap on the sold-price ledger is gone: the bot learns from it
  (calibration, where steals happen, comps), so it only grows. Back it up.

### Small things
- The snapshot says whether the bot has a Gixen account (`gixen_account`), so
  the Home Assistant dashboard of a bot without one leaves the snipe panels
  out instead of asking to turn Gixen reading on.
- A client that hangs up mid-answer (Home Assistant restarting) no longer
  leaves a broken-pipe traceback in the API's log.

### Where steals happen, and two more ways in
- A Gixen snipe on a hot seller gets a doubt ("their auctions close ~151% of
  the going rate, a cheapskate max rarely wins here"); the weekly report has a
  "Where steals happen" section, and the self-review sees the numbers.
- **Who sells it and when it ends.** The bot learns from its own ledger how
  auctions close: by seller (a consignor with ten or more sales on record
  against a one-off seller) and by ending hour (daytime against evening).
  Measured on one bot, consignors closed at 136% of the going rate and the
  max won 15% of the time; one-off sellers closed at 82% and it won 44%;
  daytime endings at small sellers closed at 77% with half the bids. Each
  auction pick now says so (`closes`: quiet or hot seller, daytime ending,
  the price it is likely to close at), alerts carry a 🧊/🔥 line, lowball
  snipes skip hot sellers and favour quiet ones, and the snapshot's `closes`
  key sums it up for the dashboard.
- **An auction's Buy It Now.** Some auctions are listed with a Buy It Now
  that vanishes at the first bid. The bot now reads it (`bin_price`), names
  it in the alert, and a cheap one is a jackpot at once rather than only in
  the auction's last two hours.
- **"Added to Gixen."** A new action, `sniped`, marks a pick as sniped the
  moment you set it, so it stops showing as needing a snipe while Gixen's
  list is still minutes old; the mark gives way to the real snipe once Gixen
  shows it, and `undo` takes it back. Picks carry `marked`.

### Cheap cards priced for the listing's own shipping
- A card under $50 is valued for the listing in front of you: Claude's going
  rate, moved by how far this listing's shipping is from the usual $2. Buyers
  of cheap cards bid on the price and pay most of a high shipping charge on
  top, so free shipping sells for less delivered and $5 shipping for more.
  On 160 picked auctions that sold, this cut the typical gap to the real
  delivered price from 46% to 26% under $10 and from 34% to 28% for $10–$50.
  Deal stars, the "to win" bid and the auction max (never above what the
  listing should cost delivered) use it. Claude's own number stays in the
  pick as `value_typical`, and calibration keeps learning from it.
- The backfill stops paging when a page brings nothing new (eBay repeats its
  last page past the end): a real sweep went from 451 eBay calls to 67.

### Fixed
- Missed steals no longer count a card already in the collection, or the very
  listing that was bought. On one real collection 16 of 24 "missed steals" in
  30 days were exactly that, and they reached the dashboard, the weekly report,
  the self-review and the scoring prompt.
- Status `last_report` only counts dated weekly reports (`YYYY-MM-DD.md`); any
  other file in the reports folder could sort after them and show instead.

### Memorabilia and the backlog
- `[search] loose`: searches whose results needn't name the player. A title
  without the name goes to Claude as "unclear" instead of being dropped.
- `python -m snipehunt.jobs backfill`: a one-off sweep of everything already
  listed, paged (`--pages`, 200 a page), optionally leaving out one category
  (`--skip-category 261328` for memorabilia only). One note, no alert per pick.

### Self-review numbers you can trust
- Runs, cost and eBay calls in the weekly self-review are cut to its seven
  days. A Sunday-to-Sunday week used to add up eight calendar days, so it
  showed more hourly runs than the week has hours and overstated cost per pick.
- Every snipe logged in the week counts against its pick, even when the pick
  was made the week before, and ends as won, lost, pending or unknown. A win
  is read off the sold price when the inventory hasn't caught up yet. Snipes
  that aren't on any pick are counted as unattributed, so the tier and band
  breakdowns add up.
- The scorecard splits its calls by where the going rate came from (`sales`,
  `guessed`, `calibrated`), overall and per price band.

### Steals mode and the brag board
- `[steals]` in the profile turns on steals mode: picks held to `max_share`
  (default 50%) of value with shipping, auction maxes cut to fit, a cheap-only
  filter before scoring (`max_landed`, 1/1s, superfractors and plates
  dropped), bid-now pushes (auctions ending within the hour at 10% of value or
  less) and price-drop pushes. Without it the bot behaves exactly as before.
- New settings `max_share` (1.0), `bid_now_alerts` and `drop_alerts` (off);
  steals mode sets 0.5, on and on. Home Assistant can override each.
- New snapshot keys for every bot: `steals`, `bid_now` and `radar` (both
  soonest ending first), `bundles`, `savings`, `dropped` and `brag`. Demo mode
  serves made-up data for each.
- The brag board: savings, the biggest steals, badges (90% Club, Dollar Store,
  Half-Off Hero), a weekly steal streak, and a share-safe brag card, also in
  the weekly report.
- `combined_ship_sellers` now defaults to empty (it named a real seller).

### Must-haves and rainbows
- Optional `data/musthave.md` (the defining cards of each year) and
  `data/rainbow.md` (every parallel of a card you chase): the snapshot's new
  `must_have` and `rainbows` keys say which you own (by each list's "Owned
  when" rule against `inventory.csv`), how many are for sale now, the cheapest
  delivered, and which are live picks. Read from files, no Claude calls.
  Examples in `examples/`. The Home Assistant dashboard's What's missing tab
  already shows both.
- Make an offer names a must-have (`offers[].must_have`) and lists it first.

### Claude outages
- When Claude is out (a usage limit, an outage), the hourly run still sends
  held picks and pushes the Google Sheet before it reports the failure; the
  unscored listings are scored next hour. The failure message now gives
  Claude's reason instead of a cut-off usage block.
- The scoring prompt no longer tells Claude its track record for a price band
  that calibration already corrects, so a guess isn't corrected twice.

### Jackpots
- `jackpot.py`: a card worth $20+ that costs 20% or less of its value delivered
  (12% when the value is only an estimate): Buy It Now / Best Offer at once, an
  auction in its last 2 hours at its current bid. Never a fake auto, an
  unverified price, a new seller or a scam-guard pick. It skips the alert
  settings, quiet hours and the bedtime bundle: one alert each, time-sensitive
  on iPhone (`push.interruption-level`), high priority on Android, urgent on
  ntfy (`notify.send(urgent=True)`), sent once. The half-hourly job checks
  auctions ending soon at their fresh bid. Setting `jackpot_alerts` (default
  on). Snapshot `jackpots` and `picks[].jackpot` ("sales" or "guess").

### Fresh bids near the end
- `bids.py`: between hourly runs, every fire or green auction pick ending
  within 3 hours is read again (this minute's bid, never the day's cache) at
  most every 25 minutes, in the `lastcall` job at :30, which now also starts
  when such a pick exists. Its own eBay lane `bids`, cut at 90% of the cap.
- Picks carry `price_at` (when eBay last gave the price) and, for auctions,
  `bids`; `seen` gained `bids` and `bid_at`.

### Fixed
- Picks showed the price they were scored at: an auction could read $0.99 on
  the dashboard while eBay was at $42. Each pick now takes price and shipping
  from the newest search, its deal is rated again, and an auction bid up to the
  bot's max leaves the list (`snapshot.current`).

### Google Sheet
- `sheets.py`: optional push of the hunt to a Google Sheet after every hourly
  run (and `python -m snipehunt sheets`). Tabs Collection, Picks, Sold, Offers,
  Lowball, Snipes and Data Sources are rewritten each time with RAW values (a
  title can't become a formula); Summary is written once, as formulas with a
  spending-by-month chart, and then left to you. A tab is grown before it
  overflows. Needs `GOOGLE_SHEET_ID`, `GOOGLE_SERVICE_ACCOUNT_FILE` and
  `google-auth` (now in requirements.txt). A failed push never stops the hunt.

### Deals the auctions miss
- Offers to send (`offers.py`): Buy It Now listings with Best Offer up 30+
  days, on cards you don't own, $3–$300, each with an odd-cent amount (70% of
  the ask, at most 80% of the going rate less shipping, none under half the
  ask). Snapshot key `offers`. Text only: the bot never makes an offer.
- Lowball snipes (`lowball.py`): auctions of $15+ cards still under half the
  going rate and ending within 48 hours, one low snipe each at a learned share
  of the going rate (starts at 35%, held to 20–60%, set so about one in five
  would win), dead-hour and easy-to-miss marks. Snapshot key `lowball`
  (ended targets left out). New job `lastcall` at :30, scheduled only when a
  target ends within three hours: a fresh eBay read (never the day's cache) and
  one phone alert for the ones still under 30% with at most one bid. Its eBay
  reads are their own lane, cut at 85% of the daily cap.
- Both price from picks, recorded sales and kept appraisals. Up to 20 listings
  nothing has priced get one Claude appraisal each (kept 30 days); setting
  `deal_appraisals` (default on) turns that off, and a team bot skips it once
  its daily budget is spent.
- Gixen snipes are checked for more than price (`snipecheck.doubts`): wrong
  player, already owned, sniped twice, CCG slab, passed on by the bot, new
  seller. Snapshot `gixen.snipes[].doubts` and `gixen.analysis.flagged`.
  Serious ones, and "over the going rate" by $3+, are pushed once each.
- Listings carry `listed_at` and `country` from eBay.

### It corrects its own guesses
- Guessed going rates are corrected per price band from how Claude's raw
  guesses sold (`calibrate.py`): shrunk toward 1 while results are few, only
  past `track_off`, held to x0.75..x1.40. An auction's max moves with its
  value; Claude's number is kept as `value_raw`. Setting `calibrate`
  (default on). Snapshot key `calibration`; shown in the weekly report and the
  self-review.

### Self-review
- Snipes on picks by tier and price band (sniped, won, lost, your max vs the
  bot's) and what won snipes cost against the going rate.
- Claude CLI failures raise `ClaudeError`, so they are counted apart.
- The prompt says which way `value_bias_pct` points.

### Reliability
- Claude costs are spooled to a file when the database is busy and added by
  the next call, instead of being lost.
- Scoring and the snipe check commit before every Claude call, so no run holds
  the write lock through one.

### Mid-tier steals lane
- A $20–$80 lane for mislabeled listings (`[search.midtier]`, `midtier.py`):
  misspellings searched first, auctions ending within 36 hours and Buy It Now /
  Best Offer listings in category 261328, item specifics read within a daily
  budget, eight detectors in `mislabel.py`, its own max (`deal_ratio` of the
  value, odd cents), "BIN ok" and offer-idea text, its own alert block with the
  item number on line two, and a daily summary. Home Assistant settings
  `midtier_enabled`, `midtier_deal_ratio`, `midtier_max_pay`. Recommend only.

### Every lane
- Junk-word filter (`[search] junk_words`, `lots`), fake-autograph flag, new-seller
  scam guard (`filters.py`).
- `[search] category_id` ("" for none), condition and photo count on every listing,
  one `price_filter()` that always adds `priceCurrency:USD`, EXTENDED search fields.
- eBay calls counted per lane, daily cap `ebay_daily_cap` with lanes cut in
  priority order past 80%, two retries on a rate limit, a same-day cache of
  single-listing reads; per-lane counts in the weekly self-review.
- Thin-comp star caps from recorded sales of the exact card; ledger value first.
- `data/known_cards.toml` (card numbers, years, mix-ups), read by the detectors,
  the card-number searches, the inventory check and win messages.
- Weekly refresh of eBay's item-specifics names (`aspect_refresh`).
- Sold prices from your won emails and `python -m snipehunt sale add`; the sold
  block names each price's source.
- Alerts: ET and PT end times, odd-cent auction maxes, "BIN ok ≤ $X", offer
  ideas, a Watch-outs line.
- `python -m snipehunt inventory check` and a weekly report section (read-only).
- Win messages with the binder page, combined-shipping reminders.
- `tests/test_safety.py`; tests can no longer reach the network.

## 0.1.0 (not yet released)

The first tagged release. Everything below is new.

### Hunting
- Hourly eBay search for one player: auctions ending soon, new listings, keyword
  searches, misspelled names, extra searches and watched sellers.
- **Team mode**: follow every player on one team (`[team]` in the profile).
  Searches page through a team's ~1,000 new listings an hour, a free filter drops
  lots, breaks, owned cards, cards outside the price band and plain base cards,
  and a steal-first ranking sends only the top `team_claude_per_run` to Claude
  within `team_daily_budget`. Seller bundles, a per-player view, enforced
  want-list ceilings, and other teams' players learned from Claude's rejections.
  See docs/TEAM_MODE.md.
- One-word names (a Pokémon) and a per-profile eBay category; example profiles
  for baseball, football, basketball, Pokémon and a team.
- Card-number searches for listings that leave the player's name out, price
  drops and relists, and an optional fast lane for brand-new Buy It Nows.

### Pricing
- Scoring by Claude with web search and web fetch only: tier, cheapskate max,
  going rate, one-to-five deal stars, "to win" bid, and an edge label for price
  mistakes, hidden listings and sleeper auctions.
- Sold prices recorded by the bot itself after every auction it saw closes
  (and fixed-price sales that took no offers), kept a year, used as comps.
- Guessed prices are capped and never alert a Buy It Now over `estimate_bin_cap`;
  low-feedback sellers are capped and flagged.
- **Spending**: spend by month, this month's pace against the budget, the usual
  price per kind of card, and a forecast of next month's spend and the next
  card's likely price, from `price_paid` and `order_date` in the inventory.

### Learning
- 👍 / 👎 feedback on picks, Gixen snipes as quiet "good calls", missed steals,
  corrections per price band.
- A weekly self-review of its own numbers, and bounded self-tuning of six
  settings that is undone when its metric gets worse.

### Around it
- Alerts through Home Assistant or ntfy, quiet hours, the bedtime bundle,
  fresh prices before a held alert goes out, one entry per card.
- Weekly report; daily limited-drops check; read-only inventory sync from eBay
  and Gixen emails; read-only Gixen snipe list with a check of each amount.
- A token-protected API for the Home Assistant integration, demo mode, Docker
  image, and a workflow that publishes it to GHCR on a version tag.

### Never
- It never bids, buys, makes offers, messages sellers or changes a Gixen snipe;
  `tests/test_guards.py` fails any change that loosens that.
