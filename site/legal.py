"""The text of the legal pages; site/company.py lays them out."""


def texts(O):
    upd = "25 December 2026"
    return {
        "disclosures": ("Disclosures", f"""
<h2>Registration</h2><p>{O['name']} is registered with the Association of Mutual Funds in India (AMFI) as a mutual fund distributor, {O['arn']}. We are not registered with SEBI as an investment adviser or a research analyst, and we do not advise on individual listed shares.</p>
<h2 id="commission">Commission we earn on mutual funds</h2><p>We earn trail commission from fund houses (asset management companies) on investments in Regular plans. It is included in the scheme's expense ratio; there is no separate fee, and the free portfolio review carries no charge. Commission rates differ across schemes and fund houses and are shown in your Consolidated Account Statement; we will tell you the rate for any scheme before you invest. Fund houses also offer Direct plans, which pay no distributor commission; those are purchased from the fund house, not through us.</p>
<h2>Portfolio management services (PMS) and alternative investment funds (AIFs)</h2><p>We distribute PMS and AIF products offered by SEBI-registered portfolio managers and AIF managers, and receive a fee or commission from them; we can tell you the amount for any product before you invest. The minimum investment is ₹50 lakh for PMS and ₹1 crore for most AIFs. These products are not guaranteed, can lose value, may be illiquid for years and carry higher fees than mutual funds. Read the disclosure document or private placement memorandum before investing.</p>
<h2>Bonds and unlisted shares</h2><p>Bonds are offered through SEBI-registered online bond platform providers or stockbrokers. Bonds carry credit, interest-rate and liquidity risk; a rating is an opinion, not a guarantee. Unlisted shares are not traded on a stock exchange, can be hard to exit, have limited public information and can lose value. We may earn a margin or fee on these transactions; ask us for it before you invest.</p>
<h2>About the ratings and data</h2><p>Ratings and statistics on this site are computed from public data (AMFI, NSE Indices and fund-house disclosures) using the method described on the Method page. They describe past track records and are not investment advice, a recommendation to purchase, redeem or hold any scheme, or a forecast of future returns. In our own tests, funds rated A+ beat their index more often than others over the next year; over three years we found no reliable link. Data may contain errors or delays; check scheme documents before investing.</p>
<h2>Risk</h2><p>Mutual fund investments are subject to market risks; read all scheme-related documents carefully. Past performance may or may not be sustained in future.</p>"""),
        "privacy": ("Privacy policy", f"""
<p>Last updated {upd}. This policy explains what personal data {O['name']} ("we") collects through this website and how we use it, in line with the Digital Personal Data Protection Act, 2023.</p>
<h2>What we collect</h2><ul><li><b>What you send us:</b> your name, phone number, email and message when you contact us by WhatsApp, phone, email or a form.</li><li><b>Usage data:</b> pages visited, device and browser type, approximate location (city) and how you reached the site, through Cloudflare Web Analytics (no cookies) and Google Analytics (which sets cookies named <code>_ga</code> and <code>_ga_*</code> holding a random identifier).</li></ul>
<p>The calculators run in your browser; the numbers you enter are not sent to us.</p>
<h2>How we use it</h2><p>To reply to you and provide the services you ask for, to meet our legal and regulatory duties (including KYC when you invest), and, in aggregate, to understand which pages are useful. Personal data is never sold and do not show ads.</p>
<h2>Who we share it with</h2><p>Fund houses, registrars (CAMS, KFintech), product manufacturers and platforms when you invest through us, as required to process your transactions; service providers that host this site and analytics (Cloudflare, Google), under their terms; and regulators or authorities when the law requires.</p>
<h2>How long we keep it</h2><p>Enquiries for up to 3 years unless you become a client; client records for as long as regulations require (generally at least 8 years).</p>
<h2>Your rights</h2><p>You can ask to see, correct or delete your personal data, or withdraw consent, by writing to {O['email']}. You can block or delete cookies in your browser settings at any time. If you are not satisfied with our response, you may complain to the Data Protection Board of India.</p>
<h2>Contact</h2><p>{O['name']}, {O['street']}, {O['city']} {O['pin']}, {O['email']}, +91 85959 93600</p>"""),
        "terms": ("Terms of use", f"""
<p>Last updated {upd}. By using this website you agree to these terms.</p>
<h2>Information, not advice</h2><p>The fund data, ratings, guides and calculators on this site are general information. They are not investment, tax or legal advice, or a recommendation to purchase, redeem or hold any product. Calculators use the assumptions you enter; actual returns will differ.</p>
<h2>Accuracy</h2><p>The data comes from public sources (AMFI, NSE Indices, fund houses) and is processed automatically. We work to keep it correct and current but do not guarantee that it is complete, accurate or timely. Check the scheme documents and the fund house before investing.</p>
<h2>Use of the data</h2><p>You may view, download and cite the fund data, including the CSV file, with a link to aeternawealth.com. Do not present it as your own or imply that we endorse your product.</p>
<h2>Links</h2><p>Links to other sites, such as fund houses or the client login provider, are for convenience; we are not responsible for their content.</p>
<h2>Liability</h2><p>To the extent the law allows, we are not liable for any loss arising from use of this site or reliance on its content.</p>
<h2>Law</h2><p>These terms are governed by the laws of India; courts in New Delhi have jurisdiction.</p>"""),
        "grievances": ("Grievance redressal", f"""
<p>If you have a complaint about our service, we want to put it right quickly.</p>
<h2>Step 1: write to us</h2><p>Email {O['email']} or call +91 85959 93600 (Mon–Sat, 10 am–7 pm), with your name, folio or PAN and what went wrong. We acknowledge within 2 working days and aim to resolve within 21 days.</p>
<h2>Step 2: the fund house</h2><p>For a complaint about a scheme or a transaction, you can also write to the asset management company's investor service team; their details are in the scheme documents and on their website.</p>
<h2>Step 3: SEBI SCORES and Online Dispute Resolution</h2><p>If you are not satisfied, you can lodge a complaint on SEBI's SCORES portal, <a href="https://scores.sebi.gov.in" target="_blank" rel="noopener">scores.sebi.gov.in</a>. After that, you can start online conciliation or arbitration through the Securities Market ODR portal, <a href="https://smartodr.in" target="_blank" rel="noopener">smartodr.in</a>.</p>
<h2>Distributor details</h2><p>{O['name']}, AMFI-registered mutual fund distributor, {O['arn']}, {O['street']}, {O['city']} {O['pin']}</p>"""),
    }
