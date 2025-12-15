# commands/registry_helper.py
from __future__ import annotations
from typing import Callable
from commands.base import CommandRegistry, Command

# Глобальный реестр (упрощение для примера)
_global_registry: CommandRegistry | None = None


def set_registry(reg: CommandRegistry) -> None:
    global _global_registry
    _global_registry = reg


def register(cls: type[Command]) -> type[Command]:
    """
    Декоратор для автоматической регистрации команд при импорте модуля.
    """
    if _global_registry is not None:
        _global_registry.register(cls())  # type: ignore
    return cls
