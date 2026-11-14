from fastapi import APIRouter, Request, Header, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db
from app.services.webhook_service import WebhookService
from app.schemas.webhook import WebhookProcessingResponse

router = APIRouter()


@router.post(
    "/superleap",
    response_model=WebhookProcessingResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Superleap CRM Inbound Webhook",
    description="Ingests student profile questionnaire from Superleap CRM. Authenticates using HMAC-SHA256 signature in X-Superleap-Signature."
)
async def receive_superleap_webhook(
    request: Request,
    x_superleap_signature: Optional[str] = Header(None, alias="X-Superleap-Signature"),
    db: AsyncSession = Depends(get_db)
):
    raw_body = await request.body()
    headers_dict = dict(request.headers)
    
    response = await WebhookService.process_superleap_payload(
        raw_body=raw_body,
        signature=x_superleap_signature,
        headers=headers_dict,
        db=db
    )
    return response
