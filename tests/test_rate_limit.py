"""IP của client khi API nằm sau proxy (vé p8/05, review vòng 1).

Hợp đồng: chỉ tin header do proxy của mình ghi, theo thứ tự
`CF-Connecting-IP` (BEHIND_CLOUDFLARE) → `X-Real-IP` (BEHIND_PROXY) → peer host.
Tắt cờ mà vẫn đọc header là client tự khai IP để né hạn mức và làm sai `traces.ip_hmac`.
"""

from __future__ import annotations

from traffic_law_chatbot.api.rate_limit import get_client_ip

PEER = "172.19.0.5"  # IP container nginx khi KHÔNG đọc header


def test_behind_proxy_doc_x_real_ip():
    ip = get_client_ip({"x-real-ip": "203.0.113.7"}, PEER, behind_proxy=True)
    assert ip == "203.0.113.7"


def test_tat_behind_proxy_thi_bo_qua_x_real_ip():
    """Kẻ tấn công tự đặt `X-Real-IP` không đổi được IP mà server thấy."""
    ip = get_client_ip({"x-real-ip": "1.2.3.4"}, PEER, behind_proxy=False)
    assert ip == PEER


def test_cf_connecting_ip_thang_x_real_ip():
    """Sau Cloudflare Tunnel (có cả nginx): CF-Connecting-IP là IP thật người dùng."""
    ip = get_client_ip(
        {"cf-connecting-ip": "198.51.100.9", "x-real-ip": PEER},
        PEER,
        behind_cloudflare=True,
        behind_proxy=True,
    )
    assert ip == "198.51.100.9"
