#!/usr/bin/env bash
# Окно A|B|C для ПР02 (запускать на хосте из корня репозитория: ./ros2-pr02/term.sh A)
# Внутри окна уже: source /opt/ros/humble, ROS_DOMAIN_ID=12, cd /work/ros2-pr02
# и source install/setup.bash (если собрано; иначе — подсказка, см. GUIDE.md раздел 2)
export DOCKER_HOST=unix:///run/docker.sock
case "$1" in
  A) hint="ros2 launch turtle_bringup sim.launch.py" ;;
  B) hint="ros2 topic pub ..." ;;
  C) hint="наблюдение: node list / topic info / pose" ;;
  *) echo "usage: $0 A|B|C"; exit 1 ;;
esac
exec alacritty --title "PR02 $1" -e docker exec -it pr02-humble bash -c \
  "source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=12; cd /work/ros2-pr02; \
   if [ -f install/setup.bash ]; then source install/setup.bash; \
   else echo '== install/ нет — сначала GUIDE.md раздел 2 (colcon build + source install/setup.bash) =='; fi; \
   echo '== $hint =='; exec bash"
