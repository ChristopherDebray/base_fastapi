"""HTTP call to a Power Automate flow triggered by a webhook."""

import logging
import re
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 10.0
_SIGNATURE = re.compile(r"(?<=[?&]sig=)[^&\s\"']+")


class _MaskWebhookSignature(logging.Filter):
    """Hide the webhook signature from the request lines httpx logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        masked = _SIGNATURE.sub("***", message)
        if masked != message:
            record.msg = masked
            record.args = ()
        return True


logging.getLogger("httpx").addFilter(_MaskWebhookSignature())


async def post_to_flow(
    url: str,
    payload: dict[str, Any],
    flow_label: str,
    transport: httpx.AsyncBaseTransport | None = None,
) -> bool:
    """Post the payload to the flow. Returns False when the HTTP call fails.

    The URL and the payload hold credentials: they must never be logged.
    ``flow_label`` identifies the flow in failure logs.
    """
    try:
        async with httpx.AsyncClient(
            transport=transport, timeout=_TIMEOUT_SECONDS
        ) as client:
            response = await client.post(url, json=payload)
    except (httpx.HTTPError, httpx.InvalidURL) as error:
        # The exception text may contain the webhook URL: log its type only.
        logger.error(
            "Failed to call Power Automate flow (%s): %s",
            flow_label,
            type(error).__name__,
        )
        return False

    if not response.is_success:
        logger.warning(
            "Power Automate flow (%s) returned status %s",
            flow_label,
            response.status_code,
        )
    return response.is_success
