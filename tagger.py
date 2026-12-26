"""Rule-based tagging: discipline, seniority, leadership, location, work mode, pay, recruiter flag.

Free to run on every scrape. An AI pass can later replace or check these rules.
"""
import re

# ---------- Discipline ----------
# Order matters: first match on the TITLE wins. Description is only used to break ties.
DISCIPLINES = [
    ("Research", r"\b(ux|cx|user|design|customer|experience|product|usability|qualitative|mixed[- ]methods)\s+research(er)?\b|research\s*ops|research operations|researchops|\buxr\b|research (lead|manager|designer)|research enablement|survey insights|behaviou?ral scien|human factors"),
    # Before CX, so a service design role in a customer experience team ("Service Designer, Customer Experience") stays here.
    ("Strategic & service design", r"service design|business design|design strateg|strategic design|human[- ]cent(red|ered)|\bhcd\b|innovation design|(?<!customer )experience strateg|journey design|co-?design|design thinking|proposition (design|lead|manager)|product discovery|engagement strateg|venture (lead|design)|inclusive (products?|design)"),
    ("Customer experience (CX)", r"\bcx\b|customer experience|voice of (the )?customer|customer listening|journey (manager|lead|specialist)|experience improvement|customer strateg"),
    ("Content", r"content design|content (?:&|and) (?:ai )?knowledge|content op(eration)?s\b|contentops|ux writ|content strateg|conversation(al)? design|copywriter.*(ux|product)|ux copy"),
    ("Systems & DesignOps", r"design system|designops|design ops|design operations|design technologist|design engineer|ui engineer.*design"),
    ("Leadership", r"head of (design|ux|user research|design research|ux research|experience|cx|product design|service design)|design (director|manager)|director.*(design|experience)|(ux|cx|research|experience design|product design|service design|content design) (manager|director)|chief design|vp.*design"),
    ("UX, UI & product", r"\bux\b|\bui\b|experience architect|user experience|user interface|product design|interaction design|experience design|digital design|web design|app design|\bixd\b|\bdx\b|usability"),
    ("Visual & brand", r"visual design|graphic design|brand design|motion design|illustrat|creative (lead|director|designer)|digital designer|multimedia design|presentation design|art director|communications? design|\bdesigner|\bdesign lead"),
]
DISC_RE = [(name, re.compile(p, re.I)) for name, p in DISCIPLINES]
DISC_BY_NAME = dict(DISC_RE)

# ---------- Accessibility ----------
# Digital accessibility roles. Checked before the exclusions below, because many of them are called
# "analyst", "tester" or "engineer". Physical access roles (buildings, venues, NDIS, disability support) are left out.
A11Y_TITLE = re.compile(r"\baccessib(le|ility)\b|\ba11y\b|\bwcag\b|digital inclusion|inclusive design", re.I)
A11Y_PHYSICAL_TITLE = re.compile(
    r"building|built environment|access consultant|venue|event|transport|travel|ndis|disability (support|services)|"
    r"support (worker|coordinat)|facilit|propert|construction|housing|tourism|parking|playground|community|librar|"
    r"recreation|sport|aged care|carer|participant|customer service|contact cent|call cent|student|campus|"
    r"physical|universal access|wheelchair|mobility|health|clinical|nurs|therap", re.I)
A11Y_DIGITAL_TITLE = re.compile(
    r"digital|\bweb|online|\bux\b|\bui\b|design|product|content|software|\bapps?\b|wcag|a11y|test|audit|"
    r"front[- ]?end|engineer|developer|technolog|\bict\b|\bit\b|inclusive design", re.I)
A11Y_DIGITAL_DESC = re.compile(
    r"wcag|screen ?readers?|assistive tech|website|digital|\bweb\b|\bapps?\b|aria\b|keyboard|colou?r contrast|a11y|"
    r"voiceover|nvda|jaws", re.I)
A11Y_PHYSICAL_DESC = re.compile(
    r"as ?1428|\bbca\b|\bncc\b|building code|premises|built environment|ndis|support workers?|wheelchair|ramps?\b|"
    r"disability (support|services)|participants", re.I)


def is_accessibility(title, desc=""):
    """True for a digital accessibility role (Accessibility Specialist, Digital Accessibility Lead, WCAG Tester...)."""
    t = title or ""
    if not A11Y_TITLE.search(t) or A11Y_PHYSICAL_TITLE.search(t):
        return False
    if A11Y_DIGITAL_TITLE.search(t):
        return True
    # A title like "Accessibility Specialist" could be either kind: the ad decides. With no ad text, keep it.
    d = desc or ""
    return not (len(A11Y_PHYSICAL_DESC.findall(d)) >= 2 and len(A11Y_DIGITAL_DESC.findall(d)) < 2)


# Titles that contain design words but are NOT design/research roles we want.
EXCLUDE = re.compile(
    r"interior|(?<!experience )(?<!information )architect|instructional|learning (experience )?design|curriculum|"
    r"engineer(?!.*design system)|solution design|network design|electrical|mechanical|civil|structural|hydraulic|"
    r"landscape|fashion|textile|kitchen|joinery|drafting|draftsperson|cad\b|bim\b|"
    r"clinical|medical|redesign|research (fellow|assistant|associate|officer|scientist|nurse|coordinator|technician|engineer|analyst)|"
    r"postdoc|lecturer|professor|phd|academic|scientist|laboratory|trial|"
    r"market research|data|analyst|analytics|sales|account (manager|executive)|recruit|talent|payroll|finance|"
    r"game design|level design|sound design|lighting|set design|costume|"
    r"assessment design|program design|policy design|course design|"
    r"customer experience (officer|consultant|representative|specialist|agent|associate|advisor|team member)|"
    r"call cent|contact cent|customer service|store|retail assistant|cashier|nurse|teacher|"
    r"business analyst|product owner|product manager|marketing manager|marketing coordinator|"
    r"insights? (analyst|manager)|software|developer|devops|qa |tester|security",
    re.I,
)
# A few strong design terms override the exclusion (e.g. "UX Engineer" is a design-adjacent role we keep).
OVERRIDE = re.compile(r"(cx|customer experience)\s*(&|and)\s*insights?|cx analyst|customer experience analyst|survey insights|research enablement|research op|behaviou?ral scien|experience architect|\bux\b|user experience|service design|product design|content design|content op(eration)?s\b|contentops|design system|ux research|user research", re.I)

CX_DESIGN = re.compile(r"(service|experience|cx|ux|product|human[- ]centred|human[- ]centered) design|design (thinking|research|practice|team|system)|"
                       r"designer|human[- ]cent|\bhcd\b|journey (map|design)|customer journey|\bux\b|user experience|user research|customer research|"
                       r"usability|insights?\b|voice of (the )?customer|\bvoc\b|\bnps\b|experience strateg|service blueprint|\bpersonas?\b|prototyp|"
                       r"co-?design|digital (experience|product|channel|service)", re.I)


HARD_EXCLUDE = re.compile(r"organi[sz]ational design|infrastructure|planning and design|capital works|urban design|town plann|visual merchandis|cyber ?cx|supervisor|integrity|ethics|grants?\b|teacher|classroom|lecturer|tutor|venue|\(wood\)|\(metal\)|school|kindergarten|early childhood|csa \||design manager - |design coordinator - |civil|drainage|\brail\b|\broad\b|\bbridge\b|tunnel", re.I)
NON_DIGITAL = re.compile(r"garment|apparel|fashion|homewares|soft home|hard home|interior design|architectural (design|drafting|documentation)|building design|cad draft|technical cad|furniture|kitchen|landscape|joinery|packaging design|textile|footwear|jewell?ery|print designer|millinery|tech pack", re.I)


def discipline(title, desc=""):
    t = title or ""
    if HARD_EXCLUDE.search(t):
        return None
    if is_accessibility(t, desc):
        return "Accessibility"
    if EXCLUDE.search(t) and not OVERRIDE.search(t):
        return None
    if not OVERRIDE.search(t) and len(NON_DIGITAL.findall(desc or "")) >= 2:
        return None
    # "Research operations" means clinical or academic research admin unless it is about UX/design research.
    if re.search(r"research\s*op", t, re.I) and not re.search(r"researchops", t, re.I) and not re.search(r"\b(ux|user|design|product|customer|digital|cx)\b", t, re.I) \
            and (not re.search(r"user research|ux research|design research|usability|researchops|research participants", desc or "", re.I)
                 or re.search(r"clinical|trials?\b|\bhrec\b|human research ethics|grants?\b|investigator", desc or "", re.I)):
        return None
    # A bare "Research Director/Manager/Lead" is usually science or academic research (e.g. CSIRO): keep it only when the
    # title or description is about UX, user or design research.
    if re.search(r"\bresearch (director|manager|lead)\b|\bdirector,? research\b", t, re.I) \
            and not re.search(r"\b(ux|user|design|customer|experience|product|cx|consumer)\s+research", t, re.I) \
            and not re.search(r"user research|ux research|design research|usability|research participants|customer research", desc or "", re.I):
        return None
    # "Customer experience" / "CX" on its own often means service operations or community programs, not design.
    # Keep those titles only when the title or description shows design or research work.
    if re.search(r"customer experience|\bcx\b", t, re.I) and not CX_DESIGN.search(t) and not CX_DESIGN.search(desc or ""):
        return None
    for name, rx in DISC_RE:
        if rx.search(t):
            # A generic "Designer" / "Design Lead" title (even with a team name after it): use the description to pick a better discipline.
            if name == "Visual & brand" and re.match(r"(senior |junior |lead |principal )?(designer|design lead)\b(?!.*\b(graphic|visual|brand|motion|creative)\b)", t.strip(), re.I):
                hits = {n2: len(rx2.findall(desc or "")) for n2, rx2 in DISC_RE[:-1]}
                sd, cx = "Strategic & service design", "Customer experience (CX)"
                for n2 in hits:
                    # Service design ads talk about CX too, so the two count together and the stronger one wins.
                    if n2 == sd and hits[sd] + hits[cx] >= 3:
                        return sd if hits[sd] >= hits[cx] else cx
                    if hits[n2] >= 3:
                        return n2
            return name
    # Research titles that are generic ("Researcher") count only if the description is about UX/design research.
    if re.search(r"\bresearcher\b", t, re.I) and re.search(r"user research|ux research|design research|usability", desc or "", re.I):
        return "Research"
    return None


def current_discipline(old, title, desc=""):
    """The category for a role kept from an earlier board. Only the summary is left by then, not the full ad, so the
    old category stands unless it no longer exists or the title now clearly belongs in CX."""
    new = discipline(title, desc)
    known = {n for n, _ in DISCIPLINES} | {"Accessibility"}
    if new and (old not in known or new == "Customer experience (CX)" and DISC_BY_NAME[new].search(title or "")):
        return new
    return old


# ---------- Seniority & leadership ----------
def seniority(title, desc=""):
    t = (title or "").lower()
    if re.search(r"\b(head of|director|chief|vp|vice president|general manager)\b", t):
        return "Head / Director"
    if re.search(r"\b(lead|leader|principal|staff|manager)\b", t):
        return "Lead / Principal"
    if re.search(r"\b(senior|snr|sr\.?)\b", t):
        return "Senior"
    if re.search(r"\b(graduate|grad|intern|internship|entry|cadet|trainee|apprentice)\b", t):
        return "Graduate / Intern"
    if re.search(r"\b(junior|jnr|jr\.?|associate|assistant)\b", t):
        return "Junior"
    m = re.search(r"(\d{1,2})\+?\s*(?:-\s*\d+\s*)?years", desc or "", re.I)
    if m:
        y = int(m.group(1))
        if y >= 7:
            return "Senior"
        if y <= 2:
            return "Junior"
    return "Mid"


def people_leader(title, desc=""):
    t = (title or "").lower()
    if re.search(r"\b(head of|director|manager|chief)\b", t):
        return True
    if re.search(r"direct reports|manage a team of|lead a team of|people leader|line manage", desc or "", re.I):
        return True
    return False


# ---------- Location ----------
STATES = {
    "NSW": r"\bnsw\b|new south wales|sydney|parramatta|newcastle|wollongong|north sydney|macquarie park|gadigal",
    "VIC": r"\bvic\b|victoria(?!n era)|melbourne|geelong|ballarat|bendigo|bundoora|burwood|docklands|wurundjeri",
    "QLD": r"\bqld\b|queensland|brisbane|gold coast|sunshine coast|townsville|cairns|toowoomba",
    "WA": r"\bwa\b(?! state)|western australia|perth|fremantle|joondalup|bunbury|claremont|crawley|kimberley|pilbara|kalgoorlie|geraldton|albany",
    "SA": r"\bsa\b|south australia|adelaide|roseworthy|whyalla|urrbrae",
    "ACT": r"\bact\b|canberra|bruce\b|barton",
    "TAS": r"\btas\b|tasmania|hobart|launceston|burnie",
    "NT": r"\bnt\b|northern territory|darwin|alice springs",
}
STATES_RE = {k: re.compile(v, re.I) for k, v in STATES.items()}
AU_RE = re.compile(r"australia|\bau\b|\baus\b|" + "|".join(STATES.values()), re.I)
APAC_RE = re.compile(r"apac|asia[- ]pacific|anz\b|oceania|new zealand|worldwide|anywhere|global|remote \(.*(australia|apac|asia)", re.I)


def states_of(location):
    return [k for k, rx in STATES_RE.items() if rx.search(location or "")]


OVERSEAS_RE = re.compile(
    r"united states|\busa\b|\bu\.?s\.?a?\b(?!\w)|\bus[- ]remote|remote[- ,(]+us\b|americas?\b|north america|latam|latin america|"
    r"canada|toronto|vancouver|montreal|new york|\bnyc\b|san francisco|\bsf\b|los angeles|seattle|chicago|boston|austin|"
    r"denver|atlanta|miami|portland|san diego|san jose|washington,? d\.?c|california|texas|florida|colorado|massachusetts|"
    r"united kingdom|\buk\b|london|manchester|edinburgh|ireland|dublin|europe|\bemea\b|germany|berlin|amsterdam|paris|"
    r"barcelona|madrid|lisbon|stockholm|copenhagen|deutschland|frankfurt|eschborn|munich|münchen|hamburg|düsseldorf|"
    r"stuttgart|cologne|köln|zurich|zürich|\b[mwd]/[mwd]/[mwd]\b|india|mumbai|bombay|bangalore|bengaluru|hyderabad|pune|chennai|"
    r"delhi|gurgaon|gurugram|noida|kolkata", re.I)
# Places named in a job title (some global careers sites put the location there). No bare "us" here: titles say "join us".
TITLE_OVERSEAS_RE = re.compile(
    r"\b[mwd]/[mwd]/[mwd]\b|united states|\busa\b|\(us\)|\bus[- ]based|canada|new york|san francisco|london|"
    r"united kingdom|\(uk\)|ireland|germany|deutschland|frankfurt|eschborn|munich|münchen|berlin|hamburg|"
    r"düsseldorf|zurich|zürich|amsterdam|paris|europe|\bemea\b|india|bangalore|bengaluru|hyderabad|pune|mumbai|bombay|"
    r"chennai|delhi|gurgaon|gurugram|noida|kolkata|, IN\)|, IN, \d{6}|"
    r"\b[A-Z]{2}, DE\b|, DE, \d{5}", re.I)


# Any place outside Australia: countries and big cities. Used on the location and the title only
# (ads often mention overseas clients or offices in passing).
FOREIGN_RE = re.compile(
    r"saudi|riyadh|jeddah|dammam|\bksa\b|dubai|abu dhabi|\buae\b|united arab emirates|qatar|doha|kuwait|bahrain|manama|\boman\b|muscat|"
    r"egypt|cairo|jordan\b|amman|lebanon|beirut|israel|tel aviv|turkey|türkiye|istanbul|"
    r"south africa|johannesburg|cape town|nigeria|lagos|kenya|nairobi|morocco|casablanca|ghana|accra|"
    r"singapore|malaysia|kuala lumpur|indonesia|jakarta|philippines|manila|thailand|bangkok|vietnam|ho chi minh|hanoi|"
    r"hong kong|china|shanghai|beijing|shenzhen|guangzhou|taiwan|taipei|japan|tokyo|osaka|korea|seoul|"
    r"sri lanka|colombo|pakistan|karachi|lahore|bangladesh|dhaka|nepal|kathmandu|"
    r"new zealand|auckland|wellington|christchurch|\bnz\b|"
    r"mexico|brazil|brasil|são paulo|sao paulo|rio de janeiro|argentina|buenos aires|colombia|bogotá|bogota|medellín|medellin|"
    r"chile|santiago|peru\b|lima\b|costa rica|"
    r"spain|portugal|porto\b|france|italy|milan|rome\b|netherlands|rotterdam|belgium|brussels|luxembourg|switzerland|geneva|"
    r"austria|vienna|poland|warsaw|krak[oó]w|czech|prague|hungary|budapest|romania|bucharest|bulgaria|sofia|greece|athens|"
    r"sweden|norway|oslo|denmark|finland|helsinki|estonia|tallinn|lithuania|vilnius|latvia|riga|ukraine|kyiv|serbia|belgrade|croatia|"
    r"england|scotland|glasgow|wales|cardiff|belfast|bristol|leeds|birmingham|"
    r"puerto rico|philadelphia|dallas|houston|phoenix|minneapolis|detroit|kansas city|cincinnati|pittsburgh|ohio|missouri|"
    r"new jersey|virginia|illinois|michigan|arkansas|north carolina|charlotte|nashville|salt lake|"
    r"ottawa|calgary|quebec|québec",
    re.I)
# Australian places, without the bare state codes (SA is also Saudi Arabia, WA is also Washington).
AU_STRONG_RE = re.compile(r"australia|\bau\b|\baus\b|\bnsw\b|\bvic\b|\bqld\b|\btas\b|" + "|".join(
    "|".join(p for p in v.split("|") if p not in (r"\bsa\b", r"\bwa\b(?! state)", r"\bnt\b", r"\bact\b")) for v in STATES.values()), re.I)


def overseas_place(text):
    """True if the text names a place outside Australia and no Australian place."""
    s = text or ""
    return bool((FOREIGN_RE.search(s) or OVERSEAS_RE.search(s)) and not AU_STRONG_RE.search(s))


def in_scope_location(location, workplace, desc=""):
    """True if the role is in Australia, or remote and open to Australia/APAC."""
    loc = location or ""
    remote = re.search(r"remote", f"{loc} {workplace}", re.I)
    if overseas_place(loc) and not (remote and APAC_RE.search(loc)):
        return False   # e.g. "Riyadh, SA" (Saudi Arabia, not South Australia) or "Singapore"
    if AU_RE.search(loc):
        return True
    if OVERSEAS_RE.search(f"{loc} {workplace}"):
        return False   # named for the US, Canada, the UK or Europe and nowhere in Australia, even if "remote"
    remote = re.search(r"remote", f"{loc} {workplace}", re.I)
    if remote and (APAC_RE.search(loc) or re.search(r"(based|located|living|reside) (in|within) australia|australia[- ]based|apac|australian time ?zone|aest", desc or "", re.I)):
        return True
    return False


def work_mode(location, workplace, desc=""):
    s = f"{workplace} {location}".lower()
    if "hybrid" in s:
        return "Hybrid"
    if "remote" in s:
        return "Remote"
    if re.search(r"on-?site|in[- ]office", s):
        return "Onsite"
    d = (desc or "").lower()
    if re.search(r"fully remote|100% remote|remote[- ]first|work from anywhere in australia|remote role", d):
        return "Remote"
    if re.search(r"hybrid|flexible working|work from home \d|days in (the )?office|\d days (in|from) (the )?office|wfh", d):
        return "Hybrid"
    return "Not stated"


# ---------- Employment type ----------
def employment(etype, title, desc=""):
    s = f"{etype} {title} {(desc or '')[:1500]}".lower()
    if re.search(r"day rate|daily rate|contract(or)?\b(?! of employment)|contract role|\d+[- ]month contract", s) and "permanent" not in (etype or "").lower():
        return "Contract"
    if re.search(r"non-ongoing|fixed[- ]term|max(imum)? term|\bftc\b|secondment|parental leave", s):
        return "Fixed term"
    if re.search(r"intern(ship)?\b|graduate program", s):
        return "Internship / Grad"
    if re.search(r"casual", s):
        return "Casual"
    if re.search(r"part[- ]time", f"{etype}".lower()):
        return "Part time"
    return "Permanent"


# ---------- Pay ----------
NUM = r"\$?\s?(\d{2,3}(?:[,\s]?\d{3})?(?:\.\d+)?)\s?(k|K)?"
PAY_RE = re.compile(
    r"(?:A?\$|AUD\s?)\s?(\d{1,3}(?:,\d{3})+|\d{2,3}(?:\.\d)?\s?[kK]|\d{3,4})"
    r"(?:\s*(?:-|–|to)\s*(?:A?\$|AUD\s?)?\s?(\d{1,3}(?:,\d{3})+|\d{2,3}(?:\.\d)?\s?[kK]|\d{3,4}))?"
    r"(\s*(?:per|p\.?\s?|/)\s*(?:annum|a\b|year|yr|day|hour|hr|d\b|h\b))?",
    re.I,
)


def _num(s):
    s = s.replace(",", "").replace(" ", "")
    if s.lower().endswith("k"):
        return float(s[:-1]) * 1000
    return float(s)


def pay(salary_text, desc=""):
    """Advertised pay only. Returns (min, max, period, display) or None."""
    for text in (salary_text or "", desc or ""):
        for m in PAY_RE.finditer(text):
            lo = _num(m.group(1))
            hi = _num(m.group(2)) if m.group(2) else lo
            per = (m.group(3) or "").lower()
            ctx = text[max(0, m.start() - 60): m.end() + 60].lower()
            if "super" in text[m.end(): m.end() + 3].lower():
                pass
            if re.search(r"day|/d\b|daily", per) or (300 <= lo <= 2500 and re.search(r"day|daily|p\.d", ctx)):
                period = "day"
            elif re.search(r"hour|hr|/h", per) or (25 <= lo < 300 and re.search(r"hour|hr|p\.h", ctx)):
                period = "hour"
            else:
                period = "year"
            if period == "year" and not (40000 <= lo <= 600000 and 40000 <= hi <= 700000):
                continue
            if period == "day" and not (250 <= lo <= 3000):
                continue
            if period == "hour" and not (25 <= lo <= 400):
                continue
            if hi < lo:
                lo, hi = hi, lo
            if period == "year":
                disp = f"${lo/1000:.0f}k" + (f" – ${hi/1000:.0f}k" if hi != lo else "")
            else:
                disp = f"${lo:,.0f}" + (f" – ${hi:,.0f}" if hi != lo else "") + f" per {period}"
            if "super" in ctx:
                disp += " + super" if "plus super" in ctx or "+ super" in ctx or "plus 1" in ctx or "+super" in ctx else ""
            return dict(min=lo, max=hi, period=period, display=disp)
    return None


# ---------- Recruiter ----------
RECRUITERS = re.compile(
    r"beacham|talent nation|hays|michael page|page personnel|robert walters|randstad|hudson|talent international|aurec|"
    r"paxus|peoplebank|chandler macleod|people2people|davidson|bluefin|talentweb|halcyon knights|"
    r"recruitment|recruiting|staffing|talent solutions|search partners|bespoke careers|experis|"
    r"jobgether|launch recruitment|the onset|digital talent|f5 recruitment|clicks it|greythorn|"
    r"sustainable talent|interpro|finite|ignite|beyond talent|sharp & carter|sharp and carter",
    re.I,
)


def via_recruiter(employer, desc=""):
    if RECRUITERS.search(employer or ""):
        return True
    if re.search(r"our client is|our client,|my client|on behalf of (our|a|an) client|we are partnering with|we're partnering with|recruitment agency|is partnering with a", (desc or "")[:2000], re.I):
        return True
    return False


def summary(desc, n=420):
    """A short, rule-based summary: prefer sentences about the role over the company intro."""
    d = re.sub(r"\s+", " ", desc or "").strip()
    d = re.sub(r"^(about (us|the company|the role)|who we are|the opportunity|the role)[:\s]*", "", d, flags=re.I)
    if len(d) <= n:
        return d
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z])", d)[:25]
    role = re.compile(r"\b(you will|you'll|you’ll|this role|the role|as (a|an|our)|we('re| are) (looking|seeking)|reporting to|responsible for|in this (role|position)|your role|join (our|the) [\w ]{0,30}team)\b", re.I)
    start = next((k for k, x in enumerate(sents) if role.search(x)), 0)
    out = ""
    for x in sents[start:]:
        if len(out) + len(x) > n and out:
            break
        out = (out + " " + x).strip()
    if len(out) > n:
        out = out[:n][: out[:n].rfind(" ")] + "…"
    return out


# ---------- One location format for the board: "City, STATE" ----------
# Ads write places dozens of ways ("Sydney - Australia - Sydney, 2000 Australia", "VIC- Melbourne CBD",
# "Cremorne, Victoria, AU", "Australia|Osborne (SA)"). The board shows each as "City, STATE": suburbs become their
# city, and postcodes, street addresses and "AU" are dropped. The ad's own wording is kept as location_raw for search.
CITIES = {"Sydney": "NSW", "Melbourne": "VIC", "Brisbane": "QLD", "Perth": "WA", "Adelaide": "SA", "Canberra": "ACT",
          "Hobart": "TAS", "Darwin": "NT", "Gold Coast": "QLD", "Sunshine Coast": "QLD", "Newcastle": "NSW",
          "Wollongong": "NSW", "Geelong": "VIC", "Ballarat": "VIC", "Bendigo": "VIC", "Townsville": "QLD", "Cairns": "QLD",
          "Toowoomba": "QLD", "Maryborough": "QLD", "Launceston": "TAS", "Burnie": "TAS", "Bunbury": "WA",
          "Albany": "WA", "Geraldton": "WA", "Kalgoorlie": "WA", "Whyalla": "SA", "Alice Springs": "NT", "Albury": "NSW",
          "Wagga Wagga": "NSW", "Orange": "NSW", "Dubbo": "NSW", "Port Macquarie": "NSW", "Coffs Harbour": "NSW"}
SUBURBS = {  # suburb -> its city
    "Sydney": ["The Rocks", "Barangaroo", "Alexandria", "Parramatta", "North Sydney", "Macquarie Park", "Pyrmont", "Ultimo",
               "Surry Hills", "Chatswood", "Redfern", "Haymarket", "Eveleigh", "St Leonards", "Rhodes", "Gadigal",
               "Sydney Olympic Park", "Norwest", "Mascot", "Waterloo", "Darlinghurst", "Bondi"],
    "Melbourne": ["Cremorne", "Docklands", "South Melbourne", "Southbank", "Chadstone", "Preston", "Richmond", "Collingwood",
                  "Fitzroy", "Carlton", "Bundoora", "Burwood", "Hawthorn", "Box Hill", "Clayton", "St Kilda",
                  "Port Melbourne", "Abbotsford", "Brunswick", "Footscray", "Wurundjeri", "Parkville", "Collins Square"],
    "Brisbane": ["Fortitude Valley", "South Brisbane", "Spring Hill", "Milton", "Newstead", "Bowen Hills", "Woolloongabba", "Herston"],
    "Perth": ["East Perth", "West Perth", "Northbridge", "Subiaco", "Fremantle", "Joondalup", "Claremont", "Crawley",
              "Osborne Park", "Bentley", "Welshpool", "Malaga", "Murdoch", "Nedlands"],
    "Adelaide": ["Osborne", "Mawson Lakes", "Bowden", "Kent Town", "Roseworthy", "Urrbrae", "Tonsley", "Lot Fourteen"],
    "Canberra": ["Deakin", "Woden", "Barton", "Bruce", "Belconnen", "Tuggeranong", "Phillip", "Fyshwick", "Parkes", "Civic"],
    "Hobart": ["Sandy Bay", "Battery Point"],
    "Darwin": ["Palmerston", "Casuarina"],
}
_SUB = {s: c for c, ss in SUBURBS.items() for s in ss}
# Longest names first, so "Osborne Park" is found before "Osborne" and "North Sydney" before "Sydney"
_NAMES = sorted(list(_SUB) + list(CITIES), key=len, reverse=True)
_NAME_RE = re.compile(r"\b(" + "|".join(re.escape(n) for n in _NAMES) + r")\b", re.I)
_CASE = {n.lower(): n for n in _NAMES}
MULTI = "Multiple locations"


def display_location(raw, states=None, remote=False):
    """One place, or a few, as "City, STATE"; "Remote, Australia" for remote roles with no city."""
    raw = (raw or "").strip()
    if raw.startswith(MULTI) or raw.startswith("Australia · "):
        return raw   # already tidied (a role kept from an earlier run)
    found = []
    for m in _NAME_RE.finditer(raw.replace("_", " ")):
        name = _CASE[m.group(1).lower()]
        city = _SUB.get(name, name)
        place = f"{city}, {CITIES[city]}"
        if place not in found:
            found.append(place)
    if not found:
        # An unknown town: the first word that isn't a state, "Australia", a postcode or office jargon
        st_words = r"nsw|vic|qld|wa|sa|act|tas|nt|new south wales|victoria|queensland|western australia|south australia|tasmania|northern territory|australian capital territory"
        for part in re.split(r"[;|,/–()]| - ", raw):
            p = re.sub(r"\b(?:hq|cbd|metro(?:politan)? area|support office|head office|office|region|regional|greater|various|anywhere in)\b|\d+", " ", part, flags=re.I)
            p = re.sub(r"\s+", " ", p).strip(" -")
            if len(p) > 2 and not re.fullmatch(rf"(?:australia|aus|au|remote|hybrid|flexible|{st_words})", p, re.I):
                st = states_of(raw) or (states or [])
                if st:
                    found.append(f"{p.title()}, {st[0]}")
                break
    if not found:
        st = [s for s in (states or states_of(raw)) if s]
        if remote or re.search(r"\bremote\b", raw, re.I):
            return "Remote, Australia" + (f" ({', '.join(st)})" if st else "")
        if len(st) == 1:
            return st[0]
        if len(st) > 1:
            return f"{MULTI} ({', '.join(st)})"
        return raw or "Australia"
    if len(found) > 3:
        st = sorted({p.split(", ")[1] for p in found} | set(states or []) | set(states_of(raw)))
        return f"{MULTI} ({', '.join(st)})"
    return "; ".join(sorted(found))   # A to Z, so the same cities always read the same way
