"""Measured intrinsics and flat-road check. No assumed camera calibration."""
import tkinter as tk
from tkinter import ttk,messagebox
from lanes import Camera


def checked(values):
    width,height,fx,fy,cx,cy,mount,pitch,row,known = values
    if not (width.is_integer() and height.is_integer() and 0<row<height-3 and 2<=known<=45):
        raise ValueError("Check resolution, pixel row and reference distance (2 to 45 m).")
    cam = Camera(int(width),int(height),fx,fy,cx,cy,mount,pitch)
    z = cam.project((cx-5,row-10,10,10),width,height)
    if not z or abs(z-known)>.12*known:
        raise ValueError("Reference disagreement exceeds 12%. Check mounting, resolution and intrinsics.")
    return cam


def configure(app):
    source = app.road
    current = app.calibration if app.calibration and app.calibration[0]==source else None
    win = tk.Toplevel(app.root,bg="#181818")
    win.title("VIGIL AI | Camera and event settings")
    def note(text):
        tk.Label(win,text=text,bg="#181818",fg="#f5f5f5",justify="left",
                 font=("Segoe UI",10)).pack(anchor="w",padx=14,pady=4)
    def switch(text,initial):
        v = tk.BooleanVar(value=initial)
        tk.Checkbutton(win,text=text,variable=v,bg="#181818",fg="white",
                       selectcolor="#181818").pack(anchor="w",padx=10)
        return v
    lane = switch("Follow visible lane markings when reliable",app.use_lanes)
    enabled = switch("Use measured calibration for the selected road input",current is not None)
    note("1   Mount the camera rigidly on level ground. Use the original, undistorted image.\n"
         "     Get intrinsics from your camera calibration at this exact resolution.")
    fields = []
    def group(names):
        line = tk.Frame(win,bg="#181818")
        line.pack(anchor="w",padx=10)
        for name in names:
            col = tk.Frame(line,bg="#181818")
            col.pack(side="left",padx=4)
            tk.Label(col,text=name,bg="#181818",fg="white").pack(anchor="w")
            entry = tk.Entry(col,width=13)
            entry.pack()
            fields.append(entry)
    group(["Width px","Height px","fx px","fy px","cx px","cy px"])
    note("2   Measure lens height and downward pitch in degrees. Place a marker at a known\n"
         "     forward distance. Read its ground-contact pixel row from the top of the frame.")
    group(["Height m","Pitch deg","Row px","Distance m"])
    if current:
        for entry,v in zip(fields,current[1]):
            entry.insert(0,str(v))
    note("3   Apply to check your reference. Recheck after moving the camera.\n"
         "     Distance stays UNKNOWN without valid geometry and consistent tracks.")
    log = switch("Record alert events locally (including SOS)",app.emergency.config.get("record",True))
    video = switch("Keep latest encrypted live road clip on HIGH or hazard (session only)",app.incidents.enabled)
    note("Protected event history limit. Review or delete in SOS setup > Event history.")
    limit = ttk.Combobox(win,state="readonly",values=["50","200","500","1000"])
    limit.set(str(app.emergency.config.get("limit",200)))
    limit.pack(anchor="w",padx=14)
    def save():
        try:
            if app.road!=source:
                raise ValueError("Road source changed. Reopen Calibrate for the selected input.")
            calibration = None
            if enabled.get():
                values = [float(f.get()) for f in fields]
                calibration = (app.road,values,checked(values))
            if video.get() and (not log.get() or not app.emergency.vault):
                raise ValueError("Road clips require protected event logging.")
            if app.emergency.vault:
                data = app.emergency.config
                before = data.copy()
                data.update(record=log.get(),limit=int(limit.get()))
                data["events"] = data["events"][-data["limit"]:]
                try:
                    app.emergency.vault.save()
                except OSError:
                    data.clear()
                    data.update(before)
                    raise
            app.incidents.enabled = video.get()
            app.incidents.state = "Off"
            if not video.get():
                app.incidents.ring.clear()
            app.use_lanes = lane.get()
            app.calibration = calibration
            win.destroy()
        except (ValueError,OSError) as e:
            messagebox.showerror("Check settings",str(e),parent=win)
    tk.Button(win,text="Apply and check",command=save,bg="#f5f5f5",fg="#080808",padx=18,pady=6).pack(pady=10)
