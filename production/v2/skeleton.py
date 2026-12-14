from pxr import Usd, UsdSkel, UsdGeom
import numpy as np, json

sk = "nvidia/motionbricks/assets/human/soma_base_skel_minimal_no_root.usd"
st = Usd.Stage.Open(sk)
print("stage space", UsdGeom.GetStageUpAxis(st), UsdGeom.GetStageMetersPerUnit(st))
names = json.load(open("nvidia/motionbricks/assets/onnx/soma/soma_n1.json"))["joint_names"]
for prim in st.Traverse():
    if not prim.IsA(UsdSkel.Skeleton):
        continue
    s = UsdSkel.Skeleton(prim)
    H = [j.split("/")[-1] for j in s.GetJointsAttr().Get()]
    T = np.array(s.GetRestTransformsAttr().Get()).transpose(0, 2, 1)
    P = list(UsdSkel.Topology(s.GetJointsAttr().Get()).GetParentIndices())
    G = T.copy()
    for i, p in enumerate(P):
        if p >= 0:
            G[i] = G[p] @ T[i]
    print("joint count", len(H), H[:12])
    ids = [H.index(n) for n in names]
    for i in ids:
        print(
            i,
            H[i],
            H[P[i]],
            G[i, :3, 3].round(4),
            T[i, :3, 3].round(4),
            np.max(np.abs(G[i, :3, :3] - np.eye(3))).round(4),
        )
    np.savez(
        "bind.npz",
        positions=G[ids, :3, 3],
        rotations=G[ids, :3, :3],
        positions_local=T[ids, :3, 3],
        parents=[ids.index(P[i]) if P[i] in ids else -1 for i in ids],
        names=names,
    )
