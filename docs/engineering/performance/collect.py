import csv
import re
import subprocess
import sys
import time
from pathlib import Path

build, output = map(Path, sys.argv[1:])
inputs = ["--workflow", "data/wind_farm_inspection.json", "--swarm", "data/swarm_8drones.json"]


def run(command):
    start = time.perf_counter()
    log = subprocess.check_output(command, text=True, timeout=45)
    return log, (time.perf_counter() - start) * 1000


def value(pattern, log):
    match = re.search(pattern, log)
    if match is None:
        raise ValueError(log)
    return float(match[1])


with (output / "fixture-samples.csv").open("w", newline="") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["mode", "algorithm", "threads", "rep", "schedule_ms", "predicted_model_ms",
                     "simulation_model_ms", "simulation_wall_ms", "process_wall_ms"])
    for algo, threads in [("greedy", 1), ("heft", 1), ("ga", 1), ("ga", 4)]:
        for rep in range(12):
            log, elapsed = run([build / "scheduler", *inputs, "--algo", algo,
                                "--threads", str(threads), "--seed", "42", "--pop", "64",
                                "--gens", "10", "--fixed-gens", "--out", "/tmp/mpt-baseline-schedule.json"])
            if "valid=YES" not in log:
                raise ValueError(log)
            if rep >= 2:
                writer.writerow(["scheduler", algo, threads, rep - 1, value(r"t_sched=([\d.]+)", log),
                                 value(r"pred_makespan=([\d.]+)", log), "", "", f"{elapsed:.3f}"])
    for rep in range(12):
        log, elapsed = run(["mpirun", "--allow-run-as-root", "--oversubscribe", "--bind-to", "none",
                            "-np", "9", build / "executor", *inputs, "--algo", "heft",
                            "--threads", "1", "--time-scale", "0.005"])
        if not re.search(r"Reports collected\s+: 22 / 22", log):
            raise ValueError(log)
        scaled = value(r"Measured makespan\s+: ([\d.]+)", log)
        if rep >= 2:
            writer.writerow(["mpi-simulation", "heft", 1, rep - 1,
                             value(r"Scheduler time\s+: ([\d.]+)", log),
                             value(r"Predicted makespan\s+: ([\d.]+)", log), scaled,
                             f"{scaled * 0.005:.6f}", f"{elapsed:.3f}"])
