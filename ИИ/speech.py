# speech.py
from __future__ import annotations
import threading
import logging
import time
import speech_recognition as sr
from typing import Optional
import queue


class SpeechRecognizer:
    """
    Менеджер распознавания речи на базе speech_recognition, с одним фоновым потоком.
    """

    def __init__(
        self,
        energy_threshold: int,
        pause_threshold: float,
        dynamic_energy: bool,
        language: str,
        awake_word: str,
        need_awake_word: bool,
        out_queue: "queue.Queue[str]",
        stop_event: threading.Event
    ) -> None:
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = energy_threshold
        self.recognizer.pause_threshold = pause_threshold
        self.recognizer.dynamic_energy_threshold = dynamic_energy

        self.language = language
        self.awake_word = awake_word
        self.need_awake_word = need_awake_word

        self._mic = sr.Microphone()
        self._out = out_queue
        self._stop = stop_event
        self._thread = threading.Thread(target=self._worker, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        # Ничего активного, поток завершится по stop_event
        pass

    def update_config(self, energy_threshold: int, pause_threshold: float, awake_word: str, need_awake_word: bool) -> None:
        self.recognizer.energy_threshold = energy_threshold
        self.recognizer.pause_threshold = pause_threshold
        self.awake_word = awake_word
        self.need_awake_word = need_awake_word

    def _worker(self) -> None:
        with self._mic as source:
            # Калибровка на шум
            try:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
            except Exception:
                logging.exception("ASR: ошибка калибровки микрофона")

            while not self._stop.is_set():
                try:
                    audio = self.recognizer.listen(source, timeout=None, phrase_time_limit=5)
                except Exception:
                    logging.exception("ASR: ошибка записи аудио")
                    time.sleep(0.5)
                    continue

                try:
                    text = self.recognizer.recognize_google(audio, language=self.language)
                    text = text.lower().strip()
                    logging.debug(f"ASR: распознано: {text}")

                    if not self.need_awake_word or self.awake_word in text:
                        if self.need_awake_word:
                            text = text.replace(self.awake_word, "").strip()
                        try:
                            self._out.put_nowait(text)
                        except queue.Full:
                            logging.warning("ASR: очередь команд заполнена")
                except sr.UnknownValueError:
                    # молча пропускаем
                    continue
                except sr.RequestError:
                    logging.warning("ASR: ошибка сети")
                    time.sleep(1.0)
                except Exception:
                    logging.exception("ASR: ошибка распознавания")
