"""Manual opt-in hardware check. No video storage or emergency transport."""
from dashboard import Dashboard,tk
from audit_isolation import isolated
from smoke_vigil import find
import time


if __name__=="__main__":
    root=tk.Tk()
    with isolated():
        app=Dashboard(root)
        app.settings()
        root.update()
        find(app.settings_window,"Camera & sound").invoke()
        w=app.wizard
        root.update()
        find(w,"Driver").invoke()
        end=time.monotonic()+12
        while time.monotonic()<end:
            root.update()
            if any(getattr(c,"photo",None) for c in w.winfo_children()):
                break
            time.sleep(.03)
        else:
            raise AssertionError("No preview")
        find(w,"Stop").invoke()
        assert not any(getattr(c,"photo",None) for c in w.winfo_children())
        find(w,"Use inputs").invoke()
        app.close()
        print("Camera preview and stop passed")
