# SRBM Matchmaking Service

## Overview

The SRBM Matchmaking Service provides intelligent matching between stakeholders and services, specifically focusing on subsidy schemes, insurance products, and advisory recommendations for agricultural land units. The service implements rule-based eligibility systems with deadline awareness, premium estimation, cost estimation, and actionable checklists for applicants.

## Features

### 🎯 Core Functionality
- **Eligibility Evaluation**: Rule-based evaluation of subsidy scheme, insurance product, and advisory recommendation eligibility
- **Score Calculation**: Multi-criteria scoring with configurable modifiers
- **Deadline Awareness**: Real-time deadline checking and urgency alerts (subsidies)
- **Premium Estimation**: Risk-adjusted insurance premium calculation
- **Cost Estimation**: Advisory service cost estimation and budgeting
- **Action Checklists**: Automated generation of required actions
- **Amount Estimation**: Intelligent subsidy amount estimation

### 📊 Risk Integration
- **Multi-dimensional Risk Scoring**: Technical, Environmental, Economic, Social
- **Risk-based Modifiers**: Score adjustments based on risk profiles
- **Context-aware Matching**: Integration with land unit characteristics

### 🔧 Configuration
- **YAML-based Schemes**: Declarative subsidy scheme, insurance product, and advisory recommendation definitions
- **Rule DSL**: Simple expression language for eligibility rules
- **Modifier System**: Flexible score modification framework
- **Template System**: Customizable explanation templates
- **Insurance Types**: Support for crop, livestock, equipment, climate, and comprehensive insurance
- **Advisory Categories**: Support for soil, crop, livestock, climate, business, water, pest, and energy advisory services

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   API Gateway   │───▶│  Matchmaking    │───▶│  Subsidy        │
│                 │    │     Service     │    │    Engine      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │  YAML Config     │───▶│  Insurance      │
                       │  (Schemes,       │    │    Engine      │
                       │   Products &     │    └─────────────────┘
                       │  Recommendations)│    ┌─────────────────┐
                       └──────────────────┘    │  Advisory       │
                                               │    Engine      │
                                               └─────────────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Service

```bash
cd services/matchmaking
python main.py
```

The service will start on `http://localhost:8001`

### 3. Test the API

```bash
# Health check
curl http://localhost:8001/health

# List available schemes
curl http://localhost:8001/api/v1/matchmaking/schemes

# Match subsidies for a land unit
curl -X POST http://localhost:8001/api/v1/matchmaking/subsidies \
  -H "Content-Type: application/json" \
  -d @examples/sample_request.json

# Match insurance products for a land unit
curl -X POST http://localhost:8001/api/v1/matchmaking/insurance \
  -H "Content-Type: application/json" \
  -d @examples/sample_request.json

# Match advisory recommendations for a land unit
curl -X POST http://localhost:8001/api/v1/matchmaking/advisory \
  -H "Content-Type: application/json" \
  -d @examples/sample_request.json
```

## API Endpoints

### POST `/api/v1/matchmaking/subsidies`
Match land unit with available subsidy schemes.

**Request Body:**
```json
{
  "land_unit_id": "farm-001",
  "risk_scores": {
    "land_unit_id": "farm-001",
    "technical": 0.3,
    "environmental": 0.6,
    "economic": 0.4,
    "social": 0.2,
    "composite": 0.375,
    "weights": {
      "technical": 0.25,
      "environmental": 0.25,
      "economic": 0.25,
      "social": 0.25
    },
    "timestamp": "2025-01-15T10:30:00Z"
  },
  "context": {
    "soil_organic_matter": 1.8,
    "farm_size_ha": 12.5,
    "slope_deg": 8.0,
    "willingness_to_adopt_practices": true
  },
  "max_results": 5
}
```

**Response:**
```json
[
  {
    "id": "match_abc123",
    "land_unit_id": "farm-001",
    "scheme_id": "cap-eco-scheme-soil-health-2025",
    "scheme_name": "CAP Eco-Scheme: Soil Health Improvement",
    "score": 0.9,
    "eligible": true,
    "explanation": "Eligible eco-scheme: soil health improvement (deadline 2026-01-15).",
    "action_items": [
      "📅 Application open until 2026-01-15",
      "📋 Complete CAP application form",
      "🌱 Prepare soil health improvement plan"
    ],
    "deadline": "2026-01-15",
    "estimated_amount": 5000.0
  }
]
```

### GET `/api/v1/matchmaking/schemes`
List available subsidy schemes.

### GET `/api/v1/matchmaking/schemes/{scheme_id}`
Get details of a specific scheme.

### POST `/api/v1/matchmaking/evaluate`
Evaluate eligibility for a specific scheme.

### POST `/api/v1/matchmaking/insurance`
Match land unit with available insurance products.

### GET `/api/v1/matchmaking/insurance/products`
List available insurance products.

### GET `/api/v1/matchmaking/insurance/products/{product_id}`
Get details of a specific insurance product.

### POST `/api/v1/matchmaking/advisory`
Match land unit with available advisory recommendations.

### GET `/api/v1/matchmaking/advisory/recommendations`
List available advisory recommendations.

### GET `/api/v1/matchmaking/advisory/recommendations/{recommendation_id}`
Get details of a specific advisory recommendation.

## Configuration

### Subsidy Schemes YAML

Schemes are defined in `config/subsidy_schemes.yaml`:

```yaml
schemes:
  - version: "1"
    scheme_id: "cap-eco-scheme-soil-health-2025"
    name: "CAP Eco-Scheme: Soil Health Improvement"
    subsidy_type: "cap_eco_scheme"
    eligibility:
      - rule: "soil_organic_matter < 2.0"
        description: "Soil organic matter must be below 2.0%"
      - rule: "farm_size_ha >= 2"
        description: "Farm size must be at least 2 hectares"
    ranking:
      base_score: 0.4
      modifiers:
        - when: "risk.environmental >= 0.5"
          add: 0.3
        - when: "willingness_to_adopt_practices == True"
          add: 0.2
    deadlines:
      application_open: "2025-10-01"
      application_close: "2026-01-15"
    explanation:
      template: "Eligible eco-scheme: soil health improvement (deadline {{ deadlines.application_close }})."
    max_amount: 5000.0
    currency: "EUR"
```

### Rule DSL

Eligibility rules use a simple expression language:

```python
# Simple comparisons
"soil_organic_matter < 2.0"
"farm_size_ha >= 2"
"slope_deg <= 15"

# Complex conditions
"farm_size_ha >= 2 and slope_deg <= 15"
"drought_index > 0.6 or risk.environmental >= 0.4"

# List membership
"crop_type in ['olive', 'vineyard', 'citrus']"
"region == 'Mediterranean'"
```

### Score Modifiers

Modifiers adjust scores based on context:

```yaml
modifiers:
  # Additive modifier
  - when: "risk.environmental >= 0.5"
    add: 0.3
    
  # Multiplicative modifier
  - when: "willingness_to_adopt_practices == True"
    multiply: 1.5
```

## Testing

### Run Unit Tests

```bash
pytest tests/unit/test_subsidy_matching.py -v
pytest tests/unit/test_insurance_matching.py -v
pytest tests/unit/test_advisory_matching.py -v
```

### Run Demos

```bash
python examples/subsidy_matching_demo.py
python examples/insurance_matching_demo.py
python examples/advisory_matching_demo.py
```

## Development

### Project Structure

```
services/matchmaking/
├── __init__.py
├── main.py              # FastAPI application
├── models.py            # Pydantic data models
├── subsidy_engine.py    # Subsidy matching logic
├── insurance_engine.py # Insurance matching logic
├── advisory_engine.py  # Advisory matching logic
├── README.md           # This file
└── tests/
    └── unit/
        ├── test_subsidy_matching.py
        ├── test_insurance_matching.py
        └── test_advisory_matching.py
```

### Adding New Schemes

1. Add scheme definition to `config/subsidy_schemes.yaml`
2. Define eligibility rules using the Rule DSL
3. Configure score modifiers
4. Set deadlines and explanation templates
5. Test with the demo script

### Adding New Insurance Products

1. Add product definition to `config/insurance_products.yaml`
2. Define eligibility rules using the Rule DSL
3. Configure coverage modifiers (additive, multiplicative, threshold)
4. Set premium rates, deductibles, and coverage limits
5. Test with the demo script

### Adding New Advisory Recommendations

1. Add recommendation definition to `config/advisory_recommendations.yaml`
2. Define eligibility conditions using the Rule DSL
3. Set priority, urgency, and estimated impact levels
4. Configure cost estimation and duration
5. Define action items and resources
6. Test with the demo script

### Extending the Engines

The `SubsidyMatchingEngine`, `InsuranceMatchingEngine`, and `AdvisoryMatchingEngine` classes are designed for extensibility:

- Add new rule types in `EligibilityRule`/`InsuranceRule`/`AdvisoryRecommendation`
- Implement custom modifiers in `ScoreModifier`/`CoverageModifier`
- Extend context building in `_build_context`
- Add new scheme/product/recommendation types
- Customize scoring algorithms for different risk profiles

## Security

### Rule Evaluation Safety

- Rules are evaluated in a sandboxed environment
- Only safe mathematical and comparison operations are allowed
- Dangerous operations are blocked
- Missing variables return `False` for safety

### Input Validation

- All inputs are validated using Pydantic models
- Risk scores are bounded to [0, 1]
- Context data is sanitized
- Scheme configurations are validated

## Monitoring

### Health Checks

```bash
curl http://localhost:8001/health
```

### Logging

The service uses structured logging with JSON format:

```json
{
  "timestamp": "2025-01-15T10:30:00Z",
  "level": "info",
  "message": "Processing subsidy matchmaking request",
  "land_unit_id": "farm-001",
  "matches_found": 3
}
```

### Metrics

Key metrics to monitor:
- Request latency
- Match success rate
- Scheme evaluation errors
- Deadline urgency alerts

## License

This project is licensed under the EUPL-1.2 License - see the [LICENSE](../LICENSE) file for details.

## Contributing

Please read [CONTRIBUTING.md](../CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.
