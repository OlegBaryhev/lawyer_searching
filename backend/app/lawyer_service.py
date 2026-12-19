from collections.abc import Iterable

from app.data_loader import KNOWN_FIELDS, load_lawyers
from app.schemas import (
    ColumnField,
    FilterField,
    FilterOption,
    FiltersResponse,
    Lawyer,
    LawyerQuery,
)


BASE_COLUMNS: list[ColumnField] = [
    ColumnField(key="fullName", label="ФИО", kind="text"),
    ColumnField(key="phone", label="Телефон", kind="text"),
    ColumnField(key="email", label="Email", kind="text"),
    ColumnField(key="sourcePlatform", label="Платформа", kind="text"),
    ColumnField(key="sourceUrl", label="Источник", kind="link"),
    ColumnField(key="casePrice", label="Цена за дело", kind="money"),
    ColumnField(key="consultationPrice", label="Консультация", kind="money"),
    ColumnField(key="specialization", label="Специализация", kind="list"),
    ColumnField(key="achievements", label="Достижения", kind="text"),
    ColumnField(key="rating", label="Рейтинг", kind="rating"),
    ColumnField(key="reviewsCount", label="Отзывы", kind="number"),
    ColumnField(key="city", label="Город", kind="text"),
    ColumnField(key="region", label="Регион", kind="text"),
    ColumnField(key="remoteAvailable", label="Дистанционно", kind="boolean"),
    ColumnField(key="notes", label="Заметки", kind="text"),
    ColumnField(key="experienceYears", label="Стаж, лет", kind="number"),
    ColumnField(key="courtCases", label="Дела в суде", kind="number"),
]

FILTER_LABELS = {
    "casePrice": "Цена за дело",
    "consultationPrice": "Цена консультации",
    "rating": "Рейтинг",
    "experienceYears": "Стаж, лет",
    "region": "Регион",
    "city": "Город",
    "sourcePlatform": "Платформа",
    "specialization": "Специализация",
    "remoteAvailable": "Дистанционная работа",
}

RANGE_UNITS = {
    "casePrice": "₽",
    "consultationPrice": "₽",
    "rating": "",
    "experienceYears": "лет",
}

FILTER_SECTIONS = {
    "casePrice": "Цена",
    "consultationPrice": "Цена",
    "rating": "Оценка",
    "experienceYears": "Оценка",
    "region": "География",
    "city": "География",
    "sourcePlatform": "Практика",
    "specialization": "Практика",
    "remoteAvailable": "Практика",
}

SEARCH_FIELDS = (
    "fullName",
    "phone",
    "email",
    "sourcePlatform",
    "achievements",
    "city",
    "region",
    "notes",
)


def _unique_sorted(values: Iterable[str]) -> list[str]:
    return sorted({value for value in values if value})


def _range_bounds(lawyers: list[Lawyer], field: str) -> tuple[float, float]:
    numbers = [float(getattr(lawyer, field)) for lawyer in lawyers if getattr(lawyer, field, None) is not None]
    if not numbers:
        return 0, 0
    return min(numbers), max(numbers)


def _matches_search(lawyer: Lawyer, search: str) -> bool:
    needle = search.casefold()
    haystacks = [str(getattr(lawyer, field, "") or "") for field in SEARCH_FIELDS]
    haystacks.extend(lawyer.specialization)
    extra = lawyer.model_extra or {}
    haystacks.extend(str(value) for value in extra.values() if value is not None)
    return any(needle in item.casefold() for item in haystacks)


def _in_range(value: float | None, minimum: float | None, maximum: float | None) -> bool:
    if value is None:
        return minimum is None and maximum is None
    if minimum is not None and value < minimum:
        return False
    if maximum is not None and value > maximum:
        return False
    return True


def _sort_value(lawyer: Lawyer, field: str) -> tuple[int, object]:
    value = getattr(lawyer, field, None)
    if value is None and lawyer.model_extra:
        value = lawyer.model_extra.get(field)
    if value is None:
        return (1, "")
    if isinstance(value, list):
        return (0, ", ".join(str(item) for item in value).casefold())
    if isinstance(value, str):
        return (0, value.casefold())
    return (0, value)


def get_lawyers(search: str | None = None) -> list[Lawyer]:
    return load_lawyers(search)


def filter_lawyers(lawyers: list[Lawyer], query: LawyerQuery) -> list[Lawyer]:
    result = lawyers
    if query.search:
        result = [lawyer for lawyer in result if _matches_search(lawyer, query.search)]
    if query.region:
        allowed = set(query.region)
        result = [lawyer for lawyer in result if lawyer.region in allowed]
    if query.city:
        allowed = set(query.city)
        result = [lawyer for lawyer in result if lawyer.city in allowed]
    if query.sourcePlatform:
        allowed = set(query.sourcePlatform)
        result = [lawyer for lawyer in result if lawyer.sourcePlatform in allowed]
    if query.specialization:
        allowed = set(query.specialization)
        result = [lawyer for lawyer in result if allowed.intersection(lawyer.specialization)]
    if query.remoteAvailable is not None:
        result = [lawyer for lawyer in result if lawyer.remoteAvailable is query.remoteAvailable]
    result = [
        lawyer
        for lawyer in result
        if _in_range(lawyer.casePrice, query.casePriceMin, query.casePriceMax)
        and _in_range(lawyer.consultationPrice, query.consultationPriceMin, query.consultationPriceMax)
        and _in_range(lawyer.rating, query.ratingMin, query.ratingMax)
        and _in_range(
            float(lawyer.experienceYears) if lawyer.experienceYears is not None else None,
            query.experienceYearsMin,
            query.experienceYearsMax,
        )
    ]
    reverse = query.order == "desc"
    return sorted(result, key=lambda lawyer: _sort_value(lawyer, query.sort), reverse=reverse)


def build_filters(lawyers: list[Lawyer]) -> FiltersResponse:
    specializations = _unique_sorted(item for lawyer in lawyers for item in lawyer.specialization)
    filters = [
        FilterField(
            id="casePrice",
            label=FILTER_LABELS["casePrice"],
            type="range",
            section=FILTER_SECTIONS["casePrice"],
            min=_range_bounds(lawyers, "casePrice")[0],
            max=_range_bounds(lawyers, "casePrice")[1],
            unit=RANGE_UNITS["casePrice"],
        ),
        FilterField(
            id="consultationPrice",
            label=FILTER_LABELS["consultationPrice"],
            type="range",
            section=FILTER_SECTIONS["consultationPrice"],
            min=_range_bounds(lawyers, "consultationPrice")[0],
            max=_range_bounds(lawyers, "consultationPrice")[1],
            unit=RANGE_UNITS["consultationPrice"],
        ),
        FilterField(
            id="rating",
            label=FILTER_LABELS["rating"],
            type="range",
            section=FILTER_SECTIONS["rating"],
            min=_range_bounds(lawyers, "rating")[0],
            max=_range_bounds(lawyers, "rating")[1],
        ),
        FilterField(
            id="experienceYears",
            label=FILTER_LABELS["experienceYears"],
            type="range",
            section=FILTER_SECTIONS["experienceYears"],
            min=_range_bounds(lawyers, "experienceYears")[0],
            max=_range_bounds(lawyers, "experienceYears")[1],
            unit=RANGE_UNITS["experienceYears"],
        ),
        FilterField(
            id="region",
            label=FILTER_LABELS["region"],
            type="multiselect",
            section=FILTER_SECTIONS["region"],
            options=[FilterOption(value=value, label=value) for value in _unique_sorted(lawyer.region for lawyer in lawyers)],
        ),
        FilterField(
            id="city",
            label=FILTER_LABELS["city"],
            type="multiselect",
            section=FILTER_SECTIONS["city"],
            options=[FilterOption(value=value, label=value) for value in _unique_sorted(lawyer.city for lawyer in lawyers)],
        ),
        FilterField(
            id="sourcePlatform",
            label=FILTER_LABELS["sourcePlatform"],
            type="multiselect",
            section=FILTER_SECTIONS["sourcePlatform"],
            options=[
                FilterOption(value=value, label=value)
                for value in _unique_sorted(lawyer.sourcePlatform for lawyer in lawyers)
            ],
        ),
        FilterField(
            id="specialization",
            label=FILTER_LABELS["specialization"],
            type="multiselect",
            section=FILTER_SECTIONS["specialization"],
            options=[FilterOption(value=value, label=value) for value in specializations],
        ),
        FilterField(
            id="remoteAvailable",
            label=FILTER_LABELS["remoteAvailable"],
            type="boolean",
            section=FILTER_SECTIONS["remoteAvailable"],
        ),
    ]
    extra_labels = {
        "registryNumber": "Реестровый номер",
        "status": "Статус",
        "address": "Адрес",
        "formation": "Адвокатское образование",
        "education": "Образование",
        "registryUrl": "Реестр",
    }
    extra_keys: list[str] = []
    for lawyer in lawyers:
        for key in (lawyer.model_extra or {}):
            if key not in extra_keys and key not in KNOWN_FIELDS:
                extra_keys.append(key)
    columns = [
        *BASE_COLUMNS,
        *[ColumnField(key=key, label=extra_labels.get(key, key), kind="text") for key in extra_keys],
    ]
    return FiltersResponse(filters=filters, columns=columns)
