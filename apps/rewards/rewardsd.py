#!/usr/bin/env python3
"""
BlockOS Redstone Rewards Daemon (rewardsd)
Root-owned systemd service managing the Redstone Dust rewards SQLite DB.
Kid session queries it over a Unix socket.
"""

import os
import sys
import json
import socket
import signal
import threading
from pathlib import Path
from typing import Optional, Dict

# Add app dir to path
APP_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(APP_DIR))

from rewards_db import RewardsDB  # noqa: E402
from timekpr_helper import add_time as timekpr_add_time  # noqa: E402

SOCKET_PATH = Path("/run/blockos-rewards.sock")
PID_PATH = Path("/run/blockos-rewardsd.pid")


class RewardsDaemon:
    """Unix socket daemon for rewards queries."""

    def __init__(self):
        self.db = RewardsDB()
        self.server: Optional[socket.socket] = None
        self.running = False

    def start(self):
        """Start the daemon."""
        # Remove old socket
        if SOCKET_PATH.exists():
            SOCKET_PATH.unlink()

        # Write PID file
        PID_PATH.write_text(str(os.getpid()))

        # Create socket
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(str(SOCKET_PATH))
        self.server.listen(5)
        # Make socket readable by kid
        os.chmod(str(SOCKET_PATH), 0o666)

        self.running = True
        print(f"[rewardsd] listening on {SOCKET_PATH}", flush=True)

        while self.running:
            try:
                self.server.settimeout(1.0)
                conn, _ = self.server.accept()
                threading.Thread(
                    target=self._handle_client, args=(conn,), daemon=True
                ).start()
            except socket.timeout:
                continue
            except OSError:
                break

    def stop(self):
        """Stop the daemon."""
        self.running = False
        if self.server:
            self.server.close()
        if SOCKET_PATH.exists():
            SOCKET_PATH.unlink()
        if PID_PATH.exists():
            PID_PATH.unlink()

    def _handle_client(self, conn: socket.socket):
        """Handle a single client connection."""
        try:
            conn.settimeout(5.0)
            data = conn.recv(4096)
            if not data:
                return

            request = json.loads(data.decode("utf-8"))
            response = self._process_request(request)
            conn.sendall(json.dumps(response).encode("utf-8"))
        except Exception as e:
            try:
                conn.sendall(json.dumps({"error": str(e)}).encode("utf-8"))
            except Exception:
                pass
        finally:
            conn.close()

    def _verify_pin(self, pin: str) -> bool:
        """Verify PIN against the stored hash."""
        pin_hash_path = Path("/etc/blockos/parent-pin.hash")
        if not pin_hash_path.exists():
            return False
        try:
            import hashlib
            stored_hash = pin_hash_path.read_text().strip()
            computed_hash = hashlib.sha256(pin.encode("utf-8")).hexdigest()
            return stored_hash == computed_hash
        except Exception:
            return False

    def _process_request(self, request: Dict) -> Dict:
        """Process a client request."""
        action = request.get("action", "")

        if action == "get_dust":
            name = request.get("name", "Kind")
            return {"dust": self.db.get_dust(name)}

        elif action == "get_time_left":
            name = request.get("name", "Kind")
            return {"time_left": self.db.get_time_left(name)}

        elif action == "get_kid":
            name = request.get("name", "Kind")
            return {"kid": self.db.get_kid(name)}

        elif action == "earn_focus":
            name = request.get("name", "Kind")
            source = request.get("source", "")
            minutes = request.get("minutes", 0)
            dust = self.db.add_focus_time(name, source, minutes)
            return {"dust_earned": dust}

        elif action == "convert_to_time":
            name = request.get("name", "Kind")
            dust_amount = request.get("dust_amount", 0)
            minutes = self.db.convert_to_time(name, dust_amount)
            if minutes > 0:
                # Apply bonus time via timekpr-next
                timekpr_add_time(name, minutes)
            return {"minutes_added": minutes}

        elif action == "get_sources":
            return {"sources": self.db.get_earning_sources()}

        elif action == "get_transactions":
            name = request.get("name", "Kind")
            limit = request.get("limit", 50)
            return {"transactions": self.db.get_transactions(name, limit)}

        elif action == "verify_pin":
            pin = request.get("pin", "")
            return {"verified": self._verify_pin(pin)}

        else:
            return {"error": f"unknown action: {action}"}


def main():
    daemon = RewardsDaemon()

    def handle_signal(signum, frame):
        daemon.stop()
        sys.exit(0)

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    daemon.start()


if __name__ == "__main__":
    main()
