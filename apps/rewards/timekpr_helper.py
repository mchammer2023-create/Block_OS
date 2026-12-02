#!/usr/bin/env python3
"""
BlockOS timekpr-next integration helper
Root-owned helper that applies bonus screen time via timekpr-next.
Called by rewardsd when a kid converts Redstone Dust to time.
Requires polkit authentication (auth_admin_keep).
"""

import sys
import subprocess
import os
from pathlib import Path

# timekpr-next command
TIMEKPR_CMD = "/usr/bin/timekpr"


def add_time(kid_name: str, minutes: int) -> bool:
    """
    Add bonus screen time minutes for a kid via timekpr-next.
    Returns True if successful.
    """
    if not kid_name or minutes <= 0:
        return False

    try:
        # timekpr-next: timekpr --add-time <user> <minutes>
        result = subprocess.run(
            [TIMEKPR_CMD, "--add-time", kid_name, str(minutes)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            print(f"[timekpr-helper] Added {minutes} min for {kid_name}", flush=True)
            return True
        else:
            print(f"[timekpr-helper] Failed: {result.stderr}", flush=True)
            return False
    except FileNotFoundError:
        print(
            f"[timekpr-helper] timekpr command not found at {TIMEKPR_CMD}",
            flush=True,
        )
        return False
    except Exception as e:
        print(f"[timekpr-helper] Error: {e}", flush=True)
        return False


def get_remaining_time(kid_name: str) -> int:
    """
    Get remaining screen time for a kid in minutes.
    Returns 0 if unknown or error.
    """
    try:
        result = subprocess.run(
            [TIMEKPR_CMD, "--status", kid_name],
            capture_output=True,
            text=True,
            timeout=10,
        )
        # Parse output for remaining time
        # timekpr output format varies; try to extract minutes
        for line in result.stdout.splitlines():
            if "min" in line.lower() or "minute" in line.lower():
                # Try to extract a number
                import re
                match = re.search(r"(\d+)\s*min", line)
                if match:
                    return int(match.group(1))
        return 0
    except Exception:
        return 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: timekpr_helper.py <kid_name> <minutes>")
        sys.exit(1)

    kid_name = sys.argv[1]
    try:
        minutes = int(sys.argv[2])
    except ValueError:
        print("Minutes must be a number")
        sys.exit(1)

    success = add_time(kid_name, minutes)
    sys.exit(0 if success else 1)
