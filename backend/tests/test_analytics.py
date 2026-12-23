"""
Tests for Analytics Endpoints (Dynamic Verified Artifacts, No Hardcoded Metrics).
"""
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_model_performance_endpoint():
    """Test /api/analytics/model-performance returns dynamic schema cleanly."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/analytics/model-performance")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("verified", "pending_final_test")
        assert "model_name" in data
        assert "threshold" in data
        if data["status"] == "verified":
            assert 0.0 <= data["roc_auc"] <= 1.0
            assert 0.0 <= data["pr_auc"] <= 1.0
            assert 0.0 <= data["recall"] <= 1.0
            assert 0.0 <= data["brier"] <= 1.0
            assert 0.0 <= data["threshold"] <= 1.0


@pytest.mark.asyncio
async def test_feature_importance_endpoint():
    """Test /api/analytics/feature-importance returns a ranked list (empty until synced)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/analytics/feature-importance")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        if data:
            assert data[0]["rank"] == 1
            assert "feature" in data[0]
            assert "importance" in data[0]
