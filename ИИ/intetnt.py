# intent.py
from __future__ import annotations
from commands.base import CommandRegistry, CommandContext, Command


class IntentClassifier:
    """
    Простая rule-based классификация: ищем лучшую команду по score и priority.
    Готово к замене на NLP/LLM позже.
    """
    def __init__(self, registry: CommandRegistry) -> None:
        self.registry = registry

    def match(self, ctx: CommandContext) -> Command | None:
        return self.registry.find_best(ctx)
