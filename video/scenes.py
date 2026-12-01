"""Scene list for the AgriConnect AI demo video. kind: 'graphic' (animated HTML) or 'app' (real screen recording of the running app)."""
VOICE = "en-IN-NeerjaNeural"
RATE = "-4%"

SCENES = [
    # ---------------------------------------------------------------- opening graphics
    dict(id="s01_title", kind="graphic", narration=(
        "AgriConnect AI. A platform where farmers trade directly with buyers, through live bidding, honest numbers, "
        "and in their own language. In this video we walk through the whole project, end to end: what it does, how it works, "
        "how we tested it, and how it is deployed.")),
    dict(id="s02_problem", kind="graphic", narration=(
        "The problem is simple. Farmers sell far below what buyers pay, because middlemen take a cut, prices are hard to see, "
        "and most apps speak only English. AgriConnect removes the layers: farmers list their produce, verified buyers bid live, "
        "and everything is explained in a language the farmer understands.")),
    dict(id="s03_roles", kind="graphic", narration=(
        "One platform, four roles. Farmers list and accept bids. Verified buyers bid and pay from a prepaid wallet. "
        "Companies sell seeds and equipment and sponsor offers. And the admin verifies users and audits every action. "
        "A trade has five steps: list, bid, choose, pay, and deliver. Every step is a single safe database transaction, "
        "so two people can never win the same lot, and money is never lost.")),
    dict(id="s04_winning", kind="graphic", narration=(
        "Here are the six winning features. FairDeal shows what each bid really leaves the farmer after transport. "
        "WaitWise and PriceNet say whether to accept now or wait. TrustShield flags suspicious bidding. "
        "KrishiPool lets small farmers pool their produce into one truckload. The KrishiSathi voice agent explains everything in their language, "
        "and the integrity engine guarantees that money and bids are always correct. Now let us see each one in the real application.")),
    # ---------------------------------------------------------------- live app
    dict(id="a05_login", kind="app", narration=(
        "We start as a farmer. Sign in is by mobile number and a one-time code. The code is simulated and clearly labelled, "
        "because no real S M S is sent in this free build. For demos, one click profiles let judges enter any role. "
        "Here is the farmer dashboard, with live listings, buyers bidding, sales, reward points, and charts computed from the farmer's own data.")),
    dict(id="a06_listing", kind="app", narration=(
        "Listing a crop takes one screen: crop, quantity in kilograms, quality grade, harvest date, how long bidding stays open, "
        "an expected price and a private minimum price that buyers can never see. The form even shows the current market average as a hint.")),
    dict(id="a07_bidding", kind="app", narration=(
        "This is the live bidding room. Watch the order book: as buyers place bids, they appear instantly, ranked by price. "
        "Bids are a ladder, so a buyer can only raise their own bid, and every revision is kept. And this is FairDeal, our first winning feature. "
        "It subtracts transport and handling from every bid and ranks them by what the farmer actually keeps per quintal. "
        "The highest price is not always the best deal, and FairDeal flags those reversals.")),
    dict(id="a08_waitwise", kind="app", narration=(
        "Our second winning feature: WaitWise, powered by PriceNet. PriceNet is our own forecasting model. It stacks several algorithms, "
        "including a pretrained time series model, and learns how much to trust each one. WaitWise turns that forecast, plus spoilage and rain risk, "
        "into a clear decision: accept the best bid now, split the sale, or wait. It is labelled as an estimate, never a guarantee. "
        "On real government price history, PriceNet beat the naive baseline in six of eight test series, and where it does not win, the screen shows the baseline instead.")),
    dict(id="a09_trust", kind="app", narration=(
        "Third: TrustShield. Shill bidding, where fake bids push the price up, is a classic auction fraud. TrustShield combines four detectors into one explainable risk score. "
        "The admin sees a risk queue with plain reasons, such as a buyer raising their own bid four times in a row. "
        "A farmer sees a simple Check this bid badge. On the public U C I shill bidding dataset, the ensemble reaches an R O C A U C of about zero point nine nine. "
        "A flag is a signal for review, never an accusation.")),
    dict(id="a10_pool", kind="app", narration=(
        "Fourth: KrishiPool. Most farmers are small and most serious buyers want volume. Nearby farmers with the same crop can pool their lots into one truckload. "
        "A pool needs fifteen hundred kilograms, the pooled lot uses the lowest declared grade and the highest member minimum price, "
        "so nobody sells below their own floor. When it sells, the money is split by quantity and grade, and every member sees their own share.")),
    dict(id="a11_agent", kind="app", narration=(
        "Fifth: KrishiSathi, the voice agent. Ask it which bid is best, and it calls our backend tools and puts the exact numbers into the answer. "
        "It never calculates by itself, and it never publishes, bids or pays without an on screen confirmation. "
        "The whole interface is available in twenty two Indian languages. Here it is in Kannada, and in Urdu, which flips the layout right to left. "
        "These are machine translations, labelled as unreviewed.")),
    dict(id="a12_trade", kind="app", narration=(
        "Now the trade itself. The farmer accepts the best bid. The buyer pays from the wallet, which is a clearly labelled sandbox, so no real money moves. "
        "The transaction completes, the farmer earns reward points, and every wallet and points movement is recorded in an append only ledger. "
        "This is the integrity engine, our sixth winning feature: row locks, unique indexes, signed payment callbacks, and idempotency, proven by concurrency tests.")),
    dict(id="a13_tour", kind="app", narration=(
        "Around the core trade there is more. Buyers have a wallet and bid form. Companies sell seeds and equipment in the store, and farmers redeem reward points. "
        "Market intelligence shows prices, history, demand and forecasts, always labelled live, historical, or forecast. "
        "Reports give charts with print and C S V export. And the admin dashboard verifies buyers, moderates listings and keeps an audit log of every action.")),
    dict(id="a14_mobile", kind="app", narration=(
        "The whole product works on a three hundred and sixty pixel phone, the size most farmers actually use. Layouts stack, tables scroll, "
        "and every control stays large enough to tap.")),
    # ---------------------------------------------------------------- closing graphics
    dict(id="s15_arch", kind="graphic", narration=(
        "Under the hood: a modular monolith in five layers. A Next dot J S web client. A Fast A P I backend with Postgre S Q L, where the database itself prevents double wins and negative balances. "
        "And free, local A I services for translation, Kannada voice, and forecasting. Everything runs free: no paid A P I, no payment gateway, and the large language model is optional.")),
    dict(id="s16_deploy", kind="graphic", narration=(
        "Now, how it is deployed. The website you see is hosted on Vercel, in the cloud. The backend, the database, and the A I services run on our own machine. "
        "A Cloudflare tunnel connects them securely: the Vercel site calls the tunnel address, and the tunnel forwards to our Fast A P I server. "
        "We are honest about the trade off. The public demo works only while our machine is on, and the tunnel address changes when it restarts. "
        "The next step for a permanent deployment is a free always on server, with the heavy models optional.")),
    dict(id="s17_tests", kind="graphic", narration=(
        "How we tested it. One hundred and sixty seven backend tests on a real Postgre S Q L database. Sixty six browser tests that drive the real app on desktop and phone, all passing. "
        "A load test of four hundred simultaneous bids with zero server errors. "
        "An independent red team found sixteen security issues, all fixed with regression tests, and in total thirty two product bugs were found and fixed, with none open.")),
    dict(id="s18_close", kind="graphic", narration=(
        "We are honest about what is simulated today: the S M S code, payments, the live market feed, and the translations. "
        "Next come real S M S and escrow, K Y C, native reviewed translations, and more features. "
        "AgriConnect AI: farmers trade directly, fairly, in their own language. The code is public on GitHub, and the live demo link is in the description. Thank you.")),
]
