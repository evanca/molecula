"""Use the verified #57 offline runner and record per-call wall time."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from prepare import BASE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--component", required=True)
    parser.add_argument("--extension", required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    command = [
        sys.executable, "-B", str(BASE / "run.py"), str(args.plan), str(args.output),
        "--endpoint", args.endpoint, "--component", args.component, "--extension", args.extension,
        "--arms", "1",
    ]
    if args.resume:
        command.append("--resume")
    timing_file = args.output.with_suffix(".timing.jsonl")
    first = True
    start = time.monotonic()
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process, timing_file.open(
        "a" if args.resume else "x"
    ) as timing:
        for line in process.stdout:
            now = time.monotonic()
            index = int(line.split("/", 1)[0])
            timing.write(json.dumps({"call": index, "seconds": now - start,
                                     "firstInSession": first}) + "\n")
            timing.flush()
            print(line, end="", flush=True)
            start = now
            first = False
        if process.wait():
            raise RuntimeError("Offline runner stopped before completion")


if __name__ == "__main__":
    main()
