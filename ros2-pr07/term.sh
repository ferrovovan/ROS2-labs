#!/usr/bin/env bash
# Окно A|B|C для ПР07 (запускать на хосте из корня репозитория: ./ros2-pr07/term.sh A)
# Внутри окна уже: source /opt/ros/humble, ROS_DOMAIN_ID=14, unset DISPLAY, cd /work/ros2-pr07
# и source install/setup.bash (если собрано; иначе — подсказка, см. GUIDE.md раздел 2)
export DOCKER_HOST=unix:///run/docker.sock
case "$1" in
  A) hint="ros2 launch course_simulation simulation.launch.py world:=... bridge_config:=... headless:=true (GUIDE раздел 3)" ;;
  B) hint="проверки: node list / topic echo / drive_source (GUIDE разделы 4-6)" ;;
  C) hint="запись bag: ros2 bag record ... (GUIDE раздел 9)" ;;
  *) echo "usage: $0 A|B|C"; exit 1 ;;
esac
exec alacritty --title "PR07 $1" -e docker exec -it pr07-humble bash -c \
  "source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=14 GZ_PARTITION=pr07; unset DISPLAY; cd /work/ros2-pr07; \
   if [ -f install/setup.bash ]; then source install/setup.bash; \
   else echo '== install/ нет — сначала GUIDE.md раздел 2 (colcon build + source install/setup.bash) =='; fi; \
   echo '== $hint =='; exec bash"
