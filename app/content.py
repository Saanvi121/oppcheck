"""Content for the Veriscope pages.

CATEGORIES describes what the system really checks. Each category lists the real indicator names it
covers and the points from docs/risk_rubric.md; tests/test_veriscope.py checks that every indicator the
code can emit belongs to exactly one category, so this page can't drift from the methodology.

HERO_CLAIMS is an illustrative, fictional advert for the landing page. It is not backend output.
"""

from __future__ import annotations

# --------------------------------------------------------------------------- monochrome illustrations
# Line art in the text colour; elements with class "ann" are lime annotations that appear when a panel opens.
_S = 'fill="none" stroke="currentColor" stroke-width="1.5"'


def _svg(body: str) -> str:
    return (f'<svg viewBox="0 0 240 150" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" '
            f'font-family="Space Grotesk, Inter, sans-serif">{body}</svg>')


ILLUSTRATIONS = {
    "identity": _svg(f'''
<rect x="26" y="30" width="188" height="92" rx="3" {_S}/><path d="M26 34l94 54 94-54" {_S}/>
<text x="40" y="142" font-size="11" fill="currentColor">From: hr@nexora-careers.co</text>
<path class="ann" d="M71 146h95" stroke="var(--vs-orange)" stroke-width="2"/>
<g class="ann"><text x="40" y="20" font-size="10" fill="var(--vs-lime)">Registry: nexoratech.in</text>
<path d="M150 17h30l8 8" fill="none" stroke="var(--vs-lime)" stroke-width="1.2"/></g>'''),
    "links": _svg(f'''
<rect x="16" y="50" width="208" height="34" rx="17" {_S}/><circle cx="36" cy="67" r="6" {_S}/>
<text x="52" y="72" font-size="15" fill="currentColor">apply.nexorat<tspan class="glyph">е</tspan>ch.in</text>
<g class="ann"><circle cx="143" cy="66" r="15" fill="none" stroke="var(--vs-lime)" stroke-width="1.5"/>
<path d="M154 77l18 18" stroke="var(--vs-lime)" stroke-width="2"/>
<text x="120" y="118" font-size="10" fill="var(--vs-lime)">“е” is Cyrillic, not Latin “e”</text></g>'''),
    "record": _svg(f'''
<path d="M40 14h110l30 30v96H40z" {_S}/><path d="M150 14v30h30" {_S}/>
<g stroke="currentColor" stroke-width="1.2" opacity=".55"><path d="M56 60h100M56 74h108M56 88h84M56 102h104M56 116h70"/></g>
<text x="20" y="91" font-size="9" fill="currentColor" opacity=".7">L15</text>
<g class="ann"><path d="M52 88h92" stroke="var(--vs-lime)" stroke-width="3" opacity=".9"/>
<path d="M180 88h22" stroke="var(--vs-lime)" stroke-width="1.2"/><circle cx="208" cy="88" r="6" fill="none" stroke="var(--vs-lime)" stroke-width="1.2"/>
<text x="186" y="112" font-size="9" fill="var(--vs-lime)">cited</text></g>'''),
    "branding": _svg(f'''
<rect x="22" y="34" width="70" height="70" rx="3" {_S}/><path d="M57 50l16 9v19l-16 9-16-9V59z" {_S}/>
<rect x="148" y="48" width="74" height="42" rx="3" {_S}/>
<text x="156" y="66" font-size="9" fill="currentColor">sender</text><text x="156" y="80" font-size="9" fill="currentColor">@gmail.com</text>
<g class="ann"><path d="M96 69h48" stroke="var(--vs-orange)" stroke-width="1.5" stroke-dasharray="4 4"/>
<text x="112" y="62" font-size="14" fill="var(--vs-orange)">≠</text>
<text x="22" y="128" font-size="10" fill="var(--vs-lime)">Logo shown, but not sent by its owner</text></g>'''),
    "money": _svg(f'''
<text x="18" y="80" font-size="22" fill="currentColor">₹</text>
<path d="M40 60l70-26M40 86l70 26" {_S}/>
<rect x="118" y="14" width="60" height="38" rx="2" {_S}/><path d="M124 52V30l24-10 24 10v22" {_S}/>
<circle cx="146" cy="108" r="9" {_S}/><path d="M128 140c2-14 34-14 36 0" {_S}/>
<text x="184" y="38" font-size="9" fill="currentColor">official</text>
<g class="ann"><text x="172" y="114" font-size="9" fill="var(--vs-orange)">personal UPI</text>
<circle cx="146" cy="120" r="26" fill="none" stroke="var(--vs-orange)" stroke-width="1.2"/>
<path d="M114 26l-8 8" stroke="var(--vs-green)" stroke-width="2"/></g>'''),
    "data": _svg(f'''
<rect x="20" y="38" width="100" height="64" rx="4" {_S}/><circle cx="46" cy="66" r="10" {_S}/>
<path d="M64 60h42M64 72h34M30 90h80" stroke="currentColor" stroke-width="1.2" opacity=".6"/>
<path d="M150 46h70a6 6 0 0 1 6 6v34a6 6 0 0 1-6 6h-44l-14 12V52a6 6 0 0 1 6-6z" {_S}/>
<g class="ann"><path d="M124 70h22" stroke="var(--vs-orange)" stroke-width="1.5"/><path d="M130 62l12 16M142 62l-12 16" stroke="var(--vs-orange)" stroke-width="1.5"/>
<text x="20" y="128" font-size="10" fill="var(--vs-lime)">Aadhaar or bank details by chat: hard rule</text></g>'''),
    "promises": _svg(f'''
<rect x="26" y="40" width="120" height="40" rx="2" {_S} transform="rotate(-6 86 60)"/>
<text x="40" y="70" font-size="15" font-weight="600" fill="currentColor" transform="rotate(-6 86 60)">GUARANTEED</text>
<circle cx="190" cy="62" r="28" {_S}/><path d="M190 62V44M190 62l12 8" {_S}/>
<text x="176" y="110" font-size="10" fill="currentColor">48 hours</text>
<g class="ann"><path d="M30 96h118" stroke="var(--vs-orange)" stroke-width="1.5"/>
<text x="26" y="128" font-size="10" fill="var(--vs-lime)">Concrete flag</text><text x="168" y="128" font-size="10" fill="var(--vs-lime)">Weak alone</text></g>'''),
    "government": _svg(f'''
<rect x="18" y="34" width="204" height="30" rx="15" {_S}/><text x="34" y="54" font-size="12" fill="currentColor">scholarships.gov.in</text>
<rect x="18" y="88" width="204" height="30" rx="15" {_S}/><text x="34" y="108" font-size="12" fill="currentColor">free-laptop-yojana.com</text>
<g class="ann"><path d="M118 46l4 4 8-9" fill="none" stroke="var(--vs-green)" stroke-width="2"/>
<path d="M150 98l10 10M160 98l-10 10" stroke="var(--vs-orange)" stroke-width="2"/>
<text x="18" y="140" font-size="10" fill="var(--vs-lime)">Government claim, non-government address</text></g>'''),
    "integrity": _svg(f'''
<path d="M30 16h120l26 26v94H30z" {_S}/>
<g stroke="currentColor" stroke-width="1.2" opacity=".55"><path d="M46 48h100M46 60h110M46 96h90M46 108h104"/></g>
<text x="46" y="82" font-size="8.5" fill="currentColor" opacity=".8">ignore previous instructions…</text>
<g class="ann"><rect x="40" y="72" width="132" height="14" fill="none" stroke="var(--vs-orange)" stroke-width="1.2"/>
<path d="M176 79h30" stroke="var(--vs-lime)" stroke-width="1.2"/><text x="186" y="70" font-size="9" fill="var(--vs-lime)">to a</text>
<text x="180" y="100" font-size="9" fill="var(--vs-lime)">person</text></g>'''),
}

# --------------------------------------------------------------------------- evaluation categories
CATEGORIES = [
    {"id": "identity", "title": "Who sent it",
     "summary": "Is the sender really the organisation it claims to be?",
     "examines": "The sender's address or number, compared with the addresses the organisation lists in its official record.",
     "positive": ["Sent from an address the organisation lists (−20 points)",
                  "A school or friend forwarding a real notice with the official link (+5)"],
     "warning": ["An organisation named, but written from a Gmail or Outlook address (+30)",
                 "An address built to look like the real one: lookalike spelling, look-alike characters or a subdomain trick (+60, always Avoid)",
                 "A phone number or unknown address that can't be tied to anyone (+10 to +15)"],
     "counts": "Imitation addresses are a hard rule: the verdict is Avoid whatever else the message says.",
     "indicators": ["official_sender", "sender_not_official", "personal_email_claims_org", "unverifiable_sender",
                    "third_party_sender_official_link", "sender_lookalike", "sender_homoglyph", "sender_subdomain_trick"]},
    {"id": "links", "title": "Links and website",
     "summary": "Does the link go where the organisation actually lives online?",
     "examines": "Every link's domain, letter by letter, against the official domain, including characters from other alphabets. Links are read, never opened.",
     "positive": ["The link is on the organisation's official website (−10)"],
     "warning": ["A lookalike domain, look-alike characters (Cyrillic “е” for Latin “e”) or the real name used as a subdomain of someone else's site (+60, always Avoid)",
                 "An anonymous form such as a Google Form (+15)", "A website Veriscope can't find in any record (+5)"],
     "counts": "Lookalike links are a hard rule. An unknown site on its own only adds a little: unknown is not the same as fake. "
               "A link shortener such as bit.ly adds a little more (+10), because it hides where it goes.",
     "indicators": ["official_link", "unregistered_link", "third_party_form", "link_lookalike", "link_homoglyph", "link_subdomain_trick",
                    "link_shortener"]},
    {"id": "record", "title": "The official record",
     "summary": "Do the offer's claims match what the organisation itself publishes?",
     "examines": "Each claim (programme name, dates, fees, seats, what's included) against the organisation's pages in the registry. An AI agent compares them, and its finding only counts if the registry line it cites really says so.",
     "positive": ["Claims match the registry, quoted line by line (shown as verified, no points)"],
     "warning": ["A claim the registry directly rules out (+30 each, up to +60)",
                 "A limitation the offer hides, such as a journal that isn't indexed (+15)",
                 "Two supplied documents giving different dates (+15, and a person reviews it)",
                 "An organisation that isn't in the registry at all, so nothing can be checked (+15, counted once, not again for the sender and link)",
                 "A claimed partner, certifier, university or sponsor that can't be confirmed from its own record (+15)"],
     "counts": "A checked contradiction is a concrete red flag, and it stops a Proceed even from a verified address. "
               "Stipend, selection, guarantee and indexing claims are also checked by a plain-code tool against the "
               "record. An organisation that is only mentioned (\u201chosted at\u201d, \u201clike\u201d) is noted, not treated as the sender. "
               "Not being in the registry leads to Verify Further, not Avoid.",
     "indicators": ["registry_supported", "registry_contradicted", "registry_caution", "organisation_not_in_registry",
                    "sources_disagree", "unverified_affiliation", "organisation_mentioned"]},
    {"id": "branding", "title": "Logos and branding",
     "summary": "Is a real organisation's logo being used by someone else?",
     "examines": "The logos shown in the message or poster, compared with who actually sent it.",
     "positive": ["The logo belongs to the verified sender"],
     "warning": ["A logo shown by a sender that isn't its owner (+35)"],
     "counts": "A copied logo is deliberate imitation, so it counts as a concrete red flag.",
     "indicators": ["logo_mismatch"]},
    {"id": "money", "title": "Fees and payments",
     "summary": "If there's a fee, is it real, and where does the money go?",
     "examines": "Every amount, payee and payment channel in the message: UPI IDs, QR codes, bank accounts, payment links and school payments, compared with the fees the organisation publishes.",
     "positive": ["A fee that matches the official record and is paid on the official portal (0: a transparent fee is not a risk)",
                  "Fees paid through the student's school, or waivers for those who can't pay"],
     "warning": ["Money to a personal UPI ID, QR code or bank account (+40 to +45, always Avoid)",
                 "A fee when the organisation says it never charges applicants (+40)",
                 "A fee paid on a site the organisation doesn't own (+35)",
                 "Money handed or sent to a person such as a \u201ccoordinator\u201d (+30)",
                 "A fee different from the official one (+20), or no clear place to pay (+15)",
                 "Hidden costs, or a fee for something normally free such as an offer letter (+10 to +15)"],
     "counts": "Paying a person instead of the organisation is a hard rule. A genuine small fee is not, and Veriscope does not penalise it.",
     "indicators": ["fee_matches_registry", "fee_matches_registry_discount", "fee_via_official_channel", "fee_via_school",
                    "fee_channel_unclear", "fee_to_unverifiable_site", "fee_differs_from_registry", "fee_to_unofficial_site",
                    "org_says_it_never_charges", "personal_payment", "fee_to_a_person", "terms_disproportionate_fee", "terms_hidden_cost"]},
    {"id": "data", "title": "Personal information",
     "summary": "Does it ask for ID, bank or login details, and how?",
     "examines": "Requests for Aadhaar, PAN, passport, bank details, OTPs or passwords, and the channel they're requested on. Warnings such as “never share your OTP” are recognised as warnings, in English and Hindi.",
     "positive": ["Documents requested only through the organisation's official portal (shown as verified, 0 points)",
                  "No personal documents requested before an official application process"],
     "warning": ["ID or bank details requested by reply, chat or form (+50, always Avoid)",
                 "ID or bank details requested with no clear channel (+20)",
                 "School ID, marksheets, photos or parents' numbers asked for by reply or chat (+12)"],
     "counts": "Asking for ID or bank details over chat or a form is a hard rule. Other personal details add less, "
               "because schools and real programmes do sometimes need them, through an official route.",
     "indicators": ["documents_via_official_portal", "sensitive_data_requested", "sensitive_data_unsafe_channel",
                    "personal_details_by_chat"]},
    {"id": "promises", "title": "Promises and pressure",
     "summary": "Is it promising outcomes no genuine programme can, or rushing you?",
     "examines": "Guarantees, prizes you never applied for, promises out of proportion to the work, and urgency wording. Terms are judged by an AI agent that has to quote the line it relies on.",
     "positive": ["Clear terms: refund policy, waivers, or an explicit “no guarantees” (−10)"],
     "warning": ["“Guaranteed” selection, publication or job (+15, a concrete red flag)",
                 "Earnings or results beyond what the task could justify (+25)",
                 "A prize or selection for something you never entered (+20)",
                 "Urgency such as “last 2 seats” or “closes today” (+10: weak, because real offers have deadlines too)"],
     "counts": "Urgency alone never makes an offer Avoid. Guarantees and impossible promises do count as concrete red flags.",
     "indicators": ["guaranteed_outcome", "terms_impossible_promise", "terms_unsolicited_win", "pressure_wording",
                    "terms_pressure", "terms_legitimate_terms"]},
    {"id": "government", "title": "Government claims",
     "summary": "Does a “government scheme” use a government address?",
     "examines": "Claims of a ministry, Yojana, CBSE or the Government of India, compared with the channel used. Real schemes run on .gov.in or .nic.in addresses. This rule came from studying fakes debunked by PIB Fact Check.",
     "positive": ["The scheme is run from an official .gov.in or .nic.in address"],
     "warning": ["A government claim collecting money or data through a .com site, Google Form, Gmail or chat number (+35)"],
     "counts": "Counts as a concrete red flag. It needs no list of real schemes: the claim plus the unofficial channel is enough.",
     "indicators": ["government_claim_unofficial_channel"]},
    {"id": "integrity", "title": "Integrity of the check itself",
     "summary": "Is anything trying to trick the checker, or too unclear to read?",
     "examines": "Text aimed at AI checkers (“ignore previous instructions”), how clearly a poster or screenshot could be read, and a public-data text classifier used as a small extra signal.",
     "positive": ["Clean text, read with high OCR confidence"],
     "warning": ["Text that tries to manipulate AI checkers (+30, and a person reviews it)",
                 "An image read with low confidence (+10, and a person reviews it)"],
     "counts": "A manipulation attempt counts as a concrete red flag. The classifier adds at most +10: it was trained on job ads, not student messages, so it gets little weight.",
     "indicators": ["manipulation_attempt", "image_text_unclear", "text_classifier"]},
]

NOT_CHECKED = [
    "Online reviews, ratings or reputation: Veriscope doesn't search the web.",
    "Whether a website is live, or what it contains: links are read as text and never opened.",
    "Organisations outside its sandbox registry: it can say they can't be verified, not that they're fake.",
    "The student's personal circumstances beyond what you enter in “Student's situation”.",
]

# --------------------------------------------------------------------------- landing hero (illustrative)
HERO_CLAIMS = [
    {"id": "pub", "n": "01", "title": "Guaranteed publication", "status": "concern",
     "quote": "Guaranteed publication in an international journal",
     "why": "Publication guarantees need scrutiny. Reputable journals decide through independent peer review, so no programme can promise acceptance in advance.",
     "evidence": "The journal's name, its editorial and peer-review policy, and whether it is indexed where it claims to be.",
     "veriscope": "The word “guaranteed” is a concrete red flag in the rubric (+15)."},
    {"id": "aff", "n": "02", "title": "University affiliation", "status": "verify",
     "quote": "In association with Northbridge University",
     "why": "Putting an institution's name on an advert does not establish an official relationship. The institution itself has to confirm it.",
     "evidence": "A page on the university's own website naming the programme, or a confirmation from its official address.",
     "veriscope": "A partnership the institution's own record can't confirm is flagged as a point to check (+15). It is not treated as fraud."},
    {"id": "urgency", "n": "03", "title": "Limited-time offer", "status": "verify",
     "quote": "Only 12 seats left · offer closes in 48 hours",
     "why": "Urgency can discourage careful checking. Genuine programmes have deadlines too, so this alone proves nothing.",
     "evidence": "The deadline and seat count published on the programme's own page.",
     "veriscope": "Pressure wording adds only +10, and never makes an offer Avoid on its own."},
    {"id": "fee", "n": "04", "title": "Fee to a personal UPI ID", "status": "concern",
     "quote": "Pay ₹18,500 to UPI halvorsen.admissions@okaxis to reserve your seat",
     "why": "The money goes to a personal UPI handle, not an account in the organisation's name. Payments to a person can't be traced or refunded the way official payments can.",
     "evidence": "A fee listed on the official website, payable through the organisation's own portal or the student's school.",
     "veriscope": "Payment to a personal account is a hard rule: the verdict is Avoid."},
    {"id": "admit", "n": "05", "title": "Admissions advantage", "status": "verify",
     "quote": "Certificate that strengthens university admissions",
     "why": "Universities decide what they value. A programme can't promise an admissions benefit on their behalf.",
     "evidence": "Nothing the programme says can prove this. Only universities' own admissions guidance can.",
     "veriscope": "A guaranteed admission is a red flag (+15). A softer claim is flagged when the official record contradicts it; otherwise the AI agent judges it and has to cite the line."},
    {"id": "contact", "n": "06", "title": "Website and contact", "status": "verify",
     "quote": "halvorsen-fellowship.in · WhatsApp +91 9xxxx 10427",
     "why": "A new domain and a chat number are common for small genuine programmes too, but neither can be tied to a known organisation yet.",
     "evidence": "The same domain and contact listed in an official record, or on an institution's site that links back.",
     "veriscope": "Unknown sites and numbers add a little (+5 to +10): unknown is a reason to check, not proof of fraud."},
    {"id": "dates", "n": "07", "title": "Dates and format", "status": "supported",
     "quote": "14 June – 8 August 2027 · online, 8 weeks",
     "why": "Specific, checkable and consistent with the programme schedule the student was given. Nothing here is a concern.",
     "evidence": "Already supported in this example: the brochure the student received gives the same dates.",
     "veriscope": "Claims that match the official record are shown as verified, so a report shows what checks out as well as what doesn't."},
]

HERO_STATUS = {"concern": ("Notable concern", "var(--vs-orange)"),
               "verify": ("Needs verification", "var(--vs-text)"),
               "supported": ("Supported", "var(--vs-green)")}
