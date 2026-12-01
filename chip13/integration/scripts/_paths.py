"""Paths shared by the chip 13 integration scripts.

PADRING_REPO  checkout of d-m-bailey/padring_chipathon2026, branch agent/project-padframe-makefile
              (tested at bdabf48), with chip13_blocks.patch applied and padring built in build/.
PDK_ROOT      directory that holds gf180mcuD (e.g. /foss/pdks in the IIC-OSIC-TOOLS container).
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHIP_DIR = HERE.parent
if "PADRING_REPO" not in os.environ:
    sys.exit("set PADRING_REPO to a padring_chipathon2026 checkout (see chip13/integration/README.md)")
REPO = Path(os.environ["PADRING_REPO"]).resolve()
SYSTEM = REPO / "chipathon2026-system"
sys.path.insert(0, str(SYSTEM / "src"))
DEFAULT_PDK = Path(os.environ.get("PDK_ROOT", "/foss/pdks")) / os.environ.get("PDK", "gf180mcuD")
