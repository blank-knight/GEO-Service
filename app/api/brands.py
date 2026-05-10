from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas import BrandCreate, BrandResponse, BrandUpdate
from app.services.brand import BrandService

router = APIRouter(prefix="/api/brands", tags=["brands"])


@router.post("", response_model=BrandResponse, status_code=status.HTTP_201_CREATED)
async def create_brand(data: BrandCreate, session: AsyncSession = Depends(get_session)):
    return await BrandService(session).create(data)


@router.get("", response_model=list[BrandResponse])
async def list_brands(session: AsyncSession = Depends(get_session)):
    return await BrandService(session).list()


@router.get("/{brand_id}", response_model=BrandResponse)
async def get_brand(brand_id: str, session: AsyncSession = Depends(get_session)):
    brand = await BrandService(session).get(brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="品牌不存在")
    return brand


@router.put("/{brand_id}", response_model=BrandResponse)
async def update_brand(brand_id: str, data: BrandUpdate, session: AsyncSession = Depends(get_session)):
    brand = await BrandService(session).update(brand_id, data)
    if not brand:
        raise HTTPException(status_code=404, detail="品牌不存在")
    return brand


@router.delete("/{brand_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_brand(brand_id: str, session: AsyncSession = Depends(get_session)):
    deleted = await BrandService(session).delete(brand_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="品牌不存在")
