"""Text generation: Gemini first, Groq as backup, and a demo mode that needs no keys."""
import time

from config import has, secret

PROVIDERS = ["Auto (Gemini, then Groq)", "Gemini only", "Groq only", "Demo mode (no API)"]

# Errors that usually clear by themselves: busy servers (503) and short rate limits (429).
RETRYABLE = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "overloaded")
RETRY_WAIT_SECONDS = 3

# Why the last call had to use the backup service (shown as a notice in the app).
last_fallback_reason = ""


class LLMError(Exception):
    pass


def _short(e: Exception) -> str:
    """A one-line, readable version of an error."""
    text = str(e)
    for code, label in (("503", "busy, error 503"), ("429", "rate limit reached, error 429"),
                        ("404", "model not found, error 404"), ("401", "key not accepted, error 401")):
        if code in text:
            return label
    return f"{type(e).__name__}: {text[:120]}"


def _gemini(system: str, prompt: str) -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=secret("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model=secret("GEMINI_MODEL"),
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system, temperature=0.8),
    )
    if not response.text:
        raise LLMError("Gemini returned an empty answer.")
    return response.text.strip()


def _groq(system: str, prompt: str) -> str:
    from groq import Groq

    client = Groq(api_key=secret("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=secret("GROQ_MODEL"),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        temperature=0.8,
    )
    return response.choices[0].message.content.strip()


def _demo(prompt: str) -> str:
    """Canned output so the app can be clicked through without any API key."""
    if "SCORE" in prompt:
        return "SCORE: 7/10\n- Demo mode: no real check was run\n- Add an API key for a real score\n- Fix: none"
    if "Rewrite the source content" in prompt:
        return "DEMO MODE: converted version of your content would appear here."
    if "Subject:" in prompt:
        return ("Subject: Fresh Iloilo-roasted coffee for your team\n\n"
                "Hi [First name],\n\nThis is DEMO MODE text. Add a GEMINI_API_KEY to secrets.toml "
                "to get real, brand-aware writing here.\n\nBest regards,\nThe Team")
    if "PRIMARY TEXT" in prompt:
        return ("HEADLINE: Demo ad headline\nPRIMARY TEXT: Demo mode ad text. Add an API key for real copy.\n"
                "DESCRIPTION: Demo description\nCALL TO ACTION: Demo mode: order today at [website link].")
    if "SEO KEYWORDS" in prompt:
        return ("SEO KEYWORDS: demo keyword 1, demo keyword 2, demo keyword 3\n"
                "A/B HEADLINES:\nA: Demo headline one / B: Demo headline two - demo reason\n"
                "META DESCRIPTION: Demo meta description.")
    if "image generator" in prompt:
        return "Warm close-up of a cup of coffee on a wooden café table, morning light, earthy brown and green tones"
    if "SCORE" in prompt:
        return "SCORE: 7/10\n- Demo mode: no real check was run\n- Add an API key for a real score\n- Fix: none"
    return ("DEMO MODE: this is placeholder text. Add a GEMINI_API_KEY or GROQ_API_KEY to "
            ".streamlit/secrets.toml to generate real content.\n\n#demo #placeholder")


def generate(system: str, prompt: str, provider: str = PROVIDERS[0]) -> tuple[str, str]:
    """Return (text, name of the service that wrote it). Raises LLMError if nothing works."""
    if provider.startswith("Demo"):
        return _demo(prompt), "Demo mode"

    attempts = []
    if provider.startswith(("Auto", "Gemini")):
        attempts.append(("Gemini", "GEMINI_API_KEY", _gemini))
    if provider.startswith(("Auto", "Groq")):
        attempts.append(("Groq", "GROQ_API_KEY", _groq))

    global last_fallback_reason
    last_fallback_reason = ""
    errors = []
    for name, key, fn in attempts:
        if not has(key):
            errors.append(f"{name}: no {key} in secrets.toml")
            continue
        for attempt in (1, 2):  # try twice if the service is only busy
            try:
                text = fn(system, prompt)
                if errors:  # an earlier service failed and this one is the backup
                    last_fallback_reason = errors[-1]
                return text, name
            except Exception as e:  # busy server, rate limit, network error, bad key...
                if attempt == 1 and any(code in str(e) for code in RETRYABLE):
                    time.sleep(RETRY_WAIT_SECONDS)
                    continue
                errors.append(f"{name}: {_short(e)}")
                break
    raise LLMError(" | ".join(errors) or "No text provider is set up.")
