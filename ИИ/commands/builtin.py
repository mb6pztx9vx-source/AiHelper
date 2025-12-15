# commands/builtin.py
from __future__ import annotations
import os
import glob
import webbrowser
import datetime
import pyautogui
import subprocess
from commands.base import Command, CommandType, CommandPriority, CommandContext
from config import AppConfig
from .registry_helper import register  # удобная утилита, см. ниже


class KeywordCommandMixin:
    keywords: tuple[str, ...] = ()

    def match(self, ctx: CommandContext) -> int:
        text = ctx.text
        return sum(1 for kw in self.keywords if kw in text)


@register
class StartProgramCommand(KeywordCommandMixin):
    type = CommandType.APPLICATION
    priority = CommandPriority.MEDIUM
    keywords = ("запусти", "открой", "включи", "запуск", "открыть", "steam", "стим", "telegram", "телеграм", "discord", "дискорд", "spotify", "спотифай", "vs code", "код", "visual studio", "студия")

    def execute(self, ctx: CommandContext):
        config: AppConfig = ctx.config
        text = ctx.text

        # custom commands
        for key, path in config.custom_commands.items():
            if key in text:
                os.system(path)
                return f"Выполняю: {key}"

        # program map
        program_map = {
            "steam": "steam", "стим": "steam",
            "visual studio": "vscode", "студия": "vscode", "код": "vscode",
            "telegram": "telegram", "телеграм": "telegram",
            "discord": "discord", "дискорд": "discord",
            "spotify": "spotify", "спотифай": "spotify",
        }

        for name, program in program_map.items():
            if name in text and program in config.program_paths:
                path = os.path.expandvars(config.program_paths[program])
                if "*" in path:
                    matches = glob.glob(path)
                    if matches:
                        path = matches[0]
                if os.path.exists(path):
                    os.startfile(path)  # Windows-only
                    return f"Запускаю {name}"
        return "Не могу найти эту программу. Добавьте её в настройки."


@register
class BrowserCommand(KeywordCommandMixin):
    type = CommandType.BROWSER
    priority = CommandPriority.LOW
    keywords = ("браузер", "гугл", "chrome", "интернет", "browser", "github", "гитхаб", "гит", "яндекс", "почта", "почту", "youtube", "ютуб", "видео", "ролики")

    def execute(self, ctx: CommandContext):
        text = ctx.text
        sites = {
            "гугл": "https://www.google.com",
            "яндекс": "https://yandex.ru",
            "почта": "https://mail.google.com",
            "почту": "https://mail.google.com",
            "гитхаб": "https://github.com",
            "github": "https://github.com",
            "гит": "https://github.com",
            "youtube": "https://youtube.com",
            "ютуб": "https://youtube.com",
        }
        for site_name, url in sites.items():
            if site_name in text:
                webbrowser.open(url)
                return f"Открываю {site_name}"
        webbrowser.open("https://www.google.com")
        return "Открываю браузер"


@register
class SearchWebCommand(KeywordCommandMixin):
    type = CommandType.BROWSER
    priority = CommandPriority.MEDIUM
    keywords = ("найди", "поиск", "гугли", "ищи", "найти", "bing", "яндекс")

    def execute(self, ctx: CommandContext):
        text = ctx.text
        # извлечение запроса
        query = text
        for phrase in ("найди", "поиск", "гугли", "ищи", "найти"):
            if phrase in query:
                query = query.replace(phrase, "").strip()
                break
        if not query:
            return "Что именно найти?"

        engine = "google"
        if "яндекс" in text:
            engine = "yandex"
        elif "bing" in text:
            engine = "bing"

        if engine == "yandex":
            url = f"https://yandex.ru/search/?text={query.replace(' ', '+')}"
        elif engine == "bing":
            url = f"https://www.bing.com/search?q={query.replace(' ', '+')}"
        else:
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        webbrowser.open(url)
        return f"Ищу '{query}' в {engine}"


@register
class SystemControlCommand(KeywordCommandMixin):
    type = CommandType.SYSTEM
    priority = CommandPriority.HIGH
    keywords = ("выключи", "перезагрузи", "перезагрузка", "выключение", "сон", "спящий", "гибернация", "отмени")

    def execute(self, ctx: CommandContext):
        text = ctx.text
        if "выключи" in text:
            if "отмени" in text:
                os.system("shutdown /a")
                return "Выключение отменено"
            os.system("shutdown /s /t 30")
            return "Выключаю компьютер через 30 секунд"
        if "перезагрузи" in text:
            os.system("shutdown /r /t 30")
            return "Перезагружаю через 30 секунд"
        if "сон" in text or "спящий" in text:
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
            return "Перевожу в спящий режим"
        if "гибернация" in text:
            os.system("shutdown /h")
            return "Перевожу в режим гибернации"
        return None


@register
class MediaControlCommand(KeywordCommandMixin):
    type = CommandType.MEDIA
    priority = CommandPriority.MEDIUM
    keywords = ("пауза", "останови", "продолжи", "продолжить", "следующий", "дальше", "предыдущий", "назад", "громче", "тише", "звук", "выключи", "включи")

    def execute(self, ctx: CommandContext):
        text = ctx.text
        if "пауза" in text or "останови" in text:
            pyautogui.press('playpause')
            return "Пауза"
        if "продолжи" in text or "продолжить" in text:
            pyautogui.press('playpause')
            return "Продолжаю"
        if "следующий" in text or "дальше" in text:
            pyautogui.press('nexttrack')
            return "Следующий трек"
        if "предыдущий" in text or "назад" in text:
            pyautogui.press('prevtrack')
            return "Предыдущий трек"
        if "громче" in text:
            pyautogui.press('volumeup')
            return "Увеличиваю громкость"
        if "тише" in text:
            pyautogui.press('volumedown')
            return "Уменьшаю громкость"
        if "звук" in text and ("выключи" in text or "включи" in text):
            pyautogui.press('volumemute')
            return "Переключаю звук"
        return None


@register
class UtilitiesCommand(KeywordCommandMixin):
    type = CommandType.UTILITY
    priority = CommandPriority.LOW
    keywords = ("калькулятор", "блокнот", "камера", "фото", "скриншот", "снимок")

    def execute(self, ctx: CommandContext):
        text = ctx.text
        if "калькулятор" in text:
            subprocess.Popen("calc.exe")
            return "Калькулятор открыт"
        if "блокнот" in text:
            subprocess.Popen("notepad.exe")
            return "Блокнот открыт"
        if "камера" in text or "фото" in text:
            try:
                subprocess.Popen("microsoft.windows.camera:")
                return "Открываю камеру"
            except Exception:
                return "Не удалось открыть камеру"
        if "скриншот" in text or "снимок" in text:
            try:
                import os
                screenshot = pyautogui.screenshot()
                desktop = os.path.join(os.path.expanduser("~"), "Desktop")
                fname = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                screenshot.save(os.path.join(desktop, fname))
                return f"Скриншот сохранён на рабочем столе как {fname}"
            except Exception:
                return "Не удалось сделать скриншот"
        return None


@register
class InformationCommand(KeywordCommandMixin):
    type = CommandType.INFORMATION
    priority = CommandPriority.LOW
    keywords = ("который час", "время", "дата", "число", "погода", "курс", "новости")

    def execute(self, ctx: CommandContext):
        text = ctx.text
        now = datetime.datetime.now()
        if "время" in text or "час" in text:
            return f"Сейчас {now.strftime('%H:%M')}"
        if "дата" in text or "число" in text:
            months = ["января", "февраля", "марта", "апреля", "мая", "июня",
                      "июля", "августа", "сентября", "октября", "ноября", "декабря"]
            return f"Сегодня {now.day} {months[now.month - 1]} {now.year} года"
        if "погода" in text:
            return "Погоду лучше проверить в специальном приложении"
        if "курс" in text or "доллар" in text or "евро" in text:
            return "Актуальный курс валют лучше проверить на сайте ЦБ или в банковском приложении"
        return None


@register
class AssistantControlCommand(KeywordCommandMixin):
    type = CommandType.ASSISTANT
    priority = CommandPriority.HIGH
    keywords = ("тихо", "молчи", "проснись", "слушай", "перезапустись", "перезапусти", "настройки", "что ты умеешь", "возможности", "пока", "до свидания", "привет", "как дела", "спасибо", "анекдот", "кто ты")

    def execute(self, ctx: CommandContext):
        text = ctx.text
        cfg = ctx.config

        if "тихо" in text or "молчи" in text:
            cfg.need_awake_word = True
            cfg.save()
            return "Теперь я буду реагировать только на слово 'ассистент'"
        if "проснись" in text or "слушай" in text:
            cfg.need_awake_word = False
            cfg.save()
            return "Слушаю постоянно"
        if "перезапустись" in text or "перезапусти" in text:
            import sys, os
            python = sys.executable
            os.execl(python, python, *sys.argv)
            return None
        if "настройки" in text:
            return "Настройки можно изменить в файле assistant_config.json"
        if "что ты умеешь" in text or "возможности" in text:
            caps = ["Запускать программы и игры", "Искать информацию в интернете", "Управлять системой",
                    "Контролировать медиа", "Работать с файлами", "Предоставлять информацию",
                    "Управлять компьютером", "И многое другое"]
            return "Я умею: " + ", ".join(caps)
        if "пока" in text or "до свидания" in text:
            # Возврат текста; завершение инициируется извне (например, core.stop())
            return "До свидания! Было приятно помочь."
        if "привет" in text:
            greetings = ["Привет!", "Здравствуйте!", "Приветствую!", "Рад вас видеть!"]
            import random
            return random.choice(greetings)
        if "как дела" in text:
            responses = [
                "Отлично, спасибо! Готов помочь.",
                "Всё хорошо, работаю в штатном режиме.",
                "Прекрасно! А у вас?",
                "Всегда в строю!"
            ]
            import random
            return random.choice(responses)
        if "спасибо" in text:
            return "Всегда пожалуйста! Обращайтесь ещё."
        if "анекдот" in text:
            jokes = [
                "Почему программисты путают Хэллоуин и Рождество? Потому что Oct 31 == Dec 25.",
                "Почему Python популярен? Потому что легко склеивает всё.",
                "Что сказал один массив другому? Я тебя не перевариваю!"
            ]
            import random
            return random.choice(jokes)
        if "кто ты" in text:
            return "Я ваш голосовой помощник на Python. Создан, чтобы облегчить работу с компьютером."
        return None
