"""VIGIL AI identity. Render native multi-resolution Windows icon from the same paths."""
from pathlib import Path
import tkinter as tk

ROOT = Path(__file__).resolve().parent
PATHS = [
    ((5,16),(25,16),(50,60),(40,78)),
    ((76,16),(96,16),(56,87),(36,87)),
    ((42,16),(62,16),(52,34))
]


def mark(parent,size,bg="#080808"):
    art = tk.Canvas(parent,width=size,height=size,bg=bg,highlightthickness=0)
    for path,color in zip(PATHS,("#F5F5F5","#F5F5F5","#FFB547")):
        art.create_polygon([(x*size/100,y*size/100) for x,y in path],fill=color)
    return art


def standby(canvas,name,w,h):
    """Neutral pre-capture symbols. No implied camera or sensor state."""
    x,y = w//2,h//2-20
    ink = "#727272"
    if h>=115:
        if name=="Road":
            for sign in (-1,1):
                canvas.create_line(x+sign*10,y-17,x+sign*29,y+16,fill=ink,width=2)
            canvas.create_line(x,y-15,x,y+16,dash=(5,6),fill="#FFB547",width=2)
        else:
            canvas.create_oval(x-9,y-18,x+9,y,outline=ink,width=2)
            canvas.create_arc(x-18,y+5,x+18,y+30,start=0,extent=180,style="arc",outline=ink,width=2)
    canvas.create_text(x,h//2+(16 if h>=115 else 0),text="Forward road" if name=="Road" else "Driver preview",
                       fill="#b3b3b3",font=("Segoe UI",12))


def icon(root):
    path = ROOT/"vigil.ico"
    if path.exists():
        root.iconbitmap(default=str(path))


if __name__=="__main__":
    from PIL import Image,ImageDraw
    img = Image.new("RGBA",(1000,1000))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((0,0,999,999),200,fill="#101010")
    for path,color in zip(PATHS,("#F5F5F5","#F5F5F5","#FFB547")):
        draw.polygon([(100+x*8,100+y*8) for x,y in path],fill=color)
    img.save(ROOT/"vigil.ico",sizes=[(i,i) for i in (16,24,32,48,64,128,256)])
