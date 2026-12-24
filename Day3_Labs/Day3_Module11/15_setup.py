"""Create throwaway local lab credentials once. Never print them."""
from pathlib import Path
import os
import secrets

path = Path(__file__).with_name("lab.env")
try:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    print("Using existing lab.env. No changes.")
    raise SystemExit(0)
with os.fdopen(fd, "w") as f:
    f.write("LAB_ENV=classroom\nLIMIT_MS=2000\n")
    for name in ("OPERATOR_KEY", "APPROVER_KEY"):
        f.write(f"{name}={secrets.token_hex(24)}\n")
print("Created lab.env. Keep it private. Use the same file for the API and checks.")
