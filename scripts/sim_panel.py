"""Local-only browser panel for the existing ROS Sim container launcher."""
import argparse
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer
import hmac
import json
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import threading
import webbrowser

from sim_container import SCENARIOS, PROFILES, ENVIRONMENTS, validate_scenario
from ros_sim.preview import PREFIX, MAX_LINE, decode
from time import monotonic

LAUNCHER = Path(__file__).with_name("sim_container.py")
PAGE = Path(__file__).with_name("sim_panel.html")


def command_for(action, options, engine=None):
    if not isinstance(options, dict):
        raise ValueError("Niepoprawna konfiguracja.")
    command = [sys.executable, "-u", str(LAUNCHER)]
    selected_engine = options.get("engine", engine or "")
    if selected_engine not in ("", "docker", "podman"):
        raise ValueError("Nieznany silnik kontenerowy.")
    if selected_engine:
        command += ["--engine", selected_engine]
    if action == "doctor":
        return command + ["doctor"]
    if action != "start":
        raise ValueError("Nieznana operacja.")
    profile = options.get("profile", "basic")
    if profile not in PROFILES:
        raise ValueError("Nieznany profil robota.")
    environment = options.get("environment", "auto")
    record = options.get("record", False)
    if environment not in ENVIRONMENTS or type(record) is not bool:
        raise ValueError("Nieznane środowisko lub opcja zapisu.")
    scenario = options.get("scenario", "stationary")
    duration = options.get("duration", 120)
    domain = options.get("domain", 87)
    outage = options.get("outage", 5)
    if scenario not in SCENARIOS or any(type(v) is not int for v in (duration, domain, outage)):
        raise ValueError("Wybierz scenariusz i podaj liczby całkowite.")
    if not 1 <= domain <= 232:
        raise ValueError("Domena ROS 2: 1–232.")
    validate_scenario(scenario, duration, outage, profile)
    if record and duration > 300:
        raise ValueError("Zapis eksperymentu maksymalnie 300 s.")
    return command + ["run", "--profile", profile, "--scenario", scenario, "--duration", str(duration),
                      "--domain", str(domain), "--outage-seconds", str(outage), "--preview",
                      "--environment", environment] + (["--record"] if record else [])


class Job:
    """One owned launcher process, bounded in-memory log, cooperative cancellation."""
    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.reader = None
        self.chunks = deque(maxlen=32)
        self.stopping = False
        self.action = None
        self.code = None
        self.preview = None
        self.preview_at = 0.0

    def snapshot(self):
        with self.lock:
            return {"active": self.process is not None, "stopping": self.stopping,
                    "action": self.action, "code": self.code,
                    "log": "".join(self.chunks),
                    "preview": self.preview if self.process is not None and
                    monotonic() - self.preview_at <= 3.0 else None}

    def start(self, action, command):
        with self.lock:
            if self.process is not None:
                raise RuntimeError("Najpierw zakończ bieżącą operację.")
            proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    stdin=subprocess.DEVNULL, start_new_session=True)
            self.process = proc
            self.action = action
            self.code = None
            self.stopping = False
            self.chunks.clear()
            self.preview = None
            self.preview_at = 0.0
            self.reader = threading.Thread(target=self._collect, args=(proc,), daemon=True)
            self.reader.start()

    def _log(self, text):
        with self.lock:
            self.chunks.append(text[-4096:])

    def _stderr(self, stream):
        import codecs
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        with stream:
            while True:
                data = stream.read1(4096)
                if not data:
                    break
                self._log(decoder.decode(data))
            self._log(decoder.decode(b"", final=True))

    def _collect(self, proc):
        # Keep machine frames separate from Gazebo/Docker stderr.
        stderr_reader = threading.Thread(target=self._stderr, args=(proc.stderr,), daemon=True)
        stderr_reader.start()
        continuation = False
        try:
            with proc.stdout as stream:
                while True:
                    data = stream.readline(MAX_LINE + 2)
                    if not data:
                        break
                    line = data.decode("utf-8", errors="replace")
                    complete = data.endswith(b"\n")
                    if not continuation and complete and line.startswith(PREFIX):
                        try:
                            frame = decode(line.rstrip("\r\n"))
                        except (ValueError, TypeError, OverflowError):
                            self._log("Odrzucono niepoprawną ramkę podglądu.\n")
                        else:
                            with self.lock:
                                self.preview = frame
                                self.preview_at = monotonic()
                    else:
                        self._log(line)
                    continuation = not complete
            proc.wait()
        finally:
            stderr_reader.join()
            with self.lock:
                self.code = proc.poll()
                self.process = None
                self.stopping = False
                self.preview = None

    def stop(self):
        with self.lock:
            if self.process is None or self.stopping:
                return
            try:
                self.process.send_signal(signal.SIGINT)
            except ProcessLookupError:
                return
            self.stopping = True

    def close(self):
        self.stop()
        reader = self.reader
        if reader is not None:
            reader.join(timeout=60)
            if reader.is_alive():
                print("Launcher nadal kończy pracę; sprawdź komunikaty procesu.", file=sys.stderr)


class Panel(HTTPServer):
    def __init__(self, job, engine=None):
        super().__init__(("127.0.0.1", 0), Handler)
        self.job = job
        self.engine = engine
        self.token = secrets.token_hex(32)
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = "http://" + self.host
        self.exit_requested = False
        self.timeout = 0.5

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(3)
        return connection, address


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def respond(self, code, payload, kind="application/json; charset=utf-8"):
        data = payload.encode("utf-8") if isinstance(payload, str) else payload
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'nonce-" + self.server.token +
                         "'; style-src 'nonce-" + self.server.token +
                         "'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def json(self, code, data):
        self.respond(code, json.dumps(data, ensure_ascii=False))

    def trusted_host(self):
        return self.headers.get("Host") == self.server.host

    def authorized(self):
        return self.trusted_host() and hmac.compare_digest(
            self.headers.get("X-ROS-Sim-Token", ""), self.server.token)

    def do_GET(self):
        if not self.trusted_host():
            self.json(403, {"error": "Niedozwolony host."})
        elif self.path == "/":
            page = PAGE.read_text(encoding="utf-8").replace("__PANEL_TOKEN__", self.server.token)
            self.respond(200, page, "text/html; charset=utf-8")
        elif self.path == "/api/state" and self.authorized():
            self.json(200, self.server.job.snapshot())
        else:
            self.json(404, {"error": "Nieznany adres."})

    def do_POST(self):
        if (not self.authorized() or self.headers.get("Origin") != self.server.origin or
                self.headers.get("Content-Type") != "application/json"):
            self.json(403, {"error": "Niedozwolone żądanie."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("Niepoprawna długość konfiguracji.")
            options = json.loads(self.rfile.read(length))
            if not isinstance(options, dict):
                raise ValueError("Niepoprawna konfiguracja.")
            job = self.server.job
            action = self.path.removeprefix("/api/")
            if action in ("start", "doctor"):
                job.start(action, command_for(action, options, self.server.engine))
            elif action == "stop":
                job.stop()
            elif action == "exit":
                if job.snapshot()["active"]:
                    raise RuntimeError("Zatrzymaj symulację przed zamknięciem panelu.")
                self.server.exit_requested = True
            else:
                self.json(404, {"error": "Nieznana operacja."})
                return
            self.json(200, job.snapshot())
        except (ValueError, RuntimeError, OSError) as exc:
            self.json(400, {"error": str(exc)})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=("docker", "podman"))
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    job = Job()
    with Panel(job, args.engine) as server:
        print(f"ROS Sim: {server.origin}/", flush=True)
        print("Zamknij panel przyciskiem Zakończ lub Ctrl+C w terminalu.", flush=True)
        if not args.no_browser:
            webbrowser.open(server.origin + "/")
        try:
            while not server.exit_requested:
                server.handle_request()
        except KeyboardInterrupt:
            pass
        finally:
            job.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
