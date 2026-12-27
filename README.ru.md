# Context Passport

**Переключайтесь между AI-инструментами, не объясняя задачу заново.**

[![CI](https://github.com/PedramNoSkill/context-passport/actions/workflows/ci.yml/badge.svg)](https://github.com/PedramNoSkill/context-passport/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-3ccfa0)](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [Приватность](docs/PRIVACY.md) · [Форматы](docs/FORMATS.md)

<p align="center">
  <img src="docs/assets/review-preview.png" alt="Офлайн-страница проверки Context Passport" width="900">
</p>

Context Passport превращает сессию Claude Code, Codex, веб-версии Claude, ChatGPT или Markdown в проверяемый пакет передачи работы: цель, решения, выполненные шаги, препятствия, следующие задачи, записанные коды выхода тестов и необязательный снимок Git — со ссылкой на исходное сообщение для каждого пункта.

Работает полностью локально и офлайн, **без внешних зависимостей** (только стандартная библиотека Python).

## Быстрый старт

Требуется Python 3.10+ (Git нужен только при использовании `--repo`).

```bash
pip install "git+https://github.com/PedramNoSkill/context-passport.git"
passport demo --out ./passport-demo
```

Откройте `passport-demo/review.html` в браузере — страница работает без сети.

### Передача последней локальной сессии одной командой

```bash
# Показать недавние локальные сессии Claude Code / Codex (только по запросу)
passport sessions

# Упаковать последнюю сессию Claude Code + текущий Git diff для Codex и скопировать HANDOFF.md
passport create --latest claude-code --repo . --target codex --out ./handoff --copy
```

Или укажите конкретный файл экспорта вручную:

```bash
passport create \
  --from ./session.jsonl \
  --repo ./my-project \
  --target cursor \
  --title "Завершить локальный поиск" \
  --next "Исправить сообщение о пустом результате и повторить тесты." \
  --out ./my-passport
```

Создаются три файла:

- `HANDOFF.md` — брифинг для передачи в Claude, Codex, Cursor или Gemini.
- `review.html` — автономная HTML-страница проверки с поиском по источникам.
- `passport.json` — валидированный JSON-пакет со схемой.

```bash
passport inspect ./my-passport
passport prompt ./my-passport --target gemini --copy
passport conversations ./conversations.json
```

## Возможности v0.2

- **Локальный поиск сессий по запросу:** команды `passport sessions` и `--latest` находят недавние сессии в `~/.claude/projects` и `~/.codex/sessions` (только метаданные, без перехода по симлинкам).
- **Умное буквальное извлечение + `--strict`:** помимо явных меток `Goal:` / `Decision:` / `Next:` (и русских `Цель:` / `Решение:` / `Готово:` / `Далее:` / `Препятствие:`), извлекает чекбоксы Markdown и явные формулировки из обычного диалога с сохранением ссылок на источник. Флаг `--strict` оставляет только явные метки.
- **Фактические запуски тестов отдельно от слов в чате:** в раздел Verification попадают только связанные вызовы инструментов с кодом выхода.
- **Снимок Git только для чтения и очистка секретов:** исключает `.env` и файлы ключей, редактирует распространённые токены перед записью. Подробности — в [docs/PRIVACY.md](docs/PRIVACY.md).

Автор: [PedramNoSkill](https://github.com/PedramNoSkill) · Лицензия MIT.
