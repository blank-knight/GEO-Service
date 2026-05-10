from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas import ContentGapResponse, GenerateContentRequest, GeneratedContentResponse
from app.services.content import ContentService
from app.services.gap import GapService

router = APIRouter(prefix="/api/content", tags=["content"])


@router.get("/gaps", response_model=list[ContentGapResponse])
async def list_gaps(brand_id: str | None = None, session: AsyncSession = Depends(get_session)):
    return await ContentService(session).list_gaps(brand_id)


@router.post("/gaps/analyze", response_model=list[ContentGapResponse], status_code=status.HTTP_201_CREATED)
async def analyze_gaps(brand_id: str, session: AsyncSession = Depends(get_session)):
    try:
        return await GapService(session).analyze_gaps(brand_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/generated", response_model=list[GeneratedContentResponse])
async def list_generated_content(brand_id: str | None = None, session: AsyncSession = Depends(get_session)):
    return await ContentService(session).list_contents(brand_id)


@router.post("/generate", response_model=GeneratedContentResponse, status_code=status.HTTP_201_CREATED)
async def generate_content(data: GenerateContentRequest, session: AsyncSession = Depends(get_session)):
    try:
        return await ContentService(session).generate_content(data.gap_id, data.target_platform)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
