# AGENTS.md — заметки агента по курсу ROS2-course

Опыт, накопленный при выполнении ПР01–ПР06. Читать перед любой новой работой в этом
репозитории.

## Agent Routing (три роли, карты в `.agents/agents/`)

- **labs-worker** (`.agents/agents/labs-worker.md`) — звать, когда для новой
  лаборатории prNN нужно написать решение с нуля: пакет, ноды, тесты, GUIDE.
- **ros-tester** (`.agents/agents/ros-tester.md`) — звать, когда GUIDE готов и
  нужен живой прогон «человек копирует — всё работает» с правками GUIDE.
- **git-master** (`.agents/agents/git-master.md`) — звать, когда изменения
  нужно закоммитить по стилю истории, проверить состав сдачи или разобраться
  с историей.

Роль выбирается по условию задачи, карта прочитывается целиком перед работой;
универсальные правила — только здесь, карты их не дублируют.

## Материалы курса

Все материалы:
https://ros.lms.ci.nsu.ru/course
Практика 1: https://ros.lms.ci.nsu.ru/practices/pr01

Остальные практики по той же схеме: `https://ros.lms.ci.nsu.ru/practices/prNN`
(pr02…pr07), страницы существуют.

## GUIDE.md — только для людей (важно)

- `ros2-prNN/GUIDE.md` — человеческий документ: каждую команду из блока можно
  тупо скопировать и вставить в названное окно, без подстановок и «эквивалентов».
  Агентские приёмы (docker exec вместо окон, логовые редиректы, таймауты-зонды)
  сюда НЕ переносить — они в этом файле (AGENTS.md).
- Агент, выполняя практику, идёт по GUIDE.md как по спецификации, но команды
  выполняет своими обходными путями (см. «Приём выполнения ПР» и «Проверка GUIDE
  прогоном»). GUIDE правится только чтобы оставаться копируемым человеком;
  найденный подводный камень — сюда, в AGENTS.md (не в отчёты в evidence).

## Среда и Docker

- Хост: Arch Linux + Hyprland (Wayland), DISPLAY=:0; X11-окна контейнеров видны на хосте.
- Сессия агента может унаследовать неверный `DOCKER_HOST=unix:///run/user/1000/docker.sock`.
  Использовать системный сокет: `export DOCKER_HOST=unix:///run/docker.sock`.
- **Что по-прежнему только человеческое:** демон Docker — `sudo systemctl start docker`
  (sudo в сессии агента заблокирован «no new privileges», сокетов docker до старта
  демона нет). Просить человека.
- **xhost (`+local:`/`-local:`):** зависит от песочницы сессии. В песочнице с tmpfs
  на /tmp (bwrap) сокета `/tmp/.X11-unix` нет — «unable to open display :0»,
  просить человека; в сессии с полным доступом (проверка 2026-11-27:danger-full-access)
  агент выполняет сам. Проверять одной пробной командой `DISPLAY=:0 xhost` перед тем
  как дергать человека.
  После старта демона и xhost агент сам делает `docker start`, все exec-сессии и GUI-ноды.
- Контейнеры практик (`pr01-humble`, `pr02-humble`, …) уже созданы; агенту
  достаточно `docker start <c>`. Перед решением «контейнера нет» (со слов
  пользователя или из-за таймаута) — `docker ps -a` + `docker inspect`: монтирования
  и ENV существующего контейнера часто точно соответствуют `docker run` гайда.
- Файлы из контейнера — root: после работы `chown -R 1000:1000` по затронутым
  каталогам `/work` (evidence, build, install, log).
- Ожидание в командах агента: foreground-`sleep` в песочнице хоста запрещён;
  короткие циклы ожидания выполнять внутри `docker exec bash -c` (usleep/`sleep`
  в контейнере легальны) или `wait_agent`/background-задачи.
- Образ: `osrf/ros:humble-desktop-full` (digest `sha256:1db1e4e9…e8178c`).
  Ноды практик живут в контейнерах `pr01-humble` (сеть-дефолт, /work=ros2-pr01),
  `pr02-humble` (/work=корень репозитория, ПР02–ПР06), `pr07-humble`
  (/work=ros2-pr07, +ros-gz/ackermann-msgs/mcap) и `pr08-humble`
  (/work=корень репозитория, -w ros2-pr08, +nav2-amcl/map-server/lifecycle-manager,
  домен 15; Gazebo не нужен — вход это bag) и `pr09-humble`
  (/work=корень репозитория, -w ros2-pr09, +ros-humble-vision-msgs/diagnostic-msgs,
  домен 18; без GUI и Gazebo) и `pr10-humble`
  (/work=корень репозитория, -w ros2-pr10, +python3-jsonschema, домен 19;
  offline, без GUI и Gazebo). ПР11 — вообще без ROS/Docker: чистый python3
  хоста (unittest + train.py), запуск из ros2-pr11/ с PYTHONPATH kit rl_intro.
- Файлы, созданные из контейнера, принадлежат root — после команд в контейнере выполнять
  `docker exec <c> chown -R 1000:1000 /work/<dir>`, иначе edit/write с хоста отказывает.

## Рабочие окна (как открывать)

- Шаблон: `ros2-pr02/term.sh A|B|C` (для новых практик — копия с своим именем контейнера,
  путем install/setup.bash и заголовком `PR0n <буква>`); запускать
  `setsid <путь>/term.sh X </dev/null >/dev/null 2>&1 &` — иначе окно умрёт вместе с сессией.
- Окна alacritty подключаются через `docker exec -it <container> bash`, внутри
  `source /opt/ros/humble/setup.bash` (+ `source install/setup.bash` своего workspace —
  с 2026-11-27 term.sh делает это условно и печатает подсказку, если workspace не собран),
  `export ROS_DOMAIN_ID=<домен практики>` (см. «Изоляция лаб по доменам»).
- **Независимость лабораторий (главное правило): запуск контейнера любой лабы
  не должен нарушать остальную работу — включая сеть.** Старт/стоп/прогоны
  одной лабы не должны влиять на граф, файлы и GUI остальных. Обязанности:
  1. Свой DDS-домен на лабу (см. «Изоляция лаб по доменам») — по умолчанию все
     контейнеры на общей docker bridge и discovery сети смешивает графи;
     проверено (2026-11-27): ноды доменов 12/13/14 друг друга не видят.
     Полная сетевая изоляция по методу ПР01 (отдельные docker-сети) — по задаче.
  2. Свои контейнер и workspace: не `docker stop`/не `pkill` чужого, `ros2 daemon
     stop` и chown — только внутри своего контейнера и по своим путям.
  3. Общие ресурсы хоста не трогать: X11 (xhost влияет на всех) — лабы headless
     где возможно; порты/GPU делятся — при конфликте искать в первую очередь
     чужой процесс (`docker exec <c> ps -ef`).
  4. Перед прогоном `ros2 node list` домена лабы пуст; после — граф лабы свёрнут
     SIGINT'ом до нуля.
- **Изоляция лаб по доменам (с 2026-11-27, каждая лаба запускается отдельно):**
  ПР01 — 16/17 (лаба про сами домены, не трогаем); ПР02–ПР05 — 12 (общее ядро:
  один контейнер pr02-humble, turtlesim из ПР02 нужен ПР03–05, поэтому они группа);
  ПР06 — 13; ПР07 — 14; ПР08 — 15; ПР09 — 18; ПР10 — 19; ПР11 — без DDS. Домен задан в GUIDE/README и
  term.sh каждой папки (pr06 живёт в контейнере pr02-humble, pr07 — в
  pr07-humble, pr08 — в pr08-humble, pr09 — в pr09-humble, pr10 — в
  pr10-humble, pr11 вне ROS).
  Исторические evidence pr02–pr06 записаны на домене 16 — не переписывать.
  GUI-нодам агента без X (xhost выключен/вырос) — `QT_QPA_PLATFORM=offscreen`
  (turtlesim без него падает «could not connect to display», 2026-11-27).
- Gazebo-транспорт — ВТОРАЯ общая «сеть» помимо DDS: у gz-серверов общий
  partition по умолчанию (GZ_PARTITION=localhost), topics `/model/...` видны
  всем gz-клиентам хоста. ПР07 экспортирует `GZ_PARTITION=pr07` (GUIDE разд. 1,
  term.sh); сервер и `ign topic` обязаны быть в одном partition, иначе пустой
  вывод вместо данных. Каждой новой gz-лабе — свой partition.
- Автоматически печатать в эти окна НЕЛЬЗЯ: alacritty — Wayland-окно, XTEST (xdotool)
  в него не пишет; `hyprctl dispatch` в Hyprland 0.56 требует Lua-синтаксис
  (`"focuswindow", "address:0x…"`), перебор вариантов — трата времени.
  Надёжный путь: GUI-ноды запускать через `docker exec -d` с логом в evidence, а
  CLI-проверки — отдельными `docker exec` («терминалы» = exec-сессии того же контейнера).
  Окна A/B/C открыты для человека (стрелки teleop, RViz).
- GUI из контейнера работает через `-e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix`
  + `xhost +local:` на хосте; tui-нодам (teleop) нужен TTY: `docker exec -d -t`.
- Окна мог закрыть пользователь — это не поломка, опыт воспроизводится без них.

## ROS 2 Humble: отличия от инструкции курса (Jazzy/Lyrical)

- `ros2 topic echo` не принимает тип сообщения вторым аргументом — вместо `$POSE_TYPE`
  зонд `pose_probe.py` с явным типом (в `ros2-pr01/`). Корневой `evidence/pr01/` от старой
  схемы (корень = workspace ПР01) удалён 2026-11-27; его уникальные student-замеры
  перенесены в `ros2-pr01/evidence/pr01/raw/`.
- `ros2 pkg create` кладёт пакет в текущий каталог, а не в `src/` — создавать из `src/`
  или переносить.
- `ros2 bag record` без флага `--topics` (топики позиционные); MCAP требует
  `apt install ros-humble-rosbag2-storage-mcap` в контейнере.
- launch Humble: `ExecuteProcess(cmd=[...])` (не `command=`); параметр string из
  Substitution оборачивать в `ParameterValue(..., value_type=str)`.
- Тип позы: `turtlesim/msg/Pose` (Lyrical — `turtlesim_msgs`).
- URDF: `parent`/`child` у joint — атрибут `link="…"`, а не текст элемента.
- `colcon build --symlink-install` НЕ обновляет data_files при переименовании файла
  ресурсов — нужна чистая пересборка пакета (удалить build/<pkg>, install/<pkg>).

## Приём выполнения ПР (сложившийся)

- Каждый «терминал» = `docker exec -w /work/<prNN>-* -e ROS_DOMAIN_ID=<домен лабы> <container> bash -c
  "source /opt/ros/humble/setup.bash; source install/setup.bash; <cmd>"`; фоновое —
  `docker exec -d` с перенаправлением в evidence-лог.
- Таймауты везде: `timeout 5s ros2 topic echo ...; echo exit=$?` — коды 0/124 это evidence.
- tee с относительным путём внутри `docker exec bash -c` падает без каталога — создавать
  заранее; надёжнее запись `{ ...; } > file` внутри контейнера + chown после.
- Цикл стадий: Собрать → Сломать (временная правка кода/конфига, лог отказа) →
  Доказать (откат, тот же тест зелёный). Правки дефектов помечать и откатывать сразу.
- Остановку нод делать только SIGINT: `pkill -9` оставляет «зомби»-участников в
  discovery DDS (дубли нод в `ros2 node list`, фантомные Publisher count).
  После SIGINT ждать ~3-5 с и чистить `ros2 daemon stop`.
  В `pkill -f` паттерне первую букву брать в скобки (`[l]aunch`), иначе шаблон
  совпадает с собственным `docker exec bash -c "...launch..."` и сессия убивает
  себя (exit 137, повтор 2026-11-27).
- `ros2 bag record -o <dir>` отказывается писать в СУЩЕСТВУЮЩИЙ каталог
  (exit 1, launch это молча прячет) — bag_dir должен отсутствовать.
- `ros2 ... | head` даёт BrokenPipeError в трейсе ros2cli — безвредно, но лучше
  `... | grep -m1` или полный вывод.
- Проверка комплектности: пути из `.course-kit/v1/practices/manifests/prNN.json` относительно
  workspace практики; `report.json`/коммиты по решению пользователя могут не делаться
  (текущий формат сдачи: живой опыт + evidence + шаги).
- Отчётность: evidence в `<prNN>/evidence/prNN/`, шаги повторения — в `GUIDE.md`
  каждой папки `ros2-prNN/` (STEPS.md удалён 2026-11-27, уникальное разнесено
  по GUIDE). Планы в PLANS.md — файл удалён; при возобновлении
  практики план восстанавливать со страницы курса.

## Проверка GUIDE прогоном (ПР02–ПР05 прогнаны так, 2026-11-27)

- Цель прогона — чтобы человек, копируя команды GUIDE по порядку, получил
  рабочий результат. Отчётов агента в evidence/ НЕ оставлять (правки — в GUIDE,
  подводные камни — в AGENTS.md); прогоночные логи `run_*` в evidence — ок.
- Перед прогоном граф чистить: пауки прошлых практик врут (три остаточных
  `/patrol` в одном графе дали hz 13.6/15.6 вместо 10 и ложный «undeclared
  parameter» — set ушёл не в ту ноду). `pkill -INT -f 'patrol|turtlesim|launch'`,
  подождать 3-5 с, `ros2 daemon stop`, проверить `ros2 node list`.
- Ожидаемый вывод в GUIDE писать только сверенным с живым прогоном:
  pytest — «N passed, 1 skipped» (test_copyright скипается, в образе нет
  copyright-модуля; без `source /opt/ros/humble` вообще падает на
  `ModuleNotFoundError: ament_pep257`); `timeout … ros2 topic hz` даёт
  exit=124 даже при успешном приёме (различает наличие `average rate`);
  `ros2 node list` сразу после старта launch может быть пуст (discovery) —
  в гайде примечание «повтори», а не удаление проверки.
- Копируемость GUIDE — чек-лист: блок = одна команда или цепочка, вставляемая
  целиком; в блоке подписан хост/окно A/B/C и `cd` workspace (окна стартуют
  в /work/ros2-pr02); условные места — `|| true` / `[ -f … ] &&` с комментарием
  ложной ошибки; ожидаемый вывод — комментарием; оглавление якорями по
  фактическим заголовкам; про агентов/шлифовку в GUIDE не писать.
- Шлифовку нескольких GUIDE давать субагентам по одному файлу на агента
  (несекующиеся write scopes, эталон — ros2-pr02/GUIDE.md); живой прогон —
  только последовательно одной цепочкой: граф DDS и контейнер общие, параллельные
  прогоны мешают друг другу.
- Стадия BROKEN: помеченная правка → лог отказа в evidence → немедленный откат
  и `grep BROKEN` (пусто) → зелёный повтор того же теста. При `--symlink-install`
  правка src действует и без rebuild — гайд всё равно держит colcon build.
- Имена evidence-файлов без пробелов (обёртка с tee режет имя по пробелу).

## Пакеты и артефакты по практикам

- ПР01: turtlesim, домены 16/17, изоляция сетей Docker (репозиторий-корень, сдано).
- ros2-pr02: пакет `turtle_bringup` (launch sim.launch.py); окно TurtleSim.
- ros2-pr03/04: пакет `patrol` — подписка/таймер/издатель, чистая `command_from_pose`,
  параметры с валидацией `valid_publish_hz` и пересозданием таймера.
- ros2-pr05: `pose_relay` (best_effort), `pose_sink`, `course_bringup/patrol.launch.py`
  (namespace, IfCondition, mcap), config/qos-overrides.yaml.
- ros2-pr06: `course_description` — `vehicle.urdf.xacro` + `rsp.launch.py`; evidence tf-qos.
- ПР07 (выполнена 2026-11-27, контейнер `pr07-humble`): пакет `course_simulation`
  (headless launch + адаптеры + bridge-конфиги), bag `ros2-pr07/fixtures/pr07-sensors`
  (mcap 44 с sim, вход ПР08, в gitignore). Headless EGL работает без GPU:
  `unset DISPLAY` + OGRE2/swrast (EGL_PLATFORM=surfaceless в launch при пустом DISPLAY).
- ПР08 (выполнена 2026-11-27, контейнер `pr08-humble`, домен 15): пакет
  `localization_case` (ament_cmake): `launch/localization.launch.py`
  (map_server+amcl+lifecycle_manager, аргументы `map`, `params_file`),
  `config/amcl.yaml` (эталон кита, не правится) + `config/amcl-defect.yaml`
  (`base_frame_id: chassis`, помечен BROKEN), `scripts/measure_localization.py`
  (метрики по `/clock`: 10 tf-запросов map→odom в sim-секунду, окно 20 с после
  warmup 10 с), 14 pytest. `src/course_description|course_simulation` — симлинки
  на ПР06/ПР07 (собираются в свой build/install). Вход — СВОЯ запись движения
  `fixtures/pr08-run3` (mcap 41.9 с, `record_motion3.sh`), НЕ pr07-sensors.
- ПР09 (выполнена 2026-11-28, контейнер `pr09-humble`, домен 18): пакет
  `perception_baseline` (ament_python): `detector.py` (netpbm P2/P3/P5/P6,
  связные красные области, пинхол-проекция — порт evaluator кита без диска),
  `perception_node.py` (Image+depth → Detection2DArray/3DArray + DiagnosticArray;
  пара по stamp, depth_wait_s; при отказе 3D пустой с причиной zero/missing_depth,
  stamp/frame_mismatch, 2D живая), `tools/send_fixture_pair.py`. Метрики:
  evaluator кита, F1 1.0(утекающее разбиение)→0.5(по split-contract).
- ПР10 (выполнена 2026-11-28, контейнер `pr10-humble`, домен 19):
  `robotics_course_interfaces` (rosidl msg SceneDescription) + `scene_adapter`
  (ament_python): contract.py (jsonschema→abstain→канонический unknown→
  5-компонентный SHA-256 ключ), mapping.py (таблица JSON↔ROS), нода
  mock/cache/live → /perception/scene; 37 pytest; live без backend = ошибка.
  Проектная ступень PID/AutoRace — вне зачёта (командный репозиторий).
- ПР11 (выполнена 2026-11-28, БЕЗ ROS): `ros2-pr11/labs/pr11/train.py`
  Q-learning (α=0.2, γ=0.95, 2000 ep, Random(12), ε=max(.05,1−i/1200)),
  unittest (переход seed=12; 1.20/1.96), evaluate: Q 10/10 vs straight 6/10.
  Среда/оценщик — kit rl_intro, не в git.
- ГРАБЛИ ПР10:
  1. rosidl-класс не модуль: `to_ros(raw, SceneDescription)` — брать
     `getattr(mod, 'SceneDescription', mod)`; иначе «type object has no
     attribute 'SceneDescription'».
  2. float32-поля ROS: int 0 в confidence → AssertionError при присваивании;
     конверсия чисел через float() в таблице маппинга; обратное сравнение —
     допуск 1e-6.
  3. pub на кастомный тип из НЕустановленного в других окнах workspace:
     ros2cli daemon держит старый кэш топиков — ros2 daemon stop перед
     live-показом, иначе echo «does not appear to be published yet» при живом
     издателе.
  4. Одиночная публикация (once) тонет в discovery: для живого эхо публиковать
     циклом до ~40 с (как send_fixture_pair в ПР09).
  5. ament_python: маркер resource/<pkg> — обычный пустой ФАЙЛ (не каталог).
- ГРАБЛИ ПР11:
  1. Терминальные состояния вне таблицы (remaining=0, |offset|>3): maxQ(s')
     читать ТОЛЬКО при terminated=False, иначе IndexError на первом эпизоде.
  2. unittest discover требует `tests/__init__.py` (неимпортируемый каталог =
     ImportError start dir).
- ГРАБЛИ ПР08 (все стоили живых прогонов):
  1. AMCL Humble подписан на относительный `odom` (→`/odom`), в записи она на
     `/vehicle/odom` → фильтр не обновляется никогда, но `map→odom` в tf ЕСТЬ
     от стартовой позы: доступность 200/200 при мёртвом фильтре и 1 сообщении
     `/amcl_pose` (transient_local). Лечится в launch: `remappings=[('odom',
     '/vehicle/odom')]` + `{'odom_topic': ...}` (профиль обязательный).
  2. `transform_tolerance: 0.2` из профиля + MessageFilter AMCL при RTF≈0.5
     молча роняет все сканы (ни одного WARN). В launch переопределён на 2.0.
  3. Стоячая запись = нули в метриках: при `odom x≡0` частицы не перевешиваются,
     `/amcl_pose` не приходит. bag ОБЯЗАТЕЛЬНО валидировать читалкой
     (`record_motion3.sh`: живой гейт «проехал ≥7 м» + разбор mcap на рост x в
     окне 10–30 с). `pgrep -af` показывает мёртвые `[python3] <defunct>` — не
     признак живого процесса.
  4. `/amcl_pose` издатель RELIABLE+TRANSIENT_LOCAL: сразу после подписки
     отдаёт ОДНО залаченное сообщение — «эхо есть» не доказательство живого
     фильтра; считать надо свежие штампы (best_effort-подписчик совместим и
     получает всё).
  5. Humble `rosbag2_py.SequentialReader`: методы `open()` → `set_filter()` →
     `has_next()/read_next()` (нет `read_messages`/`read_sequence`); `open()`
     раньше `set_filter` — иначе RuntimeError.
  6. ros2 CLI: `--log-level` у `ros2 launch` идёт ДО имени пакета; параметр
     `__log_level` у рантайм-нод не объявлен (`ros2 param set` не работает).
- ГРАБЛИ ПР09:
  1. Fixture-изображения — ASCII netpbm (P3/P2), а не бинарные P6/P5 — парсер
     обязан поддерживать оба формата.
  2. Humble vision_msgs: у `Pose2D` поля `position`+`theta` (не x/y), у
     `ObjectHypothesis` — `class_id: string` (в Lyrical class_name); сверять
     `get_fields_and_field_types()` в контейнере.
  3. `DiagnosticStatus.level` — uint8 → в rclpy это `bytes` (`b'\x01' != 1`);
     сравнивать `int.from_bytes(st.level, 'little')`.
  4. Одиночная 2-секундная подача кадра не успевает за discovery ros2cli:
     `echo --once` с exit=124 и пустым выводом = гонка, не поломка; в прогоне
     подачу повторять циклом (send_fixture_pair сам шлёт ~2 с).
  5. ament_python требует пустой маркер `resource/<pkg>` — иначе colcon
     «can't copy …/resource/<pkg>».
  6. Параметры, читаемые в `__init__` ноды, нельзя передать set_parameters
     после конструктора — нужен аргумент конструктора (тесты) или --ros-args.
- Humble ros_gz 0.244 (Fortress): CLI — `ign`, не `gz`; плагины `gz-sim-*` в SDF
  грузятся (есть симлинки ignition-gazebo-*). `qos_profile` из bridge.yaml НЕ
  применяется (topic info -v показывал RELIABLE) — сенсорный best_effort задавать
  `qos_overrides./<topic>.publisher.*` отдельным params-файлом launch.
  `bridge_types` пустой, `gz topic -i` в Fortress печатает publishers без Type.
- Humble rclpy: не присваивать `self._clock` в нодах (затирает ROSClock узла →
  create_timer падает 'NoneType' has no attribute 'handle'); TransformBroadcaster —
  `sendTransform` (Lyrical: `send_transform`).
- ament_python c console_scripts ОБЯЗАТЕлен setup.cfg с install_scripts — без него
  скрипты в install/bin, launch падает «libexec directory does not exist».
- RTF~0.5 софт-рендера: `--use-sim-time` bag 30 sim-секунд ≈ 60–150 real;
  `ros2 bag info` писать ПОСЛЕ полной финализации (bag ещё писался → «does not
  exist»); hz ниже заявленных из-за RTF — объяснять, не «чинить».
- Развели PR07-evidence по прогонам: headless.txt перезаписывается каждым launch-опытом,
  дефектные прогоны — отдельные логи headless-broken/fixed.txt.
- Живые прогоны разных практик на одном домене и docker bridge = ОДИН DDS-граф:
  у ПР06/ПР07 глобальные /tf, /tf_static, /clock, /robot_description и одноимённый
  rsp ловятся друг у друга (в pr02-humble был виден rsp от pr07-запуска, 2026-11-27).
  Устранено разведением по доменам («Изоляция лаб по доменам»); и теперь: перед
  запуском `ros2 node list` на домене лабы обязан быть ПУСТЫМ (не «повтори»),
  после — SIGINT всей цепочки до нуля.

## Комплектность для сдачи (аудит 2026-11-27)

- `required_paths` манифестов `.course-kit/v1/practices/manifests/prNN.json` — все на месте
  в ros2-pr01…ros2-pr06; tests.txt во всех — зелёные pytest; `AI_USAGE.md` — записи PR01–PR06.
- `report.json` есть только в ros2-pr01 (решение пользователя — см. выше), в pr02–pr06 его нет.
- Корневой CI добавлен 2026-11-27: `tools/check_submission.py` (манифесты всех ПР, JSON,
  py-синтаксис, AI_USAGE, анти-артефакты) + зеркальные workflow `.github/workflows/submission.yml`
  и `.gitverse/workflows/submission.yml`; старый `.github/workflows/ci.yml` (layout ПР01) удалён.
  В ros2-pr02–pr06 локальных CI по-прежнему нет — не требуется, проверка корневая.
- `term.sh` в ros2-pr02 (шаблон), ros2-pr06 и ros2-pr07 — каждое окно в своём
  контейнере, workspace и со своим доменом (см. «Изоляция лаб по доменам»).
- ros2-pr01 с 2026-11-27 — обычные файлы в этом репозитории (вложенный .git скрыт;
  история зеркала — на gitverse.ru/virusapex/ros2-pr01, бэкап .git в /tmp).
- build/install/log и .pytest_cache/__pycache__ — игнор добавлен во все `ros2-pr0*/.gitignore`
  (2026-11-27); раньше pr03–pr06 не имели .gitignore вообще и `git add` тащил ~80–150
  артефактов на практику.

## Остановка ROS-работы (делать по концу сессии)

```bash
export DOCKER_HOST=unix:///run/docker.sock
docker exec pr02-humble bash -c "pkill -INT -f launch; pkill -INT -f rviz2; sleep 3; \
  pkill -9 -f 'robot_state_publisher|turtlesim_node|turtle_teleop_key|pose_relay|pose_sink|patrol|rviz2|topic pub|bag record|bag play'; true"
docker exec pr01-humble bash -c "pkill -9 -f 'turtlesim|teleop|topic pub'; true"
docker exec pr07-humble bash -c "pkill -INT -f '[l]aunch'; sleep 5; pkill -9 -f '[i]gn gazebo'; true"
docker exec pr08-humble bash -c "pkill -INT -f '[l]aunch|[b]ag play|[m]easure_loc'; sleep 4; pkill -9 -f '[a]mcl|[m]ap_server|[l]ifecycle_m'; true"
docker exec pr09-humble bash -c "pkill -INT -f '[p]erception_node'; sleep 3; pkill -9 -f '[s]end_fixture'; true"
docker exec pr10-humble bash -c "pkill -INT -f '[s]cene_adapter'; sleep 3; ros2 daemon stop; true"
docker stop pr01-humble pr02-humble pr07-humble pr08-humble pr09-humble pr10-humble   # контейнеры — по желанию; ROS внутри них тогда тоже спит
```

Проверить: `hyprctl clients | grep -iE 'turtle|rviz'` — окон нет; `docker ps` — статус.
Перед новым опытом: `docker start`, окна — `term.sh`, пауков `topic pub` не оставлять —
несколько издателей/издателей `/tf_static` ломают наблюдения.
