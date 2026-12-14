"""Squeeze the Hob's torso skin motion into a few blend shapes (used by godot_bake_hob.js).

In:  pca.json {n, clips:[{name, file, NF, s0, s1}]}; each file is NF frames x n float32: how far each torso vertex is pushed
     out along its own direction from the body's centre line (the preview's heartbeat, swellings and swallowed bulge).
Out: basis.f32 (K x n float32) and pca_out.json {K, explained, weights:{clip: [[w0..wK-1] per kept frame]}}.
Each basis row is scaled so its weights stay within -1..1.
"""
import json, os, sys
import numpy as np

cfg = json.load(open(sys.argv[1]))
out_dir = sys.argv[2]
n = int(cfg["n"])
mats = {}
for c in cfg["clips"]:
    a = np.fromfile(c["file"], dtype=np.float32).reshape(c["NF"], n)
    mats[c["name"]] = a[c["s0"]:c["s1"] + 1]
X = np.concatenate(list(mats.values()), axis=0).astype(np.float64)
_, sv, vt = np.linalg.svd(X, full_matrices=False)
energy = np.cumsum(sv ** 2) / np.sum(sv ** 2)
K = int(min(20, max(4, np.searchsorted(energy, 0.995) + 1)))
basis = vt[:K]                                   # K x n, orthonormal rows
weights = {k: m.astype(np.float64) @ basis.T for k, m in mats.items()}
peak = np.max(np.abs(np.concatenate(list(weights.values()), axis=0)), axis=0) + 1e-9
basis = basis * peak[:, None]
weights = {k: (w / peak) for k, w in weights.items()}
basis.astype(np.float32).tofile(os.path.join(out_dir, "basis.f32"))
err = np.sqrt(np.mean((np.concatenate([weights[k] @ basis for k in mats]) - X) ** 2))
json.dump({"K": K, "explained": round(float(energy[K - 1]), 4), "rms_err_m": round(float(err), 5),
           "weights": {k: np.round(w, 4).tolist() for k, w in weights.items()}},
          open(os.path.join(out_dir, "pca_out.json"), "w"))
print("skin PCA: %d frames, %d verts -> %d shapes, %.2f%% of the motion, rms error %.2f mm"
      % (X.shape[0], n, K, 100 * energy[K - 1], 1000 * err))
