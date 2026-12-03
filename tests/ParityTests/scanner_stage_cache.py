"""Scanner-stage cache of the still renderer's Viewer stream: renders that reuse the linear print, the scanner image or
the unsharp blur of the previous request must be bit-identical to fresh renders.

Usage:
  python scanner_stage_cache.py <candidate SpektraStillRenderer.exe> [--reference <exe>] [--size 1500x1000]
                                [--models 3 4] [--tile 512] [--timing 3000x2000 5184x3456]

One candidate process (native Viewer stream) gets a FRAME per look, then REUSE requests that change one option at a
time: scanner glare, glare roughness and blur, MTF, unsharp radius and amount (the renderer may reuse stages), and in
between scanner levels, film, print and output options and a new source (it must not). Every result is compared by
SHA-256 with a fresh FRAME render of the same options in a reference process: by default the candidate with
SPEKTRAFILM_VULKAN_SCANNER_CACHE=0 (the renderer's previous buffer routing), or --reference, e.g. the installed
renderer. --paired instead sends the same FRAME/REUSE history to a second candidate process with the cache off: film
model 4 with colour adaptation has a pre-existing history dependence of up to 3e-6 between a warm and a fresh process
(installed renderer too), which this separates from the cache. The candidate logs its cache hits (SPEKTRAFILM_RENDER_TIMING_LOG=1); the test also checks that the expected
stages were reused, so it cannot pass with a cache that never hits. --tile repeats everything with tiled renders in
both processes (no cache there). --timing measures warm scanner edits with the cache on and off.
"""
import argparse
import hashlib
import os
import statistics
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "GrainMeanTests"))
from compare_renderers import BASE, Worker, read_exact, scene  # noqa: E402

LOOKS = {
    "glare, MTF, unsharp, production grain, colour adaptation": {
        "grain-model": "production", "color-adaptation": "true", "scanner-enabled": "true", "scanner-glare": "0.03",
        "scanner-mtf": "60", "scanner-unsharp-radius": "5", "scanner-unsharp-amount": "0.7"},
    "MTF and unsharp without glare, mean restore, print diffusion (buffer D)": {
        "grain-model": "production", "grain-mean-restore": "true", "print-diffusion-family": "black_pro_mist",
        "print-diffusion-strength": "0.5", "scanner-enabled": "true", "scanner-glare": "0", "scanner-mtf": "60",
        "scanner-unsharp-radius": "5", "scanner-unsharp-amount": "0.7"},
    "unsharp only, colour adaptation (early compression in model 4)": {
        "grain-model": "off", "color-adaptation": "true", "scanner-enabled": "true", "scanner-glare": "0",
        "scanner-mtf": "0", "scanner-unsharp-radius": "5", "scanner-unsharp-amount": "0.7"},
    "glare only, preview grain, halation": {
        "grain-model": "preview", "halation-amount": "2", "scanner-enabled": "true", "scanner-glare": "0.05",
        "scanner-mtf": "0", "scanner-unsharp-amount": "0"},
    "scan mode, MTF and unsharp, colour adaptation": {
        "mode": "scan", "grain-model": "production", "color-adaptation": "true", "scanner-enabled": "true",
        "scanner-mtf": "60", "scanner-unsharp-radius": "5", "scanner-unsharp-amount": "0.7"},
    "mean restore only (no scanner step), then scanner steps": {
        "grain-model": "production", "grain-mean-restore": "true", "scanner-enabled": "true", "scanner-glare": "0",
        "scanner-mtf": "0", "scanner-unsharp-amount": "0"},
}

# (option, value, expectation) where expectation names the deepest stage the candidate must reuse ("unsharp": only
# Finalize ran; "base": the unsharp blur and Finalize ran; "print": the scanner steps ran; None: nothing may be reused
# from the scanner cache; "any": no requirement). Reusing more than expected is allowed (e.g. glare in scan mode,
# where glare does not apply); the pixels decide.
CHANGES = [
    ("scanner-glare", "0.05", "print"),
    ("scanner-glare-roughness", "1.0", "print"),
    ("scanner-glare-blur", "2", "print"),
    ("scanner-mtf", "40", "print"),
    ("scanner-unsharp-radius", "8", "base"),
    ("scanner-unsharp-amount", "1.2", "any"),  # may switch the unsharp mask on (looks without it)
    ("scanner-unsharp-amount", "0.3", "unsharp"),
    ("scanner-unsharp-amount", "0", "any"),
    ("scanner-unsharp-amount", "0.9", "any"),
    ("scanner-unsharp-amount", "1.1", "unsharp"),
    ("scanner-white-level", "0.95", None),
    ("scanner-unsharp-amount", "1.5", "unsharp"),
    ("scanner-black-level", "0.02", None),
    ("scanner-mtf", "0", "print"),
    ("scanner-unsharp-amount", "0.8", "unsharp"),
    ("film-exposure", "0.3", None),
    ("scanner-unsharp-amount", "0.6", "unsharp"),
    ("print-exposure", "0.2", None),
    ("scanner-glare", "0", "print"),
    ("scanner-glare", "0.02", "print"),
    ("color-output-chroma-compression", "false", None),
    ("scanner-unsharp-radius", "3", "base"),
    ("output-color", "linear_rec709", None),
    ("scanner-mtf", "50", "print"),
    ("output-color", "srgb", None),
    ("scanner-unsharp-amount", "0.5", "unsharp"),
]
DEPTH = {"print": 1, "base": 2, "unsharp": 3}


def digest(pixels: np.ndarray) -> str:
    return hashlib.sha256(pixels.tobytes()).hexdigest()


class LoggingWorker:
    """Native Viewer stream with the render-timing log on stderr."""

    def __init__(self, exe: str, env_extra: dict):
        exe_path = Path(exe).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith("SPEKTRAFILM_")}
        env.update(env_extra)
        env["SPEKTRAFILM_RENDER_TIMING_LOG"] = "1"
        self.p = subprocess.Popen([str(exe_path), "--native-preview-stream"], cwd=exe_path.parent, env=env,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)

    def request(self, verb: str, opts: dict, shape, frame=None):
        header = verb + (f" {frame.shape[1]} {frame.shape[0]}" if frame is not None else "")
        self.p.stdin.write((header + " " + " ".join(f"--{k} {v}" for k, v in opts.items()) + "\n").encode("ascii"))
        if frame is not None:
            self.p.stdin.write(frame.astype("<f4").tobytes())
        self.p.stdin.flush()
        code, length = struct.unpack("<ii", read_exact(self.p.stdout, 8))
        data = read_exact(self.p.stdout, length)
        if code:
            raise RuntimeError(data.decode("utf-8", "replace"))
        while True:
            line = self.p.stderr.readline().decode("utf-8", "replace")
            if not line:
                raise RuntimeError("renderer closed its log")
            if line.startswith("render-timing "):
                break
        log = dict(item.split("=", 1) for item in line.split()[1:])
        return np.frombuffer(data, "<f4").reshape(shape[0], shape[1], 4), log

    def close(self):
        try:
            self.p.stdin.write(b"QUIT\n"); self.p.stdin.flush(); self.p.stdin.close(); self.p.wait(timeout=60)
        except Exception:
            self.p.kill()


def reused_depth(log: dict) -> int:
    if log["scannerUnsharpReused"] == "1":
        return 3
    if log["scannerBaseReused"] == "1":
        return 2
    return 1 if log["scannerPrintReused"] == "1" else 0


def run_identity(args, image, tiled: bool) -> tuple:
    env = {}
    if tiled:
        env = {"SPEKTRAFILM_VULKAN_TILE_MODE": "tiled", "SPEKTRAFILM_VULKAN_TILE_WIDTH": str(args.tile),
               "SPEKTRAFILM_VULKAN_TILE_HEIGHT": str(args.tile)}
    reference_env = dict(env)
    if not args.reference:
        reference_env["SPEKTRAFILM_VULKAN_SCANNER_CACHE"] = "0"
    warm = LoggingWorker(args.candidate, env)
    # --paired: the reference is a second Viewer stream of the candidate with the cache off that gets the very same
    # requests (FRAME/REUSE), so both processes share their history; otherwise fresh FRAME renders.
    paired = LoggingWorker(args.candidate, dict(env, SPEKTRAFILM_VULKAN_SCANNER_CACHE="0")) if args.paired else None
    cold = None if paired else Worker(args.reference or args.candidate, "--native-preview-stream", reference_env)
    checks = failures = hits = 0
    label = f"tiled {args.tile}" if tiled else "untiled"
    try:
        for model in args.models:
            for name, look in LOOKS.items():
                opts = {**BASE, **look, "film-model": model}
                warm.request("FRAME", opts, image.shape, image)
                if paired:
                    paired.request("FRAME", opts, image.shape, image)
                current = dict(opts)
                sources = [image]
                for i, (key, value, expected) in enumerate(CHANGES):
                    if current.get(key) == value and i != 12:
                        continue  # identical arguments: the stream answers without rendering
                    current = dict(current, **{key: value})
                    if i == 12:  # a new source in the middle: nothing of the old one may be reused
                        other = np.ascontiguousarray(sources[-1][::-1])
                        sources.append(other)
                        got, log = warm.request("FRAME", current, image.shape, other)
                        want = paired.request("FRAME", current, image.shape, other)[0] if paired else None
                        expected = None
                    else:
                        got, log = warm.request("REUSE", current, image.shape)
                        want = paired.request("REUSE", current, image.shape)[0] if paired else None
                    if want is None:
                        want = cold.render(sources[-1], current)
                    checks += 1
                    depth = reused_depth(log)
                    hits += depth > 0
                    problems = []
                    if digest(got) != digest(want):
                        problems.append(f"pixels differ (max {float(np.abs(got - want).max()):.3g})")
                    if tiled or expected is None:
                        if depth:
                            problems.append(f"reused depth {depth} where nothing may be reused")
                    elif expected != "any" and depth < DEPTH[expected]:
                        problems.append(f"reused depth {depth}, expected at least {DEPTH[expected]} ({expected})")
                    if problems:
                        failures += 1
                        print(f"FAIL [{label}] model {model} {name}: {key}={value}: " + "; ".join(problems), flush=True)
                print(f"[{label}] model {model} {name}: {len(CHANGES)} requests compared", flush=True)
    finally:
        warm.close()
        (paired or cold).close()
    return checks, failures, hits


def run_timing(candidate: str, size: str, rounds: int = 9) -> None:
    w, h = map(int, size.split("x"))
    image = scene(w, h)
    look = {**BASE, **LOOKS["glare, MTF, unsharp, production grain, colour adaptation"], "film-model": "4"}
    edits = [("unsharp amount", "scanner-unsharp-amount", lambda i: f"{0.5 + 0.05 * i:.2f}"),
             ("unsharp radius", "scanner-unsharp-radius", lambda i: f"{4 + 0.25 * i:.2f}"),
             ("MTF", "scanner-mtf", lambda i: f"{50 + i}"),
             ("glare", "scanner-glare", lambda i: f"{0.02 + 0.002 * i:.3f}"),
             ("print exposure (no scanner cache)", "print-exposure", lambda i: f"{0.01 * (i + 1):.2f}")]
    for cache in ("1", "0"):
        worker = LoggingWorker(candidate, {"SPEKTRAFILM_VULKAN_SCANNER_CACHE": cache})
        try:
            worker.request("FRAME", look, image.shape, image)
            for label, key, value in edits:
                gpu, total = [], []
                for i in range(rounds):
                    _, log = worker.request("REUSE", dict(look, **{key: value(i)}), image.shape)
                    gpu.append(float(log["gpuMs"]))
                    total.append(float(log["gpuMs"]) + float(log["setupMs"]) + float(log["outputCopyMs"]))
                    worker.request("REUSE", look, image.shape)  # back, so each edit starts from the same look
                print(f"{size} cache={'on ' if cache == '1' else 'off'} {label:34s} median GPU "
                      f"{statistics.median(gpu[1:]):7.1f} ms, renderer total {statistics.median(total[1:]):7.1f} ms "
                      f"(last hits: print {log['scannerPrintReused']} base {log['scannerBaseReused']} "
                      f"unsharp {log['scannerUnsharpReused']}; transient {int(log['transientBytes']) / 2**20:.0f} MiB)",
                      flush=True)
        finally:
            worker.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate")
    parser.add_argument("--reference", default="")
    parser.add_argument("--size", default="1500x1000")
    parser.add_argument("--models", nargs="+", default=["3", "4"])
    parser.add_argument("--tile", type=int, default=0)
    parser.add_argument("--timing", nargs="*", default=[])
    parser.add_argument("--skip-identity", action="store_true")
    parser.add_argument("--paired", action="store_true", help="reference: same request history, cache off")
    args = parser.parse_args()
    failures = 0
    if not args.skip_identity:
        w, h = map(int, args.size.split("x"))
        image = scene(w, h)
        for tiled in ([False, True] if args.tile else [False]):
            checks, failed, hits = run_identity(args, image, tiled)
            failures += failed
            print(f"{'tiled' if tiled else 'untiled'}: {checks - failed}/{checks} requests identical and as expected, "
                  f"{hits} reused scanner stages", flush=True)
    for size in args.timing:
        run_timing(args.candidate, size)
    print("PASS" if failures == 0 else f"FAIL ({failures})")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
