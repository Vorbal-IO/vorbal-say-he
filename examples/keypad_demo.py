"""Answers calls and speaks back the numbers the caller keys in.

    keys then #   the number as a number   2500#        -> אלפיים וחמש מאות
    keys then *   the digits one by one    0521234567*  -> אפס חמש שתיים ...

Setup:
    export VORBAL_API_KEY=sk_...           # a key with voice_api on the app
    export VORBAL_APP_UUID=app_...
    python3 examples/keypad_demo.py        # listens on 127.0.0.1:8080
Expose http://127.0.0.1:8080 over HTTPS (Cloudflare Tunnel, nginx, ...), set the app's
webhook URL to https://YOUR_HOST/webhook, give the app a number, and call it.

Standard library only. This demo does not verify webhook signatures, so run it only for
a short test. For production, verify every webhook as described in Vorbal's "Event
delivery" guide before acting on it.
"""

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vorbal_say_he import ASTERISK_HE, digits_tokens, number_tokens, play, to_text  # noqa: E402

API_KEY = os.environ["VORBAL_API_KEY"]
APP = os.environ["VORBAL_APP_UUID"]
SOUNDS = os.environ.get(
    "SOUNDS_URL",
    "https://raw.githubusercontent.com/Vorbal-IO/vorbal-say-he/main/sounds-asterisk-he/",
)
keys: dict[str, str] = {}
lock = threading.Lock()


def answer(sid: str) -> None:
    req = urllib.request.Request(
        f"https://api.vorbal.io/v1/apps/{APP}/sessions/{sid}/answer",
        data=b"{}",
        method="POST",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json",
                 "Idempotency-Key": f"answer-{sid}"},
    )
    with urllib.request.urlopen(req, timeout=10):
        pass


def say(sid: str, tokens: list[str]) -> None:
    print("say:", to_text(tokens))
    try:
        play(API_KEY, APP, ASTERISK_HE.urls(tokens, SOUNDS), session_uuid=sid)
    except urllib.error.HTTPError as e:
        print("play failed:", e.code, e.read()[:300])


def handle(ev: dict) -> None:
    name, sid = ev.get("event"), ev.get("session_uuid")
    if name == "session.created" and ev.get("type") == "phone_in":
        answer(sid)
    elif name == "session.established" and ev.get("type") == "phone_in":
        say(sid, number_tokens(1250))
    elif name == "dtmf.received":
        digit = str(ev.get("digit", ""))
        with lock:
            typed = keys.get(sid, "")
            if digit.isdigit():
                keys[sid] = (typed + digit)[-20:]
                return
            keys[sid] = ""
        if digit == "#" and typed and len(typed.lstrip("0") or "0") <= 9:
            say(sid, number_tokens(int(typed)))
        elif digit == "*" and typed:
            say(sid, digits_tokens(typed))
    elif name == "session.ended":
        with lock:
            keys.pop(sid, None)


class Webhook(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.send_response(200)
        self.end_headers()
        try:
            event = json.loads(body)
        except ValueError:
            return
        threading.Thread(target=handle, args=(event,), daemon=True).start()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"listening on 127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Webhook).serve_forever()
