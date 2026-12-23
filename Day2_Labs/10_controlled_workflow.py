"""Lab 18: repeatable scenarios for the same team. No external model needed."""
import argparse
from team import launch

cases = {
    "normal": {},
    "healthy": {"ticket": "T-1025"},
    "unknown": {"ticket": "T-9999"},
    "missing": {"ticket": ""},
    "outage": {"fault": "outage"},
    "invalid": {"fault": "invalid"},
    "repeat": {"fault": "repeat"},
    "budget": {"budget": 1},
    "wrong-target": {"fault": "wrong-target"},
    "restart": {"goal": "restart"},
}
parser = argparse.ArgumentParser()
parser.add_argument("--case", choices=cases, default="normal")
args = parser.parse_args()
launch(**({"ticket": "T-1024"} | cases[args.case]))
