#!/usr/bin/env python3
"""
Simple script to generate documents using OpenAI-compatible API.
Set OPENAI_API_KEY in environment. Adjust MODEL, TEMPERATURE as needed.
Saves outputs to outputs/<slug>_<timestamp>.txt
"""
import os
import sys
import time
import json
from pathlib import Path
import argparse
import requests

API_URL = os.environ.get("OPENAI_API_URL", "https://api.openai.com/v1/chat/completions")
API_KEY = os.environ.get("OPENAI_API_KEY")
MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")  # change as available

if not API_KEY:
    print("Please set OPENAI_API_KEY in environment.", file=sys.stderr)
    sys.exit(1)

def call_model(system_prompt, user_prompt, max_tokens=1500, temperature=0.2):
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    resp = requests.post(API_URL, headers=headers, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    # Adjust based on API response format
    return data["choices"][0]["message"]["content"]

def save_output(text, out_dir="outputs", prefix="doc"):
    Path(out_dir).mkdir(exist_ok=True)
    ts = int(time.time())
    filename = Path(out_dir) / f"{prefix}_{ts}.txt"
    filename.write_text(text, encoding="utf-8")
    return filename

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True, help="Short title or slug for the doc.")
    parser.add_argument("--prompt-file", help="Path to a file containing the user prompt.")
    args = parser.parse_args()
    if args.prompt_file:
        user_prompt = Path(args.prompt_file).read_text()
    else:
        print("Reading prompt from stdin. End with EOF (Ctrl+D).")
        user_prompt = sys.stdin.read()

    system_prompt = "You are a helpful, accurate scientific writing assistant. Say when you are unsure."
    print("Calling model...")
    out = call_model(system_prompt, user_prompt)
    out_path = save_output(out, prefix=args.title.replace(" ", "_"))
    print(f"Saved output to {out_path}")

if __name__ == "__main__":
    main()
