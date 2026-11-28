#!/usr/bin/env bash
# Окно A|B для ПР08 (запускать на хосте из корня репозитория: ./ros2-pr08/term.sh A)
# Внутри окна уже: source /opt/ros/humble, ROS_DOMAIN_ID=15, unset DISPLAY,
# cd /work/ros2-pr08 и source install/setup.bash (если собрано).
export DOCKER_HOST=unix:///run/docker.sock
case "$1" in
  A) hint="локализация: ros2 launch localization_case localization.launch.py map:=... (GUIDE раздел 4)" ;;
  B) hint="replay и замер: ros2 bag play / measure_localization.py (GUIDE разделы 4-5)" ;;
  *) echo "usage: $0 A|B"; exit 1 ;;
esac
exec alacritty --title "PR08 $1" -e docker exec -it pr08-humble bash -c \
  "source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=15; unset DISPLAY; cd /work/ros2-pr08; \
   if [ -f install/setup.bash ]; then source install/setup.bash; \
   else echo '== install/ нет — сначала GUIDE.md раздел 2 (colcon build + source install/setup.bash) =='; fi; \
   echo '== $hint =='; exec bash"
