import os
import logging, sys
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
B = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
bf = Session(host="localhost")
bf.set_network("smoke")
for name in ("base", "m1_isis", "m2_filter", "m3_benign"):
    bf.init_snapshot(f"{B}/{name}", name=name, overwrite=True)
bf.set_snapshot("base")
st = bf.q.fileParseStatus().answer().frame()
print("parse status:", dict(zip(st["File_Name"], st["Status"])))
r = bf.q.routes(nodes="R3").answer().frame()
print("R3 routes (base):", sorted(f"{n} via {p}" for n, p in zip(r["Network"], r["Protocol"])))
w = bf.q.initIssues().answer().frame()
print("init issues:", len(w))
for m in ("m1_isis", "m2_filter", "m3_benign"):
    dr = bf.q.differentialReachability(pathConstraints={"startLocation": "R1"}).answer(
        snapshot=m, reference_snapshot="base").frame()
    rr = bf.q.routes().answer(snapshot=m, reference_snapshot="base").frame()
    print(f"{m}: differentialReachability rows={len(dr)}; route changes={len(rr)}")
    if len(rr):
        cols = [c for c in rr.columns if c in ("Node", "Network", "Status")]
        print("   ", rr[cols].head(6).to_dict("records"))
