"""
Gemini Managed Agents Service for Multi-Agent Code Review
Implements parallel agent orchestration for real-time code analysis
"""

import asyncio
import json
from typing import Dict, List, Optional, Any
import logging
import httpx
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class GeminiManagedAgentsService:
    """
    Orchestrates Gemini Managed Agents for parallel code analysis
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY environment variable required")
        self.base_url = "https://generativelanguage.googleapis.com/v1"
        self.client = httpx.AsyncClient(timeout=120.0)

    async def analyze_code(
        self, code: str, language: str = "python", file_name: str = "code"
    ) -> Dict[str, Any]:
        """
        Orchestrate parallel agents to analyze code
        
        Agents run concurrently:
        1. Security Agent - finds vulnerabilities, SQL injection, XSS, etc
        2. Performance Agent - identifies bottlenecks, inefficiencies
        3. Style Agent - checks naming, style, PEP8/linting
        4. Complexity Agent - analyzes cyclomatic complexity, refactoring needs

        Args:
            code: Source code to analyze
            language: Programming language
            file_name: Name of the file being analyzed

        Returns:
            Aggregated analysis from all agents
        """
        # Create parallel agent tasks
        tasks = [
            self._security_agent(code, language, file_name),
            self._performance_agent(code, language, file_name),
            self._style_agent(code, language, file_name),
            self._complexity_agent(code, language, file_name),
        ]

        # Execute all agents in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle any errors
        analysis_results = {}
        for i, result in enumerate(results):
            agent_name = ["security", "performance", "style", "complexity"][i]
            if isinstance(result, Exception):
                logger.error(f"Agent {agent_name} failed: {result}")
                analysis_results[agent_name] = {
                    "status": "error",
                    "findings": [],
                    "error": str(result),
                }
            else:
                analysis_results[agent_name] = result

        # Return aggregated results
        return {
            "file_name": file_name,
            "language": language,
            "timestamp": datetime.utcnow().isoformat(),
            "analysis": analysis_results,
            "summary": self._generate_summary(analysis_results),
        }

    async def _security_agent(
        self, code: str, language: str, file_name: str
    ) -> Dict[str, Any]:
        """Security analysis agent"""
        prompt = f"""Analyze this {language} code for security vulnerabilities.
        Look for:
        - SQL injection risks
        - XSS vulnerabilities
        - Command injection
        - Hardcoded credentials
        - Unsafe deserialization
        - Missing input validation
        - Insecure cryptography
        - Authentication/authorization flaws
        
        Return JSON with 'severity' (critical/high/medium/low), 'type', 'line', 'description', 'fix'.
        
        Code:
        ```{language}
        {code}
        ```"""

        return await self._call_gemini_agent(prompt, "Security Review")

    async def _performance_agent(
        self, code: str, language: str, file_name: str
    ) -> Dict[str, Any]:
        """Performance analysis agent"""
        prompt = f"""Analyze this {language} code for performance issues.
        Look for:
        - Inefficient algorithms (O(n²) when O(n) possible)
        - Unnecessary loops or iterations
        - Memory leaks
        - N+1 queries
        - Blocking operations
        - Inefficient data structures
        - Lack of caching
        
        Return JSON with 'type', 'line', 'impact' (high/medium/low), 'description', 'suggestion'.
        
        Code:
        ```{language}
        {code}
        ```"""

        return await self._call_gemini_agent(prompt, "Performance Review")

    async def _style_agent(
        self, code: str, language: str, file_name: str
    ) -> Dict[str, Any]:
        """Code style and linting agent"""
        prompt = f"""Review this {language} code for style and formatting issues.
        Check:
        - Naming conventions (camelCase vs snake_case)
        - Code formatting and indentation
        - Line length
        - Comment quality and documentation
        - PEP8/style guide compliance
        - Unnecessary complexity
        - Code duplication
        
        Return JSON with 'type', 'line', 'severity' (error/warning/info), 'description', 'fix'.
        
        Code:
        ```{language}
        {code}
        ```"""

        return await self._call_gemini_agent(prompt, "Style Review")

    async def _complexity_agent(
        self, code: str, language: str, file_name: str
    ) -> Dict[str, Any]:
        """Code complexity analysis agent"""
        prompt = f"""Analyze this {language} code for complexity and maintainability.
        Evaluate:
        - Cyclomatic complexity
        - Function/method length
        - Nesting depth
        - Number of parameters
        - Cognitive complexity
        - Test coverage needs
        - Refactoring opportunities
        
        Return JSON with 'metric', 'value', 'threshold', 'status' (pass/warning/fail), 'suggestion'.
        
        Code:
        ```{language}
        {code}
        ```"""

        return await self._call_gemini_agent(prompt, "Complexity Review")

    async def _call_gemini_agent(self, prompt: str, agent_name: str) -> Dict[str, Any]:
        """
        Call Gemini 3.5 Flash with the prompt
        """
        try:
            url = f"{self.base_url}/models/gemini-3.5-flash:generateContent?key={self.api_key}"

            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": prompt}],
                    }
                ],
                "generationConfig": {
                    "temperature": 0.3,  # Low temp for consistent analysis
                    "maxOutputTokens": 2048,
                },
            }

            response = await self.client.post(url, json=payload)
            response.raise_for_status()

            data = response.json()

            # Extract response content
            content = ""
            if "candidates" in data and len(data["candidates"]) > 0:
                candidate = data["candidates"][0]
                if "content" in candidate and "parts" in candidate["content"]:
                    parts = candidate["content"]["parts"]
                    content = " ".join([part.get("text", "") for part in parts])

            # Parse JSON from response
            try:
                # Extract JSON from markdown code blocks if present
                if "```json" in content:
                    json_start = content.find("```json") + 7
                    json_end = content.find("```", json_start)
                    json_str = content[json_start:json_end].strip()
                elif "```" in content:
                    json_start = content.find("```") + 3
                    json_end = content.find("```", json_start)
                    json_str = content[json_start:json_end].strip()
                else:
                    json_str = content

                findings = json.loads(json_str)
                return {
                    "status": "success",
                    "findings": findings if isinstance(findings, list) else [findings],
                }
            except json.JSONDecodeError:
                return {
                    "status": "success",
                    "findings": [{"raw_analysis": content}],
                }

        except Exception as e:
            logger.error(f"Gemini agent {agent_name} error: {e}")
            return {
                "status": "error",
                "findings": [],
                "error": str(e),
            }

    def _generate_summary(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary statistics from all agents"""
        summary = {
            "total_findings": 0,
            "critical_issues": 0,
            "high_issues": 0,
            "medium_issues": 0,
            "low_issues": 0,
            "agents_completed": 0,
            "agents_failed": 0,
        }

        for agent_name, result in analysis_results.items():
            if result.get("status") == "success":
                summary["agents_completed"] += 1
            else:
                summary["agents_failed"] += 1

            findings = result.get("findings", [])
            summary["total_findings"] += len(findings)

            # Count severity levels
            for finding in findings:
                severity = finding.get("severity", "").lower()
                if severity == "critical":
                    summary["critical_issues"] += 1
                elif severity == "high":
                    summary["high_issues"] += 1
                elif severity == "medium":
                    summary["medium_issues"] += 1
                elif severity == "low":
                    summary["low_issues"] += 1

        return summary
