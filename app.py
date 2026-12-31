"""Divine Planet - local web app and JSON API."""
from __future__ import annotations

import os
import traceback
from pathlib import Path

import swisseph as swe

from dp_store import configure_legacy_server
configure_legacy_server()
from devserver import App, html, jsonify, request
from divine import ai, consult, engine, pages, places, report, service, store
from divine.panchang import daily_panchang

ROOT = Path(__file__).resolve().parent
app = App()
# On a public host (Render sets RENDER=true) saved profiles stay in each visitor's browser instead of a
# shared server file, so one visitor can never see another's birth data.
# Hosting platforms (Render, Railway, Heroku...) set PORT; locally it is unset.
PUBLIC = bool(os.environ.get("RENDER") or os.environ.get("DP_PUBLIC") or os.environ.get("PORT"))


def _private_only():
    if PUBLIC:
        raise ValueError("Server-side profiles are disabled on the public site; profiles are kept in your browser.")


def _api(fn):
    """Run fn; user-input problems become HTTP 400, anything else 500 with the trace logged."""
    try:
        return jsonify(fn())
    except ValueError as exc:
        return jsonify({"error": str(exc)}, 400)
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"error": f"Internal error: {exc}"}, 500)


@app.get("/")
def index():
    return html((ROOT / "templates" / "index.html").read_text(encoding="utf-8"))


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "engine": f"Swiss Ephemeris {swe.version}",
                    "ayanamsas": {k: v[1] for k, v in engine.AYANAMSAS.items()},
                    "house_systems": engine.HOUSE_SYSTEMS, "profiles_on_server": not PUBLIC, "ai_enabled": bool(os.environ.get("ANTHROPIC_API_KEY"))})



# --- ASTRO STATUS START ---
import json as _json
import time as _time

_STATUS_FILE = ROOT / "data" / "astro_status.json"
_ADMIN_PIN = os.environ.get("ASTRO_ADMIN_PIN", "7860")
_ASTRO_STATE = {"status": "offline", "updated_at": 0.0}
_AUTO_OFFLINE_SEC = 60

def _current_astro_status():
    st = _ASTRO_STATE["status"]
    if st in ("online", "busy") and (_time.time() - _ASTRO_STATE["updated_at"]) > _AUTO_OFFLINE_SEC:
        _ASTRO_STATE["status"] = "offline"
        return "offline"
    return st


@app.get("/admin7860")
def admin_shortcut():
    return html((ROOT / "templates" / "index.html").read_text(encoding="utf-8"))


@app.get("/api/astro-status")
def astro_status_get():
    return jsonify({"ok": True, "status": _current_astro_status()})


@app.post("/api/astro-status")
def astro_status_post():
    body = request.get_json() or {}
    pin = str(body.get("pin", "")).strip()
    st = str(body.get("status", "")).strip().lower()
    if pin != _ADMIN_PIN:
        return jsonify({"ok": False, "error": "Wrong PIN"}, 403)
    if st == "ping":
        if _ASTRO_STATE["status"] in ("online", "busy"):
            _ASTRO_STATE["updated_at"] = _time.time()
        return jsonify({"ok": True, "status": _current_astro_status()})
    if st not in ("online", "busy", "offline"):
        return jsonify({"ok": False, "error": "Invalid status"}, 400)
    _ASTRO_STATE["status"] = st
    _ASTRO_STATE["updated_at"] = _time.time() if st in ("online", "busy") else 0.0
    try:
        _STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
        _STATUS_FILE.write_text(_json.dumps({"status": st}), encoding="utf-8")
    except Exception:
        pass
    return jsonify({"ok": True, "status": st})
# --- ASTRO STATUS END ---

@app.get("/api/maps-config")
def dp_browser_maps_config():
    # Public browser key only. Restrict by HTTPS referrer and API in Cloud Console.
    return jsonify({"browser_key": os.getenv("DP_MAPS_BROWSER_KEY", "").strip()})


@app.get("/api/places")
def places_api():
    return jsonify({"results": places.search(request.args.get("q", ""))})


@app.post("/api/personal")
def personal_api():
    from divine.personal import report
    return _api(lambda: report(request.get_json()))


@app.get("/static/sky-spiral.webp")
def sky_spiral():
    from devserver import Response
    return Response((ROOT / "static/sky-spiral.webp").read_bytes(), content_type="image/webp")


@app.get("/static/sky-orbits.webp")
def sky_orbits():
    from devserver import Response
    return Response((ROOT / "static/sky-orbits.webp").read_bytes(), content_type="image/webp")


@app.get("/static/sky-stars.webp")
def sky_stars():
    from devserver import Response
    return Response((ROOT / "static/sky-stars.webp").read_bytes(), content_type="image/webp")


@app.post("/api/positions")
def positions_api():
    return _api(lambda: {"chart": engine.calculate_chart(request.get_json())})


@app.post("/api/chart")
def chart_api():
    return _api(lambda: service.full_chart(request.get_json()))


@app.post("/api/varga")
def varga_api():
    return _api(lambda: service.varga_svg(request.get_json()))


@app.post("/api/forecast")
def forecast_api():
    return _api(lambda: service.forecast(request.get_json()))


@app.post("/api/panchang")
def panchang_api():
    return _api(lambda: daily_panchang(request.get_json()))


@app.post("/api/matching")
def matching_api():
    return _api(lambda: service.match(request.get_json()))


@app.post("/api/ask")
def ask_api():
    def run():
        body = request.get_json()
        return ai.ask(service.full_chart(body.get("birth") or {}), body.get("question", ""))
    return _api(run)


@app.get("/api/profiles")
def profiles_list():
    return _api(lambda: (_private_only(), {"profiles": store.list_profiles()})[1])


@app.post("/api/profiles")
def profiles_save():
    def run():
        _private_only()
        body = request.get_json()
        engine.calculate_chart(body)          # validate before saving
        return store.save_profile(body)
    return _api(run)


@app.post("/api/profiles/delete")
def profiles_delete():
    return _api(lambda: _private_only() or {"deleted": store.delete_profile(request.get_json().get("id", ""))})


@app.get("/api/contact")
def contact_api():
    return _api(consult.contact)


@app.post("/api/payments/create-order")
def pay_create():
    return _api(lambda: consult.create_order(request.get_json()))


@app.post("/api/payments/verify")
def pay_verify():
    return _api(lambda: consult.verify_payment(request.get_json()))


@app.post("/api/consultations/video-session")
def video_session():
    return _api(lambda: consult.video_room(request.get_json()))


@app.post("/api/video/end")
def video_end_api():
    return _api(lambda: consult.video_end(request.get_json()))


@app.post("/api/video/status")
def video_status_api():
    return _api(lambda: consult.video_status(request.get_json()))


@app.get("/privacy")
def privacy_page():
    return html(pages.privacy())


@app.get("/terms")
def terms_page():
    return html(pages.terms())


@app.get("/refund")
def refund_page():
    return html(pages.refund())


@app.get("/contact")
def contact_page():
    return html(pages.contact())


@app.get("/report")
def report_page():
    try:
        args = dict(request.args)
        if args.get("profile"):
            from dp_accounts import profile
            p = profile(args["profile"])
            if not p:
                raise ValueError("Profile not found.")
            args = p
        return html(report.render(args))
    except ValueError as exc:
        return html(f"<p style='font-family:sans-serif'>Could not build report: {exc}</p>", 400)


# --- site extras ---
try:
    from astro_extra import bp as astro_extra_bp
    app.register_blueprint(astro_extra_bp)
except Exception as _e_astro_extra:
    print('astro_extra failed to load:', _e_astro_extra)

try:
    from pay_webhook import bp as pay_webhook_bp
    app.register_blueprint(pay_webhook_bp)
except Exception as _e_pay_webhook:
    print('pay_webhook failed to load:', _e_pay_webhook)

try:
    from site_extra import bp as site_extra_bp
    app.register_blueprint(site_extra_bp)
except Exception as _e_site_extra:
    print('site_extra failed to load:', _e_site_extra)

# --- horoscope ---
try:
    from horoscope_api import bp as horoscope_api_bp
    app.register_blueprint(horoscope_api_bp)
except Exception as _e_hor:
    print('horoscope_api failed to load:', _e_hor)




# --- shop ---
try:
    from dp_store import shop as shop_bp
    app.secret_key = app.secret_key or __import__('os').environ.get('SECRET_KEY', 'dev-change-me')
    app.register_blueprint(shop_bp)
except Exception as _e:
    print("shop failed to load:", _e)





# --- security ---
try:
    import os as _os
    _sk = _os.environ.get("SECRET_KEY")
    if _sk:
        app.secret_key = _sk
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=bool(_os.environ.get("RENDER")),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    )

    @app.after_request
    def _security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "geolocation=(self), payment=(self)")
        if _os.environ.get("RENDER"):
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return resp
except Exception as _e:
    print("security setup failed:", _e)

from dp_accounts import install as install_dp_accounts
install_dp_accounts(app)

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "0.0.0.0" if PUBLIC else "127.0.0.1"), port=int(os.environ.get("PORT", 5000)))
