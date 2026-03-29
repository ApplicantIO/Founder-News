"""
run_poll.py — Bot polling uchun entry point.
GitHub Actions tomonidan chaqiriladi.
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from src.bot_commands import poll

if __name__ == "__main__":
    asyncio.run(poll(duration_seconds=240))
