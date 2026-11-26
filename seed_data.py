"""Fill the content log with 40 realistic, FICTIONAL records so the demo has history to show.

Run once:  python seed_data.py      (overwrites data/content_log.csv)
"""
import random
from datetime import datetime, timedelta

import pandas as pd

from storage import COLUMNS, LOG_FILE

random.seed(27)  # same data every time

AUDIENCES = ["SME owner", "Café / restaurant owner", "Corporate buyer", "Gen Z consumer"]
PRODUCTS = ["Guimaras Sunrise", "Benguet Highland", "Isla House Blend", "Isla Cold Brew Concentrate",
            "Office Subscription"]
SNIPPETS = {
    "LinkedIn post": "Roasted this week in Iloilo City: {p} is now on its way to {c} partners. #KapeIsla",
    "Sales email": "Subject: Fresh {p} for your team\n\nHi [First name], a short note about {p}... Salamat, The Kape Isla Team",
    "Social ad": "HEADLINE: {p}, roasted this week\nPRIMARY TEXT: Small-batch, island-grown. Order today.\nCALL TO ACTION: Order your bag today at [website link].",
    "SEO & A/B ideas": "SEO KEYWORDS: {p}, Iloilo coffee, fresh coffee beans, Western Visayas coffee delivery",
    "Image": "Warm photo of {p} on a wooden café counter, morning light, brown and green tones",
    "Converted: Telegram / Facebook post": "{p} just landed ☕ Roasted Thursday, yours by Saturday. Kape ta!",
}
PROVIDERS = ["Gemini", "Gemini", "Gemini", "Groq"]
PLATFORMS = ["Telegram", "Gmail to buyer@example.com"]


def make_rows(n: int = 40) -> list[dict]:
    start = (datetime.now() - timedelta(days=28)).replace(hour=0, minute=0, second=0, microsecond=0)
    rows = []
    for i in range(n):
        asset = random.choice(list(SNIPPETS))
        product = random.choice(PRODUCTS)
        audience = random.choice(AUDIENCES)
        published = asset in ("LinkedIn post", "Sales email", "Converted: Telegram / Facebook post") \
            and random.random() < 0.45
        action = "published" if published else ("converted" if asset.startswith("Converted") else "generated")
        platform = ""
        if published:
            platform = PLATFORMS[1] if asset == "Sales email" else PLATFORMS[0]
        when = start + timedelta(days=i * 28 // n, hours=random.randint(8, 17), minutes=random.randint(0, 59))
        rows.append({
            "timestamp": when.strftime("%Y-%m-%d %H:%M:%S"),
            "action": action,
            "asset_type": asset,
            "audience": audience,
            "written_by": "Pollinations" if asset == "Image" else random.choice(PROVIDERS),
            "platform": platform,
            "content": SNIPPETS[asset].format(p=product, c=random.choice(["café", "office", "retail"])),
        })
    return rows


if __name__ == "__main__":
    LOG_FILE.parent.mkdir(exist_ok=True)
    pd.DataFrame(make_rows(), columns=COLUMNS).to_csv(LOG_FILE, index=False)
    print(f"Wrote 40 sample records to {LOG_FILE}")
