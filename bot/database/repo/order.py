from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.database.models import Cart, CartItem, Order, OrderItem, OrderStatus, PaymentStatus, User


class OrderRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_order_from_cart(
        self,
        telegram_id: int,
        delivery_address: str,
        customer_name: str,
        customer_phone: str,
        comment: Optional[str] = None,
    ) -> Order:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            raise ValueError(f"User with telegram_id {telegram_id} not found")

        result = await self.session.execute(
            select(Cart)
            .where(Cart.user_id == user.id)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
        )
        cart = result.scalar_one_or_none()
        if not cart or not cart.items:
            raise ValueError("Cart is empty")

        total = Decimal("0")
        order_items = []
        for item in cart.items:
            if item.product and item.product.is_available:
                subtotal = item.product.price * item.quantity
                total += subtotal
                order_items.append(
                    OrderItem(
                        product_id=item.product_id,
                        quantity=item.quantity,
                        price_snapshot=item.product.price,
                        product_name_snapshot=item.product.name,
                    )
                )

        order = Order(
            user_id=user.id,
            delivery_address=delivery_address,
            comment=comment,
            total_amount=total,
            customer_name=customer_name,
            customer_phone=customer_phone,
            status=OrderStatus.NEW,
            payment_status=PaymentStatus.PENDING,
        )
        self.session.add(order)
        await self.session.flush()

        for oi in order_items:
            oi.order_id = order.id
            self.session.add(oi)

        await self.session.flush()
        return order

    async def get_order_by_id(self, order_id: int) -> Optional[Order]:
        result = await self.session.execute(
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.items).selectinload(OrderItem.product),
                selectinload(Order.user),
            )
        )
        return result.scalar_one_or_none()

    async def get_orders_by_telegram_id(self, telegram_id: int) -> List[Order]:
        result = await self.session.execute(
            select(Order)
            .join(User)
            .where(User.telegram_id == telegram_id)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .limit(10)
        )
        return list(result.scalars().all())

    async def update_status(self, order_id: int, status: OrderStatus) -> Optional[Order]:
        order = await self.get_order_by_id(order_id)
        if order:
            order.status = status
            await self.session.flush()
        return order

    async def update_payment_status(
        self, order_id: int, payment_status: PaymentStatus, payment_id: Optional[str] = None
    ) -> Optional[Order]:
        order = await self.get_order_by_id(order_id)
        if order:
            order.payment_status = payment_status
            if payment_id:
                order.payment_id = payment_id
            if payment_status == PaymentStatus.SUCCEEDED:
                order.status = OrderStatus.PAID
            elif payment_status == PaymentStatus.CANCELLED:
                order.status = OrderStatus.CANCELLED
            await self.session.flush()
        return order

    async def set_payment_id(self, order_id: int, payment_id: str) -> None:
        order = await self.get_order_by_id(order_id)
        if order:
            order.payment_id = payment_id
            await self.session.flush()
