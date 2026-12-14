> **Current Windows RC** · [Verification, changes and limitations](RC_REPORT.md) · [Guided demo](DEMO_GUIDE.md). Earlier build results remain historical.

# VIGIL AI asset and license audit

Reviewed 14 December 2026. Scope includes local inference weights, clips, evaluation subsets and known derivatives. This inventory records upstream statements and unresolved permissions. **Distribution clearance remains open.** Keep these files out of Git and any release. Public download access alone gives no assurance about reuse. Confirm rights for the intended demo, retention, redistribution and commercial use separately. Where permission is unclear, substitute owned or explicitly authorized material before exhibition.

## Inference

| Input | Evidence and decision |
|---|---|
| vehicles.onnx | YOLOX Tiny from the [0.1.1rc0 release](https://github.com/Megvii-BaseDetection/YOLOX/releases/tag/0.1.1rc0). The [tagged repository license](https://github.com/Megvii-BaseDetection/YOLOX/blob/0.1.1rc0/LICENSE) is Apache-2.0. Preserve license, applicable notices and changes. Verify scope for the released tensors separately. COCO labels are used. No COCO training images were found. Check [COCO terms](https://cocodataset.org/#termsofuse) for image rights. |
| hazard.onnx | [daros10 Quito mobile model](https://huggingface.co/daros10/road-damage-yolov8s-quito-mobile/tree/859d0430db758ff68c49c2909cab9dce39a75562), AGPL-3.0, with inherited [SreekarAditya RDD2022 benchmark](https://huggingface.co/SreekarAditya/yolo-rdd2022-benchmark) attribution under CC BY 4.0 per model card. Preserve both credits. Review [AGPL corresponding source and network terms](https://www.gnu.org/licenses/agpl-3.0.html), application integration and [CC BY conditions](https://creativecommons.org/licenses/by/4.0/) before sharing. Training datasets were not supplied. No additional speed-breaker or debris weights. |
| FaceMesh | MediaPipe 0.10.21 installed package and [repository license](https://github.com/google-ai-edge/mediapipe/blob/v0.10.21/LICENSE) indicate Apache-2.0. Runtime uses short-range face detection and standard face landmarks. The wheel also ships unused sparse full-range, attention, hand, palm, iris, pose and selfie models. Verify separate model terms and notices before bundling the wheel. |

## Playback and evaluation

| Local asset | Source and rights finding |
|---|---|
| highway.mp4 and traffic-demo.mp4 | [Udacity CarND Vehicle Detection](https://github.com/udacity/CarND-Vehicle-Detection), MIT repository, © 2017–2018 Udacity, Inc. Demo is a derived 25 FPS excerpt, frames 600–849. Preserve MIT notice. Separate footage grant unverified. |
| hazard-road.mp4 | [Urban Mobility Solution](https://github.com/kc-codes/Urban-Mobility-Solution) sample_video.mp4, MIT repository, © 2024 Kunal Chaudhari. Preserve MIT notice. Separate footage grant unverified. |
| night-road.mp4 | [SimmonsZhang nightLaneDetection](https://github.com/SimmonsZhang/nightLaneDetection/tree/ef9bb60f6909dad38c72d3d82803f2c8ed29aa32). No explicit license identified. Hold for permission. |
| hazard-samples | 40 image and annotation pairs from [BhagyaSreeV29](https://github.com/BhagyaSreeV29/Pot-Hole-Detection/tree/b4fcbf29d8725ccf4f7c2662d1e9051719c64a4f/Data). No explicit license identified. Hold for permission. |
| holdout7 | 100 labeled images from [Ryukijano](https://huggingface.co/datasets/Ryukijano/Pothole-detection-Yolov8/tree/7191ceeb92bbf46359794d7ba23a884043da96e1). Generic OpenRAIL metadata conflicts with data.yaml pointing to [Roboflow project-ssayl](https://universe.roboflow.com/project-ssayl/potholes-detection-d4rma/dataset/1) under CC BY 4.0. Resolve exact terms and attribution first. |
| night-sample and night-labels.json | 80 images and derived labels. [Mirror](https://huggingface.co/datasets/fuhao7i/ExDark/tree/46f35580f51258bb1e766d428495836a3fd7c09d) Apache metadata is insufficient. [ExDark upstream dataset terms](https://github.com/cs-chan/Exclusively-Dark-Image-Dataset#license-dataset-terms-and-rights) restrict controlled materials to noncommercial academic research, with separate third-party rights and prior written permission for commercial use. Code license is separate. Do not assume a hackathon qualifies. |
| night-potholes | First 40 labeled pairs from [Bumbii12 Bengkulu Nighttime Pothole Dataset](https://github.com/Bumbii12/Bengkulu-Nighttime-Pothole-Dataset/tree/800cc335276bfe4ba6dc939d96ab01dad32ace24). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit creator and source, link license and identify selection and any transformations. |
| Other | Synthetic fixtures are generated locally. No private GPS map supplied. Review provider terms before adding offline map extracts. Webcam stream processed in memory only during this audit. |

## Local SHA-256 fingerprints

These identify local bytes. A fingerprint alone cannot establish provenance or permission.

```
427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7  vehicles.onnx
6d081436432f93aafebeb990f053cd181131898b5655ee8bb44ad039e67e7061  hazard.onnx
bbff11cebd1eb27a1e004cae0b0e63ec8c551cbf34a4451148b4908b8db3eca8  face_detection_short_range.tflite
1055cb9d4a9ca8b8c688902a3a5194311138ba256bcc94e336d8373a5f30c814  face_landmark.tflite
651949922042c223375d40bf8929def97dbb62c6ade651d1f5b08eea47127d5f  highway.mp4
e2b570982af5afd6d268de3cc18a106cdf7c36cd5b6672cf65ae82f9abf2670c  traffic-demo.mp4
859085024fae24fd6bd6a3f2a59048a3b03694d735abacc53825e055978cd5ab  hazard-road.mp4
120b067ad6befbc02ba38c5c209299bbe4b48eba72a5be2ebcf1c95df9f1980d  night-road.mp4
```

The installed dependency metadata also indicates Apache-2.0 for OpenCV 4.11 wrappers, MIT for ONNX Runtime DirectML 1.22, BSD for psutil and NumPy, and MIT-CMU for Pillow. Inventory bundled codecs, third-party binaries, runtime terms, notices and exact package versions separately before any distribution. This review grants no license to NightGuard itself.
