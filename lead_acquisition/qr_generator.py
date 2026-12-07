"""QR Code Generator for College and Campaign Registration URLs."""
from __future__ import annotations

import io
from typing import Optional


def generate_qr_svg(url: str, box_size: int = 10) -> str:
    """Generate a standalone SVG QR code for a given URL."""
    try:
        import qrcode
        import qrcode.image.svg

        factory = qrcode.image.svg.SvgPathImage
        img = qrcode.make(url, image_factory=factory, box_size=box_size)
        stream = io.BytesIO()
        img.save(stream)
        return stream.getvalue().decode("utf-8")
    except Exception:
        # Minimal fallback SVG box with encoded label
        safe_url = url.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">'
            f'<rect width="100%" height="100%" fill="#ffffff" stroke="#333333" stroke-width="2"/>'
            f'<text x="50%" y="45%" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#111827">Scan Registration URL</text>'
            f'<text x="50%" y="65%" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#4b5563">{safe_url[:30]}...</text>'
            f'</svg>'
        )


def build_registration_url(base_url: str, university: str, college_code: str = "", campaign_id: str = "") -> str:
    """Build a campaign/college-specific registration URL."""
    base = base_url.rstrip("/")
    params = []
    if university:
        params.append(f"university={university}")
    if college_code:
        params.append(f"college={college_code}")
    if campaign_id:
        params.append(f"campaign={campaign_id}")
    query = "&".join(params)
    return f"{base}/register?{query}" if query else f"{base}/register"
