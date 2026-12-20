import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime

from .base import Provider, now

url = "https://mausam.imd.gov.in/imd_latest/contents/dist_nowcast_rss.php"


def parse(data):
    rows = []
    for item in ET.fromstring(data).iter("item"):

        def dt(k, item=item):
            return datetime.fromisoformat(
                re.sub(r"\+(\d):", r"+0\1:", item.findtext(k))
            ).astimezone(UTC)

        rows.append(
            {
                "title": "IMD district nowcast",
                "authority": "India Meteorological Department",
                "region": item.findtext("title"),
                "severity": None,
                "valid_from": dt("Onset"),
                "valid_to": dt("Expires"),
                "published": dt("sent"),
                "description": item.findtext("description"),
                "url": url,
            }
        )
    return rows


class Alerts(Provider):
    name = "IMD"
    updated = 0

    async def fetch(self, kind, district=None):
        if now().timestamp() - self.updated > 300:
            self.rows = parse(await self.get(url, {}, kind, True))
            self.updated = now().timestamp()
        return [
            r
            for r in self.rows
            if r["valid_to"] > now()
            and (not district or district.casefold() == r["region"].casefold())
        ]
