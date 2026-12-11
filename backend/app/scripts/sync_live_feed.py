"""CLI helper to run one full hourly + daily background sync into .kisan-data/live_feed.json."""

import asyncio

from ..config import AppSettings
from ..db import AccountStore
from ..tools.background_sync import BackgroundFeedSync
from ..tools.finale_tools import FinaleTools
from ..tools.public_http import PublicHTTP


async def main() -> None:
    settings = AppSettings()
    public_http = PublicHTTP()
    store = AccountStore(settings.db_path)
    tools = FinaleTools(
        store,
        public_http,
        tavily_key=settings.effective_search_key,
        market_key=settings.market_key.get_secret_value().strip(),
        mandi_max_age_days=settings.mandi_max_age_days,
    )
    feed = BackgroundFeedSync(settings.db_path.parent / "live_feed.json", store=store, tools=tools)
    tools.live_feed = feed
    try:
        await feed.sync_hourly()
        await feed.sync_daily()
        print("Live feed synced:", feed.status())
    finally:
        await tools.close()
        await public_http.close()


if __name__ == "__main__":
    asyncio.run(main())
