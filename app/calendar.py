import asyncio
import random
import time
import httpx


class Calendar:
    def __init__(self, base_url):
        self.client = httpx.AsyncClient(base_url=base_url.rstrip("/") + "/",
                                       timeout=httpx.Timeout(2, connect=1))
        self.cache = {}
        self.lock = asyncio.Lock()

    async def close(self):
        await self.client.aclose()

    async def working_day(self, day):
        async with self.lock:
            cached = self.cache.get(day)
            if cached and cached[2] > time.monotonic():
                return cached[:2]
            for attempt in range(3):
                try:
                    response = await self.client.get(day.strftime("%Y%m%d"))
                    if response.status_code < 400 and response.text.strip() in ("0", "1"):
                        value = response.text.strip() == "0"
                        self.cache[day] = (value, False, float("inf"))
                        return value, False
                    if response.status_code < 500:
                        break
                except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                    pass
                if attempt < 2:
                    await asyncio.sleep(.2 * (2 ** attempt) + random.uniform(0, .1))
            result = day.weekday() < 5
            self.cache[day] = (result, True, time.monotonic() + 30)
            return result, True
