# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Risk Assessment Demo for SRBM.

This example demonstrates the complete risk assessment pipeline:
1. Data ingestion from multiple sources
2. LLM-based enrichment
3. Risk scoring with LSTM forecasting
4. Multi-criteria decision making
5. Insurance and subsidy matchmaking
6. Explainability analysis

Usage:
    python risk_assessment_demo.py
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any

import httpx
import structlog

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


class SRBMDemo:
    """Demo class for SRBM risk assessment pipeline."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """Initialize the demo with API base URL."""
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
        
    async def __aenter__(self):
        """Async context manager entry."""
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.client.aclose()
    
    async def upload_land_unit_data(self, land_unit_id: str) -> Dict[str, Any]:
        """Upload sample land unit data."""
        logger.info("Uploading land unit data", land_unit_id=land_unit_id)
        
        # Sample land unit data
        land_unit_data = {
            "land_unit_id": land_unit_id,
            "name": "Green Valley Farm",
            "land_unit_type": "farm",
            "area_ha": 150.5,
            "soil_type": "clay-loam",
            "crop_type": "wheat",
            "irrigation_type": "drip",
            "elevation_m": 250.0,
            "slope_percent": 5.2,
            "climate_zone": "temperate",
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [10.0, 50.0],
                        [10.1, 50.0],
                        [10.1, 50.1],
                        [10.0, 50.1],
                        [10.0, 50.0],
                    ]
                ],
            },
        }
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/data/land-units",
            json=land_unit_data,
        )
        response.raise_for_status()
        
        logger.info("Land unit data uploaded successfully")
        return response.json()
    
    async def upload_sensor_data(self, land_unit_id: str) -> Dict[str, Any]:
        """Upload sample sensor data."""
        logger.info("Uploading sensor data", land_unit_id=land_unit_id)
        
        # Generate sample sensor data for the last 30 days
        sensor_data = []
        base_date = datetime.utcnow() - timedelta(days=30)
        
        for i in range(30):
            date = base_date + timedelta(days=i)
            sensor_data.append({
                "timestamp": date.isoformat(),
                "type": "weather",
                "source": "weather_station_01",
                "data": {
                    "temperature": 20 + (i % 10),  # Varying temperature
                    "humidity": 60 + (i % 20),      # Varying humidity
                    "precipitation": max(0, (i % 7) - 3),  # Some rainy days
                    "wind_speed": 5 + (i % 8),      # Varying wind
                },
            })
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/data/streams",
            json={
                "land_unit_id": land_unit_id,
                "data_streams": sensor_data,
            },
        )
        response.raise_for_status()
        
        logger.info("Sensor data uploaded successfully", count=len(sensor_data))
        return response.json()
    
    async def upload_market_data(self, land_unit_id: str) -> Dict[str, Any]:
        """Upload sample market data."""
        logger.info("Uploading market data", land_unit_id=land_unit_id)
        
        # Generate sample market data
        market_data = {
            "land_unit_id": land_unit_id,
            "data_streams": [
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "type": "market",
                    "source": "commodity_exchange",
                    "data": {
                        "wheat_price_eur_per_ton": 250.0,
                        "corn_price_eur_per_ton": 180.0,
                        "soybean_price_eur_per_ton": 450.0,
                        "fertilizer_price_eur_per_ton": 350.0,
                        "fuel_price_eur_per_liter": 1.5,
                    },
                }
            ],
        }
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/data/streams",
            json=market_data,
        )
        response.raise_for_status()
        
        logger.info("Market data uploaded successfully")
        return response.json()
    
    async def upload_context_data(self, land_unit_id: str) -> Dict[str, Any]:
        """Upload sample context data for LLM enrichment."""
        logger.info("Uploading context data", land_unit_id=land_unit_id)
        
        context_data = {
            "land_unit_id": land_unit_id,
            "context_sources": [
                {
                    "type": "farmer_report",
                    "content": """
                    The wheat crop is showing signs of stress due to recent dry weather.
                    Some areas have yellowing leaves and stunted growth. I'm considering
                    additional irrigation but concerned about water costs. The soil feels
                    dry to touch and there are some pest sightings in the eastern field.
                    """,
                    "timestamp": datetime.utcnow().isoformat(),
                },
                {
                    "type": "community_feedback",
                    "content": """
                    Local farmers are reporting similar issues with wheat crops in the region.
                    The agricultural extension office has issued a drought warning for the area.
                    Some farmers are considering switching to more drought-resistant crops.
                    """,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            ],
        }
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/data/context",
            json=context_data,
        )
        response.raise_for_status()
        
        logger.info("Context data uploaded successfully")
        return response.json()
    
    async def trigger_enrichment(self, land_unit_id: str) -> Dict[str, Any]:
        """Trigger LLM-based enrichment process."""
        logger.info("Triggering enrichment process", land_unit_id=land_unit_id)
        
        response = await self.client.post(
            f"{self.base_url}/api/v1/enrichment/process",
            json={"land_unit_id": land_unit_id},
        )
        response.raise_for_status()
        
        logger.info("Enrichment process triggered successfully")
        return response.json()
    
    async def get_risk_scores(self, land_unit_id: str) -> Dict[str, Any]:
        """Get comprehensive risk scores."""
        logger.info("Retrieving risk scores", land_unit_id=land_unit_id)
        
        response = await self.client.get(
            f"{self.base_url}/api/v1/risk/{land_unit_id}",
        )
        response.raise_for_status()
        
        risk_data = response.json()
        logger.info("Risk scores retrieved", 
                   technical_risk=risk_data.get("technical_risk"),
                   environmental_risk=risk_data.get("environmental_risk"),
                   economic_risk=risk_data.get("economic_risk"),
                   social_risk=risk_data.get("social_risk"),
                   composite_risk=risk_data.get("composite_risk"))
        
        return risk_data
    
    async def get_forecasts(self, land_unit_id: str) -> Dict[str, Any]:
        """Get price and climate forecasts."""
        logger.info("Retrieving forecasts", land_unit_id=land_unit_id)
        
        response = await self.client.get(
            f"{self.base_url}/api/v1/risk/{land_unit_id}/forecasts",
        )
        response.raise_for_status()
        
        forecast_data = response.json()
        logger.info("Forecasts retrieved", forecast_count=len(forecast_data.get("forecasts", [])))
        
        return forecast_data
    
    async def get_matchmaking_recommendations(self, land_unit_id: str) -> Dict[str, Any]:
        """Get insurance and subsidy recommendations."""
        logger.info("Retrieving matchmaking recommendations", land_unit_id=land_unit_id)
        
        response = await self.client.get(
            f"{self.base_url}/api/v1/matchmaking/{land_unit_id}",
        )
        response.raise_for_status()
        
        recommendations = response.json()
        logger.info("Matchmaking recommendations retrieved",
                   insurance_count=len(recommendations.get("insurance", [])),
                   subsidy_count=len(recommendations.get("subsidies", [])))
        
        return recommendations
    
    async def get_explanations(self, land_unit_id: str) -> Dict[str, Any]:
        """Get explainability analysis."""
        logger.info("Retrieving explanations", land_unit_id=land_unit_id)
        
        response = await self.client.get(
            f"{self.base_url}/api/v1/explanations/{land_unit_id}",
        )
        response.raise_for_status()
        
        explanations = response.json()
        logger.info("Explanations retrieved", 
                   feature_importance_count=len(explanations.get("feature_importance", [])))
        
        return explanations
    
    async def run_complete_pipeline(self, land_unit_id: str = "demo-farm-001") -> Dict[str, Any]:
        """Run the complete risk assessment pipeline."""
        logger.info("Starting complete risk assessment pipeline", land_unit_id=land_unit_id)
        
        try:
            # Step 1: Upload land unit data
            await self.upload_land_unit_data(land_unit_id)
            
            # Step 2: Upload sensor data
            await self.upload_sensor_data(land_unit_id)
            
            # Step 3: Upload market data
            await self.upload_market_data(land_unit_id)
            
            # Step 4: Upload context data
            await self.upload_context_data(land_unit_id)
            
            # Step 5: Trigger enrichment
            await self.trigger_enrichment(land_unit_id)
            
            # Step 6: Get risk scores
            risk_scores = await self.get_risk_scores(land_unit_id)
            
            # Step 7: Get forecasts
            forecasts = await self.get_forecasts(land_unit_id)
            
            # Step 8: Get matchmaking recommendations
            recommendations = await self.get_matchmaking_recommendations(land_unit_id)
            
            # Step 9: Get explanations
            explanations = await self.get_explanations(land_unit_id)
            
            # Compile results
            results = {
                "land_unit_id": land_unit_id,
                "timestamp": datetime.utcnow().isoformat(),
                "risk_assessment": risk_scores,
                "forecasts": forecasts,
                "recommendations": recommendations,
                "explanations": explanations,
            }
            
            logger.info("Risk assessment pipeline completed successfully")
            return results
            
        except Exception as e:
            logger.error("Pipeline failed", error=str(e), exc_info=True)
            raise


async def main():
    """Main demo function."""
    logger.info("Starting SRBM Risk Assessment Demo")
    
    async with SRBMDemo() as demo:
        try:
            # Run the complete pipeline
            results = await demo.run_complete_pipeline()
            
            # Print summary
            print("\n" + "="*80)
            print("SRBM RISK ASSESSMENT DEMO RESULTS")
            print("="*80)
            
            risk_assessment = results["risk_assessment"]
            print(f"\nRisk Scores for {results['land_unit_id']}:")
            print(f"  Technical Risk:     {risk_assessment.get('technical_risk', 'N/A')}")
            print(f"  Environmental Risk: {risk_assessment.get('environmental_risk', 'N/A')}")
            print(f"  Economic Risk:      {risk_assessment.get('economic_risk', 'N/A')}")
            print(f"  Social Risk:        {risk_assessment.get('social_risk', 'N/A')}")
            print(f"  Composite Risk:     {risk_assessment.get('composite_risk', 'N/A')}")
            
            recommendations = results["recommendations"]
            print(f"\nTop Insurance Recommendations:")
            for i, insurance in enumerate(recommendations.get("insurance", [])[:3], 1):
                print(f"  {i}. {insurance.get('name', 'Unknown')} - Score: {insurance.get('score', 'N/A')}")
            
            print(f"\nTop Subsidy Recommendations:")
            for i, subsidy in enumerate(recommendations.get("subsidies", [])[:3], 1):
                print(f"  {i}. {subsidy.get('name', 'Unknown')} - Score: {subsidy.get('score', 'N/A')}")
            
            explanations = results["explanations"]
            print(f"\nTop Risk Factors:")
            for i, factor in enumerate(explanations.get("feature_importance", [])[:5], 1):
                print(f"  {i}. {factor.get('feature', 'Unknown')} - Importance: {factor.get('importance', 'N/A')}")
            
            print("\n" + "="*80)
            print("Demo completed successfully!")
            print("="*80)
            
        except Exception as e:
            logger.error("Demo failed", error=str(e))
            print(f"\nDemo failed: {e}")
            return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
