# Names that must stay: the file names it runs and the order. Names that can change: the local names.
import subprocess, sys, os

D = os.path.dirname(os.path.abspath(__file__))
for f in ["load.py", "features.py", "model.py", "sim.py", "cluster.py", "stats.py", "tune.py", "checks.py", "run_queries.py", "eda.py", "schema_diagram.py", "bench.py"]:
    print("running", f, flush=True)
    subprocess.run([sys.executable, os.path.join(D, f)], check=True)
