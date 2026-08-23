# FabricLoop AI (A HACKATHON PROJECT)

![Python](https://img.shields.io/badge/Python-3.12%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-005571?logo=fastapi)
![YOLO](https://img.shields.io/badge/YOLO-Ultralytics-111F68?logo=yolo)
![PySide6](https://img.shields.io/badge/PySide6-Qt-green?logo=qt)
![Ollama](https://img.shields.io/badge/Ollama-Llama%203-black)
![Computer Vision](https://img.shields.io/badge/Computer%20Vision-AI-purple)
![AI](https://img.shields.io/badge/Artificial%20Intelligence-Project-orange)
![Last Commit](https://img.shields.io/github/last-commit/hicham-4r/FabricLoop-AI)


FabricLoop AI is an AI-powered textile quality inspection system for detecting sewing and fabric defects using computer vision and YOLO segmentation.

## Features

- Textile defect detection and segmentation
- YOLO computer vision
- Automatic severity scoring
- Quality-control decision support
- AI recommendations using Ollama
- FastAPI backend
- PySide6 desktop client
- Flutter Android mobile client
- SQLite inspection history
- Live image processing

## Technologies

- Python
- Ultralytics YOLO
- OpenCV
- FastAPI
- PySide6
- SQLite
- Ollama
- Llama 3
- NumPy
- PyTorch

## Project Structure

```text
FabricLoop-AI/
│
├── app/                           # FastAPI backend + PySide6 desktop client
│   ├── __init__.py
│   ├── database.py
│   ├── decision.py
│   ├── detector.py
│   ├── llm.py
│   ├── main.py
│   ├── scorer.py
│   └── ui.py
│
├── mobile/                        # Flutter Android client
│   ├── android/
│   ├── lib/
│   │   └── main.dart
│   ├── test/
│   ├── .gitignore
│   ├── .metadata
│   ├── analysis_options.yaml
│   ├── pubspec.yaml
│   ├── pubspec.lock
│   └── README.md
│
├── scripts/
│   └── training/                  # Dataset conversion and model training
│       ├── convert_stitchingnet_to_yolo_seg.py
│       └── train_stitching_seg.py
│
├── models/                        # Local YOLO weights, ignored by Git
│   └── best.pt
│
├── .gitignore
├── requirements.txt
├── ui.spec
└── README.md
```

* `app/` contains the FastAPI backend, detection and scoring logic, database layer, Ollama integration, and PySide6 desktop client.
* `mobile/` contains the Flutter Android client.
* `scripts/training/` contains dataset conversion and YOLO segmentation training utilities.
* `models/` is a local-only directory for trained model weights and is intentionally excluded from Git.

## Installation

Clone the repository:

git clone https://github.com/hicham-4r/FabricLoop-AI.git

cd FabricLoop-AI

Create a virtual environment:

python -m venv .venv

.venv\Scripts\activate

Install dependencies:

pip install -r requirements.txt

## Running the Backend

uvicorn app.main:app --reload

Backend:

http://127.0.0.1:8000

## Running the Desktop Interface

Start the backend first, then:

python -m app.ui

## Ollama

FabricLoop AI uses Ollama with the Llama 3 model to generate quality-control recommendations.

Make sure Ollama is installed and running before using AI recommendations.

## Model Training

Training utilities are located in:

scripts/training/

The repository does not store datasets, training runs, or trained model weights.

## Purpose

FabricLoop AI demonstrates how artificial intelligence and computer vision can improve textile quality control through automatic defect detection, severity assessment, decision support, and AI-generated recommendations.

## Development Status

The project is under active development.

## Model Setup

Place the trained YOLO segmentation model at `models/best.pt` before starting the application.

You can alternatively define the `FABRICLOOP_MODEL_PATH` environment variable to use a model from another location.

## Copyright

© 2026 Hicham Boutayeb. All rights reserved.

This repository and all associated source code, models, documentation, designs, interfaces, and other project materials are the intellectual property of Hicham Boutayeb and are provided solely for viewing, educational reference, and project evaluation. No part of this project may be copied, modified, reproduced, redistributed, published, deployed, incorporated into another project, or used for commercial or non-commercial purposes without prior written permission from the copyright owner. Unauthorized use of this project or any of its components is strictly prohibited.

