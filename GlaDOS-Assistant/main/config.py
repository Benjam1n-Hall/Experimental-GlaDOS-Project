"""Loads private settings from .env."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_env = os.path.join(BASE_DIR, ".env")
if os.path.exists(_env):
    with open(_env, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get(name, default=""):
    return os.environ.get(name) or default


RESOURCES_DIR = get("RESOURCES_DIR", os.path.join(BASE_DIR, "resources"))
