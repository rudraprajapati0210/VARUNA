"""One retrieval per invocation. Schedule locally at most once per cycle."""

import asyncio

from providers.cached import CachedWeatherProvider

if __name__ == "__main__":
    data = asyncio.run(
        CachedWeatherProvider().fetch("forecast", lat=23.0225, lon=72.5714)
    )
    print(data["provider"], data["retrieved_at"], len(data["rows"]))
