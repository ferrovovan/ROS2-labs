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
  Ноды практик живут в контейнерах `pr01-humble` (сеть-дефолт, /work=ros2-pr01) и
  `pr02-humble` (/work=корень репозитория, используется для ПР02–ПР06).
- Файлы, созданные из контейнера, принадлежат root — после команд в контейнере выполнять
  `docker exec <c> chown -R 1000:1000 /work/<dir>`, иначе edit/write с хоста отказывает.

## Рабочие окна (как открывать)

- Шаблон: `ros2-pr02/term.sh A|B|C` (для новых практик — копия с своим именем контейнера,
  путем install/setup.bash и заголовком `PR0n <буква>`); запускать
  `setsid <путь>/term.sh X </dev/null >/dev/null 2>&1 &` — иначе окно умрёт вместе с сессией.
- Окна alacritty подключаются через `docker exec -it <container> bash`, внутри
  `source /opt/ros/humble/setup.bash` (+ `source install/setup.bash` своего workspace —
  с 2026-11-27 term.sh делает это условно и печатает подсказку, если workspace не собран),
  `export ROS_DOMAIN_ID=16`.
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

- Каждый «терминал» = `docker exec -w /work/<prNN>-* -e ROS_DOMAIN_ID=16 <container> bash -c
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
- ПР07 (не выполнена): файла плана нет (PLANS.md удалён), план восстанавливать со
  страницы курса pr07; риск — headless EGL без GPU, план Б через X11; потребуются
  `ros-humble-ros-gz`, `ros-humble-ackermann-msgs`.

## Комплектность для сдачи (аудит 2026-11-27)

- `required_paths` манифестов `.course-kit/v1/practices/manifests/prNN.json` — все на месте
  в ros2-pr01…ros2-pr06; tests.txt во всех — зелёные pytest; `AI_USAGE.md` — записи PR01–PR06.
- `report.json` есть только в ros2-pr01 (решение пользователя — см. выше), в pr02–pr06 его нет.
- Корневой CI добавлен 2026-11-27: `tools/check_submission.py` (манифесты всех ПР, JSON,
  py-синтаксис, AI_USAGE, анти-артефакты) + зеркальные workflow `.github/workflows/submission.yml`
  и `.gitverse/workflows/submission.yml`; старый `.github/workflows/ci.yml` (layout ПР01) удалён.
  В ros2-pr02–pr06 локальных CI по-прежнему нет — не требуется, проверка корневая.
- `term.sh` есть только в ros2-pr02 (шаблон окон).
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
docker stop pr01-humble pr02-humble        # контейнеры — по желанию; ROS внутри них тогда тоже спит
```

Проверить: `hyprctl clients | grep -iE 'turtle|rviz'` — окон нет; `docker ps` — статус.
Перед новым опытом: `docker start`, окна — `term.sh`, пауков `topic pub` не оставлять —
несколько издателей/издателей `/tf_static` ломают наблюдения.
