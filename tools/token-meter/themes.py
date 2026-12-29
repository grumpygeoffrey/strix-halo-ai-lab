"""Theme interchange: data only, no executable extensions or path lookups."""

import json
import re

DEFAULT = dict(
    background="#111b23",
    text="#f2f5ee",
    muted="#a9bdc8",
    panel="#21313d",
    local="#79e5bf",
    cloud="#ffca81",
    selected_text="#082b25",
    font="Segoe UI",
)
FONTS = (
    "Bahnschrift Condensed",
    "Segoe UI",
    "Calibri",
    "Arial",
    "Consolas",
    "Verdana",
    "Tahoma",
)
PRESETS = {
    "Bridge": {
        "background": "#000000",
        "text": "#ffe2ad",
        "muted": "#a3caff",
        "panel": "#33233d",
        "local": "#ffad42",
        "cloud": "#bbabff",
        "selected_text": "#000000",
        "font": "Bahnschrift Condensed",
        "layout": "bridge",
    },
    "Default": DEFAULT,
    "Daylight": dict(
        zip(
            DEFAULT,
            (
                "#f4f7fb",
                "#182438",
                "#495971",
                "#e1e8f4",
                "#005a82",
                "#9c420e",
                "#ffffff",
                "Segoe UI",
            ),
        )
    ),
    "Orchid": dict(
        zip(
            DEFAULT,
            (
                "#1c152d",
                "#faf4ff",
                "#c6b6d6",
                "#392850",
                "#d5a5ff",
                "#ffadba",
                "#261043",
                "Calibri",
            ),
        )
    ),
}


def luminance(color):
    rgb = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return sum(
        w * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
        for w, v in zip((0.2126, 0.7152, 0.0722), rgb)
    )


def validate(p):
    if not isinstance(p, dict) or set(p) not in (
        set(DEFAULT),
        set(DEFAULT) | {"layout"},
    ):
        raise ValueError("Use exactly the fields in theme.example.json.")
    if p.get("layout", "classic") not in ("classic", "bridge"):
        raise ValueError("Unknown layout")
    if p["font"] not in FONTS:
        raise ValueError("Select a supported font.")
    for key in DEFAULT:
        if key != "font" and (
            not isinstance(p[key], str) or not re.fullmatch("#[a-fA-F0-9]{6}", p[key])
        ):
            raise ValueError(key + " needs a #RRGGBB colour.")
    for a, b in [
        ("background", "text"),
        ("background", "muted"),
        ("background", "local"),
        ("background", "cloud"),
        ("panel", "text"),
        ("panel", "local"),
        ("local", "selected_text"),
    ]:
        x, y = sorted((luminance(p[a]), luminance(p[b])))
        if (y + 0.05) / (x + 0.05) < 3:
            raise ValueError(
                "Increase contrast between " + a + " and " + b + " (minimum 3:1)."
            )
    if p["local"].lower() == p["cloud"].lower():
        raise ValueError("Choose distinct local and cloud colours.")
    return {k: p[k] for k in DEFAULT} | (
        {"layout": "bridge"} if p.get("layout") == "bridge" else {}
    )


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Repeated theme field.")
    return dict(pairs)


def encode(p):
    return json.dumps(validate(p), indent=2) + "\n"


def decode(raw):
    if len(raw) > 8192:
        raise ValueError("Theme exceeds 8 KiB.")
    try:
        return validate(json.loads(raw, object_pairs_hook=unique))
    except RecursionError:
        raise ValueError("Invalid theme structure.") from None
