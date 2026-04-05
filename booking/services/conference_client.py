import logging

import httpx

from core.config import settings

logger = logging.getLogger(__name__)


async def fetch_conference_link() -> str | None:
    url = settings.conference_service_url
    timeout = settings.conference_service_timeout_seconds
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(url, json={})
            r.raise_for_status()
            data = r.json()
            link = data.get("link") or data.get("url")
            if not link or not isinstance(link, str):
                logger.warning("conference service returned no link: %s", data)
                return None
            return link
    except Exception as e:
        logger.warning("conference service failed: %s", e)
        return None
