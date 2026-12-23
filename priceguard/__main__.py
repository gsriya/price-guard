"""python -m priceguard change.json [rates.json]"""
import json
import sys
from .checks import review


def main(argv):
    change = json.load(open(argv[1]))
    rates = json.load(open(argv[2])) if len(argv) > 2 else None
    r = review(change, rates)
    print(f"decision: {r['decision'].upper()}")
    for s, c, m in r["findings"]:
        print(f"  [{s}] {c}: {m}")
    return 1 if r["decision"] == "block" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
