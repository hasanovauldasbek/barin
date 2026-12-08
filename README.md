# NEURO Studio 6.0.1

Локальная платформа тренировки когнитивных навыков. Репозиторий barin содержит рабочую версию, методические планы и материалы аудита. Следующая задача — оценка упражнений, начиная с N-back. Эффект переноса на повседневные навыки пока не установлен.

## Запуск на другом компьютере

Установите Git и Python 3.10 или новее. Выполните

    git clone https://github.com/hasanovauldasbek/barin.git
    cd barin

В Windows запустите START.cmd. В macOS и Linux выполните

    cd NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1
    python3 server.py

Откройте [локальный кабинет](http://127.0.0.1:8765/). Остановка сервера в терминале — Ctrl+C. Готовая веб-сборка включена.

## Работа из браузера

В GitHub выберите Code → Codespaces → Create codespace on main, если сервис доступен для аккаунта. В терминале из корня выполните

    python3 NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1/server.py

В Ports откройте 8765 с приватной видимостью. Прокси может влиять на проверки Host и Origin. Этот режим не проверен. Для гарантированного локального адреса используйте обычный клон. Не отключайте проверки сервера. У Codespaces могут быть ограничения и расходы.

## Карта проекта

- [План следующей работы](docs/PLAN.md)
- [Аудит и 30 изменений](AUDIT-RU.md)
- [Результаты тестов](tests-audit.txt)
- [Инструкции проекта](NEURO/NEURO-STUDIO-CODEX/AGENTS.md)
- [Передача проекта](NEURO/NEURO-STUDIO-CODEX/HANDOFF/START-HERE.md)
- [Технический план 6.1](NEURO/NEURO-STUDIO-CODEX/HANDOFF/ROADMAP-6.1.md)
- [Исходники](NEURO/NEURO-STUDIO-CODEX/WORKSPACE/NEURO-Studio-6.0.1/source)
- [Полные пакеты и история](https://github.com/hasanovauldasbek/barin/releases)

## Совместная разработка

Перед работой обновите main командой git pull --ff-only. Создавайте отдельную ветку для задачи, например git switch -c audit/nback. После проверки отправьте ветку через git push -u origin HEAD и откройте Pull Request. Обновляйте docs/PLAN.md при смене этапа.

Редактируйте source в рабочем каталоге версии. Собирайте командой python source/build.py. Базовые проверки — python tests/test_server.py и node tests/test_quality.js. Для JS-тестов нужен Node.js. Сохраняйте совместимость автономной версии и старых журналов.

## Личный прогресс

Git переносит программу. Для переноса результатов откройте «Хранилище», экспортируйте все журналы, перенесите JSON защищённым способом и восстановите в новом профиле после резервного копирования. Проверьте историю. Не коммитьте экспорт, пароли и рабочую SQLite. Файлы SHA256SUMS исходной поставки относятся к оригиналу до исправлений Windows.

[Как восстановить полную поставку и проверить архивы](docs/ARCHIVES.md)

[Этап 1 · Реестр тренажёров и методическая проверка](docs/audit/README.md)

[Пять новых паспортов и результаты проверок](docs/audit/FIVE.md). Приоритет — исправить режим change.
