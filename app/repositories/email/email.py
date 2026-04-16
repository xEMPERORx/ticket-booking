from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db_model import EmailTemplateConfig

class EmailTemplateRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self):
        result = await self.db.execute(select(EmailTemplateConfig))
        return result.scalars().all()

    async def get_by_slug(self, slug: str):
        result = await self.db.execute(
            select(EmailTemplateConfig).where(EmailTemplateConfig.slug == slug)
        )
        return result.scalars().first()

    async def create(self, data: dict):
        new_template = EmailTemplateConfig(**data)
        self.db.add(new_template)
        return new_template

    async def update(self, slug: str, data: dict):
        update_data = {k: v for k, v in data.items() if v is not None}
        await self.db.execute(
            update(EmailTemplateConfig)
            .where(EmailTemplateConfig.slug == slug)
            .values(**update_data)
        )

    async def delete(self, slug: str):
        await self.db.execute(
            delete(EmailTemplateConfig).where(EmailTemplateConfig.slug == slug)
        )

    async def commit(self):
        await self.db.commit()
