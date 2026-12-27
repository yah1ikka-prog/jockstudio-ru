"""Режет на части все сценарии, у которых ещё нет перевода."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for m in json.load(open(os.path.join(ROOT, "work", "scripts.json"), encoding="utf-8")):
    name = m["file"][:-5]
    if m["texts"] == 0 or os.path.exists(os.path.join(ROOT, "translation", name + ".txt")):
        continue
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "chunks.py"), name, "300"], check=True)
