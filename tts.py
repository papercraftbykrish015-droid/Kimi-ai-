import json
import os
from urllib.parse import parse_qs


def _json_response(start_response, status_code, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"),
    ]
    start_response(status_code, headers)
    return [body]


def app(environ, start_response):
    method = (environ.get("REQUEST_METHOD") or "GET").upper()
    path = environ.get("PATH_INFO") or "/"

    if method == "OPTIONS":
        headers = [
            ("Access-Control-Allow-Origin", "*"),
            ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
            ("Access-Control-Allow-Headers", "Content-Type"),
            ("Content-Length", "0"),
        ]
        start_response("204 No Content", headers)
        return [b""]

    query_params = parse_qs(environ.get("QUERY_STRING") or "")
    text = (query_params.get("text") or [""])[0].strip()

    if method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")
        except ValueError:
            length = 0
        raw_body = environ["wsgi.input"].read(length) if length > 0 else b""
        if raw_body:
            try:
                data = json.loads(raw_body.decode("utf-8"))
                if isinstance(data, dict) and isinstance(data.get("text"), str):
                    text = data["text"].strip()
            except (UnicodeDecodeError, json.JSONDecodeError):
                pass

    if not text:
        return _json_response(
            start_response,
            "200 OK",
            {
                "ok": True,
                "service": "kimi-tts",
                "mode": "wsgi",
                "path": path,
                "voice_configured": bool(os.environ.get("TTS_VOICE") or os.environ.get("OPENAI_API_KEY")),
                "message": "WSGI entrypoint ready. Send text via POST JSON or ?text=... query.",
            },
        )

    return _json_response(
        start_response,
        "200 OK",
        {
            "ok": True,
            "service": "kimi-tts",
            "text": text,
            "char_count": len(text),
            "audio_ready": False,
            "message": "Request received cleanly without invocation error.",
        },
    )
