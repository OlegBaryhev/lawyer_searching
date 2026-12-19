import json
import re
import urllib.error
import urllib.request

from app.schemas import AiOpinionRequest, AiOpinionResponse, AiScore


PROVIDERS = (
    ("https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions", "Qwen3.6-27B"),
    ("https://blockrun.ai/api/v1/chat/completions", "nvidia/nemotron-3.5-lightning"),
    ("https://flm.stonech.at/v1/chat/completions", "auto"),
)
_CACHE: dict[str, AiOpinionResponse] = {}


def _extract_json(text: str) -> dict[str, object]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?", "", stripped).strip()
        stripped = re.sub(r"```$", "", stripped).strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Neural response is not JSON")
    payload = json.loads(stripped[start:end + 1])
    if not isinstance(payload, dict):
        raise ValueError("Neural response is not an object")
    return payload


def _build_prompt(payload: AiOpinionRequest) -> str:
    lawyers = [
        {
            "id": lawyer.id,
            "fullName": lawyer.fullName,
            "rating": lawyer.rating,
            "reviewsCount": lawyer.reviewsCount,
            "experienceYears": lawyer.experienceYears,
            "courtCases": lawyer.courtCases,
            "casePrice": lawyer.casePrice,
            "consultationPrice": lawyer.consultationPrice,
            "specialization": lawyer.specialization,
            "achievements": lawyer.achievements,
            "city": lawyer.city,
            "remoteAvailable": lawyer.remoteAvailable,
            "notes": lawyer.notes,
        }
        for lawyer in payload.lawyers
    ]
    return (
        "Оцени адвокатов по разделу общего имущества. "
        "Верни только JSON вида "
        '{"scores":[{"id":"...","score":0-100,"reason":"..."}]}. '
        "score — целое число от 0 до 100, где 100 самый подходящий кандидат. "
        "Учитывай веса важности параметров, рейтинг, отзывы, стаж, судебные дела, "
        "цены, дистанционную работу, специализацию и достижения. "
        f"Поиск: {payload.search or 'нет'}. "
        f"Веса: {payload.weights.model_dump()}. "
        f"Кандидаты: {json.dumps(lawyers, ensure_ascii=False)}."
    )


def _read_content(raw: object) -> str:
    if isinstance(raw, str):
        return raw
    if not isinstance(raw, dict):
        return ""
    choices = raw.get("choices")
    if isinstance(choices, list) and choices:
        first = choices[0]
        if isinstance(first, dict):
            message = first.get("message")
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                return message["content"]
    if isinstance(raw.get("content"), str):
        return raw["content"]
    return ""


def _call_provider(url: str, model: str, prompt: str) -> tuple[str, str]:
    body = json.dumps({
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Ты помощник по выбору адвоката. Отвечай только валидным JSON без пояснений.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
    }).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "lawyer-searching-hub/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        raw = json.loads(response.read().decode("utf-8"))
    content = _read_content(raw)
    if not content:
        raise ValueError("Neural response is empty")
    used_model = model
    if isinstance(raw, dict) and isinstance(raw.get("model"), str):
        used_model = raw["model"]
    return content, used_model


def request_ai_opinion(payload: AiOpinionRequest) -> AiOpinionResponse:
    prompt = _build_prompt(payload)
    cached = _CACHE.get(prompt)
    if cached is not None:
        return cached

    last_error: Exception | None = None
    failures: list[str] = []
    allowed_ids = {lawyer.id for lawyer in payload.lawyers}
    for url, model in PROVIDERS:
        try:
            content, used_model = _call_provider(url, model, prompt)
            parsed = _extract_json(content)
            scores_raw = parsed.get("scores")
            if not isinstance(scores_raw, list):
                raise ValueError("Neural response has no scores")
            scores: list[AiScore] = []
            for item in scores_raw:
                if not isinstance(item, dict):
                    continue
                lawyer_id = item.get("id")
                score = item.get("score")
                reason = item.get("reason")
                if not isinstance(lawyer_id, str) or lawyer_id not in allowed_ids:
                    continue
                if not isinstance(score, (int, float)):
                    continue
                scores.append(AiScore(
                    id=lawyer_id,
                    score=max(0, min(100, float(score))),
                    reason=reason if isinstance(reason, str) else "",
                ))
            if not scores:
                raise ValueError("Neural response has no usable scores")
            result = AiOpinionResponse(scores=scores, model=used_model)
            _CACHE[prompt] = result
            return result
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as error:
            last_error = error
            if isinstance(error, urllib.error.HTTPError):
                failures.append(f"{model}:{error.code}")
            else:
                failures.append(f"{model}:{error}")
    if isinstance(last_error, urllib.error.HTTPError):
        raise RuntimeError(f"Neural API error: {', '.join(failures)}") from last_error
    raise RuntimeError(f"Neural API is unavailable: {', '.join(failures)}") from last_error
