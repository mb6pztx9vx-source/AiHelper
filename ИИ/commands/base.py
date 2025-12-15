# commands/base.py
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum, IntEnum
from typing import Protocol, Optional, List, Dict, Callable
from ..config import AppConfig
import logging


class CommandType(Enum):
    SYSTEM = "system"
    APPLICATION = "application"
    INFORMATION = "information"
    MEDIA = "media"
    UTILITY = "utility"
    ASSISTANT = "assistant"
    BROWSER = "browser"


class CommandPriority(IntEnum):
    HIGH = 3
    MEDIUM = 2
    LOW = 1


@dataclass
class CommandContext:
    text: str
    timestamp: float
    source: str  # "voice" | "text"
    config: "AppConfig"  # из config.py


class Command(Protocol):
    """
    Интерфейс команды: match -> score/priority, execute -> str | None
    """

    def match(self, ctx: CommandContext) -> int:
        ...

    def execute(self, ctx: CommandContext) -> Optional[str]:
        ...

    @property
    def type(self) -> CommandType:
        ...

    @property
    def priority(self) -> CommandPriority:
        ...


class CommandRegistry:
    """
    Реестр команд, поддерживает регистрацию и поиск лучшего матча.
    """
    def __init__(self) -> None:
        self._commands: List[Command] = []

    def register(self, command: Command) -> None:
        self._commands.append(command)
        logging.debug(f"CommandRegistry: зарегистрирована команда {command.__class__.__name__}")

    def find_best(self, ctx: CommandContext) -> Optional[Command]:
        best: Optional[Command] = None
        best_score = 0
        best_prio = 0
        for cmd in self._commands:
            score = cmd.match(ctx)
            if score > 0:
                prio = int(cmd.priority)
                if score > best_score or (score == best_score and prio > best_prio):
                    best = cmd
                    best_score = score
                    best_prio = prio
        return best
