> **[← Back to Backend README](../../README.md)**

# Assignment 2: Gesture Classification

Build a gesture classification system that recognizes exercise poses from camera keypoint data.

## Overview

The system uses YOLO pose estimation to detect 17 body keypoints from video frames. Your task is to:
1. **Collect training data** from scratch using the recording tools
2. **Engineer features** to capture gesture characteristics
3. **Train and compare models** to find the best classifier
4. **Deploy** your model for live prediction

## Getting Started

### Setup Environment

```bash
# Navigate to the backend directory
cd backend

# Activate the virtual environment
source .venv/bin/activate
```

### Running the Camera UI

```bash
python -m camera.ui
```

> **Note:** On first run, the YOLO pose model (~50MB) will be downloaded automatically. This may take a minute.

### Running the Training Notebook in a separate terminal in VSCode (recommended) or any other IDE. 

```bash
jupyter notebook
```

Then open `notebooks/gesture_training.ipynb` in your browser.

### Files You Will Modify

- **`camera/processors/gesture_classifier.py`** - Contains `extract_features()` and `predict_gesture()`
- **`notebooks/gesture_training.ipynb`** - For training and evaluation

**Important:** The `extract_features()` function must match in both files!

---

## Part 1: Data Collection

1. Start the camera UI: `python -m camera.ui`
2. Connect to the Pi
3. Open **Gesture Tools** → **Data Recording**
4. Select a gesture label and click **Start Recording**
5. Perform the gesture during the 4-second window
6. Record **at least 5 samples per gesture**

**Tips:** Use multiple people, vary distance/lighting, ensure consistent gesture execution.

Data is saved to `backend/gesture_data/<gesture_name>/`.

---

## Part 2: Feature Engineering

The starter `extract_features()` only computes mean positions (34 features). Improve it by adding better features. See the "Ideas for Improvement" section in the notebook for hints.

---

## Part 3: Model Experimentation

Experiment with different classifiers from scikit-learn:
- `RandomForestClassifier`, `GradientBoostingClassifier`
- `SVC` (Support Vector Machine)
- `KNeighborsClassifier`
- `MLPClassifier` (Neural Network)
- `LogisticRegression`

Use cross-validation to compare models fairly and pick the best one for your data.

---

## Part 4: Display/Audio Output on Sensing Kit

Extend `predict_gesture()` to show results on the Whisplay board's LCD and speaker.

Use the clients in `whisplay/display_client.py` and `whisplay/audio_client.py` to connect to the Pi and send output. For more information on how to use these clients, see the [Whisplay README](../../whisplay/README.md).

---

## Keypoint Reference (COCO Format)

| Index | Keypoint | Index | Keypoint |
|-------|----------|-------|----------|
| 0 | Nose | 9, 10 | Left/Right Wrist |
| 1, 2 | Left/Right Eye | 11, 12 | Left/Right Hip |
| 3, 4 | Left/Right Ear | 13, 14 | Left/Right Knee |
| 5, 6 | Left/Right Shoulder | 15, 16 | Left/Right Ankle |
| 7, 8 | Left/Right Elbow | | |

Each keypoint: `[x, y, confidence]`

---

## Workflow

1. **Collect data** → Record 5+ samples per gesture
2. **Run notebook** → Extract features, train models, compare accuracy
3. **Iterate** → Improve features or collect more data
4. **Deploy** → Save model, test live prediction
