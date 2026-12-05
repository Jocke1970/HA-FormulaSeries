"""Offline replay of a JSONL capture, optionally stop at a specific frame."""
import argparse
import importlib.util
import json
from pathlib import Path
spec=importlib.util.spec_from_file_location("engine",Path(__file__).parents[1]/"custom_components/formula_series/engine.py")
engine=importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("frames",type=Path)
    parser.add_argument("--limit",type=int,default=0)
    parser.add_argument("--history",action="store_true")
    args=parser.parse_args()
    state=engine.State()
    with args.frames.open() as f:
        for i,line in enumerate(f,1):
            if args.limit and i>args.limit:
                break
            state.apply(json.loads(line))
    result=state.view()
    if args.history:
        result["history"]=state.history
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
