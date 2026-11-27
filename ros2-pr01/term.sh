#!/usr/bin/env bash
export DOCKER_HOST=unix:///run/docker.sock
# usage: ./term.sh A|B|C — окно терминала, подключённое к контейнеру pr01-humble
case "$1" in
  A) hint="Запусти: ros2 run turtlesim turtlesim_node" ;;
  B) hint="Запусти: ros2 run turtlesim turtle_teleop_key, жми стрелки в этом окне" ;;
  C) hint="Наблюдение: ros2 node list / ros2 topic ..." ;;
  *) echo "usage: $0 A|B|C"; exit 1 ;;
esac
exec alacritty --title "PR01 $1" -e docker exec -it pr01-humble bash -c \
  "source /opt/ros/humble/setup.bash && export ROS_DOMAIN_ID=16 && cd /work && echo '== $hint ==' && exec bash"
