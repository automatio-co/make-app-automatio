"""One text file per module with every section, ready to paste."""
import pathlib, json
A = pathlib.Path("app"); out = pathlib.Path("paste"); out.mkdir(exist_ok=True)
for old in out.glob("*.txt"): old.unlink()
def sec(p): return f"===== {p.stem} =====\n{p.read_text()}"
(out/"app.txt").write_text("\n".join(sec(p) for p in [A/"base.json", A/"connection/parameters.json", A/"connection/communication.json", A/"groups.json"]))
for d in sorted((A/"modules").iterdir()):
    order=["module","communication","static-parameters","mappable-parameters","epoch","interface","samples"]
    (out/f"{d.name}.txt").write_text("\n".join(sec(d/f"{n}.json") for n in order if (d/f"{n}.json").exists()))
