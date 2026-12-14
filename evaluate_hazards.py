from hazards import Damage, ROOT, cv2
from vehicles import overlap

def evaluate():
    model = Damage()
    root = ROOT/"hazard-samples"/"Data"
    images = sorted((root/"images").rglob("*.jpg"))
    if len(images)!=40:
        raise SystemExit("Expected 40 images. Run fetch_hazard_samples.py")
    tp = fp = fn = negative = total = other = 0
    for image in images:
        labels = (root/"labels"/image.relative_to(root/"images")).with_suffix(".txt")
        frame = cv2.imread(str(image))
        h,w = frame.shape[:2]
        truth = []
        for line in labels.read_text().splitlines():
            if not line.strip():
                continue
            cls,x,y,a,b = map(float,line.split())
            assert cls==0 and a>0 and b>0
            truth.append(((x-a/2)*w,(y-b/2)*h,a*w,b*h))
        total += len(truth)
        negative += not truth
        for box,name,score in sorted(model(frame),key=lambda row:-row[2]):
            if name!="pothole":
                other += 1
                continue
            iou,index = max(((overlap(box,g),i) for i,g in enumerate(truth)),
                            default=(0,None))
            if iou>=.5:
                tp += 1
                truth.pop(index)
            else:
                fp += 1
        fn += len(truth)
    print(len(images),"images",negative,"negatives",total,"labels",tp,"TP",
          fp,"FP",fn,"FN",other,"unscored cracks")
    print("Precision",tp/max(1,tp+fp),"Recall",tp/max(1,total))

if __name__=="__main__":
    evaluate()

