# ApexQuant Risk Platform

A high-performance, event-driven system that models Formula 1 race telemetry as a real-time financial risk engine.

This project demonstrates how concepts from high-frequency trading and banking-grade risk systems can be applied to motorsport telemetry.

---

## 🧠 Concept

This platform treats an F1 race like a volatile financial market:

| Formula 1 Concept      | Financial Analogy      |
|------------------------|------------------------|
| Car Telemetry          | Asset Health           |
| Tire Degradation       | Asset Depreciation     |
| Pit Stop Strategy      | Liquidity Events       |
| Mechanical Failure     | Market Risk / Crash    |
| Lap Time Variance      | Price Volatility       |

---

## 🏗️ System Architecture
FastF1 → Kafka → Consumer → InfluxDB (Raw Telemetry)
↓
Feature Builder
↓
InfluxDB (Derived Signals)


### Components

- **FastF1** → historical race telemetry ingestion  
- **Kafka** → event streaming backbone  
- **InfluxDB** → time-series database  
- **Feature Engine** → real-time signal generation (rolling window analytics)  
- **(Upcoming)** Risk Engine → predictive models (Monte Carlo, XGBoost)  
- **(Upcoming)** Dashboard → Bloomberg-style terminal UI  

---

## ⚙️ Tech Stack

- Python (FastF1, Pandas, Confluent Kafka)  
- Apache Kafka (event streaming)  
- InfluxDB (time-series database)  
- Docker (local infrastructure)  
- FastAPI (planned)  
- Next.js (planned frontend)  

---

## ✅ Phase 1: Telemetry Pipeline (Completed)

- Real-time ingestion using FastF1 (historical replay)  
- Kafka producer-consumer architecture  
- Time-series storage in InfluxDB  
- End-to-end pipeline validated with Monaco 2023 data  

---

## 🚀 Phase 2: Feature Engineering (Completed)

- Built rolling-window analytics over telemetry stream
- Computed derived driver signals:
  - engine_stress_index
  - throttle_aggression_score
  - brake_intensity_score
  - speed_volatility
  - asset_health_score
- Stored engineered features in InfluxDB for downstream risk modeling

---

## 📊 Example Signals

- `engine_stress_index`  
- `driver_aggression_score`  
- `speed_volatility`  

These signals form the foundation for risk modeling and strategy optimization.

---

## 🔥 Future Work

### Risk Engine
- Monte Carlo simulation for pit window optimization  
- Mechanical DNF risk prediction (XGBoost)  

### Dashboard
- Real-time streaming UI (Next.js)  
- Terminal-style visualization (Bloomberg-inspired)  

### Production Enhancements
- Dockerized services  
- Observability (logging, metrics)  
- WebSocket streaming  

---

## 🧪 How to Run Locally

### 1. Start Infrastructure
```bash
docker compose up -d

### 2. Run Consumer
cd services/ingestion
source .venv/bin/activate
python consumer.py

### 3. Run Producer
python producer.py

### 4. Run Feature Builder
python feature_builder.py

### 5. View Data

Open: http://localhost:8086

📈 Why This Project Matters
This project demonstrates:
Event-driven system design
Real-time data pipelines
Time-series analytics
Feature engineering for risk systems
Distributed architecture principles

👨‍💻 Author
Kunj Bhavsar
Computer Science @ Algoma University
Graduating April 2026

⭐ Key Takeaway
This is not just a motorsport project it is a financial-grade risk system built on real-time telemetry data.
