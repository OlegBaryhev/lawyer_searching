import re
import urllib.error
import urllib.parse
import urllib.request
from html import unescape
from time import sleep, time


BASE_URL = "https://www.apmo.ru"
REGISTRY_URL = f"{BASE_URL}/advokaty-palaty/reestr-advokatov/"
USER_AGENT = "lawyer-searching-hub/1.0"
CACHE_TTL = 600

_cache: dict[str, tuple[float, str]] = {}


def _fetch(url: str) -> str:
    cached = _cache.get(url)
    now = time()
    if cached and now - cached[0] < CACHE_TTL:
        return cached[1]
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    payload = ""
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                payload = response.read().decode("utf-8", "replace")
            break
        except (urllib.error.URLError, TimeoutError, ValueError):
            if attempt == 0:
                sleep(1)
    if not payload:
        return ""
    _cache[url] = (now, payload)
    return payload


def _clean(value: str) -> str:
    text = unescape(re.sub(r"<[^>]+>", " ", value))
    return re.sub(r"\s+", " ", text).strip()


def _title_name(value: str) -> str:
    parts = []
    for word in value.replace(",", " ").split():
        parts.append("-".join(piece[:1].upper() + piece[1:].lower() for piece in word.split("-") if piece))
    return " ".join(parts)


def _search_url(query: str) -> str:
    return f"{REGISTRY_URL}?{urllib.parse.urlencode({'q': query, 'how': 'r'})}"


def _member_rows(html: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for block in re.findall(r'<div class="search-result-item">([\s\S]*?)</div>\s*<hr>', html):
        title = re.search(r'class="lawyer-title">([\s\S]*?)</p>', block)
        if not title:
            continue
        title_text = _clean(title.group(1))
        number_match = re.search(r"(\d+/\d+)", title_text)
        if not number_match:
            continue
        full_name = _title_name(re.sub(r",?\s*реестровый №\s*\d+/\d+", "", title_text, flags=re.I))
        formation_match = re.search(r"Избранная форма адв\. образования:</strong>\s*([\s\S]*?)</div>", block)
        formation = _clean(formation_match.group(1)) if formation_match else ""
        rows.append({
            "fullName": full_name,
            "registryNumber": number_match.group(1),
            "formation": formation,
            "status": "В реестре",
        })
    return rows


def lookup_oblast_member(registry_number: str) -> dict[str, str] | None:
    query = registry_number.split("/", 1)[-1]
    rows = _member_rows(_fetch(_search_url(query)))
    return next((row for row in rows if row["registryNumber"] == registry_number), None)


def load_oblast_lawyers(search: str) -> list[dict[str, object]]:
    query = search.strip()
    if re.fullmatch(r"50/\d+", query):
        member = lookup_oblast_member(query)
        rows = [member] if member else []
    else:
        rows = _member_rows(_fetch(_search_url(query)))
    lawyers: list[dict[str, object]] = []
    for row in rows:
        registry_number = row["registryNumber"]
        lawyers.append({
            "id": f"apmo-{registry_number.replace('/', '-')}",
            "fullName": row["fullName"],
            "phone": "",
            "email": "",
            "sourceUrl": _search_url(registry_number.split("/", 1)[-1]),
            "sourcePlatform": "Адвокатская палата Московской области",
            "casePrice": None,
            "consultationPrice": None,
            "specialization": [],
            "achievements": row["formation"],
            "rating": None,
            "reviewsCount": None,
            "city": "Москва",
            "region": "Московская область",
            "remoteAvailable": None,
            "notes": row["status"],
            "experienceYears": None,
            "courtCases": None,
            "registryNumber": registry_number,
            "status": row["status"],
            "address": "",
            "formation": row["formation"],
        })
    return lawyers
