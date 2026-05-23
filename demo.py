#!/usr/bin/env python3
"""
Google I/O Hackathon Demo Script
Multi-Agent Code Review System
Run this to see the system in action
"""

import asyncio
import sys
import os

from gemini_managed_agents import GeminiManagedAgentsService


async def demo_vulnerable_code():
    """Demo with vulnerable code"""
    print("\n" + "=" * 70)
    print("🔴 DEMO 1: Vulnerable Code (Should find security issues)")
    print("=" * 70)

    vulnerable_code = """
def authenticate_user(username, password):
    query = "SELECT * FROM users WHERE username = '" + username + "' AND password = '" + password + "'"
    import sqlite3
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute(query)  # SQL INJECTION!
    user = cursor.fetchone()
    return user is not None
"""

    print("\n📝 Code to analyze:")
    print(vulnerable_code)

    try:
        service = GeminiManagedAgentsService()
        print("\n⏳ Running 4 agents in parallel...")
        result = await service.analyze_code(vulnerable_code, language="python", file_name="auth.py")

        print(f"\n✅ Analysis complete!")
        print(f"\n📊 Summary:")
        print(f"   Total findings: {result['summary']['total_findings']}")
        print(f"   Critical: {result['summary']['critical_issues']}")
        print(f"   High: {result['summary']['high_issues']}")
        print(f"   Agents completed: {result['summary']['agents_completed']}/4")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("Make sure GOOGLE_API_KEY is set!")


async def demo_clean_code():
    """Demo with clean code"""
    print("\n" + "=" * 70)
    print("🟢 DEMO 2: Clean Code (Should find minimal issues)")
    print("=" * 70)

    clean_code = """
def calculate_factorial(n):
    '''Calculate factorial of n recursively.'''
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0 or n == 1:
        return 1
    return n * calculate_factorial(n - 1)
"""

    print("\n📝 Code to analyze:")
    print(clean_code)

    try:
        service = GeminiManagedAgentsService()
        print("\n⏳ Running 4 agents in parallel...")
        result = await service.analyze_code(clean_code, language="python", file_name="math.py")

        print(f"\n✅ Analysis complete!")
        print(f"\n📊 Summary:")
        print(f"   Total findings: {result['summary']['total_findings']}")
        print(f"   Agents completed: {result['summary']['agents_completed']}/4")

    except Exception as e:
        print(f"\n❌ Error: {e}")


async def main():
    """Run all demos"""
    print("\n" + "=" * 70)
    print("🔍 Multi-Agent Code Review Demo")
    print("Google I/O Hackathon 2025")
    print("=" * 70)

    # Check for API key
    if not os.getenv("GOOGLE_API_KEY"):
        print("\n❌ Error: GOOGLE_API_KEY environment variable not set")
        print("Set it with: export GOOGLE_API_KEY='your-key'")
        sys.exit(1)

    print(f"\n✅ GOOGLE_API_KEY is configured")

    # Run demos
    await demo_vulnerable_code()
    await demo_clean_code()

    print("\n" + "=" * 70)
    print("✅ All demos completed!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
