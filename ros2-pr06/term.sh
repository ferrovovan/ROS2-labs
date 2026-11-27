#!/usr/bin/env bash
# Окно A|B|C для ПР06 (запускать на хосте из корня репозитория: ./ros2-pr06/term.sh A)
# Внутри окна уже: source /opt/ros/humble, ROS_DOMAIN_ID=13, cd /work/ros2-pr06
# и source install/setup.bash (если собрано; иначе — подсказка, см. GUIDE.md раздел 2)
export DOCKER_HOST=unix:///run/docker.sock
case "$1" in
  A) hint="ros2 launch course_description rsp.launch.py" ;;
  B) hint="ros2 run tf2_ros tf2_echo base_link camera_link" ;;
  C) hint="наблюдение: node list / topic info -v /tf_static" ;;
  *) echo "usage: $0 A|B|C"; exit 1 ;;
esac
exec alacritty --title "PR06 $1" -e docker exec -it pr02-humble bash -c \
  "source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=13; cd /work/ros2-pr06; \
   if [ -f install/setup.bash ]; then source install/setup.bash; \
   else echo '== install/ нет — сначала GUIDE.md раздел 2 (colcon build + source install/setup.bash) =='; fi; \
   echo '== $hint =='; exec bash"
