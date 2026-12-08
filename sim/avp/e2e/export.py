"""ONNX 내보내기(배포 형식 시연): torch와 onnxruntime 출력 일치 검사, CPU 추론 지연 측정, 모델 기록(json)."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch

from avp.e2e.rules import rules_of
from avp.e2e.train import load_model

OPSET = 18
INPUTS = ("img", "speed", "cmd")


def _example(rng: np.random.Generator):
    img = rng.random((1, 3, 64, 160), dtype=np.float32)
    speed = (rng.random((1, 1), dtype=np.float32) * 14.0).astype(np.float32)
    cmd = rng.integers(0, 4, size=(1,)).astype(np.int64)
    return img, speed, cmd


def _strip_debug_metadata(path: Path) -> None:
    """dynamo 내보내기가 노드마다 남기는 디버그 정보(스택 추적 = 소스 파일 절대 경로, fx 노드 이름 등)를 지운다.
    모델 파일은 저장소에 커밋하므로 계정 경로가 들어가면 안 된다. 계산 그래프·가중치는 그대로."""
    import onnx

    m = onnx.load(str(path))
    graphs = [m.graph, *(f for f in m.functions)]
    for g in graphs:
        for n in g.node:
            del n.metadata_props[:]
    del m.graph.metadata_props[:]
    del m.metadata_props[:]
    onnx.save(m, str(path))


def export_onnx(model_pt: Path, out: Path, *, version: str, latency_runs: int = 1000, check_runs: int = 32) -> dict:
    model_pt, out = Path(model_pt), Path(out)
    train_json = model_pt.parent / "train.json"
    if not train_json.exists():  # 없으면 규칙 판·학습 데이터 id를 알 수 없다 — 말없이 판 1로 적으면 다른 규칙으로 돈다
        raise ValueError(f"{train_json}이 없습니다 — model.pt는 학습 기록(train.json)과 같은 폴더에서 내보냅니다")
    train_info = json.loads(train_json.read_text("utf-8"))
    rules = rules_of(train_info)
    net = load_model(model_pt)
    rng = np.random.default_rng(0)
    img, speed, cmd = _example(rng)
    out.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(net, (torch.from_numpy(img), torch.from_numpy(speed), torch.from_numpy(cmd)), str(out),
                      input_names=list(INPUTS), output_names=["wp"], opset_version=OPSET, dynamo=True,
                      external_data=False, verbose=False)
    _strip_debug_metadata(out)
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    sess = ort.InferenceSession(str(out), opts, providers=["CPUExecutionProvider"])
    diff = 0.0
    for _ in range(check_runs):
        x = _example(rng)
        got = sess.run(["wp"], dict(zip(INPUTS, x)))[0]
        with torch.no_grad():
            want = net(*(torch.from_numpy(a) for a in x)).numpy()
        diff = max(diff, float(np.abs(got - want).max()))
    if diff >= 1e-4:
        raise RuntimeError(f"ONNX 출력이 torch와 다릅니다(최대 {diff:.2e})")
    feeds = dict(zip(INPUTS, _example(rng)))
    for _ in range(10):
        sess.run(["wp"], feeds)
    ms = []
    for _ in range(latency_runs):
        t0 = time.perf_counter()
        sess.run(["wp"], feeds)
        ms.append((time.perf_counter() - t0) * 1000)
    ms.sort()
    meta = {
        "name": "e2e", "version": version, "sha12": hashlib.sha256(out.read_bytes()).hexdigest()[:12],
        "train_data": train_info.get("train_data"), "rules": rules, "params": sum(p.numel() for p in net.parameters()),
        "opset": OPSET, "inputs": {"img": [1, 3, 64, 160], "speed": [1, 1], "cmd": [1]}, "output": {"wp": [1, 6, 2]},
        "latency_ms": {"p50": round(ms[len(ms) // 2], 3), "p95": round(ms[int(0.95 * (len(ms) - 1))], 3),
                       "runs": latency_runs, "threads": 1, "runtime": f"onnxruntime {ort.__version__} CPU"},
        "max_abs_diff": diff, "from": model_pt.parent.name,
    }
    out.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return meta
