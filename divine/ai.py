"""Optional grounded Q&A. The model receives only computed chart facts and rule-based readings,
and is told not to invent placements. Disabled unless ANTHROPIC_API_KEY is set."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

SYSTEM = (
    "You are a Vedic astrology assistant inside the Divine Planet app. Answer ONLY from the JSON chart context "
    "provided: positions, dashas, transits, yogas, doshas and rule-based readings computed by the app. Never invent "
    "or alter a placement, date or score. If the context does not contain what is needed, say so. Name the "
    "chart factor and classical rule behind each statement. Present astrology as traditional interpretation, not "
    "certainty; do not give medical, legal or financial instructions, and never predict death or serious illness. "
    "Keep answers under 250 words."
)


def build_context(full: dict) -> dict:
    ch = full["chart"]
    return {
        "ascendant": ch["ascendant"]["sign"], "moon": ch["moon"],
        "planets": [{k: p[k] for k in ("name", "sign", "degree_in_sign", "house", "nakshatra", "dignity",
                                       "retrograde", "combust", "houses_owned", "functional_nature")}
                    for p in ch["planets"]],
        "yogas": ch["yogas"], "doshas": ch["doshas"],
        "current_dasha": {k: v for k, v in full["current_dasha"].items() if k != "pratyantardashas"},
        "transits": full["transits"]["planets"], "saturn_status": full["transits"]["saturn_status"],
        "sade_sati_periods": full["sade_sati"],
        "life_areas": full["life_areas"], "settings": ch["settings"],
    }


def ask(full: dict, question: str) -> dict:
    question = (question or "").strip()
    if not question:
        raise ValueError("Please type a question.")
    key = os.environ.get("ANTHROPIC_API_KEY")
    ctx = build_context(full)
    if not key:
        return {"enabled": False,
                "answer": "AI answers are off. Set the ANTHROPIC_API_KEY environment variable before starting the "
                          "app to enable them. The rule-based readings in the other tabs work without it.",
                "context_preview": ctx}
    body = {"model": os.environ.get("DIVINE_AI_MODEL", "claude-sonnet-5-5"), "max_tokens": 700, "system": SYSTEM,
            "messages": [{"role": "user", "content": f"Chart context (JSON):\n{json.dumps(ctx, ensure_ascii=False)}"
                                                     f"\n\nQuestion: {question[:1000]}"}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json", "x-api-key": key,
                                          "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ValueError(f"AI service error {e.code}: {e.read().decode(errors='ignore')[:300]}")
    except urllib.error.URLError as e:
        raise ValueError(f"Could not reach the AI service: {e.reason}")
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    return {"enabled": True, "answer": text}
