# Lightweight self-hosted captcha for the login endpoint.
#
# A random arithmetic problem is rendered as a jittered SVG (uses
# `currentColor`, so it adapts to the frontend theme). The expected answer
# lives only server-side — stored in the cache with a short TTL and deleted
# on first validation attempt (single-use).
#
# The default cache backend is configured as DatabaseCache in settings.py so
# challenges work across multiple gunicorn workers.
import random
import uuid

from django.core.cache import cache

TTL_SECONDS = 300
CACHE_PREFIX = "captcha:"

_FONT_SIZES = (22, 24, 26)


def _cache_key(captcha_id):
    return f"{CACHE_PREFIX}{captcha_id}"


def _random_problem():
    """Return (question, answer) for a small arithmetic problem."""
    op = random.choice(("+", "-", "×"))
    if op == "+":
        a, b = random.randint(2, 9), random.randint(2, 9)
        answer = a + b
    elif op == "-":
        a, b = random.randint(5, 15), random.randint(1, 4)
        answer = a - b
    else:
        a, b = random.randint(2, 5), random.randint(2, 4)
        answer = a * b
    return f"{a} {op} {b}", str(answer)


def _render_svg(question):
    """Render the question as a slightly obfuscated inline SVG."""
    width, height = 150, 50
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="CAPTCHA challenge">'
    ]

    # Noise lines
    for _ in range(4):
        x1, y1 = random.uniform(0, width), random.uniform(0, height)
        x2, y2 = random.uniform(0, width), random.uniform(0, height)
        parts.append(
            f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
            f'stroke="currentColor" stroke-opacity="0.25" stroke-width="1"/>'
        )

    # Jittered characters (spaces advance the cursor without rendering)
    x = 16.0
    for ch in question:
        if ch != " ":
            rotation = random.uniform(-18, 18)
            dy = random.uniform(-3, 3)
            size = random.choice(_FONT_SIZES)
            parts.append(
                f'<text x="{x:.0f}" y="{31 + dy:.1f}" '
                f'font-family="ui-monospace, monospace" font-size="{size}" '
                f'fill="currentColor" fill-opacity="0.9" '
                f'transform="rotate({rotation:.0f} {x:.0f} 30)">{ch}</text>'
            )
        x += 20.0

    parts.append("</svg>")
    return "".join(parts)


def generate_captcha():
    """
    Create a challenge. Returns:
        { id, question, answer, svg }
    `answer` is for internal use (tests); strip it before sending to clients.
    """
    question, answer = _random_problem()
    captcha_id = uuid.uuid4().hex
    cache.set(_cache_key(captcha_id), answer, TTL_SECONDS)
    return {
        "id": captcha_id,
        "question": question,
        "answer": answer,
        "svg": _render_svg(question),
    }


def validate_captcha(captcha_id, answer):
    """Single-use check: True only if `answer` matches an unexpired challenge."""
    if not captcha_id or answer is None or str(answer).strip() == "":
        return False
    key = _cache_key(str(captcha_id))
    expected = cache.get(key)
    if expected is None:
        return False
    cache.delete(key)
    return str(answer).strip() == str(expected)
