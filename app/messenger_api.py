"""Talk to Meta: check webhook signatures and send messages (Send API)."""
import hashlib
import hmac
import logging

import httpx

from app.config import settings

log = logging.getLogger(__name__)

# One shared client keeps the HTTPS connection to Meta open between messages,
# so each reply skips a new TLS handshake (often 100-300 ms from Bangladesh).
_client = httpx.Client(timeout=10, http2=False)


def verify_signature(body: bytes, header: str | None) -> bool:
    """Check the X-Hub-Signature-256 header Meta adds to every webhook POST.

    The header is "sha256=<hex>" where hex = HMAC-SHA256(app_secret, raw body).
    If no app secret is set (local testing), skip the check.
    """
    if not settings.fb_app_secret:
        log.warning("FB_APP_SECRET is empty: webhook signature NOT checked")
        return True
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(settings.fb_app_secret.encode(), body, hashlib.sha256).hexdigest()
    # compare_digest: constant-time compare, safe against timing attacks
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def send_text(page_access_token: str, psid: str, text: str,
              quick_replies: list[str] | None = None) -> bool:
    """Send one text message to a customer. Returns True on success.

    quick_replies: up to 13 tap-to-ask buttons (20 characters each) under the message.
    """
    url = f"https://graph.facebook.com/{settings.graph_api_version}/me/messages"
    payload = {
        "recipient": {"id": psid},
        "messaging_type": "RESPONSE",
        "message": {"text": text[:2000]},  # Messenger text limit is 2000 chars
    }
    if quick_replies:
        payload["message"]["quick_replies"] = [
            {"content_type": "text", "title": q[:20], "payload": q[:20]} for q in quick_replies[:13]]
    try:
        r = _client.post(url, params={"access_token": page_access_token}, json=payload)
    except httpx.HTTPError as e:
        log.error("Send API network error: %s", e)
        return False
    if r.status_code != 200:
        log.error("Send API error %s: %s", r.status_code, r.text[:300])
        return False
    return True
