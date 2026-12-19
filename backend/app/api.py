import json

from fastapi import APIRouter, HTTPException, Query

from app.ai_opinion import request_ai_opinion
from app.lawyer_service import build_filters, filter_lawyers, get_lawyers
from app.schemas import AiOpinionRequest, AiOpinionResponse, FiltersResponse, LawyerQuery, LawyersResponse


router = APIRouter()


@router.get("/lawyers", response_model=LawyersResponse)
def list_lawyers(
    search: str | None = None,
    sort: str = "rating",
    order: str = "desc",
    region: list[str] | None = Query(default=None),
    city: list[str] | None = Query(default=None),
    sourcePlatform: list[str] | None = Query(default=None),
    specialization: list[str] | None = Query(default=None),
    remoteAvailable: bool | None = None,
    casePriceMin: float | None = None,
    casePriceMax: float | None = None,
    consultationPriceMin: float | None = None,
    consultationPriceMax: float | None = None,
    ratingMin: float | None = None,
    ratingMax: float | None = None,
    experienceYearsMin: float | None = None,
    experienceYearsMax: float | None = None,
) -> LawyersResponse:
    query = LawyerQuery(
        search=search,
        sort=sort,
        order="asc" if order == "asc" else "desc",
        region=region or [],
        city=city or [],
        sourcePlatform=sourcePlatform or [],
        specialization=specialization or [],
        remoteAvailable=remoteAvailable,
        casePriceMin=casePriceMin,
        casePriceMax=casePriceMax,
        consultationPriceMin=consultationPriceMin,
        consultationPriceMax=consultationPriceMax,
        ratingMin=ratingMin,
        ratingMax=ratingMax,
        experienceYearsMin=experienceYearsMin,
        experienceYearsMax=experienceYearsMax,
    )
    items = filter_lawyers(get_lawyers(search), query)
    return LawyersResponse(items=items, total=len(items))


@router.get("/filters", response_model=FiltersResponse)
def list_filters() -> FiltersResponse:
    return build_filters(get_lawyers())


@router.post("/ai/opinion", response_model=AiOpinionResponse)
def ai_opinion(payload: AiOpinionRequest) -> AiOpinionResponse:
    if not payload.lawyers:
        raise HTTPException(status_code=400, detail="Lawyers are required")
    try:
        return request_ai_opinion(payload)
    except (RuntimeError, ValueError, json.JSONDecodeError) as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
