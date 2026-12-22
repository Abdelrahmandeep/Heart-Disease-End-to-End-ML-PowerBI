"""
Tests for Analytics Service and Model Performance Benchmarks.
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_model_performance_endpoint():
    """Test /api/analytics/model-performance returns LightGBM metrics."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/analytics/model-performance")
        assert response.status_code == 200
        data = response.json()
        assert data["model_name"] == "LightGBM V2 (Optuna-Tuned)"
        assert data["roc_auc"] == 0.8404
        assert data["recall"] == 0.8057
        assert data["threshold"] == 0.4922


@pytest.mark.asyncio
async def test_feature_importance_endpoint():
    """Test /api/analytics/feature-importance returns top features."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/analytics/feature-importance")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 15
        assert data[0]["feature"] == "Age_Numeric"
        assert data[0]["rank"] == 1
