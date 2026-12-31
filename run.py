#!/usr/bin/env python3
"""Ponto de entrada: `python3 run.py` e abra http://127.0.0.1:8000"""
import os

from app.server import run

if __name__ == "__main__":
    run(host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8000")))
