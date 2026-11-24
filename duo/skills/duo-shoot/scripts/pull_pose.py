#!/usr/bin/env python3
"""Wait for the app to finish shooting the pose the device is now in, then pull the evidence.

    pull_pose.py <udid> <bundle-id> <out-dir> [--launch] [--timeout 180]

The app stays up for the whole session and reshoots whenever the pose changes, so this runs
once per pose, with --launch only on the first call. Posing the device is not here: nothing
in simctl folds a Duo, and asking the app to rotate is refused by the very apps worth
measuring.

Each pose gets its own report named after the pose the app observed, so one pose can never
overwrite another and this can wait for one by name. A report counts as finished when its
last line says so.

Exit 0 pulled a pose that was not already pulled. Exit 1 nothing new finished in time, which
usually means the device did not move.
"""

import shutil
import subprocess
import sys
import time
from pathlib import Path


def documents_dir(udid, bundle):
    out = subprocess.run(
        ["xcrun", "simctl", "get_app_container", udid, bundle, "data"],
        capture_output=True,
        text=True,
    )
    if out.returncode:
        sys.exit(f"no container for {bundle}: {out.stderr.strip()}")
    return Path(out.stdout.strip()) / "Documents"


def launch(udid, bundle):
    """simctl has no option for environment variables. Anything after the bundle id goes in
    as a launch argument instead, so the variable has to be set on this process."""
    subprocess.run(
        ["xcrun", "simctl", "launch", "--terminate-running-process", udid, bundle],
        capture_output=True,
        text=True,
        env={"SIMCTL_CHILD_DUO_SWEEP": "1", "PATH": "/usr/bin:/bin"},
    )


def shoot_display(udid, out):
    """One picture of the whole display, taken from outside.

    The app's own shots are drawn from its window, so anything another process draws is
    absent: the status bar, the Dynamic Island, a system alert. On this device those share
    the side strip with the app's bars, and a reader looking only at the app's picture will
    call that strip empty when the system is using part of it. One shot per pose is enough
    to see what stands there, and costs one call where shooting every screen this way would
    cost one per screen."""
    done = subprocess.run(
        ["xcrun", "simctl", "io", udid, "screenshot", str(out)],
        capture_output=True,
        text=True,
    )
    return done.returncode == 0 and out.exists()


def finished(report):
    try:
        return report.read_text().rstrip().splitlines()[-1].startswith("done:")
    except (OSError, IndexError):
        return False


def wait_for_new_pose(documents, already, timeout):
    """The report for a pose that finished and has not been pulled before. Poses pulled by
    earlier calls are skipped, so a device that did not move times out rather than handing
    back the previous answer as a new one."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        for report in sorted(documents.glob("sweep-*.txt")):
            if report.name not in already and finished(report):
                return report
        refused = documents / "sweep.txt"
        if refused.exists() and refused.read_text().startswith("no "):
            return refused
        time.sleep(1)
    return None


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    udid, bundle, out_dir = argv[0], argv[1], Path(argv[2])
    timeout = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 180

    documents = documents_dir(udid, bundle)
    out_dir.mkdir(parents=True, exist_ok=True)
    already = {p.name for p in out_dir.glob("sweep-*.txt")}

    if "--launch" in argv:
        for stale in list(documents.glob("sweep*.txt")) + list(documents.glob("*.png")):
            stale.unlink(missing_ok=True)
        already = set()
        launch(udid, bundle)

    report = wait_for_new_pose(documents, already, timeout)
    if report is None:
        print(f"no new pose finished within {timeout}s. the device may not have moved")
        return 1
    if report.name == "sweep.txt":
        print(report.read_text().strip())
        return 1

    pose = report.stem.removeprefix("sweep-")
    shutil.copy2(report, out_dir / report.name)
    pulled = []
    for png in sorted(documents.glob(f"{pose}-*.png")):
        shutil.copy2(png, out_dir / png.name)
        pulled.append(png.name)

    display = out_dir / f"display-{pose}.png"
    whole = shoot_display(udid, display)

    print(f"pose {pose}")
    for line in report.read_text().splitlines():
        if line.startswith("["):
            print(f"  {line}")
    print(f"pulled {len(pulled)} png into {out_dir}")
    print(f"display {display.name}" if whole else "display shot failed")
    return 0 if pulled else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
