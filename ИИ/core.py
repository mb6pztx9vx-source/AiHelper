# core.py
from __future__ import annotations
import threading
import queue
import time
import logging
from typing import Optional
from config import AppConfig
from speech import SpeechRecognizer
from tts import TTS
from commands.base import CommandRegistry, CommandContext
from intent import IntentClassifier


class AssistantCore:
    """
    Центральный оркестратор. Управляет потоками ASR/TTS, диспетчером команд,
    конфигом и graceful shutdown.
    """

    def __init__(self, config_path: str = "assistant_config.json") -> None:
        self.config = AppConfig.load(config_path)
        self.events = {
            "stop": threading.Event()
        }
        self.command_queue: "queue.Queue[str]" = queue.Queue(maxsize=256)
        self.tts = TTS(rate=self.config.voice_rate, volume=self.config.voice_volume, preferred_langs=["ru", "russian", "russia"])
        self.asr = SpeechRecognizer(
            energy_threshold=self.config.energy_threshold,
            pause_threshold=self.config.pause_threshold,
            dynamic_energy=True,
            language="ru-RU",
            awake_word=self.config.awake_word,
            need_awake_word=self.config.need_awake_word,
            out_queue=self.command_queue,
            stop_event=self.events["stop"],
        )
        self.registry = CommandRegistry()
        self.intent = IntentClassifier(self.registry)
        self._setup_logging()
        self._load_plugins()

    def _setup_logging(self) -> None:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
        # Дополнительно можно добавить RotatingFileHandler при желании

    def _load_plugins(self) -> None:
        """
        Регистрация встроенных и внешних команд.
        Можно динамически загружать модули из папки commands/ через importlib.
        """
        from commands import builtin  # noqa: F401  # импорт вызывает регистрацию
        # TODO: При желании: динамическая загрузка .py из commands/ через importlib

    def start(self) -> None:
        self.tts.start()
        self.asr.start()
        self.tts.say("Голосовой помощник запущен и готов к работе!")

        try:
            while not self.events["stop"].is_set():
                # Hot-reload конфига (простая проверка mtime)
                if self.config.try_reload():
                    self.tts.update(rate=self.config.voice_rate, volume=self.config.voice_volume)
                    self.asr.update_config(
                        energy_threshold=self.config.energy_threshold,
                        pause_threshold=self.config.pause_threshold,
                        awake_word=self.config.awake_word,
                        need_awake_word=self.config.need_awake_word
                    )

                try:
                    cmd_text = self.command_queue.get(timeout=0.5)
                except queue.Empty:
                    continue

                ctx = CommandContext(
                    text=cmd_text,
                    timestamp=time.time(),
                    source="voice",
                    config=self.config
                )

                command = self.intent.match(ctx)
                if command:
                    try:
                        response = command.execute(ctx)
                        if response:
                            self.tts.say(response)
                    except Exception as exc:
                        logging.exception("Ошибка выполнения команды")
                        self.tts.say(f"Ошибка выполнения команды: {exc}")
                else:
                    self.tts.say("Извините, я не понял команду. Повторите или уточните.")

        except KeyboardInterrupt:
            self.tts.say("Завершаю работу")
        finally:
            self.stop()

    def stop(self) -> None:
        self.events["stop"].set()
        self.asr.stop()
        self.tts.stop()
        logging.info("AssistantCore: остановлен")
