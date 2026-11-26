"""All the prompt wording in one place, so it is easy to tune."""

AUDIENCES = {
    "SME owner": "Owner of a small or medium business in the Philippines. Busy, cost-conscious, "
                 "wants practical benefits, clear prices and quick return on investment.",
    "Café / restaurant owner": "Runs one to three cafés or restaurants. Cares about consistent quality, "
                               "reliable supply, margins and what their customers will love.",
    "Corporate buyer": "Procurement or office manager at a large company. Formal tone, cares about "
                       "reliability, invoicing, bulk pricing and company values such as sustainability.",
    "Gen Z consumer": "18-26 year old buying for themselves. Casual, short sentences, values authenticity, "
                      "local brands and good visuals. Light use of emoji is fine.",
}

ASSET_TYPES = ["LinkedIn post", "Sales email", "Social ad", "SEO & A/B ideas", "Image"]

CONVERT_TARGETS = {
    "LinkedIn post": "a LinkedIn post of 120-200 words with a strong first line and 3-5 hashtags",
    "Telegram / Facebook post": "a short social post under 80 words with one call to action",
    "Sales email": "a sales email with a subject line, greeting, 3 short paragraphs and a clear call to action",
    "Blog intro": "a 150-word blog introduction with an engaging title",
    "SMS / Viber blast": "a single SMS under 160 characters",
}


def system_prompt(brand_guide: str, samples: str = "") -> str:
    guide = brand_guide.strip() or "(No brand guide uploaded. Use a friendly, professional tone.)"
    sample_block = (f"\n\nSAMPLE MATERIALS (past content that shows the brand's style; "
                    f"match this style, do not copy it):\n{samples.strip()}") if samples.strip() else ""
    return (
        "You are the in-house marketing and sales writer for the company described in the brand guide below.\n"
        "Rules:\n"
        "1. Follow the brand guide and brand voice exactly: tone, words to use, words to avoid, formatting.\n"
        "2. Only use facts, products and prices found in the brief or the brand guide. "
        "If a fact is missing, write [placeholder] instead of inventing it.\n"
        "3. Write in plain text (no markdown headings or ** bold). Output only the requested content, "
        "no commentary.\n\n"
        f"BRAND GUIDE AND BRAND VOICE:\n{guide}{sample_block}"
    )


def _audience_block(audience: str, audience_note: str) -> str:
    return f"TARGET AUDIENCE: {audience}. {audience_note}".strip()


def linkedin_post(brief: str, audience: str, note: str) -> str:
    return (f"{_audience_block(audience, note)}\n\nBRIEF:\n{brief}\n\n"
            "Write one LinkedIn post (120-200 words) for this audience. Start with a hook line, "
            "use short paragraphs, end with a call to action and 3-5 relevant hashtags.")


def sales_email(brief: str, audience: str, note: str, recipient: str, company: str) -> str:
    who = recipient or "[First name]"
    org = company or "[Company]"
    return (f"{_audience_block(audience, note)}\n\nBRIEF:\n{brief}\n\n"
            f"Write a personalised outreach email to {who} at {org}.\n"
            "Format exactly:\nSubject: <subject line>\n\n<email body>\n\n"
            "Keep the body under 150 words, mention their likely needs as this audience, "
            "and end with one clear call to action and a sign-off from the company.")


def social_ad(brief: str, audience: str, note: str) -> str:
    return (f"{_audience_block(audience, note)}\n\nBRIEF:\n{brief}\n\n"
            "Write one Facebook/Instagram ad for this audience.\n"
            "Format exactly:\nHEADLINE: <max 40 characters>\nPRIMARY TEXT: <max 125 characters>\n"
            "DESCRIPTION: <max 30 characters>\n"
            "CALL TO ACTION: <one full sentence telling the reader exactly what to do next, e.g. where or how "
            "to order and by when. Use only links, phone numbers or places found in the brief or brand guide; "
            "if none are given, write [website link] or [contact details] instead of inventing them.>")


def seo_ideas(brief: str, audience: str, note: str) -> str:
    return (f"{_audience_block(audience, note)}\n\nBRIEF:\n{brief}\n\n"
            "Give:\nSEO KEYWORDS: 8 keywords or phrases, comma-separated.\n"
            "A/B HEADLINES: 3 pairs of headlines (A vs B) to test, each with a one-line reason.\n"
            "META DESCRIPTION: one under 155 characters.")


def image_prompt(brief: str, audience: str, note: str) -> str:
    return (f"{_audience_block(audience, note)}\n\nBRIEF:\n{brief}\n\n"
            "Write ONE prompt (max 60 words) for an AI image generator to create a marketing image "
            "for this brief and audience. Describe subject, setting, lighting, colours from the brand "
            "guide and style. No text or logos in the image. Output only the prompt.")


def convert(text: str, target: str) -> str:
    return (f"SOURCE CONTENT:\n{text}\n\n"
            f"Rewrite the source content as {CONVERT_TARGETS[target]}. Keep the facts and the brand voice.")


def brand_check(text: str) -> str:
    return (f"CONTENT TO CHECK:\n{text}\n\n"
            "Score how well this content follows the brand guide, from 1 to 10.\n"
            "Format exactly:\nSCORE: <number>/10\n- <issue or strength>\n- <issue or strength>\n"
            "- <one suggested fix>")
