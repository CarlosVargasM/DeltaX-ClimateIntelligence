"""Export the existing illustrative matrix through the repository's RiskMatrix engine."""
import json
from pathlib import Path
from risk_matrix import RiskMatrix

ROOT = Path(__file__).resolve().parent

def build(config):
    engine = RiskMatrix(config["levels"])
    return {"version": config["version"], "kind": config["kind"],
            "levels": [[engine.classify(p, i) for i in range(1, len(config["levels"][0])+1)]
                       for p in range(1, len(config["levels"])+1)]}

if __name__ == "__main__":
    config = json.loads((ROOT / "risk-config.json").read_text(encoding="utf-8"))
    (ROOT / "risk-grid.json").write_text(json.dumps(build(config), ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
