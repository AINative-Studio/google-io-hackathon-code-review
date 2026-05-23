#!/usr/bin/env python3
"""
Multi-Agent Code Review System
Google I/O Hackathon 2025

Main FastAPI server for code review endpoint.
All agents run in parallel for ~2-3s total analysis time.
"""

import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from gemini_managed_agents import GeminiManagedAgentsService
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Multi-Agent Code Review",
    description="Real-time code analysis with Gemini 3.5 Flash + Managed Agents",
    version="1.0.0",
)


# Request/Response schemas
class CodeReviewRequest(BaseModel):
    """Code review request"""
    code: str
    language: str = "python"
    file_name: str = "code"


class CodeReviewResponse(BaseModel):
    """Code review response"""
    file_name: str
    language: str
    timestamp: str
    analysis: dict
    summary: dict


# Routes
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "🔍 Multi-Agent Code Review API",
        "endpoints": [
            "POST /code-review - Submit code for analysis",
            "GET /health - Health check",
        ],
    }


@app.get("/health")
async def health():
    """Health check"""
    return {"status": "ok"}


@app.post("/code-review", response_model=CodeReviewResponse)
async def review_code(request: CodeReviewRequest):
    """
    Submit code for multi-agent review
    
    All 4 agents run in parallel:
    - Security agent (finds vulnerabilities)
    - Performance agent (finds inefficiencies)
    - Style agent (checks code style)
    - Complexity agent (analyzes complexity)
    
    Returns aggregated analysis from all agents.
    """
    try:
        # Initialize service
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable not set")

        service = GeminiManagedAgentsService(api_key=api_key)

        # Run analysis (all agents in parallel)
        logger.info(f"Analyzing {request.file_name} ({request.language})...")
        result = await service.analyze_code(
            code=request.code,
            language=request.language,
            file_name=request.file_name,
        )

        logger.info(f"Analysis complete: {result['summary']['total_findings']} findings")
        return CodeReviewResponse(**result)

    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=f"Code review failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    # Run server
    print("\n" + "=" * 70)
    print("🚀 Multi-Agent Code Review Server Starting")
    print("=" * 70)
    print(f"API Key configured: {'✓' if os.getenv('GOOGLE_API_KEY') else '✗'}")
    print(f"Server running at: http://localhost:8000")
    print(f"Docs at: http://localhost:8000/docs")
    print("=" * 70 + "\n")

    uvicorn.run(app, host="0.0.0.0", port=8000)
