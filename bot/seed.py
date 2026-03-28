"""
Seed script: fills categories and products for НАГАНО restaurant.
Run: docker-compose run bot python -m bot.seed
"""
import asyncio
from decimal import Decimal

import structlog

from bot.database.models import Base, Category, Product
from bot.database.session import async_session_factory, engine

logger = structlog.get_logger()

MENU_DATA = [
    {
        "name": "Сеты",
        "slug": "sets",
        "emoji": "🎁",
        "sort_order": 1,
        "products": [
            {"name": "Сет «Лайт»", "description": "8 роллов на выбор", "price": Decimal("490"), "weight_grams": 350},
            {"name": "Сет «Стандарт»", "description": "16 роллов на выбор", "price": Decimal("890"), "weight_grams": 700},
            {"name": "Сет «Вечеринка»", "description": "32 ролла на выбор", "price": Decimal("1690"), "weight_grams": 1400},
            {"name": "Сет «Семейный»", "description": "24 ролла + 2 соуса", "price": Decimal("1290"), "weight_grams": 1050},
        ],
    },
    {
        "name": "Роллы классические",
        "slug": "rolls-classic",
        "emoji": "🍣",
        "sort_order": 2,
        "products": [
            {"name": "Ролл Нагано", "description": "Лосось, сливочный сыр, огурец, авокадо (8 шт)", "price": Decimal("390"), "weight_grams": 220},
            {"name": "Филадельфия", "description": "Лосось, сливочный сыр (8 шт)", "price": Decimal("420"), "weight_grams": 240},
            {"name": "Калифорния", "description": "Краб, авокадо, огурец, икра тобико (8 шт)", "price": Decimal("350"), "weight_grams": 210},
            {"name": "Огурец-авокадо", "description": "Огурец, авокадо, кунжут (8 шт)", "price": Decimal("250"), "weight_grams": 180},
            {"name": "Дракон", "description": "Угорь, авокадо, огурец, унаги соус (8 шт)", "price": Decimal("480"), "weight_grams": 260},
            {"name": "Радуга", "description": "Лосось, тунец, краб, авокадо (8 шт)", "price": Decimal("460"), "weight_grams": 250},
        ],
    },
    {
        "name": "Роллы запечённые",
        "slug": "rolls-baked",
        "emoji": "🔥",
        "sort_order": 3,
        "products": [
            {"name": "Запечённый лосось", "description": "Лосось, сливочный сыр, майонез, запечённый (8 шт)", "price": Decimal("440"), "weight_grams": 250},
            {"name": "Запечённый краб", "description": "Краб, авокадо, майонез, запечённый (8 шт)", "price": Decimal("410"), "weight_grams": 240},
            {"name": "Запечённая креветка", "description": "Тигровая креветка, сыр, соус спайси (8 шт)", "price": Decimal("460"), "weight_grams": 255},
            {"name": "Вулкан", "description": "Лосось, икра масаго, сыр, острый соус (8 шт)", "price": Decimal("490"), "weight_grams": 265},
        ],
    },
    {
        "name": "Пицца",
        "slug": "pizza",
        "emoji": "🍕",
        "sort_order": 4,
        "products": [
            {"name": "Маргарита (30 см)", "description": "Томатный соус, моцарелла, помидоры, базилик", "price": Decimal("450"), "weight_grams": 500},
            {"name": "Пепперони (30 см)", "description": "Томатный соус, моцарелла, пепперони", "price": Decimal("550"), "weight_grams": 550},
            {"name": "4 сыра (30 см)", "description": "Моцарелла, чеддер, дор блю, пармезан", "price": Decimal("600"), "weight_grams": 520},
            {"name": "Гавайская (30 см)", "description": "Томатный соус, моцарелла, курица, ананас", "price": Decimal("530"), "weight_grams": 540},
            {"name": "Маргарита (23 см)", "description": "Томатный соус, моцарелла, помидоры, базилик", "price": Decimal("320"), "weight_grams": 350},
            {"name": "Пепперони (23 см)", "description": "Томатный соус, моцарелла, пепперони", "price": Decimal("390"), "weight_grams": 380},
        ],
    },
    {
        "name": "Вок-лапша",
        "slug": "wok",
        "emoji": "🍜",
        "sort_order": 5,
        "products": [
            {"name": "Вок с курицей", "description": "Яичная лапша, курица, овощи, соус терияки", "price": Decimal("320"), "weight_grams": 350},
            {"name": "Вок с креветками", "description": "Яичная лапша, тигровые креветки, овощи", "price": Decimal("390"), "weight_grams": 340},
            {"name": "Вок с говядиной", "description": "Яичная лапша, говядина, перец, грибы", "price": Decimal("370"), "weight_grams": 360},
            {"name": "Вок с овощами", "description": "Рисовая лапша, сезонные овощи, соус", "price": Decimal("280"), "weight_grams": 320},
        ],
    },
    {
        "name": "Бургеры",
        "slug": "burgers",
        "emoji": "🍔",
        "sort_order": 6,
        "products": [
            {"name": "Классик", "description": "Говяжья котлета, листья салата, томат, лук, соус", "price": Decimal("320"), "weight_grams": 280},
            {"name": "Чикен", "description": "Куриная котлета в панировке, салат, томат", "price": Decimal("310"), "weight_grams": 270},
            {"name": "Двойной", "description": "Две говяжьи котлеты, двойной сыр, бекон", "price": Decimal("450"), "weight_grams": 380},
            {"name": "Барбекю", "description": "Говяжья котлета, лук, соус BBQ, чеддер", "price": Decimal("360"), "weight_grams": 300},
        ],
    },
    {
        "name": "Горячие блюда",
        "slug": "hot",
        "emoji": "🍱",
        "sort_order": 7,
        "products": [
            {"name": "Темпура (8 шт)", "description": "Креветки и овощи в хрустящем кляре", "price": Decimal("340"), "weight_grams": 200},
            {"name": "Гёдза (6 шт)", "description": "Японские пельмени с курицей и капустой", "price": Decimal("290"), "weight_grams": 180},
            {"name": "Мисо-суп", "description": "Традиционный японский суп с тофу и водорослями", "price": Decimal("190"), "weight_grams": 300},
            {"name": "Том-ям", "description": "Тайский суп с креветками и кокосовым молоком", "price": Decimal("350"), "weight_grams": 350},
        ],
    },
    {
        "name": "Напитки",
        "slug": "drinks",
        "emoji": "🥤",
        "sort_order": 8,
        "products": [
            {"name": "Кола 0.5л", "description": "Coca-Cola 0.5 л", "price": Decimal("90"), "weight_grams": 500},
            {"name": "Сок 0.2л", "description": "Яблочный / апельсиновый / вишнёвый", "price": Decimal("80"), "weight_grams": 200},
            {"name": "Вода 0.5л", "description": "Негазированная питьевая вода", "price": Decimal("60"), "weight_grams": 500},
            {"name": "Лимонад 0.5л", "description": "Домашний лимонад (клубника / цитрус)", "price": Decimal("120"), "weight_grams": 500},
        ],
    },
    {
        "name": "Соусы",
        "slug": "sauces",
        "emoji": "🥣",
        "sort_order": 9,
        "products": [
            {"name": "Соевый соус", "description": "Классический японский соевый соус", "price": Decimal("30"), "weight_grams": 30},
            {"name": "Спайси соус", "description": "Острый соус на основе майонеза", "price": Decimal("40"), "weight_grams": 30},
            {"name": "Унаги соус", "description": "Сладкий соус на основе угрей", "price": Decimal("40"), "weight_grams": 30},
            {"name": "Кимчи соус", "description": "Корейский острый соус", "price": Decimal("40"), "weight_grams": 30},
        ],
    },
]


async def seed() -> None:
    logger.info("seed_started")

    async with async_session_factory() as session:
        for i, cat_data in enumerate(MENU_DATA):
            products_data = cat_data.pop("products")
            category = Category(**cat_data)
            session.add(category)
            await session.flush()

            for j, prod_data in enumerate(products_data):
                product = Product(
                    category_id=category.id,
                    sort_order=j,
                    is_available=True,
                    **prod_data,
                )
                session.add(product)

        await session.commit()
        logger.info("seed_complete")


async def main() -> None:
    await seed()


if __name__ == "__main__":
    asyncio.run(main())
