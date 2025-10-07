import asyncio
from playwright.async_api import async_playwright
import logging

logger = logging.getLogger(__name__)

async def setup_browser():
    try:
        p = await async_playwright().start()
        browser = await p.chromium.launch(
            headless=False,
            args=['--disable-dev-shm-usage']
        )
        return p, browser
    except Exception as e:
        logger.error(f"Browser setup failed: {e}")
        return None, None