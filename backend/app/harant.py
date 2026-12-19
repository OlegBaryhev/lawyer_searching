import json
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from time import sleep, time

from app.moscow_bar import lookup_formation, lookup_moscow_member
from app.moscow_oblast import lookup_oblast_member


BASE_URL = "https://harant.ru"
CATEGORY_URL = f"{BASE_URL}/lawyers/moskva/cat/imushhestvennye-spory/"
USER_AGENT = "lawyer-searching-hub/1.0"
CACHE_TTL = 600
PAGE_LIMIT = 6
CATALOG_LIMIT = 30
ACTIVE_STATUSES = {"Действующий", "Возобновлен"}
TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "j", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "cz",
    "ч": "ch", "ш": "sh", "щ": "shh", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya",
}

_cache: dict[str, tuple[float, str]] = {}
_catalog_cache: tuple[float, list[dict[str, object]]] | None = None
_profile_cache: dict[str, dict[str, object] | None] = {}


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
    return value.casefold().replace("ё", "е")


def _page_url(page: int) -> str:
    if page <= 1:
        return CATEGORY_URL
    return f"{CATEGORY_URL}page/{page}/"


def _parse_price(value: str) -> int | None:
    match = re.search(r"\d[\d\s]*", value)
    if not match:
        return None
    digits = re.sub(r"\D", "", match.group(0))
    if not digits:
        return None
    return int(digits)


def _price_map(html: str) -> dict[str, int]:
    prices: dict[str, int] = {}
    for name, raw in re.findall(r"<li><span>([^<]+)</span>\s*<span>\s*([^<]+)</span></li>", html):
        amount = _parse_price(raw)
        label = _clean(name)
        if amount is None or not label or label in prices:
            continue
        prices[label] = amount
    return prices


def _consultation_price(prices: dict[str, int]) -> int | None:
    if "Консультация устная" in prices:
        return prices["Консультация устная"]
    for label, amount in prices.items():
        if label.startswith("Консультация"):
            return amount
    return None


def _case_price(prices: dict[str, int]) -> int | None:
    if "Представительство в суде" in prices:
        return prices["Представительство в суде"]
    for label, amount in prices.items():
        if "Представительство в суде" in label:
            return amount
    return None


def _specializations(html: str) -> list[str]:
    block = re.search(r'<ul class="list_category">([\s\S]*?)</ul>', html)
    source = block.group(1) if block else html
    items = [_clean(item) for item in re.findall(r"/cat/[^\"']+/\"[^>]*>([^<]+)</a>", source)]
    if not items:
        items = [_clean(item) for item in re.findall(r"<li(?: class='hidden')?>([^<]+)</li>", html)]
    seen: list[str] = []
    for item in items:
        if item and item not in seen and not item.startswith("+"):
            seen.append(item)
    return seen


def _education(html: str) -> str:
    start = html.find('id="education_jurist"')
    if start < 0:
        return ""
    end = html.find('id="documents_jurist"', start + 1)
    if end < 0:
        end = html.find("Дипломы, сертификаты", start + 1)
    chunk = html[start:end] if end > start else html[start:start + 2500]
    text = _clean(chunk)
    text = re.sub(r"^.*?Образование и дипломы \(\d+\)\s*", "", text)
    text = text.replace("Документы не проверены", " ")
    text = re.sub(r"<[^>]*$", "", text)
    text = re.sub(r"\s+", " ", text).strip(" |")
    return text[:280]


def _remote(html: str) -> bool | None:
    if "Онлайн-услуги" in html:
        return True
    if "Встреча в офисе" in html or "Выезд к клиенту" in html:
        return False
    return None


def _rating(html: str) -> float | None:
    match = re.search(r'itemprop="aggregateRating"[\s\S]*?itemprop="ratingValue" content="([\d.]+)"', html)
    if not match:
        match = re.search(r'itemprop="ratingValue" content="([\d.]+)"', html)
    if not match:
        return None
    value = float(match.group(1))
    if value > 5:
        value = round(value / 2, 1)
    return value


def _reviews(html: str) -> int | None:
    match = re.search(r'itemprop="ratingCount" content="(\d+)"', html)
    if match:
        return int(match.group(1))
    match = re.search(r"(\d+)\s+отзыв", html)
    return int(match.group(1)) if match else None


def _experience(html: str) -> int | None:
    match = re.search(r"Стаж более (\d+) лет", html)
    return int(match.group(1)) if match else None


def _court_cases(html: str) -> int | None:
    match = re.search(r"(\d+)\s+судебн", html)
    return int(match.group(1)) if match else None


def _registry_number(html: str) -> str:
    match = re.search(r"Номер в реестре адвокатов:[\s\S]{0,400}?(\d+/\d+)", html)
    return match.group(1) if match else ""


def _meta(html: str, prop: str) -> str:
    match = re.search(rf'itemprop="{prop}" content="([^"]+)"', html)
    return unescape(match.group(1)).strip() if match else ""


def _address(html: str) -> str:
    match = re.search(r'data-copy-address="([^"]+)"', html)
    if match:
        return unescape(match.group(1)).strip()
    match = re.search(r'id="address_lawyer">([^<]+)<', html)
    if match:
        return _clean(match.group(1))
    return _meta(html, "streetAddress") or _meta(html, "address")


def _profile_url(path: str) -> str:
    if path.startswith("http"):
        return path
    return f"{BASE_URL}{path}"


def _parse_profile(url: str, html: str) -> dict[str, object] | None:
    if not html:
        return None
    registry_number = _registry_number(html)
    if not registry_number:
        return None
    prices = _price_map(html)
    email = _meta(html, "email")
    if email.endswith("@harant.ru"):
        email = ""
    name_match = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html)
    full_name = _clean(name_match.group(1)) if name_match else ""
    full_name = re.sub(r"^Адвокат\s+", "", full_name)
    return {
        "fullName": full_name,
        "registryNumber": registry_number,
        "profileUrl": url,
        "phone": _meta(html, "telephone"),
        "email": email,
        "address": _address(html),
        "casePrice": _case_price(prices),
        "consultationPrice": _consultation_price(prices),
        "specialization": _specializations(html),
        "rating": _rating(html),
        "reviewsCount": _reviews(html),
        "experienceYears": _experience(html),
        "courtCases": _court_cases(html),
        "education": _education(html),
        "remoteAvailable": _remote(html),
    }


def _load_profile(url: str) -> dict[str, object] | None:
    if url in _profile_cache:
        return _profile_cache[url]
    html = _fetch(url)
    if not html:
        return None
    parsed = _parse_profile(url, html)
    _profile_cache[url] = parsed
    return parsed


def _listing_advocates(html: str) -> list[dict[str, object]]:
    advocates: list[dict[str, object]] = []
    for raw in re.findall(r'<script type="application/json" data-hrnt-lawyer-portrait>(.*?)</script>', html):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict) or data.get("role") != "Адвокат":
            continue
        path = data.get("profileUrl")
        name = data.get("name")
        if not isinstance(path, str) or not isinstance(name, str):
            continue
        advocates.append({
            "fullName": name,
            "profileUrl": _profile_url(path),
            "experienceYears": data.get("experience") if isinstance(data.get("experience"), int) else None,
            "courtCases": data.get("casesCount") if isinstance(data.get("casesCount"), int) else None,
            "reviewsCount": data.get("reviewCount") if isinstance(data.get("reviewCount"), int) else None,
            "rating": (float(data["rating"]) / 2) if isinstance(data.get("rating"), (int, float)) else None,
        })
    return advocates


def _slug(full_name: str) -> str:
    letters = []
    for char in full_name.casefold().replace("ё", "е"):
        if char in TRANSLIT:
            letters.append(TRANSLIT[char])
        elif char.isalnum():
            letters.append(char)
        elif char in {" ", "-", "."}:
            letters.append("-")
    slug = re.sub(r"-{2,}", "-", "".join(letters)).strip("-")
    return slug


def _candidate_urls(full_name: str) -> list[str]:
    slug = _slug(full_name)
    if not slug:
        return []
    return [
        f"{BASE_URL}/lawyers/moskva/{slug}/",
        f"{BASE_URL}/lawyers/moskva/{slug}-2/",
    ]


def _confirm_member(profile: dict[str, object]) -> dict[str, str] | None:
    registry_number = str(profile.get("registryNumber") or "")
    full_name = str(profile.get("fullName") or "")
    if not registry_number:
        return None
    if registry_number.startswith("77/"):
        member = lookup_moscow_member(registry_number)
        if member is None or member["status"] not in ACTIVE_STATUSES:
            return None
    elif registry_number.startswith("50/"):
        member = lookup_oblast_member(registry_number)
        if member is None:
            return None
    else:
        return None
    if full_name and _normalize(member["fullName"]) != _normalize(full_name):
        return None
    return member


def _to_lawyer(member: dict[str, str], profile: dict[str, object], formation: dict[str, str] | None) -> dict[str, object]:
    registry_number = member["registryNumber"]
    oblast = registry_number.startswith("50/")
    registry_url = (
        f"https://www.apmo.ru/advokaty-palaty/reestr-advokatov/?q={registry_number.split('/', 1)[-1]}&how=r"
        if oblast
        else f"https://www.advokatymoscow.ru/reestr/members/?q%5Bnum%5D={registry_number}"
    )
    phone = str(profile.get("phone") or "") or (formation["phone"] if formation else "")
    email = str(profile.get("email") or "") or (formation["email"] if formation else "")
    address = str(profile.get("address") or "") or (formation["address"] if formation else "")
    education = str(profile.get("education") or "")
    achievements = education or member["formation"]
    return {
        "id": f"{'apmo' if oblast else 'apm'}-{registry_number.replace('/', '-')}",
        "fullName": member["fullName"],
        "phone": phone,
        "email": email,
        "sourceUrl": str(profile["profileUrl"]),
        "sourcePlatform": "HARANT",
        "casePrice": profile.get("casePrice"),
        "consultationPrice": profile.get("consultationPrice"),
        "specialization": profile.get("specialization") or [],
        "achievements": achievements,
        "rating": profile.get("rating"),
        "reviewsCount": profile.get("reviewsCount"),
        "city": "Москва",
        "region": "Московская область" if oblast else "Москва",
        "remoteAvailable": profile.get("remoteAvailable"),
        "notes": member["status"],
        "experienceYears": profile.get("experienceYears"),
        "courtCases": profile.get("courtCases"),
        "registryNumber": registry_number,
        "status": member["status"],
        "address": address,
        "formation": member["formation"],
        "education": education,
        "registryUrl": registry_url,
    }


def _build_lawyer(profile: dict[str, object]) -> dict[str, object] | None:
    member = _confirm_member(profile)
    if member is None:
        return None
    formation = (
        lookup_formation(member["formation"])
        if member["formation"] and member["registryNumber"].startswith("77/")
        else None
    )
    return _to_lawyer(member, profile, formation)


def load_harant_property_advocates() -> list[dict[str, object]]:
    global _catalog_cache
    now = time()
    if _catalog_cache and now - _catalog_cache[0] < CACHE_TTL:
        return _catalog_cache[1]
    listing: list[dict[str, object]] = []
    seen: set[str] = set()
    for page in range(1, PAGE_LIMIT + 1):
        html = _fetch(_page_url(page))
        if not html:
            break
        for item in _listing_advocates(html):
            url = str(item["profileUrl"])
            if url in seen:
                continue
            seen.add(url)
            listing.append(item)
        if len(listing) >= CATALOG_LIMIT * 2:
            break
        if f"page/{page + 1}/" not in html:
            break
    profiles: list[dict[str, object]] = []
    failed_profiles = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        for url, profile in zip(
            [str(item["profileUrl"]) for item in listing],
            pool.map(_load_profile, [str(item["profileUrl"]) for item in listing]),
        ):
            if profile is None and url not in _profile_cache:
                failed_profiles += 1
                continue
            if profile is not None:
                profiles.append(profile)
    lawyers: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for lawyer in pool.map(_build_lawyer, profiles):
            if lawyer is None:
                continue
            lawyers.append(lawyer)
            if len(lawyers) >= CATALOG_LIMIT:
                break
    if lawyers and failed_profiles == 0:
        _catalog_cache = (now, lawyers)
    return lawyers


def _find_profile_for_lawyer(full_name: str, registry_number: str) -> dict[str, object] | None:
    catalog = _catalog_cache[1] if _catalog_cache else []
    for lawyer in catalog:
        if lawyer.get("registryNumber") == registry_number:
            return {
                "fullName": lawyer["fullName"],
                "registryNumber": registry_number,
                "profileUrl": lawyer["sourceUrl"],
                "phone": lawyer.get("phone") or "",
                "email": lawyer.get("email") or "",
                "address": lawyer.get("address") or "",
                "casePrice": lawyer.get("casePrice"),
                "consultationPrice": lawyer.get("consultationPrice"),
                "specialization": lawyer.get("specialization") or [],
                "rating": lawyer.get("rating"),
                "reviewsCount": lawyer.get("reviewsCount"),
                "experienceYears": lawyer.get("experienceYears"),
                "courtCases": lawyer.get("courtCases"),
                "education": lawyer.get("education") or "",
                "remoteAvailable": lawyer.get("remoteAvailable"),
            }
    for url in _candidate_urls(full_name):
        profile = _load_profile(url)
        if profile and profile.get("registryNumber") == registry_number:
            return profile
    return None


def enrich_moscow_lawyers(records: list[dict[str, object]]) -> list[dict[str, object]]:
    enriched: list[dict[str, object]] = []
    for record in records:
        profile = _find_profile_for_lawyer(str(record["fullName"]), str(record.get("registryNumber") or ""))
        if profile is None:
            enriched.append(record)
            continue
        member = {
            "fullName": str(record["fullName"]),
            "registryNumber": str(record.get("registryNumber") or ""),
            "formation": str(record.get("formation") or ""),
            "status": str(record.get("status") or ""),
        }
        formation = {
            "phone": str(record.get("phone") or ""),
            "email": str(record.get("email") or ""),
            "address": str(record.get("address") or ""),
        }
        enriched.append(_to_lawyer(member, profile, formation))
    return enriched
