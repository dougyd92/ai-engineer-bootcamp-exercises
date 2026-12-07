"""A practice API for Session 7.

It answers like a model API, but it is a small program running in your
own Codespace. It costs nothing, and it can fail on purpose, so you can
see what your app does when a real API has a bad day.

Start it in its own terminal and leave it running:
    python /tmp/practice_api.py

Stop it with Ctrl+C.

Your app chooses how it behaves, with PRACTICE_API_MODE in assistant.py:
    normal  it always answers
    busy    two requests out of every three get a rate limit (429)
    down    every request gets "service unavailable" (503)
    slow    it answers, but only after 12 seconds
"""

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8765
MODES = ["normal", "busy", "down", "slow"]
SLOW_SECONDS = 12

request_count = 0
busy_count = 0


def count_tokens(messages):
    """A rough count: about four characters to a token, plus a few per message."""
    return sum(len(str(message.get("content", ""))) // 4 + 4 for message in messages)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass  # we print our own, shorter, log lines

    def send_json(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_error_reply(self, status, message):
        self.send_json(status, {"error": {"message": message, "code": status}})

    def do_POST(self):
        global request_count, busy_count
        request_count += 1
        number = request_count

        mode = self.path.strip("/").split("/")[0]
        if mode not in MODES:
            mode = "normal"

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        messages = body.get("messages", [])
        chat = [m for m in messages if m.get("role") != "system"]
        tokens_in = count_tokens(messages)

        clock = time.strftime("%H:%M:%S")
        start = f"{clock}  request {number:<3} {mode:<7} {len(chat):>2} messages, about {tokens_in:>5} tokens in"

        if mode == "busy":
            busy_count += 1
            if busy_count % 3 != 0:
                print(f"{start}  ->  429 rate limit", flush=True)
                return self.send_error_reply(429, "Rate limit reached. Too many requests. Try again in a few seconds.")
        if mode == "down":
            print(f"{start}  ->  503 service unavailable", flush=True)
            return self.send_error_reply(503, "Service unavailable. The model is not answering right now.")
        if mode == "slow":
            print(f"{start}  ->  thinking for {SLOW_SECONDS} seconds ...", flush=True)
            time.sleep(SLOW_SECONDS)

        oldest = str(chat[0].get("content", "")) if chat else ""
        if len(oldest) > 60:
            oldest = oldest[:60] + "..."
        plural = "" if len(chat) == 1 else "s"
        text = (
            f"Practice reply. I can see {len(chat)} message{plural} from this chat, "
            f"about {tokens_in} tokens with the system prompt. "
            f'The oldest message I can see is: "{oldest}"'
        )
        tokens_out = len(text) // 4
        usage = {
            "prompt_tokens": tokens_in,
            "completion_tokens": tokens_out,
            "total_tokens": tokens_in + tokens_out,
        }
        print(f"{start}  ->  200 OK", flush=True)

        if body.get("stream"):
            return self.send_stream(body, text, usage)

        self.send_json(200, {
            "id": f"practice-{number}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": body.get("model", "practice"),
            "choices": [{
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": text},
            }],
            "usage": usage,
        })

    def send_stream(self, body, text, usage):
        """Send the reply a word at a time, the way a real API streams."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

        def send_chunk(choices, extra=None):
            chunk = {
                "id": "practice-stream",
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": body.get("model", "practice"),
                "choices": choices,
            }
            chunk.update(extra or {})
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.flush()

        for word in text.split(" "):
            send_chunk([{"index": 0, "delta": {"content": word + " "}, "finish_reason": None}])
            time.sleep(0.08)
        send_chunk([{"index": 0, "delta": {}, "finish_reason": "stop"}])
        if (body.get("stream_options") or {}).get("include_usage"):
            send_chunk([], {"usage": usage})
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


try:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
except OSError:
    sys.exit(
        "The practice API is already running in another terminal.\n"
        "Use that one. To restart it, press Ctrl+C in that terminal first."
    )

print("The practice API is running. Leave this terminal open.")
print("Each request your app sends shows up below as one line.")
print("Stop it with Ctrl+C.\n", flush=True)
try:
    server.serve_forever()
except KeyboardInterrupt:
    print("\nPractice API stopped.")
