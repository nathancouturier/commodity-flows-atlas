import sys; sys.path.insert(0,"/tmp/claude-0/s/650470632771/scratchpad/work")
import lib, runpy, io, contextlib, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): t = runpy.run_path(lib.W+"/declared.py")["t"]
x = t[(t["y"]==2024)&(t["group"]=="phosphate-rock")&(t["flow"]=="X")].sort_values("atlas",ascending=False)
print(x[["rep","atlas","after","kt"]].head(8).round(1).to_string(index=False))
for c in ("MAR","JOR"):
    y = t[(t["group"]=="phosphate-rock")&(t["flow"]=="X")&(t["rep"]==c)&(t["y"]>=2016)].sort_values("y"); print(c); print(y[["y","atlas","after","kt"]].round(1).to_string(index=False))
q = pd.read_pickle(lib.W+"/final.pkl").xs(2024).reset_index(); print(q[(q["group"]=="phosphate-rock")&(q["o"]=="MAR")][["d","held","s","b","out","kept"]].sort_values("out",ascending=False).round(1).to_string(index=False))
