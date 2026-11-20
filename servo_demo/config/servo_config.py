# servo_demo/config/servo_config.py
"""
Configuration loader for the servo demo.
All hardware-specific constants live in servo_config.json.
Modify servo_config.json to match your physical drive setup.
"""

import json
import os
import sys
from typing import Any

# Allow importing logging_config from parent project when running standalone
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

try:
    from logging_config import get_logger
    logger = get_logger(__name__)
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

_DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "servo_config.json")
_config_cache: dict | None = None


def load_config(path: str | None = None) -> dict:
    """Load and cache the servo configuration from JSON."""
    global _config_cache
    if _config_cache is not None:
        return _config_cache

    cfg_path = path or _DEFAULT_CONFIG_PATH
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            _config_cache = json.load(f)
        logger.info("Servo config loaded from %s", cfg_path)
    except Exception as e:
        logger.warning("Could not load servo config from %s: %s. Using empty config.", cfg_path, e)
        _config_cache = {}
    return _config_cache


def get(section: str, key: str, default: Any = None) -> Any:
    """Get a config value by section and key."""
    cfg = load_config()
    return cfg.get(section, {}).get(key, default)


def get_all() -> dict:
    """Return the full config dict."""
    return load_config()


def reload() -> dict:
    """Force reload of config from disk."""
    global _config_cache
    _config_cache = None
    return load_config()
