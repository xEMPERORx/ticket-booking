from fastapi import HTTPException
from app.repositories.email.email import EmailTemplateRepository


class EmailTemplateService:
    def __init__(self, repo: EmailTemplateRepository):
        self.repo = repo

    async def list_templates(self):
        return await self.repo.get_all()

    async def get_template(self, slug: str):
        template = await self.repo.get_by_slug(slug)
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        return template

    async def update_template(self, slug: str, update_data: dict):
        await self.get_template(slug)
        await self.repo.update(slug, update_data)
        await self.repo.commit()
        return await self.repo.get_by_slug(slug)
