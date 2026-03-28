from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import Category, Product


class ProductRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_all_categories(self) -> List[Category]:
        result = await self.session.execute(
            select(Category).order_by(Category.sort_order, Category.id)
        )
        return list(result.scalars().all())

    async def get_category_by_id(self, category_id: int) -> Optional[Category]:
        result = await self.session.execute(
            select(Category).where(Category.id == category_id)
        )
        return result.scalar_one_or_none()

    async def get_products_by_category(
        self, category_id: int, offset: int = 0, limit: int = 5
    ) -> List[Product]:
        result = await self.session.execute(
            select(Product)
            .where(Product.category_id == category_id, Product.is_available == True)
            .order_by(Product.sort_order, Product.id)
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_products_by_category(self, category_id: int) -> int:
        from sqlalchemy import func
        result = await self.session.execute(
            select(func.count(Product.id))
            .where(Product.category_id == category_id, Product.is_available == True)
        )
        return result.scalar_one()

    async def get_product_by_id(self, product_id: int) -> Optional[Product]:
        result = await self.session.execute(
            select(Product).where(Product.id == product_id)
        )
        return result.scalar_one_or_none()
