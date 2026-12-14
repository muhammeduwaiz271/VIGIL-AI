"""Serialized local PCM warnings."""
import io
import threading
import time
import wave
import winsound
from functools import lru_cache
import numpy as np

emergency_audio = threading.Event()
sound_lock = threading.Lock()
PATTERNS = {
    "HIGH": (1380,920,1380,920),
    "person": (800,1600,800,1600),
    "sleep": (640,810,1040,1310),
    "rapid": (1450,1100,1450),
    "attention": (1000,730),
    "surface": (550,810,1110),
    "failure": (450,450),
}
ESSENTIAL = {"HIGH","person","sleep","rapid"}
WORDS = {"HIGH":"Collision risk","person":"Pedestrian","sleep":"Stay alert",
         "rapid":"Closing fast","attention":"Eyes ahead","surface":"Road hazard",
         "failure":"Check sensors"}
VOICE = {}


def prepare_voice(phrases=None):
    """Use installed Windows voice for fixed phrases only. Keep PCM in memory."""
    import base64
    import os
    import subprocess
    from pathlib import Path
    words = WORDS if phrases is None else phrases
    if not all(s.replace(" ","").isalpha() for s in words.values()):
        return
    shell = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    script = """
    $ErrorActionPreference='Stop'
    Add-Type -AssemblyName System.Speech
    $s=New-Object System.Speech.Synthesis.SpeechSynthesizer
    $s.Rate=4
    foreach ($word in @('PHRASES')) {
      $m=New-Object System.IO.MemoryStream
      $s.SetOutputToWaveStream($m)
      $s.Speak($word)
      $s.SetOutputToNull()
      [Convert]::ToBase64String($m.ToArray())
    }""".replace("PHRASES","','".join(words.values()))
    try:
        data = subprocess.check_output([str(shell),"-NoProfile","-NonInteractive","-Command",script],
            creationflags=subprocess.CREATE_NO_WINDOW,timeout=15,stderr=subprocess.DEVNULL)
        for name,line in zip(words,data.splitlines()):
            with wave.open(io.BytesIO(base64.b64decode(line))) as wav:
                if wav.getsampwidth()==2 and wav.getnchannels()==1 and wav.getnframes()<1.65*wav.getframerate():
                    VOICE[name] = wav.getframerate(),np.frombuffer(wav.readframes(wav.getnframes()),"<i2")
    except (OSError,subprocess.SubprocessError,ValueError,wave.Error,EOFError):
        return


@lru_cache(maxsize=56)
def pcm(name,volume,spoken):
    if spoken and name in VOICE:
        rate,signal = VOICE[name]
    else:
        rate = 22050
        t = np.arange(2646)/rate
        env = np.clip(np.minimum(t,.09-t)*160,0,1)
        signal = np.concatenate([np.sin(2*np.pi*f*t)*env*23500 for f in ((1480,610,1480,610) if name=="SOS" else PATTERNS[name])])
    out = io.BytesIO()
    with wave.open(out,"wb") as w:
        w.setparams((1,2,rate,0,"NONE","NONE"))
        w.writeframes(np.clip(signal*(volume/100),-30000,30000).astype("<i2").tobytes())
    return out.getvalue()


class Audio:
    volume = 80
    voice = False
    silent = False
    failed = False

    def __init__(self,stop,mute):
        self.stop,self.mute = stop,mute
        self.lock = threading.Lock()
        self.pending = {}
        self.until = {}
        threading.Thread(target=self.run,daemon=True).start()

    def allowed(self,name):
        return not self.silent and not emergency_audio.is_set() and (not self.mute or name in ESSENTIAL)

    def push(self,name):
        name = name if name in PATTERNS else "surface"
        now = time.monotonic()
        with self.lock:
            if self.allowed(name) and now>=self.until.get(name,0):
                self.pending[name] = now

    def run(self):
        while not self.stop.wait(.03):
            with self.lock:
                name = next((k for k in PATTERNS if k in self.pending),None)
                if not name:
                    continue
                age = time.monotonic()-self.pending.pop(name)
                if age>1.2 or not self.allowed(name):
                    continue
                self.until[name] = time.monotonic()+(1.45 if name in ESSENTIAL else 5)
            with sound_lock:
                if self.stop.is_set() or not self.allowed(name):
                    continue
                volume = max(self.volume,65 if name in ESSENTIAL else 0)
                try:
                    winsound.PlaySound(pcm(name,volume,self.voice and name in VOICE),winsound.SND_MEMORY)
                    self.failed = False
                except RuntimeError:
                    self.failed = True
                    try:
                        winsound.Beep(PATTERNS[name][0],220)
                    except RuntimeError:
                        pass
            self.stop.wait(.09)
