"""读取配置：.env 里的密钥，config/ 里的画像和播报设置。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(os.environ.get("AGENT_HOME", Path(__file__).resolve().parent.parent))
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"

load_dotenv(ROOT / ".env")


@dataclass
class Settings:
    profile: str
    briefing: dict
    data_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "agent.db"

    @property
    def inbox_dir(self) -> Path:
        return self.data_dir / "inbox"

    @property
    def briefings_dir(self) -> Path:
        return self.data_dir / "briefings"


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def load_settings(config_dir: Path = CONFIG_DIR, data_dir: Path = DATA_DIR) -> Settings:
    profile = (config_dir / "profile.md").read_text(encoding="utf-8")
    briefing = yaml.safe_load((config_dir / "briefing.yaml").read_text(encoding="utf-8")) or {}
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "inbox").mkdir(exist_ok=True)
    (data_dir / "briefings").mkdir(exist_ok=True)
    return Settings(profile=profile, briefing=briefing, data_dir=data_dir)
