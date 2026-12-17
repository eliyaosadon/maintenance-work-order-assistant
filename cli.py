"""python cli.py submit happy_path | python cli.py decide REQ-... approve DEMO-003"""
import json
import sys

from dotenv import load_dotenv

from flow.approve import decide
from flow.pipeline import FlowError, submit
from flow.state import DATA

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8")

try:
    command, *args = sys.argv[1:]
    if command == "submit":
        samples = json.loads((DATA / "sample_requests.json").read_text(encoding="utf-8"))
        result = submit(samples[args[0]])
    elif command == "decide":
        result = decide(args[0], {"decision": args[1], "approver": args[2]})
    else:
        raise ValueError
    print(json.dumps(result, ensure_ascii=False, indent=2))
except FlowError as error:
    print(f"Error {error.status}: {error}")
except (ValueError, IndexError, KeyError):
    print(__doc__)
