from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Lawyer(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    fullName: str
    phone: str = ""
    email: str = ""
    sourceUrl: str
    sourcePlatform: str
    casePrice: float | None = None
    consultationPrice: float | None = None
    specialization: list[str] = Field(default_factory=list)
    achievements: str = ""
    rating: float | None = None
    reviewsCount: int | None = None
    city: str
    region: str
    remoteAvailable: bool | None = None
    notes: str = ""
    experienceYears: int | None = None
    courtCases: int | None = None


class FilterOption(BaseModel):
    value: str
    label: str


class FilterField(BaseModel):
    id: str
    label: str
    type: Literal["multiselect", "range", "boolean"]
    section: str
    options: list[FilterOption] | None = None
    min: float | None = None
    max: float | None = None
    unit: str | None = None


class ColumnField(BaseModel):
    key: str
    label: str
    sortable: bool = True
    kind: Literal["text", "number", "money", "rating", "boolean", "list", "link"] = "text"


class FiltersResponse(BaseModel):
    filters: list[FilterField]
    columns: list[ColumnField]


class LawyersResponse(BaseModel):
    items: list[Lawyer]
    total: int


class LawyerQuery(BaseModel):
    search: str | None = None
    sort: str = "rating"
    order: Literal["asc", "desc"] = "desc"
    region: list[str] = Field(default_factory=list)
    city: list[str] = Field(default_factory=list)
    sourcePlatform: list[str] = Field(default_factory=list)
    specialization: list[str] = Field(default_factory=list)
    remoteAvailable: bool | None = None
    casePriceMin: float | None = None
    casePriceMax: float | None = None
    consultationPriceMin: float | None = None
    consultationPriceMax: float | None = None
    ratingMin: float | None = None
    ratingMax: float | None = None
    experienceYearsMin: float | None = None
    experienceYearsMax: float | None = None


class AiLawyerInput(BaseModel):
    id: str
    fullName: str
    rating: float | None = None
    reviewsCount: int | None = None
    experienceYears: int | None = None
    courtCases: int | None = None
    casePrice: float | None = None
    consultationPrice: float | None = None
    specialization: list[str]
    achievements: str
    city: str
    remoteAvailable: bool | None = None
    notes: str = ""


class AiWeights(BaseModel):
    rating: float = 8
    reviewsCount: float = 6
    experienceYears: float = 7
    courtCases: float = 7
    casePrice: float = 5
    consultationPrice: float = 4
    remoteAvailable: float = 3


class AiOpinionRequest(BaseModel):
    lawyers: list[AiLawyerInput]
    weights: AiWeights = Field(default_factory=AiWeights)
    search: str = ""


class AiScore(BaseModel):
    id: str
    score: float
    reason: str = ""


class AiOpinionResponse(BaseModel):
    scores: list[AiScore]
    model: str
