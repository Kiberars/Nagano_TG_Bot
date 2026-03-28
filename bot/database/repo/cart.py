from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.database.models import Cart, CartItem, Product, User


class CartRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_user(self, telegram_id: int, username: Optional[str], full_name: Optional[str]) -> User:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            user = User(telegram_id=telegram_id, username=username, full_name=full_name)
            self.session.add(user)
            await self.session.flush()
        return user

    async def get_cart(self, telegram_id: int) -> Optional[Cart]:
        result = await self.session.execute(
            select(Cart)
            .join(User)
            .where(User.telegram_id == telegram_id)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
        )
        return result.scalar_one_or_none()

    async def get_or_create_cart(self, telegram_id: int, username: Optional[str] = None, full_name: Optional[str] = None) -> Cart:
        user = await self.get_or_create_user(telegram_id, username, full_name)
        result = await self.session.execute(
            select(Cart).where(Cart.user_id == user.id)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
        )
        cart = result.scalar_one_or_none()
        if not cart:
            cart = Cart(user_id=user.id)
            self.session.add(cart)
            await self.session.flush()
        return cart

    async def add_item(self, telegram_id: int, product_id: int, username: Optional[str] = None, full_name: Optional[str] = None) -> CartItem:
        cart = await self.get_or_create_cart(telegram_id, username, full_name)
        result = await self.session.execute(
            select(CartItem).where(CartItem.cart_id == cart.id, CartItem.product_id == product_id)
        )
        item = result.scalar_one_or_none()
        if item:
            item.quantity += 1
        else:
            item = CartItem(cart_id=cart.id, product_id=product_id, quantity=1)
            self.session.add(item)
        await self.session.flush()
        return item

    async def increment_item(self, cart_item_id: int) -> Optional[CartItem]:
        result = await self.session.execute(
            select(CartItem).where(CartItem.id == cart_item_id)
        )
        item = result.scalar_one_or_none()
        if item:
            item.quantity += 1
            await self.session.flush()
        return item

    async def decrement_item(self, cart_item_id: int) -> Optional[CartItem]:
        result = await self.session.execute(
            select(CartItem).where(CartItem.id == cart_item_id)
        )
        item = result.scalar_one_or_none()
        if item:
            if item.quantity > 1:
                item.quantity -= 1
            else:
                await self.session.delete(item)
                item = None
            await self.session.flush()
        return item

    async def remove_item(self, cart_item_id: int) -> None:
        result = await self.session.execute(
            select(CartItem).where(CartItem.id == cart_item_id)
        )
        item = result.scalar_one_or_none()
        if item:
            await self.session.delete(item)
            await self.session.flush()

    async def clear_cart(self, telegram_id: int) -> None:
        cart = await self.get_cart(telegram_id)
        if cart:
            await self.session.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
            await self.session.flush()

    async def get_cart_total(self, telegram_id: int) -> Decimal:
        cart = await self.get_cart(telegram_id)
        if not cart or not cart.items:
            return Decimal("0")
        total = Decimal("0")
        for item in cart.items:
            if item.product:
                total += item.product.price * item.quantity
        return total

    async def get_cart_items_count(self, telegram_id: int) -> int:
        cart = await self.get_cart(telegram_id)
        if not cart:
            return 0
        return sum(item.quantity for item in cart.items)
