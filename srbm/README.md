# Smart Risk-Based Brokering Module (SRBM)

[![License: EUPL-1.2](https://img.shields.io/badge/License-EUPL%201.2-blue.svg)](https://joinup.ec.europa.eu/collection/eupl/eupl-text-eupl-12)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

An intelligent, context-aware intermediary for rural data processing, risk assessment, and stakeholder matchmaking as part of the EU GROWTH project.

## Overview

The Smart Risk-Based Brokering Module (SRBM) ingests heterogeneous rural data, enriches it with LLM-based context, produces multi-criteria risk scores, and matchmakes stakeholders with appropriate services (insurance, subsidies, advisory). It serves as a critical component in the GROWTH Digital Twin ecosystem.

## Key Features

- **Intelligent Data Processing**: Ingests and normalizes data from multiple sources (sensors, markets, climate, socio-economic)
- **LLM-Based Enrichment**: Contextual analysis of unstructured rural data using large language models
- **Multi-Criteria Risk Assessment**: Comprehensive scoring across technical, environmental, economic, and social dimensions
- **Smart Matchmaking**: Automated matching of stakeholders with insurance products and subsidy schemes
- **Explainable AI**: Transparent risk assessment with SHAP-based explanations
- **Event-Driven Architecture**: Real-time integration with Digital Twin Core via Kafka/NATS
- **Semantic Interoperability**: JSON-LD vocabulary with W3C SOSA/SSN bindings

## Architecture

The SRBM follows a five-stage processing pipeline:

```
Input → Enrichment → Risk Scoring → Matchmaking → Output
```

### Core Services

1. **Ingestion Service**: Data connectors and normalization
2. **Enrichment Service**: LLM context extraction, VMD decomposition, GA feature selection
3. **Risk Scoring Service**: LSTM forecasting and MCDM aggregation
4. **Matchmaking Service**: Insurance and subsidy matching engines
5. **API Gateway**: REST and async endpoints
6. **Explainability Service**: SHAP/LIME-based explanations

### Technology Stack

- **Language**: Python 3.11
- **APIs**: FastAPI (REST) + WebSocket (streaming)
- **Messaging**: Kafka/NATS for event-driven integration
- **Data**: PostgreSQL + PostGIS, Redis, MinIO/S3
- **ML**: PyTorch (LSTM), DEAP (GA), custom VMD, Optuna, SHAP
- **MCDM**: Custom AHP/TOPSIS implementations

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- PostgreSQL with PostGIS
- Redis
- Kafka/NATS (optional, for event streaming)

### Installation

```bash
# Clone the repository
git clone https://github.com/growth-consortium/srbm.git
cd srbm

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Start services with Docker Compose
docker-compose up -d

# Run database migrations
python -m alembic upgrade head

# Start the API gateway
python -m uvicorn services.api_gateway.main:app --reload
```

### Basic Usage

```python
import requests

# Upload data
response = requests.post(
    "http://localhost:8000/api/v1/data/upload",
    json={
        "land_unit_id": "farm_001",
        "data_streams": [
            {
                "type": "sensor",
                "source": "weather_station_01",
                "data": {"temperature": 25.3, "humidity": 65.2}
            }
        ]
    }
)

# Get risk scores
risk_scores = requests.get(
    "http://localhost:8000/api/v1/risk/farm_001"
).json()

# Get recommendations
recommendations = requests.get(
    "http://localhost:8000/api/v1/matchmaking/farm_001"
).json()
```

## Documentation

- [Architecture Overview](docs/architecture.md)
- [API Reference](docs/api/openapi.yaml)
- [Data Schemas](docs/data/schemas.md)
- [Deployment Guide](docs/ops/deployment.md)
- [Examples & Tutorials](examples/)

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the European Union Public License 1.2 (EUPL-1.2). See [LICENSE](LICENSE) for details.

Alternative licensing under Apache-2.0 may be available for specific use cases with strong dependency conflicts.

## Governance

This project follows the GROWTH Consortium governance model. See [GOVERNANCE.md](GOVERNANCE.md) for details.

## Security

For security concerns, please see [SECURITY.md](SECURITY.md) for our security policy and reporting procedures.

## Acknowledgments

This work is part of the EU GROWTH project, funded under the Horizon Europe programme.

## Support

- Documentation: [https://growth-consortium.github.io/srbm](https://growth-consortium.github.io/srbm)
- Issues: [GitHub Issues](https://github.com/growth-consortium/srbm/issues)
- Discussions: [GitHub Discussions](https://github.com/growth-consortium/srbm/discussions)

