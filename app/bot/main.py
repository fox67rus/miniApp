"""Stage 1 bot stub. Long polling is implemented in Stage 3."""

import asyncio
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)


async def run_stub() -> None:
    """Keep the bot container alive without calling Telegram."""
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)
    logger.info("Bot stub is running; aiogram polling starts in Stage 3")
    await asyncio.Event().wait()


def main() -> None:
    """CLI entry point for the bot container."""
    asyncio.run(run_stub())


if __name__ == "__main__":
    main()
