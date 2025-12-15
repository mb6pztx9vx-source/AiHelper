# config.py
from __future__ import annotations
import json
import os
import time
from dataclasses import dataclass, field
from typing import Dict


@dataclass
class AppConfig:
    energy_threshold: int = 300
    pause_threshold: float = 0.8
    voice_rate: int = 170
    voice_volume: float = 0.95
    awake_word: str = "ассистент"
    need_awake_word: bool = False
    program_paths: Dict[str, str] = field(default_factory=lambda: {
        "steam": r"C:\Program Files (x86)\Steam\steam.exe",
        "vscode": r"C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        "telegram": r"C:\Users\%USERNAME%\AppData\Roaming\Telegram Desktop\Telegram.exe",
        "discord": r"C:\Users\%USERNAME%\AppData\Local\Discord\app-*\Discord.exe",
        "spotify": r"C:\Users\%USERNAME%\AppData\Roaming\Spotify\Spotify.exe"
    })
    custom_commands: Dict[str, str] = field(default_factory=lambda: {
        "рабочий стол": "explorer.exe",
        "диспетчер задач": "taskmgr.exe",
        "проводник": "explorer.exe",
        "настройки": "ms-settings:"
    })

    _path: str = field(default="assistant_config.json", repr=False)
    _mtime: float = field(default=0.0, repr=False)

    @classmethod
    def load(cls, path: str) -> "AppConfig":
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg = cls(**cls._validate(data))
            cfg._path = path
            cfg._mtime = os.path.getmtime(path)
            return cfg
        cfg = cls()
        cfg._path = path
        return cfg

    def save(self) -> None:
        data = self.__dict__.copy()
        # скрытые технические поля не сохраняем
        data.pop("_path", None)
        data.pop("_mtime", None)
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self._mtime = os.path.getmtime(self._path)

    def try_reload(self) -> bool:
        if not os.path.exists(self._path):
            return False
        mtime = os.path.getmtime(self._path)
        if mtime > self._mtime:
            # перезагрузка
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
            validated = self._validate(data)
            for k, v in validated.items():
                setattr(self, k, v)
            self._mtime = mtime
            return True
        return False

    @staticmethod
    def _validate(data: Dict) -> Dict:
        # Простейшая схема валидации. Можно расширить под нужды.
        data = dict(data)
        data["energy_threshold"] = int(data.get("energy_threshold", 300))
        data["pause_threshold"] = float(data.get("pause_threshold", 0.8))
        data["voice_rate"] = int(data.get("voice_rate", 170))
        data["voice_volume"] = float(data.get("voice_volume", 0.95))
        data["awake_word"] = str(data.get("awake_word", "ассистент"))
        data["need_awake_word"] = bool(data.get("need_awake_word", False))
        data["program_paths"] = dict(data.get("program_paths", {}))
        data["custom_commands"] = dict(data.get("custom_commands", {}))
        return data
