import logging
from playwright.async_api import Page
from typing import Optional

logger = logging.getLogger(__name__)

async def get_browser_page(app) -> Optional[Page]:
    try:
        if not hasattr(app.state, "browser"):
            logger.error("Browser not initialized")
            return None
        return await app.state.browser.new_page()
    except Exception as e:
        logger.error(f"Failed to create new page: {e}")
        return None