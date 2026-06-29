# Carpet Bombing Dataset Lab

Experimental platform for building carpet bombing DDoS datasets and training
detection models from CICDDoS2019 data.

## Project Structure

```text
src/
├── datasets/
├── detection/
├── characterization/      # legacy
├── mitigation/            # legacy
└── simulations/           # legacy
```

## Requirements

- Python 3.12
- Poetry
- A local copy of CICDDoS2019 CSV files

## Installation

Clone the repository:

```bash
git clone <repo-url>
cd Carpet_Bombing_Simulation_Lab
```

Install dependencies:

```bash
poetry install
```

Activate virtual environment:

```bash
poetry shell
```

## Main Dependencies

- scapy
- pandas
- numpy
- matplotlib
- scikit-learn
- pyshark
- jupyter

## Dataset Workflow

Large local CSV files are intentionally ignored by Git. Keep the downloaded
CICDDoS2019 files outside the repository, or under a local ignored directory,
then build the balanced working sample:

```bash
PYTHONPATH=src poetry run python -m carpet_bombing.datasets.build_base_sample \
  --input-dir data/raw/03-11 \
  --output data/raw/base_sample.csv \
  --benign-count 50000 \
  --attack-count 50000 \
  --attack-label UDP \
  --random-seed 42
```

The generated working dataset contains 50,000 benign flows and 50,000 UDP
attack flows while preserving the original CICFlowMeter features.

Generate the first time-based carpet bombing scenario:

```bash
PYTHONPATH=src poetry run python -m \
  carpet_bombing.datasets.generate_carpet_bombing_scenario \
  --input data/raw/base_sample.csv \
  --output data/processed/carpet_bombing_scenario.csv \
  --victim-prefix 10.20.1.0/24 \
  --victims-per-rotation 32 \
  --benign-server-count 16 \
  --rotation-seconds 300 \
  --attacker-prefix 198.51.100.0/24 \
  --attacker-count 128
```

The scenario lasts 60 minutes. Benign traffic spans the full timeline, while
the attack runs from minute 15 to minute 45 and changes its 32 active victims
every five minutes.

Aggregate the scenario into 60-second detection windows:

```bash
PYTHONPATH=src poetry run python -m \
  carpet_bombing.datasets.aggregate_window_features \
  --input data/processed/carpet_bombing_scenario.csv \
  --output data/processed/windowed_features.csv \
  --window-seconds 60
```

Build 100 split-safe scenarios for model training and evaluation:

```bash
PYTHONPATH=src poetry run python -m \
  carpet_bombing.datasets.build_multi_scenario_dataset \
  --input data/raw/base_sample.csv \
  --output-dir data/processed \
  --train-scenarios 70 \
  --validation-scenarios 15 \
  --test-scenarios 15 \
  --benign-flows-per-scenario 3000 \
  --window-seconds 60 \
  --random-seed 42
```

## Objectives

- Transform CICDDoS2019 flows into a carpet bombing scenario
- Rewrite attack addresses across many destinations in one victim prefix
- Preserve original addresses for audit and reproducibility
- Train and evaluate detection models on the generated dataset

## Team Roles

- Hugo → Detection / architecture
- Eve → Characterization / threat intelligence
- Doha → Mitigation

## Notes

Large `.pcap` files and generated datasets are ignored via `.gitignore`.
