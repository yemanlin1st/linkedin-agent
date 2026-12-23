from fastapi import APIRouter, HTTPException
router = APIRouter()

@router.post("/webhook/whatsapp")
async def whatsapp_webhook():
    # Fail closed until signed, sender-bound, single-use approval is qualified.
    raise HTTPException(status_code=503, detail="Approval channel not yet qualified")
