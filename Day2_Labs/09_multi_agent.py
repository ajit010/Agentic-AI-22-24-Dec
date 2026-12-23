"""Lab 17: delegate ticket work to a team of specialists."""
import argparse
from agents import REQUESTS
from team import launch

parser = argparse.ArgumentParser()
parser.add_argument("--ticket", default="T-1024")
parser.add_argument("--goal", choices=REQUESTS, default="investigate")
parser.add_argument("--live", action="store_true")
args = parser.parse_args()
launch(args.ticket, args.goal, args.live)
