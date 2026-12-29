"""
Unified Canonical Domain Taxonomy for Right Fit AI Assistant.

Single source of truth shared by EligibilityEngine and RecommendationService so
every student target (MCom, Actuarial Science, MBA, Finance, CS/AI, Law,
Psychology, Sports Science, Biotech, Mechanical, Civil, Architecture, Design,
Hospitality, etc.) resolves deterministically without cross-domain distortion
or keyword-substring hijacking (e.g., "Actuarial Science" -> Computer Science).
"""

import re
from typing import Dict, List, Set, Tuple


_GENERIC_DEGREE_TOKENS: Set[str] = {
    "and", "the", "for", "with", "from", "in", "of", "to", "a", "an",
    "msc", "ms", "ma", "meng", "mtech", "mba", "mcom", "bba", "bcom", "bsc",
    "bachelor", "bachelors", "master", "masters", "degree", "program", "programme",
    "course", "studies", "study", "science", "sciences", "applied", "advanced",
    "international", "global", "general", "honours", "hons", "systems", "management",
    "specialising", "specializing", "specialisation", "specialization", "concentration", "track",
    "auto", "best", "fit", "aiming", "phd", "doctor", "philosophy", "doctorate", "dphil",
    "coursework", "thesis", "based", "full", "time", "part", "dual", "option",
}

_ENGINEERING_DEGREE_RX = re.compile(
    r"\b(b\.?eng|m\.?eng|b\.?tech|m\.?tech|bachelor of engineering|master of engineering|"
    r"aeronautical engineering|aerospace engineering|mechanical engineering|civil engineering|"
    r"electrical engineering|electronic engineering|mechatronics engineering|chemical engineering|"
    r"structural engineering|robotics engineering|automotive engineering|aeronautics and astronautics|"
    r"aeronautical|aerospace)\b",
    re.I,
)
_CLINICAL_LICENSURE_RX = re.compile(
    r"\b(mbbs|bds|dds|md\b|nursing|midwifery|dentistry|dental surgery|veterinary|"
    r"physiotherapy|optometry|radiography|occupational therapy|clinical medicine|"
    r"bachelor of medicine|bachelor of pharmacy|b\.?pharm|m\.?pharm)\b",
    re.I,
)
_NON_STEM_STREAMS = frozenset({"commerce", "arts"})
_NON_HEALTH_CLINICAL_STREAMS = frozenset({"commerce", "arts", "pcm"})

_NICHE_SYNONYM_GROUPS: Dict[str, Tuple[str, ...]] = {
    "aviation": ("aviation", "airline", "airport", "air transport", "avionics", "aeronautic", "aerospace", "flight", "pilot", "aircraft"),
    "maritime": ("maritime", "marine", "shipping", "nautical", "naval", "port "),
    "equine": ("equine", "horse", "equestrian"),
    "forensic": ("forensic", "criminolog", "digital forensic"),
    "luxury": ("luxury", "fashion", "brand management"),
    "fashion": ("fashion", "apparel", "textile", "merchandising"),
    "culinary": ("culinary", "gastronomy", "baking", "pastry", "hospitality", "food "),
    "hospitality": ("hospitality", "hotel", "tourism", "resort"),
    "tourism": ("tourism", "hospitality", "travel", "hotel"),
    "event": ("event", "festival", "conference", "hospitality"),
    "music": ("music", "audio", "sound", "recording", "sonic"),
    "film": ("film", "cinema", "screen", "broadcast", "media production"),
    "gaming": ("game", "gaming", "esports", "interactive media"),
    "drone": ("drone", "uav", "unmanned", "robotics", "aerospace"),
    "real estate": ("real estate", "property", "valuation", "surveying"),
    "construction": ("construction", "quantity survey", "building", "civil"),
    "supply chain": ("supply chain", "logistics", "procurement", "operations"),
    "logistics": ("logistics", "supply chain", "transport", "shipping"),
    "renewable": ("renewable", "clean energy", "sustainable energy", "energy", "solar", "wind"),
    "petroleum": ("petroleum", "oil and gas", "reservoir", "subsurface"),
    "mining": ("mining", "mineral", "geotech", "metallurg"),
    "nuclear": ("nuclear", "radiation"),
    "veterinary": ("veterinary", "animal science"),
    "dentistry": ("dentist", "dental", "orthodont"),
    "optometry": ("optometr", "vision science"),
    "textile": ("textile", "apparel", "fashion"),
    "archaeology": ("archaeolog", "heritage", "anthropolog"),
    "theology": ("theolog", "divinity", "religion"),
    "criminology": ("criminolog", "criminal justice", "forensic"),
    "journalism": ("journal", "media", "broadcast", "communication"),
    "animation": ("animat", "vfx", "visual effects", "illustration", "game"),
}

_BROAD_TARGET_TOKENS: Set[str] = {
    "mba", "mim", "bba", "bcom", "mcom", "business", "administration", "management",
    "commerce", "finance", "financial", "accounting", "accountancy", "marketing",
    "economics", "analytics", "strategy", "entrepreneurship", "leadership", "operations",
    "project", "human", "resource", "resources", "international", "global", "general",
    "technology", "engineering", "consulting", "executive", "digital", "innovation",
    "risk", "banking", "investment", "corporate", "strategic", "sustainable", "sustainability",
    "data", "science", "computer", "computing", "software", "artificial", "intelligence",
    "machine", "learning", "information", "systems", "cloud", "mechanical", "electrical",
    "electronic", "electronics", "civil", "chemical", "industrial", "structural",
    "environmental", "public", "policy", "health", "healthcare", "education", "teaching",
    "law", "legal", "llm", "llb", "psychology", "biology", "biotech", "biotechnology",
    "physics", "chemistry", "mathematics", "statistics", "economics", "arts", "media",
    "design", "communications", "communication", "media", "studies", "applied", "advanced",
    "honours", "hons", "bachelor", "bachelors", "master", "masters", "msc", "bsc", "meng",
    "beng", "mtech", "btech", "phd", "doctor", "doctorate", "degree", "program", "programme",
    "diploma", "certificate", "foundation", "pathway", "year", "years", "full", "time",
    "auto", "best", "fit", "any", "and", "the", "for", "with", "from", "into", "about",
    "want", "career", "become", "work", "role", "industry", "sector", "field", "company",
    "abroad", "india", "strong", "growth", "salary", "future", "dream", "goal", "skills",
    "leading", "focus", "seeking", "looking", "interest", "interested", "top", "good",
    "high", "entry", "level", "senior", "manager", "analyst", "engineer", "specialist",
    "consultant", "developer", "scientist", "designer", "officer", "director", "expert",
    "leader", "jobs", "opportunities", "placement", "visa", "prefer", "preferred", "target",
    "stream", "major", "majoring", "after", "before", "only", "also", "more", "like", "such", "very",
    "well", "open", "month", "months", "school", "college", "university",
    "specialising", "specializing", "specialisation", "specialization", "concentration", "track",
    "coursework", "extended", "emphasis", "honors", "option", "product", "growth",
    "cloud", "cyber", "cybersecurity", "security", "network", "networks", "mobile",
    "backend", "frontend", "fullstack", "devops", "research", "researcher",
    "entrepreneur", "startup", "startups", "fintech", "consulting",
}

_NOISE_COURSE_TERMS: Tuple[str, ...] = (
    "institutional profile", "academic programs", "semesters)",
    "summer school", "online", "distance education", "distance learning",
    "part-time", "part time", "short course", "evening",
)

# SQL ILIKE filter patterns per canonical domain so SQLite fetch(limit=20000)
# never truncates relevant domain courses behind 50k unrelated degrees.
_DOMAIN_SQL_TERMS: Dict[str, List[str]] = {
    "MCOM_COMMERCE": ["%commerce%", "%mcom%", "%actuarial%", "%accounting%", "%accountancy%", "%finance%", "%audit%", "%tax%"],
    "FINANCE_ECONOMICS": ["%finance%", "%financial%", "%fintech%", "%banking%", "%economics%", "%econometric%", "%investment%", "%risk%"],
    "BUSINESS_ANALYTICS": ["%business analytics%", "%financial analytics%", "%marketing analytics%", "%business intelligence%", "%analytics%"],
    "MBA_MANAGEMENT": ["%mba%", "%management%", "%business%", "%bba%", "%commerce%", "%finance%", "%marketing%", "%supply chain%", "%logistics%", "%entrepreneur%"],
    "CS_AI_DATA": ["%computer%", "%computing%", "%data%", "%artificial intelligence%", "%machine learning%", "%software%", "%cyber%", "%cloud%", "%informatics%", "%information technology%", "%information systems%"],
    "AUTOMOTIVE_MECH": ["%automot%", "%vehicle%", "%motorsport%", "%powertrain%", "%mechanic%", "%mechatronic%", "%robotics%", "%manufacturing%", "%aerospac%"],
    "AVIATION_AEROSPACE": ["%aviation%", "%airline%", "%airport%", "%avionics%", "%aeronautic%", "%air transport%", "%commercial flight%", "%aircraft%", "%pilot%", "%air traffic%"],
    "ECE_EMBEDDED": ["%electr%", "%embedded%", "%vlsi%", "%telecom%", "%iot%", "%signal%", "%robotics%", "%mechatronic%", "%power%"],
    "CIVIL_STRUCTURAL": ["%civil%", "%structural%", "%construction%", "%geotech%", "%urban%", "%transport%"],
    "ENGINEERING_GENERAL": ["%engineering%", "%b.eng%", "%m.eng%", "%b.tech%", "%m.tech%"],
    "ARCHITECTURE": ["%architect%", "%urban design%", "%landscape%"],
    "MEDICINE_CLINICAL": ["%medicine%", "%medical%", "%mbbs%", "%nursing%", "%midwifery%", "%public health%", "%mph%", "%pharma%", "%dentist%", "%veterinary%", "%epidemiolog%", "%nutrition%", "%dietetic%", "%optometry%", "%health informatics%", "%clinical%", "%biomed%"],
    "BIOTECH_HEALTH": ["%biotech%", "%bioinfo%", "%biology%", "%genetics%", "%microbiolog%", "%biochem%", "%life science%", "%molecular%"],
    "AGRICULTURE_ENV": ["%agricult%", "%agronom%", "%horticult%", "%forestry%", "%fisheries%", "%aquaculture%", "%food science%", "%food technology%", "%environmental science%", "%sustainability%", "%crop%", "%soil%", "%rural development%"],
    "CHEMICAL_MATERIALS": ["%chemical engineering%", "%materials science%", "%metallurg%", "%petroleum%", "%mining engineering%", "%polymer%", "%process engineering%"],
    "PHYSICAL_SCIENCES": ["%physics%", "%astrophysics%", "%quantum%", "%chemistry%", "%biochemistry%", "%geology%", "%earth science%", "%meteorology%", "%oceanography%", "%astronomy%"],
    "MATH_STATISTICS": ["%mathematic%", "%statistic%", "%operations research%", "%quantitative finance%", "%cryptography%"],
    "SOCIAL_SCIENCES": ["%sociology%", "%anthropolog%", "%criminolog%", "%social work%", "%political science%", "%international relations%", "%public policy%", "%public administration%", "%development studies%", "%urban planning%"],
    "ARTS_HUMANITIES": ["%history%", "%archaeolog%", "%classics%", "%theology%", "%divinity%", "%literature%", "%linguistics%", "%creative writing%", "%translation%"],
    "EDUCATION_TEACHING": ["%education%", "%pedagogy%", "%tesol%", "%tefl%", "%curriculum%", "%teaching%"],
    "LAW_LEGAL": ["%law%", "%legal%", "%llb%", "%llm%", "%criminolog%", "%arbitration%", "%juris%"],
    "PSYCHOLOGY": ["%psycholog%", "%neuroscience%", "%counselling%", "%counseling%", "%cognitive%"],
    "DESIGN_MEDIA": ["%graphic design%", "%ui/ux%", "%ux design%", "%interior design%", "%industrial design%", "%fashion%", "%media%", "%journal%", "%film%", "%animation%", "%fine art%", "%mass communication%"],
    "HOSPITALITY_TOURISM": ["%hospitality%", "%hotel%", "%tourism%", "%culinary%", "%event management%"],
    "SPORTS_SCIENCE": ["%sport%", "%kinesiology%", "%exercise%", "%physiotherap%"],
}

# Primary keyword checks using word boundaries where short acronyms could collide.
_LAW_RX = re.compile(r"\b(law|laws|llb|llm|legal|criminology|jurisprudence|arbitration)\b", re.I)
_AI_RX = re.compile(r"\b(ai|ml|bca|mca)\b", re.I)
_ECE_ACRONYM_RX = re.compile(r"\b(ece|eee|iot|vlsi)\b", re.I)

# Cross-domain modifier veto: blocks "Digital Chemistry: AI", "Geospatial AI",
# "Sound & Music Computing", "AI for Design & Creative Practice", "Financial Data Analytics",
# "Business Analytics & AI", "AI in Business", etc. when the foreign modifier is NOT in target.
_FOREIGN_DOMAIN_MODIFIERS: Dict[str, re.Pattern] = {
    "chemistry": re.compile(r"\b(chemistry|chemical|pharma|pharmaceutical)\b", re.I),
    "geospatial": re.compile(r"\b(geospatial|gis|geography|earth\s+observation|remote\s+sensing)\b", re.I),
    "music_audio": re.compile(r"\b(music|sound|audio|acoustics)\b", re.I),
    "design_arts": re.compile(r"\b(creative\s+practice|creative\s+media|fine\s+art|graphic\s+design|fashion|design\s+and\s+creative|hair|make-?up)\b", re.I),
    "finance": re.compile(r"\b(financial|finance|fintech|accounting|banking|actuarial)\b", re.I),
    "business": re.compile(r"\b(business\s+analytics|in\s+business|business\s+administration|mba|marketing|human\s+resource|supply\s+chain|management)\b", re.I),
    "media": re.compile(r"\b(media|journalism|communication)\b", re.I),
    "healthcare": re.compile(r"\b(health\s?care|clinical|medical|medicine|nursing|psychiatry|biomedical|bioinformatics|neuroscience|biology)\b", re.I),
    "law": re.compile(r"\b(law|legal|criminology|forensic\s+law)\b", re.I),
    "education": re.compile(r"\b(pgce|qts|teaching|teacher|education|tesol)\b", re.I),
    "physics_astro": re.compile(r"\b(physics|astrophysics|relativity|quantum\s+optics)\b", re.I),
}

# Canonical CS/IT sub-domain rules (specific checks before general AI/CS; AI checked before broad Computer Engineering
# when a target combines both, e.g. "Computer Engineering - Machine Intelligence and Applications").
_CS_SUBDOMAIN_RULES: List[Tuple[str, re.Pattern]] = [
    ("CYBERSECURITY", re.compile(r"\b(cyber\s?security|information\s+security|digital\s+forensics|forensics|ethical\s+hacking|infosec)\b", re.I)),
    ("NETWORK_CLOUD", re.compile(r"\b(network\s+management|networking|cloud\s+computing|telecommunications|computer\s+networks?)\b", re.I)),
    ("INFO_SYSTEMS", re.compile(r"\b(information\s+systems|m\.?c\.?i\.?s|informatics|it\s+management|technology\s+management|is\s*&\s*it)\b", re.I)),
    ("CS_AI", re.compile(r"\b(artificial\s+intelligence|machine\s+intelligence|machine\s+learning|deep\s+learning|computer\s+vision|generative\s+ai|natural\s+language\s+processing|\bnlp\b|\bai\b)\b", re.I)),
    ("COMPUTER_ENG", re.compile(r"\b(computer\s+engineering|electrical.*computer|embedded\s+systems|vlsi|\bece\b)\b", re.I)),
    ("DATA_SCIENCE", re.compile(r"\b(data\s+science|data\s+analytics|big\s+data)\b", re.I)),
    ("CS_CORE", re.compile(r"\b(computer\s+science|software\s+engineering|software\s+development|advanced\s+computing|msc\s+(?:in\s+)?computing|computing\s+science|edge\s+computing)\b", re.I)),
    ("IT_GENERAL", re.compile(r"\b(information\s+technology|applied\s+information\s+technology)\b", re.I)),
]

_CS_ALLOWED_SUBDOMAINS: Dict[str, Set[str]] = {
    "CS_AI": {"CS_AI", "CS_CORE"},
    "CS_CORE": {"CS_CORE", "CS_AI"},
    "DATA_SCIENCE": {"DATA_SCIENCE", "CS_AI"},
    "CYBERSECURITY": {"CYBERSECURITY"},
    "NETWORK_CLOUD": {"NETWORK_CLOUD"},
    "COMPUTER_ENG": {"COMPUTER_ENG"},
    "INFO_SYSTEMS": {"INFO_SYSTEMS", "IT_GENERAL"},
    "IT_GENERAL": {"IT_GENERAL", "INFO_SYSTEMS"},
}

_UNI_ALIASES: Dict[str, str] = {
    "tu dublin": "technological university dublin",
    "queen mary university of london uk": "queen mary university of london",
    "queen mary university of london": "queen mary university of london",
    "queen mary": "queen mary university of london",
    "university of galway ireland": "university of galway",
    "heriot watt university dubai": "heriot watt university dubai",
    "tus midlands midwest limerick": "technological university of the shannon",
    "technological university of the shannon tus": "technological university of the shannon",
    "tus midlands midwest athlone": "technological university of the shannon",
    "trinity college dublin the university of dublin": "trinity college dublin",
    "university of new south wales sydney": "university of new south wales",
    "the university of western australia": "university of western australia",
    "university of western australia": "university of western australia",
    "university of birmingham uk": "university of birmingham",
    "media design university of applied sciences": "mediadesign hochschule",
    "mdh university of applied sciences": "mediadesign hochschule",
    "mediadesign hochschule university of applied sciences": "mediadesign hochschule",
    "mediadesign hochschule": "mediadesign hochschule",
    "srh university": "srh university",
    "srh hochschule": "srh university",
    "srh hochschule berlin": "srh university",
    "srh university berlin": "srh university",
    "srh university of applied sciences": "srh university",
    "steinbeis university berlin": "steinbeis university",
    "steinbeis university": "steinbeis university",
    "griffith college dublin": "griffith college",
    "griffith college": "griffith college",
    "south east technological university setu carlow": "south east technological university",
    "south east technological university setu waterford": "south east technological university",
    "south east technological university setu": "south east technological university",
    "south east technological university": "south east technological university",
    "atlantic technological university": "atlantic technological university",
    "atu": "atlantic technological university",
    "loughborough university london": "loughborough university",
    "university of huddersfield london": "university of huddersfield",
    "lakehead university barrie stem hub": "lakehead university",
    "lakehead university thunder bay campus": "lakehead university",
    "university of wollongong dubai": "university of wollongong",
    "curtin university dubai": "curtin university",
    "university of niagara falls unf": "university of niagara falls",
    "university of notre dame": "university of notre dame australia",
}

_SCRAPER_NOISE_PATTERNS: Tuple[re.Pattern, ...] = (
    re.compile(r"\(\s*ILEP\s*:[^)]*\)", re.I),
    re.compile(r"\(\s*APS\s+required\s*\)", re.I),
    re.compile(r"\|\s*\d+\s*ECTS(?:\s*\([^)]*\))?", re.I),
    re.compile(r"\s*-\s*\d+(?:\.\d+)?\s*Years?\s*$", re.I),
    re.compile(r"\s*-\s*[A-Za-z ]+\s+Campus\s*$", re.I),
)

_CAMPUS_SUFFIX_RX = re.compile(
    r"\s+(?:berlin|dresden|leipzig|heidelberg|hamburg|munich|stuttgart|cologne|"
    r"galway mayo|galway|letterkenny|sligo|donegal|mayo|london|barrie stem hub|barrie|"
    r"thunder bay campus|thunder bay|dubai|sydney|perth|melbourne|brisbane|campus)\b.*$",
    re.I,
)

_DEDUP_STOPWORDS: Set[str] = {
    "in", "of", "and", "the", "for", "with", "msc", "ms", "ma", "meng", "beng",
    "bsc", "master", "masters", "bachelor", "bachelors", "degree", "programme",
    "program", "honours", "hons", "option", "track",
}


class DomainTaxonomy:
    """Deterministic multi-domain matcher preventing cross-field distortion."""

    @staticmethod
    def normalize_stream(raw: str) -> str:
        """Normalize student academic stream safely (Commerce/Accounting checked BEFORE Science)."""
        s = (raw or "").strip().lower()
        if not s:
            return "unknown"
        if "pcmb" in s:
            return "pcmb"
        if any(k in s for k in ("commerce", "b.com", "bcom", "bba", "account", "finance", "business", "economics")):
            return "commerce"
        if any(k in s for k in ("arts", "humanities", "b.a ", "literature", "history", "sociology", "political science")):
            return "arts"
        if any(k in s for k in ("pcb", "biology", "biomed", "mbbs", "nursing", "pharm", "medical", "dental", "veterinary", "physio")):
            return "healthcare"
        if any(k in s for k in ("pcm", "pcmcs", "b.tech", "btech", "b.e.", "engineering", "computer", "physics", "maths", "mathematics", "science")):
            return "pcm"
        return "unknown"

    @staticmethod
    def is_noise_course(course_name: str) -> bool:
        c_low = (course_name or "").lower().strip()
        return len(c_low) < 4 or any(k in c_low for k in _NOISE_COURSE_TERMS)

    @staticmethod
    def extract_specific_tokens(text: str) -> Set[str]:
        return {
            w for w in re.findall(r"[a-z]{3,}", (text or "").lower())
            if w not in _GENERIC_DEGREE_TOKENS
        }

    @staticmethod
    def clean_program_title(raw_title: str, institution_name: str = "") -> str:
        """Strips leaked scraper tags (ILEP, ECTS, APS required, trailing campus/duration suffixes)."""
        title = str(raw_title or "").strip()
        if institution_name:
            title = re.sub(rf"\(\s*{re.escape(institution_name)}\s*\)", "", title, flags=re.I)
        for rx in _SCRAPER_NOISE_PATTERNS:
            title = rx.sub("", title)
        title = re.sub(r"(\w)-\s+", r"\1 - ", title)
        title = re.sub(r"^MASTER OF\b", "Master of", title)
        title = title.replace("[Professional)", "(Professional)")
        title = re.sub(r"\s+", " ", title).strip(" -|")
        return title

    @staticmethod
    def canonicalize_university(name: str) -> str:
        """Normalizes aliased and multi-campus university names for deduplication across shortlists and PDF exports."""
        raw = (name or "").lower().strip()
        # Check full normalized name FIRST (keeps 'Birmingham - Dubai' distinct unless explicitly aliased)
        full_clean = re.sub(r"[^a-z0-9\s]", " ", raw)
        full_clean = re.sub(r"\s+", " ", full_clean).strip()
        if full_clean.startswith("the "):
            full_clean = full_clean[4:].strip()
        if full_clean in _UNI_ALIASES:
            return _UNI_ALIASES[full_clean]
        if full_clean.startswith(("srh university", "srh hochschule")):
            return "srh university"
        if full_clean.startswith("atlantic technological university"):
            return "atlantic technological university"
        if full_clean.startswith(("mediadesign hochschule", "media design university", "mdh university")):
            return "mediadesign hochschule"
        if full_clean.startswith("griffith college"):
            return "griffith college"
        if full_clean.startswith("south east technological university"):
            return "south east technological university"
        stripped_full = _CAMPUS_SUFFIX_RX.sub("", full_clean).strip()
        if stripped_full in _UNI_ALIASES and "birmingham" not in full_clean and "heriot watt" not in full_clean:
            return _UNI_ALIASES[stripped_full]

        raw_head = re.split(r"\s*(?:[–—:]|\s-\s|,)\s*", raw, maxsplit=1)[0].strip()
        head_clean = re.sub(r"[^a-z0-9\s]", " ", raw_head)
        head_clean = re.sub(r"\s+", " ", head_clean).strip()
        if head_clean.startswith("the "):
            head_clean = head_clean[4:].strip()
        # Preserve explicitly distinct offshore campuses (e.g. Birmingham - Dubai, Heriot-Watt Dubai)
        if "dubai" in full_clean and full_clean not in _UNI_ALIASES:
            return full_clean
        return _UNI_ALIASES.get(head_clean, head_clean or full_clean)

    @classmethod
    def course_dedup_key(cls, university_name: str, course_name: str) -> Tuple[str, str]:
        """Deduplicates aliased universities and minor wording variations (e.g. missing 'in'/'&'/'MSc')."""
        u_key = cls.canonicalize_university(university_name)
        c_norm = (course_name or "").lower().replace("&", " and ")
        toks = [t for t in re.findall(r"[a-z0-9]+", c_norm) if t not in _DEDUP_STOPWORDS]
        return u_key, "".join(toks)

    @staticmethod
    def classify_cs_subdomain(text: str) -> str:
        src = (text or "").strip()
        for subdom, rx in _CS_SUBDOMAIN_RULES:
            if rx.search(src):
                return subdom
        return "OTHER"

    @classmethod
    def check_cs_subdomain_and_modifiers(
        cls,
        target_signal: str,
        course_name: str,
        specialisation: str = "",
    ) -> Tuple[bool, str]:
        """
        Cross-domain modifier veto + strict CS/AI sub-domain allowlist.
        Prevents 'Digital Chemistry: AI', 'Geospatial AI', 'Sound & Music Computing',
        'Financial Data Analytics', 'AI in Business', 'Cybersecurity', 'Cloud', 'IS',
        and hardware 'Computer Engineering' from leaking into pure CS/AI targets.
        """
        t_low = (target_signal or "").strip()
        c_full = f"{course_name or ''} {specialisation or ''}".strip()

        # 1. Cross-Domain Modifier Veto
        for mod_name, rx in _FOREIGN_DOMAIN_MODIFIERS.items():
            if rx.search(c_full) and not rx.search(t_low):
                return False, f"Cross-Domain Mismatch: '{course_name}' contains foreign discipline '{mod_name}' not in target."

        # 2. Sub-Domain Lock inside CS/AI/IT umbrella
        t_sub = cls.classify_cs_subdomain(t_low)
        c_sub = cls.classify_cs_subdomain(c_full)
        if t_sub != "OTHER" and c_sub != "OTHER":
            allowed = _CS_ALLOWED_SUBDOMAINS.get(t_sub, {t_sub})
            if c_sub not in allowed:
                return False, f"Sub-Domain Mismatch: Target '{t_sub}' does not accept '{c_sub}' course '{course_name}'."
        return True, f"MATCH:{c_sub}"

    @staticmethod
    def sql_terms_for_domain(domain: str) -> List[str]:
        return list(_DOMAIN_SQL_TERMS.get(domain, []))

    @classmethod
    def classify_student_target(
        cls,
        preferred_course: str,
        career_objectives: str,
        stream_specialisation: str,
        track: str,
    ) -> str:
        """Resolves student's canonical domain from explicit preferred_course FIRST, falling back to career_objectives then stream."""
        pref = (preferred_course or "").lower().strip()
        career = (career_objectives or "").lower().strip()
        stream = (stream_specialisation or "").lower().strip()

        if track == "CLASS_10":
            return "FOUNDATION"

        pref_is_auto = (not pref) or pref in {"auto", "best fit"}

        def _classify_text(src: str, use_track_mba: bool = True) -> str:
            if not src:
                return "GENERAL"
            # Explicit degree priority first: MBA-* (e.g. MBA - Accounting, MBA Tourism) stays MBA_MANAGEMENT
            is_explicit_mcom = bool(re.search(r"\b(mcom|m\.com|master of commerce|bcom|b\.com|bachelor of commerce)\b", src))
            is_explicit_mba = bool(re.search(r"\b(mba|emba|executive mba|master of business administration|mim|master in management|engineering management)\b", src)) and not is_explicit_mcom
            if is_explicit_mba or (use_track_mba and track == "MBA"):
                return "MBA_MANAGEMENT"
            if any(k in src for k in ["aviation", "airline", "airport", "air transport", "avionics", "aeronautic", "commercial flight", "aircraft maintenance", "air traffic", "pilot"]):
                return "AVIATION_AEROSPACE"
            if any(k in src for k in ["mcom", "m.com", "master of commerce", "bcom", "b.com", "bachelor of commerce", "actuarial", "commerce", "accounting", "accountancy", "chartered accountant"]):
                return "MCOM_COMMERCE"
            if any(k in src for k in ["sport science", "sports science", "kinesiology", "exercise science", "physiotherapy", "sports management"]):
                return "SPORTS_SCIENCE"
            if _LAW_RX.search(src):
                return "LAW_LEGAL"
            if any(k in src for k in ["psycholog", "counselling", "cognitive neuroscience", "mental health"]):
                return "PSYCHOLOGY"
            if any(k in src for k in ["agricult", "agronom", "horticult", "forestry", "fisheries", "aquaculture", "food science", "food technology", "environmental science", "sustainability", "wildlife conservation", "crop science", "soil science", "rural development"]):
                return "AGRICULTURE_ENV"
            if any(k in src for k in ["hospitality", "hotel management", "culinary", "tourism", "event management"]):
                return "HOSPITALITY_TOURISM"
            if any(k in src for k in ["architecture", "b.arch", "m.arch", "urban design", "landscape architecture"]):
                return "ARCHITECTURE"
            if any(k in src for k in ["graphic design", "fashion", "ux ", "ui ", "industrial design", "interior design", "design", "journalism", "film", "animation", "media", "fine arts"]):
                return "DESIGN_MEDIA"
            if any(k in src for k in ["business analytics", "financial analytics", "marketing analytics", "business intelligence"]):
                return "BUSINESS_ANALYTICS"
            if any(k in src for k in ["finance", "financial", "fintech", "banking", "investment", "wealth management", "economics", "econometrics"]):
                return "FINANCE_ECONOMICS"
            if any(k in src for k in ["mba", "master of business administration", "master in management", "mim", "engineering management", "bba", "business", "management", "marketing", "consult", "supply chain", "logistics", "human resource"]):
                return "MBA_MANAGEMENT"
            if any(k in src for k in ["bachelor of education", "master of education", "b.ed", "m.ed", "pedagogy", "tesol", "tefl", "curriculum", "early childhood education", "special education", "educational leadership", "education", "teaching"]) and "physical education" not in src:
                return "EDUCATION_TEACHING"
            if any(k in src for k in ["history", "archaeolog", "classics", "theology", "divinity", "literature", "linguistics", "creative writing", "translation", "arts humanities", "humanities", "languages", "liberal arts"]):
                return "ARTS_HUMANITIES"
            if any(k in src for k in ["sociology", "anthropolog", "social work", "political science", "international relations", "public policy", "public administration", "development studies", "urban planning"]):
                return "SOCIAL_SCIENCES"
            if any(k in src for k in ["mathematic", "statistic", "operations research", "quantitative finance", "cryptography"]):
                return "MATH_STATISTICS"
            if any(k in src for k in ["biotech", "bioinfo", "biology", "life science", "genetics", "microbiology", "biochem", "molecular"]):
                return "BIOTECH_HEALTH"
            if any(k in src for k in ["physics", "astrophysics", "quantum", "chemistry", "earth science", "geology", "meteorology", "oceanography", "astronomy"]) and "chemical engineering" not in src:
                return "PHYSICAL_SCIENCES"
            if any(k in src for k in ["chemical engineering", "materials science", "metallurg", "petroleum", "mining engineering", "polymer"]):
                return "CHEMICAL_MATERIALS"
            if any(k in src for k in ["pharma", "public health", "mph", "mha", "mbbs", "bds", "dds", "nursing", "midwifery", "medical", "medicine", "veterinary", "dentist", "epidemiolog", "nutrition", "dietetic", "optometry", "biomed", "clinical", "health informatics", "good manufacturing practice"]):
                return "MEDICINE_CLINICAL"
            if any(k in src for k in ["automot", "vehicle", "motorsport", "powertrain", "mechanic", "aerospac", "thermal", "robotics", "manufacturing", "mechatronic"]):
                return "AUTOMOTIVE_MECH"
            if any(k in src for k in ["civil", "structural", "construction", "urban engineering", "geotech", "transport engineering"]):
                return "CIVIL_STRUCTURAL"
            if any(k in src for k in ["computer science", "computer engineering", "computer", "computing", "data science", "data analytics", "artificial intelligence", "machine learning", "software", "cloud", "cyber", "informatics", "information systems", "information technology"]) or _AI_RX.search(src):
                return "CS_AI_DATA"
            if any(k in src for k in ["electr", "embedded", "telecom"]) or _ECE_ACRONYM_RX.search(src):
                return "ECE_EMBEDDED"
            if "engineering" in src:
                return "ENGINEERING_GENERAL"
            return "GENERAL"

        if not pref_is_auto:
            pref_dom = _classify_text(pref, use_track_mba=True)
            if pref_dom != "GENERAL":
                return pref_dom

        career_dom = _classify_text(career, use_track_mba=True)
        if career_dom != "GENERAL":
            return career_dom

        return _classify_text(stream, use_track_mba=True)

    @classmethod
    def check_background_mismatch(
        cls,
        student_stream: str,
        target_course: str,
        track: str,
    ) -> Tuple[bool, str]:
        """Detects major prerequisite mismatches (e.g., Accounting/Commerce degree targeting MSc Biotechnology)."""
        t_up = (track or "").upper()
        if t_up in {"CLASS_10", "PU_12", "MBA"}:
            return False, ""
        s_norm = cls.normalize_stream(student_stream)
        if s_norm not in {"commerce", "arts"}:
            return False, ""
        t_dom = cls.classify_student_target(
            preferred_course=target_course,
            career_objectives="",
            stream_specialisation="",
            track=t_up or "POSTGRADUATE",
        )
        stem_strict_domains = {
            "BIOTECH_HEALTH": "life-science / biology",
            "PHYSICAL_SCIENCES": "physics / chemistry / quantitative science",
            "CHEMICAL_MATERIALS": "chemical / materials engineering",
            "AUTOMOTIVE_MECH": "mechanical / aerospace engineering",
            "CIVIL_STRUCTURAL": "civil / structural engineering",
            "ECE_EMBEDDED": "electrical / electronics engineering",
            "ENGINEERING_GENERAL": "engineering",
            "MEDICINE_CLINICAL": "clinical / healthcare",
            "ARCHITECTURE": "architecture / design portfolio",
        }
        if t_dom in stem_strict_domains and "health informatics" not in (target_course or "").lower():
            req_lbl = stem_strict_domains[t_dom]
            raw_s = (student_stream or s_norm.title()).strip()
            return (
                True,
                f"Background mismatch: {raw_s} qualification does not typically meet {req_lbl} prerequisites for {target_course}; confirm relevant subject transcripts or bridge options before applying.",
            )
        return False, ""

    @classmethod
    def classify_course_domain(cls, course_name: str, specialisation: str = "") -> str:
        """Classifies a catalog course cleanly with CS/Clinical checked before Business catch-alls."""
        c_name = (course_name or "").lower().strip()
        c_spec = (specialisation or "").lower().strip()
        c_full = f"{c_name} {c_spec}".strip()

        # Pure Aviation / CS / AI / Clinical / Law / Design / Psych / Sports / Teacher-Training MUST be recognized before generic "business"/"management"/"science"
        if re.search(r"\b(pgce|qts|teacher training|secondary science|primary education)\b", c_name, re.I):
            return "EDUCATION_TEACHING"
        if any(k in c_name for k in ["aviation", "airline", "airport", "air transport", "avionics", "aeronautic", "commercial flight", "aircraft maintenance", "air traffic", "professional pilot"]):
            return "AVIATION_AEROSPACE"
        if _LAW_RX.search(c_name):
            return "LAW_LEGAL"
        if any(k in c_name for k in ["psycholog", "cognitive neuroscience", "psychotherapy"]):
            return "PSYCHOLOGY"
        if any(k in c_name for k in ["sport", "kinesiology", "exercise science", "physiotherap"]):
            return "SPORTS_SCIENCE"
        if any(k in c_name for k in ["hospitality", "hotel management", "culinary", "tourism", "event management", "events management"]):
            return "HOSPITALITY_TOURISM"
        if any(k in c_name for k in ["architecture", "b.arch", "m.arch", "urban design", "landscape architecture"]) and not any(x in c_name for x in ["computer architecture", "software architecture", "system architecture", "systems architecture", "network architecture", "enterprise architecture", "cloud architecture", "informatics", "data architecture", "solution architecture"]):
            return "ARCHITECTURE"
        if any(k in c_name for k in ["graphic design", "fashion", "ux ", "ui ", "interior design", "industrial design", "journalism", "film", "animation"]) and not any(x in c_name for x in ["computer vision", "computer graphics", "informatics", "robotics", "artificial intelligence", "machine learning"]):
            return "DESIGN_MEDIA"

        if any(k in c_name for k in ["master of commerce", "mcom", "m.com", "actuarial", "accounting", "accountancy", "auditing", "taxation"]) or (
            "commerce" in c_name and not any(x in c_name for x in ["e-commerce", "ecommerce", "commercial law", "llm"])
        ):
            return "MCOM_COMMERCE"

        is_explicit_biz_analytics = any(k in c_name for k in ["business analytics", "financial analytics", "marketing analytics", "business intelligence"])
        if is_explicit_biz_analytics:
            return "BUSINESS_ANALYTICS"

        if (any(k in c_name for k in [
            "computer science", "artificial intelligence", "machine learning", "software engineering",
            "cyber", "cloud computing", "data science", "information science", "computer engineering",
            "computational", "informatics", "information technology"
        ]) or (
            any(k in c_name for k in ["computer", "computing", "data analytics", "information systems"])
            and not any(k in c_name for k in ["business", "finance", "commerce", "accounting", "mba"])
        ) or (
            bool(_AI_RX.search(c_name))
            and not any(k in c_name for k in ["societies", "society", "policy", "ethics", "humanities", "business", "finance", "mba"])
        )) and not any(ed in c_name for ed in ["bachelor of education", "master of education", "secondary education", "elementary education", "teaching ", "health informatics"]):
            return "CS_AI_DATA"

        if any(k in c_name for k in ["agricult", "agronom", "horticult", "forestry", "fisheries", "aquaculture", "food science", "food technology", "environmental science", "sustainability", "wildlife conservation", "crop science", "soil science", "rural development"]):
            return "AGRICULTURE_ENV"
        if any(k in c_name for k in ["bachelor of education", "master of education", "b.ed", "m.ed", "pedagogy", "tesol", "tefl", "curriculum", "early childhood education", "special education", "educational leadership", "secondary education", "elementary education"]):
            return "EDUCATION_TEACHING"
        if any(k in c_name for k in ["history", "archaeolog", "classics", "theology", "divinity", "literature", "linguistics", "creative writing", "translation"]):
            return "ARTS_HUMANITIES"
        if any(k in c_name for k in ["sociology", "anthropolog", "social work", "political science", "international relations", "public policy", "public administration", "development studies", "urban planning"]):
            return "SOCIAL_SCIENCES"
        if any(k in c_name for k in ["mathematic", "statistic", "operations research", "quantitative finance", "cryptography"]):
            return "MATH_STATISTICS"
        if any(k in c_name for k in ["chemical engineering", "materials science", "metallurg", "petroleum", "mining engineering", "polymer"]):
            return "CHEMICAL_MATERIALS"
        if any(k in c_name for k in ["physics", "astrophysics", "quantum", "chemistry", "earth science", "geology", "meteorology", "oceanography", "astronomy"]) and "chemical engineering" not in c_name:
            return "PHYSICAL_SCIENCES"
        if any(k in c_name for k in ["pharma", "public health", "health policy", "health care", "healthcare", "health management", "hospital management", "health economics", "health service", "mph", "mha", "mbbs", "bds", "dds", "nursing", "midwifery", "medicine", "medical", "veterinary", "dentist", "epidemiolog", "nutrition", "dietetic", "optometry", "biomed", "clinical", "health informatics", "good manufacturing practice"]):
            return "MEDICINE_CLINICAL"
        if any(k in c_name for k in ["biotech", "bioinfo", "biology", "genetics", "microbiology", "biochem", "life science", "molecular"]):
            return "BIOTECH_HEALTH"

        if any(k in c_full for k in ["finance", "financial", "fintech", "banking", "investment", "economics", "econometric"]) and not any(x in c_name for x in ["engineering"]):
            return "FINANCE_ECONOMICS"

        if any(k in c_full for k in ["mba", "master of business administration", "engineering management", "mim", "bba", "b.com", "bcom", "business administration", "business management", "management", "business", "marketing", "supply chain", "logistics", "entrepreneur", "human resource"]):
            return "MBA_MANAGEMENT"

        if any(k in c_full for k in ["automot", "vehicle", "motorsport", "powertrain", "mechanic", "aerospac", "thermal", "robotics", "manufacturing", "mechatronic"]):
            return "AUTOMOTIVE_MECH"
        if any(k in c_full for k in ["civil", "structural", "construction", "geotech", "urban engineering", "transport engineering"]):
            return "CIVIL_STRUCTURAL"
        if any(k in c_full for k in ["design", "media", "arts", "electronic art", "digital art", "bfa ", "mass communication", "journalism", "film", "animation"]) and not any(x in c_full for x in ["communication systems", "telecommunication", "wireless communication", "data communication"]):
            return "DESIGN_MEDIA"
        if any(k in c_full for k in ["electr", "embedded", "telecom", "signal", "hardware"]) or _ECE_ACRONYM_RX.search(c_full):
            return "ECE_EMBEDDED"
        if any(k in c_full for k in ["computer", "computing", "software", "data", "network"]):
            return "CS_AI_DATA"
        return "GENERAL"

    @classmethod
    def check_domain_compatibility(
        cls,
        student_domain: str,
        course_name: str,
        specialisation: str,
        target_signal: str,
        student_stream: str = "",
    ) -> Tuple[bool, float, str]:
        """
        Single unified eligibility & filter gate used by both RecommendationService & EligibilityEngine.
        Returns (is_compatible, domain_score, rationale_note).
        """
        if student_domain == "FOUNDATION":
            c_low = (course_name or "").lower()
            if any(k in c_low for k in ["foundation", "diploma", "pathway", "certificate", "preparatory", "associate"]):
                return True, 100.0, "Foundation / Year-Zero progression pathway for Class 10th."
            return False, 15.0, "Class 10 applicants require Foundation / Diploma pathways."

        c_domain = cls.classify_course_domain(course_name, specialisation)
        c_low = (course_name or "").lower()
        c_full = f"{c_low} {(specialisation or '').lower()}".strip()
        t_low = (target_signal or "").lower()
        norm_stream = cls.normalize_stream(student_stream)

        # Management-vs-Engineering lock (applies even to PCM students, e.g. Aviation Management -> BEng Aero):
        if _ENGINEERING_DEGREE_RX.search(c_low):
            target_wants_eng = bool(_ENGINEERING_DEGREE_RX.search(t_low)) or ("engineer" in t_low)
            if not target_wants_eng and "management" in t_low:
                return False, 20.0, f"Domain Mismatch: '{course_name}' is an Engineering degree rather than a Management program."
            if norm_stream in _NON_STEM_STREAMS:
                return False, 20.0, f"Stream Mismatch: Engineering degree '{course_name}' is ineligible for '{norm_stream}' background."

        # Clinical licensure prerequisite gate (leaves Health Informatics / Healthcare Management open):
        if _CLINICAL_LICENSURE_RX.search(c_low) and norm_stream in _NON_HEALTH_CLINICAL_STREAMS:
            if not any(k in c_low for k in ("informatics", "management", "policy", "analytics", "economics", "administration")):
                return False, 20.0, f"Stream Mismatch: Clinical licensure degree '{course_name}' is ineligible for '{norm_stream}' background."

        # Universal Niche-Domain Lock (runs before broad MBA_MANAGEMENT / GENERAL catch-alls):
        # Prevents "<Niche Noun> Management/Business/Science" from ever collapsing into generic Management/Finance.
        for anchor, accepted_terms in _NICHE_SYNONYM_GROUPS.items():
            if re.search(rf"\b{re.escape(anchor)}\b", t_low):
                if not any(term in c_full for term in accepted_terms):
                    return False, 20.0, f"Domain Mismatch: '{course_name}' lacks target specialization '{anchor}'."

        # Unknown niche-noun fallback for short degree titles in broad buckets
        # (protects even domains not listed in _NICHE_SYNONYM_GROUPS, e.g. "Viticulture Management").
        if student_domain in {"MBA_MANAGEMENT", "GENERAL", "ENGINEERING_GENERAL"}:
            t_words = re.findall(r"[a-z]{4,}", t_low)
            if 0 < len(t_words) <= 10:
                unknown_niche = [
                    w for w in t_words
                    if w not in _BROAD_TARGET_TOKENS and w not in _NICHE_SYNONYM_GROUPS
                ]
                if unknown_niche:
                    if not any(w[:5] in c_full for w in unknown_niche):
                        return False, 20.0, f"Domain Mismatch: '{course_name}' lacks niche target term ({', '.join(unknown_niche[:2])})."
                    return True, 95.0, f"Niche Domain Alignment: Matched target specialization ({', '.join(unknown_niche[:2])})."

        if student_domain != "MEDICINE_CLINICAL":
            if any(k in c_low for k in ["healthcare", "health care", "health policy", "health management", "hospital management", "public health", "clinical", "medical", "medicine", "nursing"]) and not any(k in t_low for k in ["health", "hospital", "pharma", "clinical", "medical", "medicine", "nursing", "biomed"]):
                return False, 20.0, f"Domain Mismatch: '{course_name}' targets Healthcare/Clinical rather than {student_domain}."

        if student_domain == "CS_AI_DATA" and t_low:
            sub_ok, sub_reason = cls.check_cs_subdomain_and_modifiers(
                target_signal=target_signal,
                course_name=course_name,
                specialisation=specialisation,
            )
            if not sub_ok:
                return False, 20.0, sub_reason

        if student_domain == "GENERAL" or c_domain == student_domain:
            # Fine-grained automotive protection so automotive targets don't get pure space/aeronautics
            if student_domain == "AUTOMOTIVE_MECH" and any(k in t_low for k in ["automot", "vehicle", "motorsport", "powertrain"]):
                if any(k in c_low for k in ["aerospace", "aeronautic", "astronau", "space"]) and not any(k in c_low for k in ["automot", "vehicle", "motorsport"]):
                    return False, 20.0, f"Course ({course_name}) is pure aerospace rather than automotive/mechanical."
            if student_domain == "CS_AI_DATA":
                for off_tok, allow_toks in (
                    ("social data science", ("social", "sociolog")),
                    ("politics & data", ("politic", "government", "policy")),
                    ("politics and data", ("politic", "government", "policy")),
                    ("for weather", ("weather", "meteorolog", "climate")),
                    ("climate change", ("climate", "weather", "environment")),
                ):
                    if off_tok in c_low and not any(a in t_low for a in allow_toks):
                        return False, 20.0, f"Domain Mismatch: '{course_name}' is an applied {off_tok} track rather than core CS/AI."
            return True, 100.0, f"Domain Alignment: Directly matches target specialization ({student_domain})."

        # Strict domain families — what adjacent domains are legitimately acceptable
        if student_domain == "MCOM_COMMERCE":
            if c_domain == "FINANCE_ECONOMICS":
                return True, 92.0, "Aligned Postgraduate Commerce/Finance degree (direct international equivalent to MCom)."
            if c_domain == "BUSINESS_ANALYTICS" and any(k in c_low for k in ["accounting", "finance", "commerce"]):
                return True, 88.0, "Aligned Accounting & Analytics degree."
            if c_domain == "MBA_MANAGEMENT" and any(k in c_low for k in ["commerce", "accounting", "finance", "international business", "global business"]):
                return True, 82.0, "Aligned Postgraduate Business & Commerce pathway."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) does not match MCom / Commerce / Actuarial target."

        if student_domain == "FINANCE_ECONOMICS":
            if c_domain in {"MCOM_COMMERCE", "BUSINESS_ANALYTICS"} or (c_domain == "MBA_MANAGEMENT" and any(k in c_low for k in ["finance", "fintech", "banking", "accounting", "economics"])):
                return True, 90.0, "Aligned postgraduate Finance / Commerce degree."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) is outside Finance & Economics."

        if student_domain == "BUSINESS_ANALYTICS":
            if c_domain in {"MBA_MANAGEMENT", "FINANCE_ECONOMICS", "CS_AI_DATA"} and any(k in c_low for k in ["analytics", "business", "data", "intelligence", "finance"]):
                return True, 90.0, "Aligned Analytics & Management degree."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) is outside Business Analytics."

        if student_domain == "MBA_MANAGEMENT":
            wants_explicit_mba = any(k in t_low for k in ["mba", "master of business administration", "business administration"])
            wants_mem = any(k in t_low for k in ["engineering management", "technology management", "mem"])
            wants_mba_spec = any(k in t_low for k in ["finance", "financial", "accounting", "marketing", "human resource", "supply chain", "logistics", "banking", "analytics", "entrepreneur", "international business"])
            if any(k in c_low for k in ["health policy", "health care", "healthcare", "health management", "hospital management", "public health", "nursing", "clinical"]) and not any(k in t_low for k in ["health", "hospital", "pharma", "clinical", "nursing"]):
                return False, 20.0, f"Domain Mismatch: '{course_name}' is Healthcare / Public Health rather than MBA / Business."
            if any(k in c_low for k in ["sports management", "sport management", "sport science", "kinesiology"]) and not any(k in t_low for k in ["sport", "kinesiology", "athletic"]):
                return False, 20.0, f"Domain Mismatch: '{course_name}' is Sports Management rather than general MBA / Business."
            if wants_explicit_mba and not wants_mem and any(k in c_low for k in ["engineering management", "technology management", "construction management"]):
                if wants_mba_spec:
                    return False, 20.0, f"Domain Mismatch: '{course_name}' is Engineering/Tech Management rather than specialized MBA."
            if c_domain in {"FINANCE_ECONOMICS", "MCOM_COMMERCE", "BUSINESS_ANALYTICS"}:
                return True, 92.0, f"Cross-Stream Management Fit: Valid {student_stream or 'graduate'} progression."
            if c_domain == "CS_AI_DATA" and any(k in c_low for k in ["information systems", "engineering management", "technology management"]):
                if wants_explicit_mba and wants_mba_spec and not wants_mem:
                    return False, 20.0, f"Domain Mismatch: '{course_name}' is outside specialized MBA target."
                return True, 88.0, "Aligned Tech/Information Management transition."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) does not match MBA / Business Management."

        if student_domain == "CS_AI_DATA":
            if c_domain == "BUSINESS_ANALYTICS" or (c_domain == "ECE_EMBEDDED" and any(k in c_low for k in ["computing", "embedded", "robotics", "iot", "ai"])):
                return True, 86.0, "Adjacent Computing / Analytics specialization."
            if c_domain == "GENERAL" and any(k in c_low for k in ["information systems", "cloud", "computing", "software"]):
                return True, 85.0, "Aligned Computing pathway."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) is not Computer Science / Data / AI."

        if student_domain == "AUTOMOTIVE_MECH":
            if c_domain == "ECE_EMBEDDED" and any(k in c_low for k in ["mechatronic", "robotics", "control", "autonomous"]):
                return True, 85.0, "Adjacent Mechatronics / Robotics degree."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) is outside Mechanical / Automotive."

        if student_domain == "ECE_EMBEDDED":
            if c_domain == "AUTOMOTIVE_MECH" and any(k in c_low for k in ["robotics", "mechatronic", "autonomous"]):
                return True, 85.0, "Adjacent Robotics / Mechatronics engineering."
            if c_domain == "CS_AI_DATA" and any(k in c_low for k in ["embedded", "iot", "robotics", "hardware", "signal"]):
                return True, 84.0, "Adjacent Computing / Embedded Systems specialization."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) is outside Electrical / Electronics."

        if student_domain == "CIVIL_STRUCTURAL" and c_domain == "ARCHITECTURE" and any(k in c_low for k in ["construction", "urban", "structural"]):
            return True, 82.0, "Adjacent Urban / Construction Engineering."

        if student_domain == "ARCHITECTURE" and c_domain == "CIVIL_STRUCTURAL" and any(k in c_low for k in ["urban", "sustainable", "design"]):
            return True, 82.0, "Adjacent Sustainable Urban Design."

        if student_domain == "ENGINEERING_GENERAL":
            if c_domain in {"AUTOMOTIVE_MECH", "ECE_EMBEDDED", "CIVIL_STRUCTURAL", "CHEMICAL_MATERIALS"} or "engineering" in c_low:
                return True, 92.0, "Aligned Engineering & Technology degree."
            return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) is not an Engineering degree."

        # Strict isolation for LAW_LEGAL, PSYCHOLOGY, DESIGN_MEDIA, HOSPITALITY_TOURISM, SPORTS_SCIENCE, BIOTECH_HEALTH, AGRICULTURE_ENV, MEDICINE_CLINICAL:
        return False, 20.0, f"Domain Mismatch: '{course_name}' ({c_domain}) does not match target field ({student_domain})."
