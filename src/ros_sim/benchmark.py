"""Bounded soak-test telemetry and Linux cgroup v2 resource measurements."""
from pathlib import Path
from time import monotonic

EXPECTED = {
    "basic": ("odom", "imu_z", "clock_s"),
    "navigation": ("odom", "imu_z", "clock_s", "scan"),
    "perception": ("odom", "imu_z", "clock_s", "scan", "rgb", "depth"),
    "arm": ("arm", "clock_s"),
}


def cgroup_stats(root=Path("/sys/fs/cgroup")):
    """Container-wide counters; unsupported values are None, never zero-filled."""
    result = {"cpu_usage_usec": None, "memory_bytes": None}
    try:
        values = dict(line.split() for line in (root / "cpu.stat").read_text().splitlines())
        result["cpu_usage_usec"] = int(values["usage_usec"])
    except (OSError, ValueError, KeyError):
        pass
    try:
        result["memory_bytes"] = int((root / "memory.current").read_text())
    except (OSError, ValueError):
        pass
    return result


class Benchmark:
    def __init__(self, profile, clock=monotonic, stats=cgroup_stats):
        self.profile = profile
        self.clock = clock
        self.stats = stats
        self.start = clock()
        self.next = self.start
        self.initial = stats()
        self.peak = self.initial["memory_bytes"]
        self.expected = EXPECTED[profile]
        self.first_ready = None
        self.samples = 0
        self.fresh = dict.fromkeys(self.expected, 0)
        self.seen = dict.fromkeys(self.expected, False)
        self.first_clock = self.last_clock = None
        self.clock_reversals = 0

    def observe(self, snapshot):
        now = self.clock()
        if now < self.next:
            return
        self.next = now + 1
        elapsed = now - self.start
        if all(snapshot.get(key) is not None for key in self.expected) and self.first_ready is None:
            self.first_ready = elapsed
        for key in self.expected:
            if snapshot.get(key) is not None:
                self.seen[key] = True
        # First 10 seconds are startup/warm-up, not part of steady-state availability.
        if elapsed >= 10:
            self.samples += 1
            for key in self.expected:
                self.fresh[key] += snapshot.get(key) is not None
        clock_value = snapshot.get("clock_s")
        if clock_value is not None:
            if self.first_clock is None:
                self.first_clock = (now, clock_value)
            if self.last_clock is not None and clock_value < self.last_clock[1]:
                self.clock_reversals += 1
            self.last_clock = (now, clock_value)
        memory = self.stats()["memory_bytes"]
        if memory is not None:
            self.peak = memory if self.peak is None else max(memory, self.peak)

    def report(self, interrupted=False):
        elapsed = self.clock() - self.start
        final = self.stats()
        cpu_start, cpu_end = self.initial["cpu_usage_usec"], final["cpu_usage_usec"]
        mean_cores = ((cpu_end - cpu_start) / (elapsed * 1e6)
                      if elapsed > 0 and cpu_start is not None and cpu_end is not None
                      and cpu_end >= cpu_start else None)
        first, last = self.first_clock, self.last_clock
        rtf = ((last[1] - first[1]) / (last[0] - first[0])
               if first and last and last[0] > first[0] and not self.clock_reversals else None)
        availability = {key: count / self.samples if self.samples else None
                        for key, count in self.fresh.items()}
        return {
            "schema_version": 1, "profile": self.profile, "wall_s": elapsed,
            "interrupted": interrupted, "first_all_signals_s": self.first_ready,
            "steady_state_samples": self.samples, "fresh_fraction": availability,
            "all_signals_seen": all(self.seen.values()), "clock_reversals": self.clock_reversals,
            "real_time_factor": rtf, "mean_cpu_cores": mean_cores,
            "sampled_peak_cgroup_memory_bytes": self.peak,
            "initial_cgroup_memory_bytes": self.initial["memory_bytes"],
            "final_cgroup_memory_bytes": final["memory_bytes"],
        }
