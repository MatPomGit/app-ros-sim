"""Build the full ROS Sim runtime on demand and launch a private headless container."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ros_sim.runtime import SCENARIOS, validate_scenario, scenarios_for
from ros_sim.profiles import PROFILES, ENVIRONMENTS
from ros_sim.integrity import verify_export

IMAGE = "ros-sim:local"
PRESETS = {
    "stationary": "Postój: aktywne sensory, robot nieruchomy",
    "straight": "Jazda prosto: telemetria i odometria",
    "arc": "Jazda po łuku: trajektoria i orientacja",
    "outage": "Awaria: przerwanie i przywrócenie komunikacji",
    "sweep": "Ruch manipulatora: cykliczne wychylenia przegubów",
}


def choose_engine(name=None):
    if name:
        executable = shutil.which(name)
        if executable:
            return executable
        raise RuntimeError(f"{name} is not installed")
    for candidate in ("podman", "docker"):
        executable = shutil.which(candidate)
        if executable:
            return executable
    raise RuntimeError("Install Docker or Podman first; no host packages are installed automatically")


def build(engine):
    subprocess.run([engine, "build", "--tag", IMAGE, str(ROOT)], check=True)


def run_isolated(engine, duration=120, domain=87, motion=False, scenario=None, outage_seconds=5, profile="basic", preview=False, environment="auto", record=False, benchmark=False):
    if benchmark and duration < 30:
        raise ValueError("Benchmark wymaga co najmniej 30 s.")
    if environment not in ENVIRONMENTS or (record and duration > 300):
        raise ValueError("Nieznane środowisko lub nagranie dłuższe niż 300 s.")
    if profile not in PROFILES:
        raise ValueError("Nieznany profil robota.")
    validate_scenario("straight" if motion else (scenario or "stationary"), duration, outage_seconds, profile)
    if not 1 <= domain <= 232:
        raise ValueError("ROS domain must be 1..232")
    if motion and scenario:
        raise ValueError("Choose motion or scenario, not both")
    name = "ros-sim-" + uuid.uuid4().hex[:12]
    network = name + "-net"
    subprocess.run([engine, "network", "create", "--internal", network], check=True)
    export_ok = not record
    code = 1
    try:
        args = [engine, "run", *([] if record else ["--rm"]), "--name", name, "--network", network,
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--stop-timeout", "35",
                "-e", "ROS_SIM_ISOLATED=1", "-e", f"ROS_DOMAIN_ID={domain}",
                "-e", f"GZ_PARTITION={name.replace('-', '_')}", IMAGE,
                "python3", "-m", "ros_sim", "run", "--duration", str(duration),
                "--domain", str(domain), "--partition", name.replace("-", "_")]
        if profile != "basic":
            args.extend(["--profile", profile])
        if motion:
            args.append("--motion")
        elif scenario:
            args.extend(["--scenario", scenario, "--outage-seconds", str(outage_seconds)])
        if preview:
            args.append("--preview")
        if environment != "auto":
            args.extend(["--environment", environment])
        if record:
            args.append("--record")
        if benchmark:
            args.append("--benchmark")
        print(f"Uruchamianie {name} | domena ROS 2: {domain} | czas: {duration} s", flush=True)
        print(f"Topiki w drugim terminalu: {Path(engine).name} exec {name} bash -c 'source /opt/ros/jazzy/setup.bash && ros2 topic list'", flush=True)
        print("Zatrzymanie: Ctrl+C. Kontener i jego sieć zostaną usunięte.", flush=True)
        code = subprocess.run(args, check=False).returncode
        print("Symulacja zakończona." if code == 0 else f"Symulacja zakończona z kodem {code}.", flush=True)
    finally:
        # Only resources created by this invocation, never an existing user container.
        subprocess.run([engine, "stop", "--time", "35", name],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if record:
            destination = ROOT / "build" / "experiments" / name
            try:
                destination.mkdir(parents=True, mode=0o700, exist_ok=False)
                copied = subprocess.run([engine, "cp", name + ":/home/simuser/experiment/.", str(destination)], check=False)
                if copied.returncode == 0:
                    manifest = verify_export(destination)
                    export_ok = True
                    print(f"Zapis eksperymentu: {destination} | SHA-256: OK | status: {manifest.get('status')}", flush=True)
                    if manifest.get("missing_topics"):
                        print("Brak wiadomości: " + ", ".join(manifest["missing_topics"]), file=sys.stderr)
                    removed = subprocess.run([engine, "rm", name], check=False)
                    if removed.returncode:
                        print(f"Zweryfikowana kopia istnieje, kontener {name} wymaga ręcznego sprzątania.", file=sys.stderr)
                else:
                    print(f"Nie udało się wyeksportować zapisu. Zachowano kontener {name} do odzyskania.", file=sys.stderr)
            except (OSError, ValueError, TypeError) as exc:
                print(f"Błąd eksportu ({name}): {exc}. Zachowano kontener do odzyskania.", file=sys.stderr)
        result = subprocess.run([engine, "network", "rm", network], check=False)
        if result.returncode:
            print(f"Network cleanup failed: {network}", file=sys.stderr)
    return code if export_ok else 1


def show_presets(profile=None):
    for index, name in enumerate(scenarios_for(profile) if profile else SCENARIOS, 1):
        print(f"  {index}. {PRESETS[name]}")


def ask_number(prompt, default, minimum, maximum, read=input):
    while True:
        value = read(f"{prompt} [{default}]: ").strip()
        try:
            number = int(value) if value else default
            if minimum <= number <= maximum:
                return number
        except ValueError:
            pass
        print(f"Podaj liczbę całkowitą od {minimum} do {maximum}.")


def choose_preset(read=input, profile="basic"):
    """No engine selection, downloads or filesystem changes during the menu."""
    print("\nROS Sim | ROS 2 Jazzy + Gazebo Harmonic")
    choices = scenarios_for(profile)
    show_presets(profile)
    print("  0. Zakończ")
    index = ask_number("Wybierz scenariusz", 1, 0, len(choices), read)
    if index == 0:
        return None
    scenario = choices[index - 1]
    outage = ask_number("Czas awarii (s)", 5, 1, 60, read) if scenario == "outage" else 5
    minimum = outage + 20 if scenario == "outage" else (5 if scenario != "stationary" else 1)
    duration = ask_number("Czas symulacji (s)", 120, minimum, 3600, read)
    print(f"\n{PRESETS[scenario]} | {duration} s | profil: {profile} | domena ROS 2: 87")
    print("Przy pierwszym uruchomieniu zostaną pobrane zależności do obrazu kontenera.")
    while True:
        confirm = read("Uruchomić? [T/n]: ").strip().lower()
        if confirm in ("", "t", "tak", "y", "yes"):
            return duration, 87, scenario, outage
        if confirm in ("n", "nie", "no"):
            return None
        print("Wybierz T (tak) lub N (nie).")


def doctor(engine):
    """Read-only availability check. Does not build an image or start a container."""
    print(f"Silnik: {engine}")
    status = subprocess.run([engine, "info"], stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE, text=True, check=False, timeout=15)
    if status.returncode:
        print("Silnik niedostępny. Sprawdź uprawnienia lub uruchom usługę.", file=sys.stderr)
        if status.stderr:
            print(status.stderr.strip(), file=sys.stderr)
        return 1
    print("Silnik kontenerowy: OK")
    image = subprocess.run([engine, "image", "inspect", IMAGE],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=False, timeout=15)
    print("Obraz lokalny: dostępny" if image.returncode == 0 else
          "Obraz lokalny: brak (powstanie przy pierwszym uruchomieniu)")
    print("Gotowość symulacji potwierdza dopiero uruchomienie i test ROS 2.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="ROS Sim: uruchamiaj gotowe symulacje ROS 2 bez instalowania ROS na hoście.")
    parser.add_argument("--engine", choices=("docker", "podman"))
    commands = parser.add_subparsers(dest="command")
    menu = commands.add_parser("menu", help="Interaktywny wybór scenariusza")
    menu.add_argument("--profile", choices=PROFILES, default="basic")
    panel = commands.add_parser("gui", help="Lokalny panel graficzny w przeglądarce")
    panel.add_argument("--no-browser", action="store_true")
    commands.add_parser("list", help="Lista gotowych scenariuszy")
    commands.add_parser("doctor", help="Sprawdź silnik i lokalny obraz")
    commands.add_parser("build", help="Zbuduj obraz bez uruchamiania")
    run = commands.add_parser("run", help="Uruchom bez pytań (automatyzacja)")
    run.add_argument("--profile", choices=PROFILES, default="basic")
    run.add_argument("--duration", type=int, default=120)
    run.add_argument("--domain", type=int, default=87)
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--motion", action="store_true")
    mode.add_argument("--scenario", choices=SCENARIOS)
    run.add_argument("--outage-seconds", type=int, default=5)
    run.add_argument("--preview", action="store_true", help="Strumień podglądu JSON")
    run.add_argument("--environment", choices=ENVIRONMENTS, default="auto")
    run.add_argument("--record", action="store_true", help="Zapis rosbag2 do build/experiments")
    run.add_argument("--benchmark", action="store_true", help="Pomiar CPU, pamięci i dostępności sygnałów")
    args = parser.parse_args(argv)
    try:
        if args.command == "gui":
            from sim_panel import main as panel_main
            flags = ["--engine", args.engine] if args.engine else []
            if args.no_browser:
                flags.append("--no-browser")
            return panel_main(flags)
        if args.command == "list":
            show_presets()
            return 0
        if args.command is None and not sys.stdin.isatty():
            parser.print_help()
            return 2
        if args.command in (None, "menu"):
            profile = getattr(args, "profile", "basic")
            selected = choose_preset(profile=profile)
            if selected is None:
                return 0
            duration, domain, scenario, outage = selected
            engine = choose_engine(args.engine)
            print("Przygotowywanie środowiska (cache obrazu jest używany ponownie)...", flush=True)
            build(engine)
            return run_isolated(engine, duration, domain, scenario=scenario, outage_seconds=outage, profile=profile)
        if args.command == "run":
            if args.benchmark and args.duration < 30:
                raise ValueError("Benchmark wymaga co najmniej 30 s.")
            if args.record and args.duration > 300:
                raise ValueError("Zapis eksperymentu maksymalnie 300 s")
            validate_scenario("straight" if args.motion else (args.scenario or "stationary"),
                              args.duration, args.outage_seconds, args.profile)
            if not 1 <= args.domain <= 232:
                raise ValueError("Domena ROS 2 musi mieścić się w zakresie 1..232")
        engine = choose_engine(args.engine)
        if args.command == "doctor":
            return doctor(engine)
        print("Przygotowywanie środowiska (cache obrazu jest używany ponownie)...", flush=True)
        build(engine)
        if args.command == "run":
            return run_isolated(engine, args.duration, args.domain, args.motion,
                                args.scenario, args.outage_seconds, args.profile, args.preview, args.environment, args.record, args.benchmark)
    except (KeyboardInterrupt, EOFError):
        print("\nAnulowano.", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"ROS Sim: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
