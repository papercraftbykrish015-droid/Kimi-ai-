import asyncio
import json
from http.server import BaseHTTPRequestHandler
import edge_tts

ALLOWED_VOICES = {
    "hi-IN-SwaraNeural",
    "en-IN-NeerjaNeural",
    "en-US-AnaNeural",
}

async def synthesize_mp3(text: str, voice: str, pitch: str, rate: str) -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice, pitch=pitch, rate=rate)
    chunks = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.append(chunk["data"])
    return b"".join(chunks)

class handler(BaseHTTPRequestHandler):
    def _send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors()
        self.end_headers()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8"))

            text = str(body.get("text", "")).strip()[:800]
            if not text:
                self.send_response(400)
                self._send_cors()
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Missing text"}).encode("utf-8"))
                return

            voice = body.get("voice", "hi-IN-SwaraNeural")
            if voice not in ALLOWED_VOICES:
                voice = "hi-IN-SwaraNeural"

            pitch = str(body.get("pitch", "+12Hz"))[:10]
            rate = str(body.get("rate", "+4%"))[:10]

            audio_bytes = asyncio.run(synthesize_mp3(text, voice, pitch, rate))

            self.send_response(200)
            self._send_cors()
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(audio_bytes)
        except Exception as exc:
            self.send_response(500)
            self._send_cors()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(exc)}).encode("utf-8"))
