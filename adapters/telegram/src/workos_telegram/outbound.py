"""Send a notification through the provider API. Do not log the request URL."""

from __future__ import annotations

import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from workos.secrets import mask_secrets


def send_message(bot_token: str, allowed_user_ids: frozenset[int], text: str) -> None:
    if not allowed_user_ids:
        raise RuntimeError("no authorized recipient")
    chat_id = str(min(allowed_user_ids))
    payload = urlencode(
        {"chat_id": chat_id, "text": text, "disable_web_page_preview": "true"}
    ).encode("utf-8")
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    request = Request(url, data=payload, method="POST")
    try:
        with urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
    except URLError as exc:
        raise RuntimeError(mask_secrets(str(exc))) from exc
    if not body.get("ok"):
        raise RuntimeError("provider rejected the notification")
