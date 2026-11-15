"""Phiên quản trị độc lập (vé p9/01): `POST`/`GET`/`DELETE /api/admin/session`.

Router này **không** mang `require_admin` — nếu mang thì chính lệnh đăng nhập sẽ 401.
Lệnh ghi vẫn qua `require_csrf` (thiếu `X-Requested-With` ⇒ 403).

Cookie quản trị (`auth.ADMIN_COOKIE_NAME`) chỉ gửi tới `/api/admin` và sống 8 giờ; đọc
phiên bằng `auth.admin_account`, không bao giờ bằng cookie chat.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from traffic_law_chatbot.api import auth
from traffic_law_chatbot.api.admin import require_admin, require_csrf
from traffic_law_chatbot.api.schemas import Credentials

__all__ = ["router"]

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_csrf)])


@router.post("/session")
def create_session(body: Credentials, request: Request, response: Response) -> dict:
    """Đăng nhập quản trị: chỉ tài khoản `is_admin`, đặt cookie quản trị 8 giờ."""
    auth.throttle_admin_login(request)
    account = auth.authenticate(request, body.email, body.password)
    if account is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )
    if account["locked"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Tài khoản đã bị khoá"
        )
    if not account["is_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản không có quyền quản trị",
        )
    auth.set_admin_session(request, response, account["id"])
    return auth.public_account(account)


@router.get("/session")
def read_session(account: dict = Depends(require_admin)) -> dict:
    """Phiên quản trị hiện tại (ứng dụng quản trị không dùng `/api/auth/me`)."""
    return auth.public_account(account)


@router.delete("/session")
def delete_session(response: Response) -> dict:
    """Xoá cookie quản trị; cookie phiên chat trong cùng trình duyệt giữ nguyên.

    Có chủ đích **không** đòi phiên: đăng xuất phải chạy được cả khi phiên đã hết hạn
    hay đã bị thu quyền (khi đó `require_admin` sẽ 401 và cookie cũ ở lại máy). Lệnh
    ghi vẫn qua `require_csrf`, và `X-Requested-With` là header không đơn giản nên
    form/fetch chéo site bị chặn trước cả CSRF; hậu quả tối đa nếu lọt là logout CSRF
    (xoá cookie của nạn nhân, đăng nhập lại là xong) — không lộ dữ liệu, không nâng
    quyền.
    """
    auth.clear_admin_session(response)
    return {"status": "ok"}
