"""Reproducible local Windows build. Never collect app data or discover media by glob."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys
import json
import importlib.metadata as metadata
from vehicles import ROOT

APP = """scenes.py theater.py preferences.py capture_link.py setup_panel.py boot.py launch_vigil.py identity.py vigil.ico dashboard.py desktop_core.py
android_sos.py guide.py gps_bridge.py nightguard.py night.py phone.html
signals_audio.py incidents.py lanes.py vehicles.py modes.py risk.py hazards.py
sos.py sos_ui.py compare_modes.py showcase.py verify_portable.py""".split()
DOCS = """RC_REPORT.md DEMO_RESULTS.md DEMO_GUIDE.md README.md USER_GUIDE.md TECHNICAL_ARCHITECTURE.md TEST_REPORT.md
PERFORMANCE_REPORT.md KNOWN_LIMITATIONS.md HARDWARE_REQUIREMENTS.md
THIRD_PARTY_LICENSES.md HACKATHON_DEMO_GUIDE.md CHANGELOG.md HARDWARE_TESTING.md
ASSET_LICENSES.md PHASE7.md SOS.md DESKTOP.md""".split()
FILES = {
    "bengaluru.webm":"98e3989dacc4f1d69924743851a0f2a023e8b49ff9db8f8d7c7f63a18fd7df2f",
    "kranjHD.webm":"9734f26460e213ca67ddd141f53e6bc82aa4c95dd69911e6f9cb5ae2c870bb6c",
    "nightHD.webm":"a9e0c882b233a81b26a7ea8059a1d39dc4bf26a2c15509c3be488492f3867b06",
    "kranj.webm":"b4c6d44689f95fb986ebaa25da02aa06a816fe2b2f2ccb0d2cfa69df8d863511",
    "nightbend.webm":"0bdaf266f5d21f12693ff4f3e8913bf8bd083f7441ee81c5641a9bc922f31a15",
}
STILLS = ["20260530_230110_jpg.rf.c333d711d6a5e63ca8077f47d35b50fe.jpg",
          "20260530_230139_jpg.rf.f76819b6dcef67cc8bf96bb9a20afafc.jpg",
          "20260530_230220_jpg.rf.b843cbe711a813e0cb3e0bbc5c3c7678.jpg"]
MODELS = {"vehicles.onnx":"427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7",
          "hazard.onnx":"6d081436432f93aafebeb990f053cd181131898b5655ee8bb44ad039e67e7061"}
OUT = ROOT/"release"/"VIGIL AI RC"
RUNTIME = OUT/"runtime"
SITE = RUNTIME/"Lib"/"site-packages"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def provision():
    private = Path(os.environ["LOCALAPPDATA"])/"VigilAI"/"Models"
    private.mkdir(parents=True,exist_ok=True)
    for name,digest in MODELS.items():
        target = private/name
        if sha(ROOT/name)!=digest:
            raise ValueError("Unrecognized source model")
        if not target.exists():
            with target.open("xb") as dest,(ROOT/name).open("rb") as source:
                shutil.copyfileobj(source,dest)
        if sha(target)!=digest:
            raise ValueError("Existing private model differs. No overwrite.")
    print("Verified two private models outside release")


def runtime():
    python = Path(sys.base_prefix)
    RUNTIME.mkdir()
    ignore = shutil.ignore_patterns("site-packages","__pycache__","*.pyc","test","tests","idlelib","ensurepip")
    for name in ("Lib","DLLs","tcl"):
        shutil.copytree(python/name,RUNTIME/name,ignore=ignore)
    for name in ("python.exe","pythonw.exe","python312.dll","python3.dll","vcruntime140.dll",
                 "vcruntime140_1.dll","LICENSE.txt"):
        shutil.copy2(python/name,RUNTIME/name)
    libs = {}
    for env in (ROOT/".venv"/"Lib"/"site-packages", ROOT/".dashboard"):
        for dist in metadata.distributions(path=[str(env)]):
            name = dist.metadata["Name"]
            license_id = dist.metadata.get("License-Expression") or dist.metadata.get("License","unknown").split("\n")[0][:150]
            libs[name] = [dist.version,license_id]
            for item in dist.files or []:
                p = Path(item)
                if p.is_absolute() or ".." in p.parts or any(x in p.parts for x in ("__pycache__","tests","test")):
                    continue
                if p.suffix.lower() in (".pyc",".pth",".onnx",".exe",".mp4",".webm",".pem",".key",".whl") or p.name=="direct_url.json":
                    continue
                if p.suffix==".tflite" and p.name not in ("face_detection_short_range.tflite","face_landmark.tflite"):
                    continue
                source = Path(dist.locate_file(item))
                if not source.resolve().is_relative_to(env.resolve()) or not source.is_file():
                    continue
                dest = SITE/p
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copy2(source,dest)
    (OUT/"dependency-notices.json").write_text(json.dumps(libs,indent=2),encoding="utf8")


def build():
    if OUT.exists():
        raise FileExistsError("Choose a fresh local release directory")
    app = OUT/"app"
    app.mkdir(parents=True)
    for name in APP:
        shutil.copy2(ROOT/name,app/name)
    for name in DOCS:
        shutil.copy2(ROOT/name,OUT/name)
    for name,digest in FILES.items():
        if sha(ROOT/name)!=digest:
            raise ValueError("Unrecognized demo footage")
        shutil.copy2(ROOT/name,app/name)
    folder = Path("night-potholes/images")
    (app/folder).mkdir(parents=True)
    hashes = ("e488da96056f37e3f3a558e4ca59b3e98144888b6295b07e1a1c18f9721d1973",
              "99f3766183d76f753a2de0a75a1d6c4909668bde7fdf6bfef982ef7e64783ba5",
              "bc5913a3eeabc7e7d16ebf26f2213a826efafe068d13c61fb4044583af5b94c2")
    for name,digest in zip(STILLS,hashes):
        if sha(ROOT/folder/name)!=digest:
            raise ValueError("Unexpected demonstration picture")
        shutil.copy2(ROOT/folder/name,app/folder/name)
    runtime()
    compiler = Path(os.environ["SystemRoot"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(compiler),"/nologo","/target:winexe","/reference:System.Windows.Forms.dll",
        "/win32icon:"+str(ROOT/"vigil.ico"),"/out:"+str(OUT/"VIGIL AI.exe"),str(ROOT/"Vigil.cs")],check=True)
    assert not any(OUT.rglob("*.onnx"))
    print("Built",OUT,sum(x.stat().st_size for x in OUT.rglob("*") if x.is_file())//1048576,"MiB")


if __name__=="__main__":
    if sys.argv[1:]==["--provision-private"]:
        provision()
    elif not sys.argv[1:]:
        build()
    else:
        raise SystemExit("Expected --provision-private or no options")
