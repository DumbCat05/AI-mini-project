"""Local browser interface. Run python web_app.py; stop with Ctrl+C."""
import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from engine import CSP, SEARCH, simulate

BASE = Path(__file__).resolve().parent
FILES = {
    "/": ("web/index.html", "text/html; charset=utf-8"),
    "/style.css": ("web/style.css", "text/css; charset=utf-8"),
    "/ui.js": ("web/ui.js", "text/javascript; charset=utf-8"),
    "/example.json": ("example.json", "application/json"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def solve(request):
    require(isinstance(request, dict), "Expected a JSON request.")
    d = request.get("scenario")
    route, solver = request.get("route"), request.get("solver")
    require(route in SEARCH and solver in CSP, "Select a supported algorithm.")
    require(isinstance(d, dict), "Scenario must be a JSON object.")
    grid, slots, robots, tasks = (d.get(k) for k in ("grid", "slots", "robots", "tasks"))
    require(isinstance(grid, list) and 1 <= len(grid) <= 50 and
            all(isinstance(r, str) and r.isascii() and r.isprintable() and
                1 <= len(r) <= 50 and len(r) == len(grid[0]) for r in grid),
            "Use 1–50 rectangular rows of printable ASCII characters, up to 50 columns.")
    require(isinstance(slots, list) and 1 <= len(slots) <= 24 and
            all(type(n) is int and n > 0 for n in slots), "Use 1–24 positive integer slot lengths.")
    require(isinstance(robots, dict) and 1 <= len(robots) <= 16, "Use 1–16 robots.")
    require(isinstance(tasks, dict) and 1 <= len(tasks) <= 32, "Use 1–32 tasks.")
    for name in [*robots, *tasks]:
        require(isinstance(name, str) and 1 <= len(name.strip()) <= 64, "Use short, nonempty names.")
    for robot, avail in robots.items():
        require(isinstance(avail, list) and all(type(i) is int and 1 <= i <= len(slots) for i in avail)
                and len(set(avail)) == len(avail), f"{robot}: list available slots once each.")
    for name, rules in tasks.items():
        require(isinstance(rules, dict), f"{name}: expected a task object.")
        marker = rules.get("pickup", name)
        require(isinstance(marker, str) and len(marker) == 1 and marker not in ".#~ ",
                f"{name}: use a single pickup marker, not a terrain character.")
        for k in ("earliest", "latest"):
            if k in rules:
                require(type(rules[k]) is int and 1 <= rules[k] <= len(slots), f"{name}: invalid {k} slot.")
        for k in ("after", "eligible"):
            if k in rules:
                require(isinstance(rules[k], list) and all(isinstance(s, str) for s in rules[k]),
                        f"{name}: {k} must be a list of names.")
    routes, minutes, schedule = simulate(d, route, solver, limit=5)
    return dict(routes=routes, minutes=minutes, schedule=schedule)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, mime="application/json"):
        if mime == "application/json" and not isinstance(content, bytes):
            content = json.dumps(content).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def local_request(self):
        hosts = {f"{host}:{self.server.server_port}" for host in ("127.0.0.1", "localhost")}
        host = self.headers.get("Host")
        return host in hosts and self.headers.get("Origin", f"http://{host}") == f"http://{host}"

    def do_GET(self):
        if not self.local_request():
            return self.reply(403, {"error": "Local requests only."})
        asset = FILES.get(urlsplit(self.path).path)
        if not asset:
            return self.reply(404, {"error": "Not found."})
        return self.reply(200, (BASE / asset[0]).read_bytes(), asset[1])

    def do_POST(self):
        if not self.local_request():
            return self.reply(403, {"error": "Local requests only."})
        if self.path != "/api/plan":
            return self.reply(404, {"error": "Not found."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Send JSON."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            require(0 < length <= 131072, "Scenario must be under 128 KiB.")
            result = solve(json.loads(self.rfile.read(length)))
        except (ValueError, RecursionError) as err:
            return self.reply(400, {"error": str(err)})
        self.reply(200, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000, help="Use 0 for an available port.")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as err:
        parser.exit(1, f"Cannot start on port {args.port}: {err}. Try --port 0.\n")
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Warehouse Robot Planner: {url}   (Ctrl+C to stop)", flush=True)
    with server:
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

