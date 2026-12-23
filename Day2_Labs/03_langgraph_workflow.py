"""Lab 12. Display only the nodes that actually ran. Export the graph locally."""
import argparse
from pathlib import Path
from investigation import app

parser = argparse.ArgumentParser()
parser.add_argument("--ticket", default="T-1024")
parser.add_argument("--diagram", action="store_true")
args = parser.parse_args()

if args.diagram:
    path = Path(__file__).with_name("investigation.mmd")
    path.write_text(app.get_graph().draw_mermaid(), encoding="utf-8")
    print("DIAGRAM", path.name)

for update in app.stream({"ticket_id": args.ticket}, stream_mode="updates"):
    for node, change in update.items():
        print(node, change)
