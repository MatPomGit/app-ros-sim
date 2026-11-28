"""Build the full ROS Sim runtime on demand and launch a private headless container."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "ros-sim:local"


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


def run_isolated(engine, duration=120, domain=87, motion=False, scenario=None, outage_seconds=5):
    if not 1 <= duration <= 3600 or not 1 <= domain <= 232:
        raise ValueError("Invalid duration or domain")
    name = "ros-sim-" + uuid.uuid4().hex[:12]
    network = name + "-net"
    subprocess.run([engine, "network", "create", "--internal", network], check=True)
    try:
        args = [engine, "run", "--rm", "--name", name, "--network", network,
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--stop-timeout", "35",
                "-e", "ROS_SIM_ISOLATED=1", "-e", f"ROS_DOMAIN_ID={domain}",
                "-e", f"GZ_PARTITION={name.replace('-', '_')}", IMAGE,
                "python3", "-m", "ros_sim", "run", "--duration", str(duration),
                "--domain", str(domain), "--partition", name.replace("-", "_")]
        if motion:
            args.append("--motion")
        elif scenario:
            args.extend(["--scenario", scenario, "--outage-seconds", str(outage_seconds)])
        print(f"Starting {name} (isolated network {network}, ROS domain {domain})", flush=True)
        return subprocess.run(args, check=False).returncode
    finally:
        # Only resources created by this invocation, never an existing user container.
        subprocess.run([engine, "stop", "--time", "35", name],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        result = subprocess.run([engine, "network", "rm", network], check=False)
        if result.returncode:
            print(f"Network cleanup failed: {network}", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=("docker", "podman"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    run = commands.add_parser("run")
    run.add_argument("--duration", type=int, default=120)
    run.add_argument("--domain", type=int, default=87)
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--motion", action="store_true")
    mode.add_argument("--scenario", choices=("stationary", "straight", "arc", "outage"))
    run.add_argument("--outage-seconds", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        engine = choose_engine(args.engine)
        if args.command == "run" and not (1 <= args.duration <= 3600 and 1 <= args.domain <= 232):
            parser.error("Invalid duration or domain")
        build(engine)
        if args.command == "run":
            return run_isolated(engine, args.duration, args.domain, args.motion,
                                args.scenario, args.outage_seconds)
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"ROS Sim container: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
