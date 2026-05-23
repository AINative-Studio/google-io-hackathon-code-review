"""
Tests for Multi-Agent Code Review System
"""

import pytest
import asyncio
from unittest.mock import patch, MagicMock
from gemini_managed_agents import GeminiManagedAgentsService
import json
import os


@pytest.fixture
def sample_code():
    """Sample Python code for testing"""
    return """
def calculate_sum(numbers):
    total = 0
    for i in range(len(numbers)):
        total += numbers[i]
    return total
"""


@pytest.fixture
def mock_gemini_response():
    """Mock Gemini API response"""
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps([
                                {
                                    "severity": "high",
                                    "type": "Inefficient Loop",
                                    "description": "Using range(len()) instead of direct iteration",
                                    "fix": "Use: for num in numbers",
                                }
                            ])
                        }
                    ]
                },
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 500,
            "candidatesTokenCount": 200,
            "totalTokenCount": 700,
        },
    }


@pytest.mark.asyncio
async def test_service_initialization():
    """Test service can be initialized"""
    with patch.dict(os.environ, {"GOOGLE_API_KEY": "test-key"}):
        service = GeminiManagedAgentsService(api_key="test-key")
        assert service.api_key == "test-key"


@pytest.mark.asyncio
async def test_missing_api_key():
    """Test initialization fails without API key"""
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(ValueError):
            GeminiManagedAgentsService()


@pytest.mark.asyncio
async def test_analyze_code_structure(sample_code, mock_gemini_response):
    """Test that analyze_code returns correct structure"""
    with patch.dict(os.environ, {"GOOGLE_API_KEY": "test-key"}):
        service = GeminiManagedAgentsService(api_key="test-key")

        mock_response = MagicMock()
        mock_response.json = MagicMock(return_value=mock_gemini_response)

        async def mock_post(*args, **kwargs):
            return mock_response

        with patch.object(service.client, "post", side_effect=mock_post):
            result = await service.analyze_code(sample_code, language="python", file_name="test.py")

            assert result["file_name"] == "test.py"
            assert result["language"] == "python"
            assert "timestamp" in result
            assert "analysis" in result
            assert "summary" in result


@pytest.mark.asyncio
async def test_summary_generation(sample_code):
    """Test summary generation counts issues by severity"""
    with patch.dict(os.environ, {"GOOGLE_API_KEY": "test-key"}):
        service = GeminiManagedAgentsService(api_key="test-key")

        analysis_results = {
            "security": {
                "status": "success",
                "findings": [
                    {"severity": "critical"},
                    {"severity": "high"},
                ],
            },
            "performance": {
                "status": "success",
                "findings": [{"severity": "medium"}],
            },
            "style": {
                "status": "success",
                "findings": [],
            },
            "complexity": {
                "status": "success",
                "findings": [{"severity": "low"}],
            },
        }

        summary = service._generate_summary(analysis_results)

        assert summary["agents_completed"] == 4
        assert summary["total_findings"] == 4
        assert summary["critical_issues"] == 1
        assert summary["high_issues"] == 1
        assert summary["medium_issues"] == 1
        assert summary["low_issues"] == 1


@pytest.mark.asyncio
async def test_multi_language_support(mock_gemini_response):
    """Test code review works with different programming languages"""
    languages = [
        ("javascript", "function test() { return 42; }"),
        ("java", "public class Test { public int getValue() { return 42; } }"),
        ("go", "func main() { fmt.Println(42) }"),
    ]

    with patch.dict(os.environ, {"GOOGLE_API_KEY": "test-key"}):
        service = GeminiManagedAgentsService(api_key="test-key")

        mock_response = MagicMock()
        mock_response.json = MagicMock(return_value=mock_gemini_response)

        async def mock_post(*args, **kwargs):
            return mock_response

        with patch.object(service.client, "post", side_effect=mock_post):
            for lang, code in languages:
                result = await service.analyze_code(code, language=lang)
                assert result["language"] == lang


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=.", "--cov-report=term-missing"])
