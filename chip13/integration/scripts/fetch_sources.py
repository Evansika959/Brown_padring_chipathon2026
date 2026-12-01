#!/usr/bin/env python3
"""Check out every project at the commit pinned in sources.yaml into data/<TEAM>.

usage: python3 scripts/fetch_sources.py [TEAM ...]
An existing data/<TEAM> clone is fetched and moved to the pinned commit.
"""
import subprocess
import sys
from pathlib import Path

import yaml

CHIP_DIR = Path(__file__).resolve().parent.parent


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def main():
    src = yaml.safe_load((CHIP_DIR / "sources.yaml").read_text())["projects"]
    teams = sys.argv[1:] or list(src)
    for team in teams:
        p = src[team]
        dest = CHIP_DIR / "data" / team
        if not (dest / ".git").exists():
            dest.parent.mkdir(exist_ok=True)
            git("clone", "--filter=blob:none", "--no-checkout", p["repo"], str(dest))
        else:
            git("fetch", "origin", cwd=dest)
        git("-c", "advice.detachedHead=false", "checkout", "--force", p["commit"], cwd=dest)
        print(f"{team}: {p['repo']} @ {p['commit'][:7]}")


if __name__ == "__main__":
    main()
