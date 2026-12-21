import logging, sys, time, shutil, os
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
B = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
bf = Session(host="localhost"); bf.set_network("speed")
bf.init_snapshot(f"{B}/base", name="base", overwrite=True)
bf.q.routes().answer(snapshot="base")
t0 = time.time(); N = 10
for i in range(N):
    d = f"{B}/speed_{i}"
    shutil.rmtree(d, ignore_errors=True); shutil.copytree(f"{B}/m1_isis" if i % 2 else f"{B}/m3_benign", d)
    bf.init_snapshot(d, name=f"s{i}", overwrite=True)
    rr = bf.q.routes().answer(snapshot=f"s{i}", reference_snapshot="base").frame()
    dr = bf.q.differentialReachability(pathConstraints={"startLocation": "R1"}).answer(snapshot=f"s{i}", reference_snapshot="base").frame()
    bf.delete_snapshot(f"s{i}"); shutil.rmtree(d)
dt = (time.time() - t0) / N
print(f"per labelled change (init + route diff + reachability diff): {dt:.2f} s  ->  ~{3600/dt:,.0f} changes/hour")
