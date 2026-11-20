#!/usr/bin/env python3
"""Launch the app with the sweep enabled, wait for it to finish, and pull the evidence.

    launch_and_pull.py <udid> <bundle-id> <out-dir> [--timeout 120]

Runs once per fold state and never varies, so it is a script. Folding is not here: no
simctl subcommand folds a Duo, so that happens before this runs, by a tool or by hand.

One run covers both orientations, because the app rotates its own scene. So one run
reports two poses when the app supports both, and one when it supports only portrait.

The app names its PNGs after the pose it observed, so runs do not collide. It rewrites
sweep.txt from scratch every run, so this pulls that out named after the display it ran
on before the next run overwrites it.

Exit 0 pulled a finished run. Exit 1 the app never finished, or wrote no image.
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


def wait_for_report(sweep, timeout):
    """The app writes the file as it goes, so the last line is how far it got."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if sweep.exists():
            text = sweep.read_text()
            for ending in ("done:", "no live window scene", "no screens listed"):
                if ending in text:
                    return text
        time.sleep(1)
    return None


def poses_of(text):
    """Taken from the labels the app wrote, not from any pose that was asked for. One run
    yields more than one when the app rotated, and they share the display half of the name."""
    seen = []
    for line in text.splitlines():
        if line.startswith("["):
            pose = line[1:].split("]")[0]
            if pose not in seen:
                seen.append(pose)
    return seen


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    udid, bundle, out_dir = argv[0], argv[1], Path(argv[2])
    timeout = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 120

    documents = documents_dir(udid, bundle)
    sweep = documents / "sweep.txt"
    sweep.unlink(missing_ok=True)

    launch(udid, bundle)
    text = wait_for_report(sweep, timeout)
    if text is None:
        print(f"no finish within {timeout}s. check {sweep}")
        return 1

    poses = poses_of(text)
    if not poses:
        print(f"the app reported no pose. check {sweep}")
        return 1

    label = "-".join(poses[0].split("-")[::2]) if "-folded" in poses[0] else poses[0].split("-")[0]
    out_dir.mkdir(parents=True, exist_ok=True)

    pulled, collided = [], []
    for name, src in [(f"sweep-{label}.txt", sweep)] + [
        (png.name, png) for pose in poses for png in sorted(documents.glob(f"{pose}-*.png"))
    ]:
        target = out_dir / name
        # A name that is already here came from an earlier run, which means two runs saw the
        # same pose. Overwriting would leave the right number of files and the wrong poses.
        if target.exists():
            collided.append(name)
        shutil.copy2(src, target)
        if name.endswith(".png"):
            pulled.append(name)

    print(f"display {display}, poses {', '.join(poses)}")
    for line in text.splitlines():
        if line.startswith("[") or line.startswith("skipped"):
            print(f"  {line}")
    print(f"pulled {len(pulled)} png into {out_dir}")
    if collided:
        print(f"overwrote {len(collided)} from an earlier run: the device did not move")
    return 0 if pulled else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
