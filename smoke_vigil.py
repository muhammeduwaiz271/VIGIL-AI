"""Dashboard GUI and offline simulation controls, isolated from personal data."""
from unittest.mock import patch,Mock
from audit_isolation import isolated
from dashboard import Dashboard,tk,ttk
from signals_audio import prepare_voice,VOICE


def find(win,text):
    def visit(widget):
        yield widget
        for c in widget.winfo_children():
            yield from visit(c)
    return next(w for w in visit(win) if isinstance(w,tk.Button) and w["text"]==text)


def verify():
    errors = []
    root = tk.Tk()
    root.report_callback_exception = lambda *args:errors.append(args)
    try:
        with isolated(),patch("socket.socket",side_effect=AssertionError("no network")):
            app = Dashboard(root)
            for size in ("980x600","1366x720","1520x860"):
                root.geometry(size)
                root.update()
                road = app.feeds["Road"][1]
                driver = app.feeds["Driver"][1]
                print(size,road.winfo_width(),driver.winfo_width(),driver.winfo_height())
                assert road.winfo_width()>driver.winfo_width()>120
                assert min(driver.winfo_height(),road.winfo_height())>80
                assert app.nav["Demo Mode"].winfo_ismapped()
            app.nav["Live Monitoring"].invoke()
            app.fullscreen()
            root.update()
            assert root.attributes("-fullscreen")
            app.fullscreen()
            app.nav["System Diagnostics"].invoke()
            root.update()
            app.panel_window.destroy()
            app.nav["Night Vision"].invoke()
            win = app.settings_window
            cs = [c for c in win.winfo_children() if isinstance(c,ttk.Combobox)]
            cs[1].set("0")
            find(win,"Apply settings").invoke()
            assert win.winfo_exists() and app.road=="1"
            cs[1].set("https://example.invalid/camera.mp4")
            find(win,"Apply settings").invoke()
            assert win.winfo_exists()
            win.destroy()
            app.nav["Driving Intelligence"].invoke()
            find(app.panel_window,"Highway").invoke()
            assert app.mode=="highway"
            app.emergency.live = True
            app.nav["Demo Mode"].invoke()
            assert not app.emergency.live
            with patch("dashboard.Session") as session:
                app.driver = "Off"
                find(app.panel_window,"Night   /   Highway").invoke()
                assert app.demo and app.active_road.endswith("nightbend.webm")
                app.session.stop.is_set.return_value=False
                app.session.latest = {}
                app.session.started_at = 0
                app.nav["Demo Mode"].invoke()
                find(app.panel_window,"Stationary").invoke()
                assert app.sim=="Stationary"
                find(app.panel_window,"Impact").invoke()
                assert app.emergency.response.deadline and app.emergency.response.simulated
                app.emergency.cancel()
                app.emergency.dispatch("sms")
                assert "SIMULATION" in app.emergency.response.status and not app.bridge
                app.stop()
                session.return_value.stop.set.assert_called()
            app.session = None
            root.update()
            assert not errors,errors
            app.close()
            print("Navigation, resizing, rejected configuration, simulation guard, start and stop passed")
    except BaseException:
        root.destroy()
        raise


if __name__=="__main__":
    verify()
    prepare_voice()
    print("Offline voice cache",sorted(VOICE))
