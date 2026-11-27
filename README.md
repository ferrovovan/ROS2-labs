# ROS2-labs — лабораторные практики курса «Робототехника · ROS 2»

| Площадка CI | Статус |
| --- | --- |
| GitHub Actions | [![Состав сдачи — проверка всех ПР](https://github.com/ferrovovan/ROS2-labs/actions/workflows/submission.yml/badge.svg?branch=main)](https://github.com/ferrovovan/ROS2-labs/actions/workflows/submission.yml) |
| GitVerse CI/CD | [![pipeline status](https://gitverse.ru/virusapex/ROS2-labs/badges/main/pipeline.svg)](https://gitverse.ru/virusapex/ROS2-labs/pipelines) |

> Бейдж оживает после первого push: до первого прогона CI платформа ещё не
> знает ни один workflow.

Личный репозиторий для практических работ НГУ по курсу
[«Робототехника · ROS 2»](https://ros.lms.ci.nsu.ru/course).
Каждая практика — отдельная папка `ros2-prNN/` со своим workspace
(`src/`, `evidence/prNN/`, `README.md`, `GUIDE.md`); формат сдачи —
живой опыт в контейнере, зафиксированные доказательства (evidence) и
повторяемый сценарь команд в `GUIDE.md` работы.

Полный список практик курса с кратким смыслом каждой — в
[PRACTICES.md](PRACTICES.md).

## Среда

| Компонент | Значение |
| --- | --- |
| Хост | Arch Linux, Docker |
| Образ контейнера | `osrf/ros:humble-desktop-full` (Ubuntu 22.04) |
| ROS 2 | Humble (`ROS_VERSION=2`) |
| `ROS_DOMAIN_ID` | 16 |
| GUI | X11 из контейнера: `-e DISPLAY -v /tmp/.X11-unix` |
| Рабочие контейнеры | `pr01-humble` (ПР01), `pr02-humble` (ПР02–ПР06) |

Контейнер ПР02–ПР06 монтирует корень репозитория в `/work`; каждая практика
собирается своим colcon-workspace (`colcon build --symlink-install`
внутри `ros2-prNN/`).

## Что где лежит

| Путь | Содержимое |
| --- | --- |
| [PRACTICES.md](PRACTICES.md) | список всех лаб курса, статус, ссылки на условия |
| `ros2-prNN/GUIDE.md` | команды повторения каждой ПР: собрать → сломать → доказать |
| [AI_USAGE.md](AI_USAGE.md) | обязательная декларация помощи ИИ по каждой ПР |
| `ros2-pr01/` | ПР01 — среда и граф (отдельный git-репозиторий на GitVerse) |
| `ros2-pr02/` … `ros2-pr06/` | ПР02–ПР06 — workspace с пакетами и evidence |
| `tools/check_submission.py` | корневая проверка состава сдачи по манифестам курса |
| `.github/workflows/`, `.gitverse/workflows/` | CI: один и тот же прогон на обеих площадках |

## Структура одной практики

```
ros2-prNN/
├── src/<pkg>/          # пакеты ROS 2 (launch, ноды, тесты)
├── evidence/prNN/      # логи и наблюдения: собрать → сломать → доказать
├── README.md           # что сделано и как воспроизвести
└── GUIDE.md            # разбор по заданиям условия
```

Маршрут каждой работы — **собрать → сломать → доказать**: дефект вносится
временно, лог отказа сохраняется, откат подтверждает исправление тем же
зелёным прогоном.

## Проверка

Локально (course-kit лежит в `.course-kit/v1/`, скачивается с
[курса](https://ros.lms.ci.nsu.ru/course/course-kit)):

```bash
python3 tools/check_submission.py
```

Проверяет по манифестам курса: наличие обязательных файлов каждой ПР,
целостность JSON-evidence, синтаксис всех `.py` в `src/`, разделы
`AI_USAGE.md`, отсутствие артефактов сборки (`build/`, `install/`, `log/`)
в git. Тот же скрипт запускает CI (`.github/workflows/submission.yml` и
зеркало в `.gitverse/workflows/`).

Проверка одной практики по полному контракту курса:

```bash
python3 .course-kit/v1/tools/check_practice.py PR02 --submission ros2-pr02
```

## Сдача

Материалы курса: https://ros.lms.ci.nsu.ru/course
Практика 1: https://ros.lms.ci.nsu.ru/practices/pr01

Каждая ПР сдаётся коммитом в этот репозиторий; история одна ветка `main`,
пуш в `origin` (GitHub). Зеркало ПР01 живёт отдельно:
https://gitverse.ru/virusapex/ros2-pr01.
