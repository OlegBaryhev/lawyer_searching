import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from time import sleep, time


BASE_URL = "https://www.advokatymoscow.ru"
MEMBERS_URL = f"{BASE_URL}/reestr/members/"
FORMATION_URL = f"{BASE_URL}/reestr/formation/"
USER_AGENT = "lawyer-searching-hub/1.0"
ACTIVE_STATUSES = {"Действующий", "Возобновлен"}
CACHE_TTL = 600
DEFAULT_ACTIVE_LIMIT = 40
SEARCH_PAGE_LIMIT = 4
DEFAULT_PAGE_LIMIT = 12

_cache: dict[str, tuple[float, str]] = {}
_formation_cache: dict[str, dict[str, str] | None] = {}


def _fetch(url: str) -> str:
    cached = _cache.get(url)
    now = time()
    if cached and now - cached[0] < CACHE_TTL:
        return cached[1]
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    payload = ""
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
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


def _normalize(value: str) -> str:
    return (
        value.casefold()
        .replace("ё", "е")
        .replace("«", '"')
        .replace("»", '"')
        .replace("“", '"')
        .replace("”", '"')
    )


def _page_url(base: str, params: dict[str, str], page: int) -> str:
    query = dict(params)
    if page > 1:
        query["PAGEN_1"] = str(page)
    if not query:
        return base
    return f"{base}?{urllib.parse.urlencode(query)}"


def _member_rows(html: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for row in re.findall(r"<tr[\s\S]*?</tr>", html, flags=re.I):
        cells = re.findall(r"<td[\s\S]*?</td>", row, flags=re.I)
        if len(cells) < 4:
            continue
        full_name = _clean(cells[0])
        registry_number = _clean(cells[1])
        formation = _clean(cells[2])
        status = _clean(cells[3])
        if not full_name or not re.fullmatch(r"\d+/\d+", registry_number):
            continue
        rows.append({
            "fullName": full_name,
            "registryNumber": registry_number,
            "formation": "" if formation in {"—", "-"} else formation,
            "status": status,
        })
    return rows


def _formation_rows(html: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for row in re.findall(r"<tr[\s\S]*?</tr>", html, flags=re.I):
        cells = re.findall(r"<td[\s\S]*?</td>", row, flags=re.I)
        if len(cells) < 4:
            continue
        name = _clean(cells[0])
        if not name or name == "Наименование":
            continue
        rows.append({
            "name": name,
            "phone": _clean(cells[1]),
            "address": _clean(cells[2]),
            "email": _clean(cells[3]),
        })
    return rows


def _lookup_formation(name: str) -> dict[str, str] | None:
    if name in _formation_cache:
        return _formation_cache[name]
    html = _fetch(_page_url(FORMATION_URL, {"q[name]": name}, 1))
    needle = _normalize(name)
    match = next((row for row in _formation_rows(html) if _normalize(row["name"]) == needle), None)
    _formation_cache[name] = match
    return match


def _to_lawyer(row: dict[str, str], formation: dict[str, str] | None) -> dict[str, object]:
    registry_number = row["registryNumber"]
    source_url = _page_url(MEMBERS_URL, {"q[num]": registry_number}, 1)
    return {
        "id": f"apm-{registry_number.replace('/', '-')}",
        "fullName": row["fullName"],
        "phone": formation["phone"] if formation else "",
        "email": formation["email"] if formation else "",
        "sourceUrl": source_url,
        "sourcePlatform": "Адвокатская палата города Москвы",
        "casePrice": None,
        "consultationPrice": None,
        "specialization": [],
        "achievements": row["formation"],
        "rating": None,
        "reviewsCount": None,
        "city": "Москва",
        "region": "Москва",
        "remoteAvailable": None,
        "notes": row["status"],
        "experienceYears": None,
        "courtCases": None,
        "registryNumber": registry_number,
        "status": row["status"],
        "address": formation["address"] if formation else "",
        "formation": row["formation"],
    }


def _collect_members(params: dict[str, str], page_limit: int, active_only: bool, limit: int | None) -> list[dict[str, str]]:
    collected: list[dict[str, str]] = []
    seen: set[str] = set()
    for page in range(1, page_limit + 1):
        html = _fetch(_page_url(MEMBERS_URL, params, page))
        rows = _member_rows(html)
        if not rows:
            break
        for row in rows:
            if row["registryNumber"] in seen:
                continue
            if active_only and row["status"] not in ACTIVE_STATUSES:
                continue
            seen.add(row["registryNumber"])
            collected.append(row)
            if limit is not None and len(collected) >= limit:
                return collected
        if f"PAGEN_1={page + 1}" not in html:
            break
    return collected


def lookup_moscow_member(registry_number: str) -> dict[str, str] | None:
    rows = _collect_members({"q[num]": registry_number}, 1, False, None)
    return next((row for row in rows if row["registryNumber"] == registry_number), None)


def lookup_formation(name: str) -> dict[str, str] | None:
    return _lookup_formation(name)


def load_moscow_lawyers(search: str | None = None) -> list[dict[str, object]]:
    query = (search or "").strip()
    if re.fullmatch(r"\d+/\d+", query):
        rows = _collect_members({"q[num]": query}, 1, False, None)
    elif query:
        rows = _collect_members({"q[name]": query}, SEARCH_PAGE_LIMIT, False, 80)
    else:
        rows = _collect_members({}, DEFAULT_PAGE_LIMIT, True, DEFAULT_ACTIVE_LIMIT)
    formations = sorted({row["formation"] for row in rows if row["formation"]})
    found: dict[str, dict[str, str] | None] = {}
    if formations:
        with ThreadPoolExecutor(max_workers=6) as pool:
            for name, formation in zip(formations, pool.map(_lookup_formation, formations)):
                found[name] = formation
    return [_to_lawyer(row, found.get(row["formation"])) for row in rows]
