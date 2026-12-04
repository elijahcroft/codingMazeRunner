"""A stand-in for DeepSeek's chat API, for tests: canned plans and hints, no internet, no cost.

    python3 tools/fake_deepseek.py --port 8199 [--log /tmp/asked.jsonl]
    DEEPSEEK_API_KEY=test PIXEL_AI_URL=http://127.0.0.1:8199/chat/completions python3 server.py

An idea with "blood" in it is turned down with a kinder idea; anything else gets the same 4-step plan.
Every request body is written to --log, so a test can check what was sent.
"""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLAN = {"ok": True, "title": "Fish Catch", "say": "A cat catching fish is a great first game!",
        "steps": [
            {"title": "Move the cat", "do": "Draw your pal at the bottom and move it with the arrow keys.",
             "why": "update() runs 30 times a second, so a small move each time looks smooth.",
             "kit": ["sprite", "keys"], "example": "if keys.right:\n    hero_x += 5"},
            {"title": "A falling fish", "do": "Draw a fish at the top and make it fall a little every frame.",
             "why": "A bigger y is further down. Add to it every frame and it falls.",
             "kit": ["circle", "update"], "example": "apple_y += 3"},
            {"title": "Catch it", "do": "When the cat touches the fish, add 1 to the score and send the fish back up.",
             "why": "distance() tells how close two things are.", "kit": ["distance", "text"],
             "example": "if distance(ax, ay, bx, by) < 30:\n    points += 1"},
            {"title": "Game over", "do": "If a fish gets past the cat, end the game with your score.",
             "why": "game_over() puts your score on the class table.", "kit": ["game_over"], "example": "game_over(points)"},
        ]}
KINDER = {"ok": False, "say": "How about a knight who rescues a dragon's lost eggs instead?", "steps": []}
HINT = {"hint": "Look at where you change the fish's y: it needs to be inside update(), with global at the top.",
        "line": 3, "example": "def update():\n    global apple_y\n    apple_y += 3"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8199)
    ap.add_argument("--log", default="")
    args = ap.parse_args()

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if args.log:
                with open(args.log, "a", encoding="utf-8") as f:
                    f.write(body.decode("utf-8") + "\n")
            req = json.loads(body)
            system, user = req["messages"][0]["content"], req["messages"][1]["content"]
            if "You check things" in system:
                out = {"ok": "unsafe" not in user.lower()}
            elif "stuck" in system:
                out = HINT
            else:
                out = KINDER if "blood" in user.lower() else PLAN
            data = json.dumps({"choices": [{"message": {"content": json.dumps(out)}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()


if __name__ == "__main__":
    main()
