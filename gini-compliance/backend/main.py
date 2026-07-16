"""CLI : python main.py --inventory data/final_match_1000.xlsx"""
import argparse, json
from app.pipeline import run

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--inventory", default="data/final_match_1000.xlsx")
    p.add_argument("--outputs", default="outputs")
    args = p.parse_args()
    result = run(args.inventory, args.outputs)
    print(json.dumps(result["kpi"], indent=2, ensure_ascii=False))
    print(f"\nExports : {args.outputs}/diagnostics.csv, {args.outputs}/action_plan.csv")
