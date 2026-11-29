# SENTRAIL
### Collective Road-Risk Intelligence

SENTRAIL is a fleet telemetry monitoring and road-risk intelligence prototype. It processes vehicle telemetry, detects abnormal driving and vehicle conditions, and aggregates detected anomalies into road-segment risk signals.

The project demonstrates how individual vehicle events can contribute to a broader picture of emerging road risk.

## Problem

Fleet operators and mobility planners need more than isolated vehicle alerts. They need visibility into abnormal events and a way to identify road segments where multiple risk signals may be emerging.

SENTRAIL explores this through telemetry generation, anomaly detection, risk aggregation, and a monitoring dashboard.

## Current Features

- **Synthetic telemetry generation:** deterministic vehicle events with timestamps, GPS coordinates, speed, braking, acceleration, and engine temperature.
- **Anomaly detection:** identifies conditions such as overspeeding, harsh braking, high acceleration, and engine overheating.
- **Risk aggregation:** groups anomalies by road segment and maintains risk scores and risk-level changes.
- **Monitoring dashboard:** Streamlit interface with telemetry, risk results, active alerts, and a vehicle-location map.
- **Automated tests:** unit tests covering telemetry generation, anomaly detection, and risk-engine behaviour.

## Architecture

```text
Synthetic Telemetry
        |
        v
Telemetry Generator
        |
        v
Anomaly Detector
        |
        v
Risk Engine
        |
        v
Streamlit Dashboard
  |       |       |
Telemetry Alerts  Risk Map
          Risk Results
```

The current demo uses synthetic telemetry. Live Kafka/Condense ingestion and deployment as a Condense application are planned integration steps, not currently implemented features.

## Project Structure

```text
Sentrail/
├── sentrail/
│   ├── telemetry_generator.py
│   ├── anomaly_detector.py
│   └── risk_engine.py
├── dashboard/
│   ├── app.py
│   ├── demo.py
│   ├── overview.py
│   ├── telemetry_table.py
│   ├── risk_table.py
│   ├── alerts_table.py
│   ├── risk_map.py
│   ├── assets/
│   └── requirements.txt
├── tests/
├── docs/
│   └── DEMO_AND_SUBMISSION.md
└── pyproject.toml
```

## Requirements

- Python 3.9 or later
- Dependencies listed in `dashboard/requirements.txt`

## Run Locally

From the repository root:

```powershell
py -m pip install -r dashboard/requirements.txt
py -m streamlit run dashboard/app.py --server.port 8502
```

Open [http://localhost:8502](http://localhost:8502).

## Run Tests

```powershell
py -m unittest discover -s tests -v
```

Compile-check the project:

```powershell
py -m compileall -q sentrail dashboard tests
```

## Current Limitations and Roadmap

- Live Kafka/Condense ingestion is not yet connected.
- Condense deployment packaging and Docker integration are not yet implemented.
- The dashboard currently uses synthetic telemetry rather than a live fleet feed.
- The map displays vehicle locations; segment-level risk visualisation is a future enhancement.
- Persistent storage and long-term risk history are not yet implemented.
- End-to-end latency and throughput benchmarks remain future work.

## Demo and Submission

See [`docs/DEMO_AND_SUBMISSION.md`](docs/DEMO_AND_SUBMISSION.md) for the demonstration script, setup notes, architecture status, and submission checklist.

---

**SENTRAIL** — From individual vehicle signals to collective road-risk intelligence.
