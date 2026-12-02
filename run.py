"""Launch a disposable, credential-free Linux process before SDK imports."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import zipfile
import shutil
import hashlib

ROOT = Path(__file__).resolve().parent


def worker():
    from guard import install, canaries
    install()
    canaries()
    for path, expected in (
        (ROOT / ".pinned.zip", "e200df4dc6982b88a6e25015be9c4e11adc768b4e279affaf451cca3b5cee063"),
        (ROOT / ".deps" / "typing_extensions.py",
         "433d11d170d3a24d2eb065ebc1bfe848cea7e3d7ce68567ab52bea2d4c2f7ed8"),
    ):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError("source provenance mismatch")
    source = Path(os.environ["HOME"]) / "pinned"
    with zipfile.ZipFile(ROOT / ".pinned.zip") as archive:
        archive.extractall(source)
    shutil.copyfile(ROOT / ".deps" / "typing_extensions.py",
                    source / "typing_extensions.py")
    sys.path[:0] = [str(source)] + [
        str(source / package / "src") for package in
        ("opentelemetry-api", "opentelemetry-sdk",
         "opentelemetry-semantic-conventions")]
    target = sys.argv[2]
    sys.argv = [target] + sys.argv[3:]
    runpy.run_path(str(ROOT / target), run_name="__main__")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker()
    else:
        with tempfile.TemporaryDirectory(prefix="otel-budget-") as home:
            env = {"HOME": home, "TMPDIR": home, "TEMP": home, "TMP": home,
                   "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
                   "OTEL_PYTHON_SDK_INTERNAL_METRICS_ENABLED": "false",
                   "OTEL_METRICS_EXEMPLAR_FILTER": "always_off"}
            command = [sys.executable, "-S", "-B", str(ROOT / "run.py"),
                       "--worker"] + sys.argv[1:]
            raise SystemExit(subprocess.run(command, env=env, cwd=ROOT,
                                             timeout=90).returncode)
