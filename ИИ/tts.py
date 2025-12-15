# tts.py
from __future__ import annotations
import threading
import queue
import logging
import pyttsx3


class TTS:
    """
    Безопасный для потоков TTS-менеджер. Один рабочий поток обслуживает очередь сообщений.
    """

    def __init__(self, rate: int = 170, volume: float = 0.95, preferred_langs: list[str] | None = None) -> None:
        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", rate)
        self._engine.setProperty("volume", volume)
        self._lock = threading.Lock()
        self._q: "queue.Queue[str]" = queue.Queue(maxsize=128)
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._stop = threading.Event()
        self._prefer = [s.lower() for s in (preferred_langs or [])]
        self._select_voice()

    def _select_voice(self) -> None:
        try:
            voices = self._engine.getProperty("voices")
            for v in voices:
                vid = str(v.id).lower()
                if any(lang in vid for lang in self._prefer):
                    self._engine.setProperty("voice", v.id)
                    logging.info(f"TTS: выбран голос {v.name}")
                    return
            logging.info("TTS: русский голос не найден, используем системный")
        except Exception:
            logging.exception("TTS: ошибка выбора голоса")

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        # Положим пустую строку, чтобы worker проснулся и завершился
        self._q.put_nowait("")

    def say(self, text: str) -> None:
        try:
            self._q.put_nowait(text)
        except queue.Full:
            logging.warning("TTS: очередь заполнена, пропуск сообщения")

    def update(self, rate: int | None = None, volume: float | None = None) -> None:
        with self._lock:
            if rate is not None:
                self._engine.setProperty("rate", rate)
            if volume is not None:
                self._engine.setProperty("volume", volume)

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                text = self._q.get(timeout=0.5)
            except queue.Empty:
                continue
            if not text:
                continue
            with self._lock:
                try:
                    self._engine.stop()
                    self._engine.say(text)
                    self._engine.runAndWait()
                except Exception:
                    logging.exception("TTS: ошибка озвучивания")
