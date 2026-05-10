from fastapi import APIRouter, Depends, HTTPException, Query as ApiQuery, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas import GenerateQueriesRequest, QueryCreate, QueryResponse, QueryUpdate
from app.services.query import QueryService

router = APIRouter(prefix="/api/queries", tags=["queries"])


@router.post("", response_model=QueryResponse, status_code=status.HTTP_201_CREATED)
async def create_query(data: QueryCreate, session: AsyncSession = Depends(get_session)):
    return await QueryService(session).create(data)


@router.get("", response_model=list[QueryResponse])
async def list_queries(
    brand_id: str | None = None,
    enabled: bool | None = ApiQuery(default=None),
    session: AsyncSession = Depends(get_session),
):
    return await QueryService(session).list(brand_id=brand_id, enabled=enabled)


@router.put("/{query_id}", response_model=QueryResponse)
async def update_query(query_id: str, data: QueryUpdate, session: AsyncSession = Depends(get_session)):
    query = await QueryService(session).update(query_id, data)
    if not query:
        raise HTTPException(status_code=404, detail="查询不存在")
    return query


@router.delete("/{query_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_query(query_id: str, session: AsyncSession = Depends(get_session)):
    deleted = await QueryService(session).delete(query_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="查询不存在")


@router.post("/generate", response_model=list[QueryResponse], status_code=status.HTTP_201_CREATED)
async def generate_queries(data: GenerateQueriesRequest, session: AsyncSession = Depends(get_session)):
    try:
        return await QueryService(session).generate_queries(data.brand_id, data.count_per_category, data.language)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
