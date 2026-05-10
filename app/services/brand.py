from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Brand
from app.schemas import BrandCreate, BrandUpdate


class BrandService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: BrandCreate) -> Brand:
        brand = Brand(**data.model_dump())
        self.session.add(brand)
        await self.session.commit()
        await self.session.refresh(brand)
        return brand

    async def get(self, brand_id: str) -> Brand | None:
        return await self.session.get(Brand, brand_id)

    async def list(self) -> list[Brand]:
        result = await self.session.execute(select(Brand).order_by(Brand.created_at.desc()))
        return list(result.scalars().all())

    async def update(self, brand_id: str, data: BrandUpdate) -> Brand | None:
        brand = await self.get(brand_id)
        if not brand:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(brand, field, value)
        await self.session.commit()
        await self.session.refresh(brand)
        return brand

    async def delete(self, brand_id: str) -> bool:
        brand = await self.get(brand_id)
        if not brand:
            return False
        await self.session.delete(brand)
        await self.session.commit()
        return True
