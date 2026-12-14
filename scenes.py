"""Demonstration scenarios. Generated inputs never impersonate camera detections."""
import cv2
import numpy as np
from desktop_core import Road,Corridor,ROOT
from risk import Risk,Alarm
from night import Lighting,LightConfig
from hazards import Warnings,Context
from vehicles import Tracker

DRIVER="Driver safety"
RISK="Collision prevention"
SURFACE="Road hazards"
DARK="Nighttime intelligence"
SOS="Emergency response"
ALL="Complete system"
# Title, category, teaching caption
SCENES={
 "intro":("See beyond. React sooner.",ALL,"Perceive. Predict. Protect. Recorded roads use live inference. Amber simulation labels identify generated inputs."),
 "driver":("Driver check",DRIVER,"Live webcam. Face forward in even light. Missing eye landmarks mean unavailable, never confirmed drowsiness."),
 "city":("Bengaluru · city drive",ALL,"C V Raman Road, India. Watch live tracking on recorded video. GPS and speed are unavailable."),
 "kranj":("Kranj · urban traffic",ALL,"Recorded in Kranj. Boxes and IDs come from the local detector. A path estimate may fail."),
 "highway":("Highway cruise",ALL,"A generated lead vehicle holds its projected size. Watch for unintended warnings."),
 "approach":("Closing fast",RISK,"A slower vehicle grows in view. The estimator tests expansion over time."),
 "brake":("Sudden braking",RISK,"The lead vehicle changes from steady size to rapid expansion."),
 "parked":("Stationary obstacle",RISK,"Approach a stopped car. Apparent growth alone cannot establish absolute speed."),
 "merge":("Cut-in",RISK,"An adjacent vehicle crosses the perspective corridor."),
 "miss":("Near miss",RISK,"A closing car moves out of the path. Observe the risk gate."),
 "bike":("Motorcycle merge",RISK,"A narrow target enters the path. Short tracks may be unreliable."),
 "person":("Unexpected crossing",RISK,"A generated pedestrian enters the path. The risk calculation uses supplied geometry."),
 "hole":("In-path pothole",SURFACE,"A generated pothole reaches the path gate. Confirmation requires repeated observations."),
 "many":("Broken pavement",SURFACE,"Several generated hazards test warning cooldown."),
 "crack":("Road cracks",SURFACE,"Surface geometry illustrates path filtering. This is a policy test."),
 "outside":("Roadside damage",SURFACE,"An outside-path hazard should stay quiet."),
 "photos":("Night road damage",SURFACE,"Three licensed Bengkulu photographs. Actual model candidates can be wrong. General recall remains low."),
 "night":("Dark highway",DARK,"Recorded roadside view. Check the actual boxes. Collision estimates are not meaningful from this fixed viewpoint."),
 "dim":("Poorly lit vehicle",DARK,"Compare bounded brightness correction on a dim simulated vehicle."),
 "walk":("Low-light crossing",DARK,"A simulated crossing tests visibility and path gating separately."),
 "glare":("Headlight glare",DARK,"Glare destroys detail. Compare the processed view without assuming recovered information."),
 "compare":("Before and after",DARK,"Recorded highway. Compare raw luminance with the input used for inference."),
 "signal":("Traffic signal",ALL,"Steady stopped vehicles provide a negative control."),
 "side":("Adjacent lane",ALL,"A passing car stays outside the expected path."),
 "queue":("Congestion",ALL,"Multiple slow changes should not trigger urgent alerts."),
 "impact":("Suspected crash",SOS,"Generated approach, then simulated motion samples and GPS. Countdown uses real seconds. No network or phone."),
 "summary":("Incident review",ALL,"Review the run. Missing detections and UNKNOWN are limitations. No emergency requests were transmitted.")}
GUIDE="intro driver city highway approach person photos compare impact summary".split()
FILES={"city":"bengaluru.webm","kranj":"kranjHD.webm","night":"nightHD.webm","compare":"nightHD.webm"}
def duration(k):
    return 15 if k=="impact" else 20

def kind(k):
    return "RECORDED · CV" if k in FILES else "LIVE CAMERA" if k=="driver" else "PHOTOS · CV" if k=="photos" else "SIMULATED" if k not in ("intro","summary") else "GUIDE"

def drawing(k,t):
    f=np.zeros((540,960,3),np.uint8)
    f[:]=(96,78,63)
    f[243:]=(51,52,51)
    cv2.fillConvexPoly(f,np.int32([(398,243),(562,243),(970,540),(-10,540)]),(40,40,40))
    for sign in (-1,1):
        cv2.line(f,(480+sign*50,253),(480+sign*335,540),(186,185,175),4)
    a=min(1,max(0,(t-3)/6))
    if k=="impact":
        # Perspective roadside furniture, advancing lane markings and a braking lead.
        for side in (-1,1):
            for j in range(9):
                z=1/(1+((j-t*2.3)%9))
                u,v=int(480+side*410*z),int(243+300*z)
                cv2.line(f,(u,v),(u,v-int(106*z)),(155,157,151),max(1,int(6*z)))
                cv2.line(f,(int(480+side*167*z),v),(int(480+side*192*z),v+int(45*z)),(218,221,224),max(1,int(9*z)))
        a=min(1,max(0,(t-2)/6))
    size=1/(1-.77*a)
    x=480
    if k in ("merge","bike"): x=780-int(300*a)
    if k=="miss": x+=int(390*max(0,a-.42)*1.7)
    if k=="side": x,size=810,1
    if k in ("highway","signal","queue","hole","many","crack","outside","dim","glare"): size=1
    if k=="queue": size+=.025*np.sin(t)
    if k=="brake": size=1/max(.26,1-.19*max(0,t-5))
    objects=[]
    for cx in ([x,220,735] if k in ("signal","queue") else [x]):
        w=int(78*size)
        h=int(48*size)
        name="car"
        if k in ("person","walk","bike"):
            name="motorcycle" if k=="bike" else "pedestrian"
            if name=="pedestrian": cx=735-int(390*a)
            w,h=int(28*size),int(62*size)
        y=262+int(13*size)
        box=[cx-w//2,y,w,h]
        objects.append((box,name,.95))
        if name=="car":
            cv2.rectangle(f,(box[0],y),(cx+w//2,y+h),(114,104,90),-1)
            cv2.rectangle(f,(cx-w//3,y+3),(cx+w//3,y+h//2),(35,33,30),-1)
            for s in (-1,1):
                cv2.circle(f,(cx+s*w//3,y+3*h//4),max(4,w//13),(30,30,245 if k!="brake" or t>5 else 90),-1)
            if k=="impact":
                brake=(22,32,255) if t>=2 else (30,32,97)
                for side in (-1,1):
                    u=cx+side*w//3
                    cv2.rectangle(f,(u-w//9,y+h*3//5),(u+w//9,y+h*4//5),brake,-1)
                    cv2.rectangle(f,(u-w//12,y+h),(u+w//12,y+h+h//10),(20,20,20),-1)
                cv2.rectangle(f,(cx-w//8,y+h*2//3),(cx+w//8,y+h*4//5),(214,211,192),-1)
                cv2.rectangle(f,(cx-w//10,y+h//3),(cx+w//10,y+h//3+max(2,h//24)),brake,-1)
                cv2.putText(f,"SIMULATION   /   "+("LEAD VEHICLE BRAKING" if t>=2 else "FOLLOWING"),(30,52),0,.75,(235,240,252),2,cv2.LINE_AA)
        else:
            cv2.circle(f,(cx,y+h//7),h//8,(200,193,176),-1)
            for s in (-1,1):
                cv2.line(f,(cx,y+h//4),(cx+s*w//3,y+h),(200,193,176),max(5,w//5))
            if name=="motorcycle":
                cv2.circle(f,(cx,y+h-10),w//2,(10,10,10),-1)
    hazards=[]
    if k in ("hole","many","crack","outside"):
        for cx in ([440,540,710] if k=="many" else [860 if k=="outside" else 480]):
            cy=int(330+150*a)
            hazards.append(([cx-40,cy-12,80,24],"transverse crack" if k=="crack" else "pothole",.9))
            if k=="crack": cv2.line(f,(cx-40,cy),(cx+40,cy+6),(0,0,0),5)
            else: cv2.ellipse(f,(cx,cy),(40,12),0,0,360,(8,8,8),-1)
    if k in ("walk","dim","glare"):
        f=cv2.convertScaleAbs(f,alpha=.39)
        if k=="glare":
            for r in range(100,0,-4):
                c=min(255,320-r*3)
                cv2.circle(f,(685,300),r,(c,c,c),-1)
    return f,objects,hazards


class Reader:
    def __init__(self):
        self.cap=self.road=None
        self.token=None

    def close(self):
        if self.cap is not None:
            self.cap.release()
            self.cap=None

    def reset(self,k,token):
        self.close()
        self.light=Lighting()
        self.risk=Risk("highway",True)
        self.tracker=Tracker()
        self.alarm=Alarm()
        self.warn=Warnings()
        self.last=-1
        if self.road:
            self.road.reset_tracking()
        if k in FILES:
            path=ROOT/FILES[k]
            if not path.is_file():
                raise ValueError("Missing demo clip")
            self.cap=cv2.VideoCapture(str(path))
            if not self.cap.isOpened():
                raise ValueError("Unreadable demo clip")
        self.token=token

    def push(self,name):
        self.sounds.append(name)

    def read(self,k,t,token):
        if token!=self.token:
            self.reset(k,token)
        self.sounds=[]
        if k in FILES or k=="photos":
            if k=="photos":
                photos=sorted((ROOT/"night-potholes/images").glob("*.jpg"))
                n=min(2,int(t//7))
                f=cv2.imread(str(photos[n]))
                if f is None: raise ValueError("Missing still")
                if self.last!=n:
                    self.light=Lighting()
                    if self.road:self.road.reset_tracking()
                self.last=n
                f=cv2.resize(f,(800,int(800*f.shape[0]/f.shape[1])))
            else:
                pos=int(t*self.cap.get(5))
                if pos==self.last:return None
                if pos<self.last or pos-self.last>24:
                    self.cap.set(1,pos)
                else:
                    for _ in range(pos-self.last-1):self.cap.grab()
                ok,f=self.cap.read()
                if not ok:raise ValueError("Cannot decode video")
                self.last=pos
            original=f.copy()
            view=self.light.apply(f,LightConfig())
            if self.light.bad:return original,view,"Insufficient visibility • UNKNOWN",[],0
            if not self.road:self.road=Road()
            if k=="photos":
                hits=self.road.infer("damage",view)
                from desktop_core import annotate
                for b,l,p in hits:annotate(view,b,f"{l} {p:.0%}",(30,190,255))
                status=f"{len(hits)} surface candidates" if self.road.damage else "Surface model unavailable"
                return original,view,status,[],len(hits)
            if k in ("night","compare"):
                # Fixed roadside camera: keep detector and ID association, no ego geometry.
                from desktop_core import annotate
                tracks=self.road.tracker.update(self.road.infer("detector",view))
                for i,b,name,p in tracks:
                    annotate(view,b,f"#{i} {name} {p:.0%}",(225,225,150))
                status=f"{len(tracks)} tracked   •   TTC UNKNOWN   •   Fixed camera / path alerts disabled"
                if not self.road.detector:status="Vehicle model unavailable"
                return original,view,status,[],len(tracks)
            row=self.road.step(view,pos/self.cap.get(5),"city",Corridor(),self)
            status=f"{row['objects']} tracked   •   {row['level']}   •   {row['reason']}   •   {row['info']}"
            return original,view,status,self.sounds,row["objects"]
        f,objs,holes=drawing(k,t)
        view=self.light.apply(f.copy(),LightConfig())
        tracks=self.tracker.update(objs)
        states=self.risk.update(t,tracks,960,540,True)
        level,ttc=next(iter(states.values()))
        if self.alarm.due(level,t,"highway"):
            self.push("person" if objs[0][1]=="pedestrian" else "rapid" if level=="MODERATE" else level)
        hazard=self.warn.update(Context(t),[(i,*h) for i,h in enumerate(holes)],960,540)
        if hazard:self.push("surface")
        Corridor().draw(view,"highway")
        status=f"Generated geometry   •   {level}"+(f"   •   TTC ~{ttc:.1f} s" if ttc else "")
        return f,view,status,self.sounds,0
