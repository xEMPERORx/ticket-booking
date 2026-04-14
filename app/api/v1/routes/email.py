from typing import Annotated
from fastapi import APIRouter, Depends, Request

from app.core.dependency_factory import get_email_service
from app.services.email.email import EmailTemplateService

router = APIRouter(tags=["Email"])


@router.get("/")
async def list_slugs(service: EmailTemplateService = Depends(get_email_service)):
    return await service.list_templates()

@router.get("/{slug}")
async def get_by_slug(slug: str, service: EmailTemplateService = Depends(get_email_service)):
    return await service.get_template(slug)

@router.patch("/{slug}")
async def update_slug(
    slug: str,
    data: dict,
    service: EmailTemplateService = Depends(get_email_service)
):
    return await service.update_template(slug, data)
