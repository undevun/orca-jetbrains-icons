"""Merge a light and a dark JetBrains SVG into one icon that reads on both backgrounds.

Orca draws multi-color icons as plain images, so they cannot follow the theme.
Instead we pick colors that work on both: neutral strokes become a mid grey,
accent colors become the average of the light and dark variants, and pale
tinted fills become the icon accent at low opacity.
"""

import colorsys
import re
from collections import Counter

PAINT_RE = re.compile(r'\b(fill|stroke|stop-color)="(#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3}|black|white)"')

NEUTRAL_STROKE = "#6C707E"
UNIVERSAL_GREY = "#8B8E99"
TINT_OPACITY = "0.18"
ACCENT_MIN_SATURATION = 0.2


NAMED = {"black": "#000000", "white": "#FFFFFF"}


MODIFIED_NOTE = "<!-- Modified: colors adjusted so the icon reads on light and dark backgrounds. -->\n"


def _mark_modified(original: str, result: str) -> str:
    if result == original:
        return result
    start = result.index("<svg")
    return result[:start] + MODIFIED_NOTE + result[start:]


def _rgb(color: str) -> tuple[int, int, int]:
    value = NAMED.get(color.lower(), color).lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def _lightness(color: str) -> float:
    r, g, b = (channel / 255 for channel in _rgb(color))
    return colorsys.rgb_to_hls(r, g, b)[1]


def _saturation(color: str) -> float:
    r, g, b = (channel / 255 for channel in _rgb(color))
    return colorsys.rgb_to_hls(r, g, b)[2]


def _average(first: str, second: str) -> str:
    a, b = _rgb(first), _rgb(second)
    return _hex(tuple((x + y) // 2 for x, y in zip(a, b)))  # type: ignore[arg-type]


def _is_tint(light: str, dark: str) -> bool:
    return _lightness(light) > 0.85 and _lightness(dark) < 0.35


def neutralize(light_text: str) -> str:
    """Recolor only the neutral grey of a light icon."""
    result = light_text.replace(NEUTRAL_STROKE, UNIVERSAL_GREY).replace(NEUTRAL_STROKE.lower(), UNIVERSAL_GREY)
    return _mark_modified(light_text, result)


def merge_universal(light_text: str, dark_text: str) -> str:
    """Merge a light and a dark SVG; when their structure differs, recolor the light one."""
    light_paints = PAINT_RE.findall(light_text)
    dark_paints = PAINT_RE.findall(dark_text)
    if [attr for attr, _ in light_paints] != [attr for attr, _ in dark_paints]:
        return neutralize(light_text)

    # The icon accent is the most common averaged color that is not neutral or a tint.
    accents: Counter[str] = Counter()
    for (attr, light), (_, dark) in zip(light_paints, dark_paints):
        if light.upper() == NEUTRAL_STROKE or _is_tint(light, dark):
            continue
        if light.lower() != dark.lower():
            accents[_average(light, dark)] += 1
        elif _saturation(light) >= ACCENT_MIN_SATURATION:
            accents[light.upper()] += 1
    accent = accents.most_common(1)[0][0] if accents else UNIVERSAL_GREY

    replacements = iter(zip(light_paints, dark_paints))

    def replace(match: re.Match[str]) -> str:
        (attr, light), (_, dark) = next(replacements)
        if light.lower() == dark.lower():
            return match.group(0)
        if light.upper() == NEUTRAL_STROKE:
            return f'{attr}="{UNIVERSAL_GREY}"'
        if attr == "fill" and _is_tint(light, dark):
            color = accent if _saturation(dark) >= ACCENT_MIN_SATURATION else UNIVERSAL_GREY
            return f'fill="{color}" fill-opacity="{TINT_OPACITY}"'
        return f'{attr}="{_average(light, dark)}"'

    return _mark_modified(light_text, PAINT_RE.sub(replace, light_text))
