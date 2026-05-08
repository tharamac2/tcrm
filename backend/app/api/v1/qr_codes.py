"""QR code generator for contact cards, booking links, and payment links."""
import io, base64
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/qr", tags=["qr"])


def _make_qr_b64(data: str) -> str:
    import qrcode
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@router.get("/contact")
async def contact_qr(current_user: User = Depends(get_current_user)) -> dict:
    vcard = f"BEGIN:VCARD\nVERSION:3.0\nFN:{current_user.full_name}\nEMAIL:{current_user.email}\nORG:Tharamac\nEND:VCARD"
    return {"qr_base64": _make_qr_b64(vcard), "data": vcard, "type": "vcard"}


@router.get("/url")
async def url_qr(url: str = Query(...), current_user: User = Depends(get_current_user)) -> dict:
    return {"qr_base64": _make_qr_b64(url), "data": url, "type": "url"}


@router.get("/contact.png")
async def contact_qr_image(current_user: User = Depends(get_current_user)) -> Response:
    import qrcode
    vcard = f"BEGIN:VCARD\nVERSION:3.0\nFN:{current_user.full_name}\nEMAIL:{current_user.email}\nORG:Tharamac\nEND:VCARD"
    img = qrcode.make(vcard)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png", headers={"Content-Disposition": f"attachment; filename=contact-{current_user.id[:8]}.png"})
