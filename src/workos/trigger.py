"""Ask an external executor to start a workflow. The URL is not an agent identity."""

from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from workos.secrets import mask_secrets


class TriggerError(RuntimeError):
    """The trigger endpoint could not be called."""


def post_workflow_trigger(
    url: str,
    workflow_id: str,
    token: str | None = None,
    *,
    timeout: float = 10,
) -> int:
    if not url.startswith(("https://", "http://")):
        raise TriggerError("trigger URL must be http or https")
    payload = json.dumps({"workflow_id": workflow_id}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, data=payload, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            return int(response.status)
    except URLError as exc:
        raise TriggerError(mask_secrets(str(exc))) from exc
