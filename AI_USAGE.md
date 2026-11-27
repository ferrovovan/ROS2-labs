# Декларация использования ИИ

Файл обязателен для каждой ПР. Для следующей ПР скопируйте шаблон (замените PRNN
на номер работы), выберите один вариант ниже и добавьте раздел выше финальной строки,
сохраняя предыдущие разделы.

## PR01

### Если ИИ использовался

- Использован ИИ: да (`ai_used: true` в отчёте этой ПР).
- Модель и версия: qwen3.8-flash-next (CLI-агент opencode).
- Среда или интерфейс агента: opencode CLI, Arch Linux + Docker.
- Затронутые компоненты: README.md, .github/workflows/ci.yml, evidence/pr01/*
  (кроме сырых логов — они получены из реальных запусков), AI_USAGE.md.
- Характер помощи: подготовка команд, запуск контейнеров и эксперимента,
  оформление отчёта.
- Как результат был проверен независимо: все числа и выводы в evidence — фактический
  stdout и коды возврата команд из контейнеров; отчёт проверен
  check_practice.py PR01 и python3 -m json.tool; живой опыт со стрелками и
  GUI-окном выполнялся человеком в тех же контейнерах.

### Если ИИ не использовался

ИИ не использовался (`ai_used: false` в отчёте этой ПР).

## PR02

- Использован ИИ: да (`ai_used: true`).
- Модель и версия: qwen3.8-flash-next (CLI-агент opencode).
- Затронутые компоненты: `ros2-pr02/src/turtle_bringup` (package.xml, setup.py,
  launch/sim.launch.py), `ros2-pr02/evidence/pr02/{commands.md,types.md}`, STEPS.md.
- Характер помощи: написание пакета и launch-файла, прогон сборки/запуска/CLI-опыта
  «сломать-имя-топика», оформление наблюдений.
- Как проверено: build-логи и позывы/QoS-выводы — фактический stdout контейнера
  (build-empty.txt, build.txt, pose-*.txt, info-*.txt); py_compile launch-файла;
  комплектность по манифесту PR02.

## PR03

- Использован ИИ: да (`ai_used: true`).
- Модель и версия: qwen3.8-flash-next (CLI-агент opencode).
- Затронутые компоненты: `ros2-pr03/src/patrol` (нода с подпиской/таймером/издателем,
  чистая `command_from_pose`, тесты), `evidence/pr03/{demo.md,tests.txt}`, STEPS.md.
- Характер помощи: код ноды и тестов, прогон «сломать (относительный cmd_vel) —
  доказать (remap)», замер hz.
- Как проверено: pytest 4 passed (tests.txt); ros2 topic info/hz — фактический вывод;
  комплектность по манифесту PR03.

## PR04

- Использован ИИ: да (`ai_used: true`).
- Модель и версия: qwen3.8-flash-next (CLI-агент opencode).
- Затронутые компоненты: `ros2-pr04/src/patrol` (параметры, callback-валидация),
  тесты, `evidence/pr04/{parameters.md,tests.txt}`, STEPS.md.
- Характер помощи: параметры + `valid_publish_hz`, временное отключение проверки для
  воспроизведения ZeroDivisionError, откат, замер hz 10/5 Гц.
- Как проверено: pytest 7 passed; rejected.txt/hz-5.txt/broken-run.log — фактический
  вывод; комплектность по манифесту PR04.

## PR05

- Использован ИИ: да (`ai_used: true`).
- Модель и версия: qwen3.8-flash-next (CLI-агент opencode).
- Затронутые компоненты: `ros2-pr05/src/patrol` (pose_relay/pose_sink + тесты QoS),
  `src/course_bringup/launch/patrol.launch.py`, `config/qos-overrides.yaml`,
  `evidence/pr05/{qos-before.txt,qos-after.txt,bag-metadata.yaml}`, STEPS.md.
- Характер помощи: запуск reliable/best_effort-несовместимости, MCAP-запись, replay
  с overrides; установка mcap-плагина в контейнер.
- Как проверено: pytest 10 passed; exit-коды echo 124/0; ros2 bag info (1 поток,
  1036 сообщений); комплектность по манифесту PR05.

## PR06

- Использован ИИ: да (`ai_used: true`).
- Модель и версия: qwen3.8-flash-next (CLI-агент opencode).
- Затронутые компоненты: `ros2-pr06/src/course_description` (vehicle.urdf.xacro,
  rsp.launch.py, rviz-конфиг, тесты структуры), `evidence/pr06/{frames.md,
  model-check.txt,tf-qos.txt}`, STEPS.md.
- Характер помощи: Xacro по размерам kit-SDF, дефект parent=camera_link и откат,
  замер QoS /tf_static, запуск RViz.
- Как проверено: check_urdf, pytest 5 passed, tf2_echo 0.28/0/0.38 (и 0.56 в дефекте),
  exit=0/124 для transient_local/volatile; комплектность по манифесту PR06.

## PR07

- Использован ИИ: да (`ai_used: true`).
- Модель и версия: qwen3.8-flash-next (CLI-агент DeepSeek Harness).
- Затронутые компоненты: `ros2-pr07/src/course_simulation` (ackermann_gz_adapter,
  odom_adapter, drive_source, simulation.launch.py, bridge.yaml/bridge-broken.yaml/
  bridge-qos.yaml, тесты), `evidence/pr07/{headless,drive-path,defect-broken,
  defect-fixed,sensor-rates,tests,bag-info}.txt, sensors.json, odom-adapter.md`,
  GUIDE.md, README.md.
- Характер помощи: пакет и адаптеры по контракту курса с нуля, headless EGL
  подбором связки (swrast, без GPU), дефект опечатки gz-топика IMU и диагностика
  по topic info/gz topic, замеры hz/QoS/RTF, mcap-запись с --use-sim-time.
- Как проверено: pytest 15 passed (+5 из ПР06); ROS↔Gazebo значения команды
  совпали побитово; exit=124/0 до/после дефекта; ros2 bag info: 44.4 с sim,
  7 топиков ненулевые; комплектность по манифесту PR07.

Полные чаты и личные промпты не прикладываются. Не включайте ключи, секреты,
персональные данные и hidden tests.
