#!/usr/bin/env bash
# Окна ПР09: docker exec в pr09-humble, домен 18, workspace ros2-pr09.
# Использование: setsid ./term.sh A </dev/null >/dev/null 2>&1 &   (или B)
set -euo pipefail
WIN="${1:-A}"
exec alacritty --title "PR09 $WIN" -e docker exec -it pr09-humble bash -lc '
  source /opt/ros/humble/setup.bash
  export ROS_DOMAIN_ID=18
  unset DISPLAY
  cd /work/ros2-pr09
  [ -f install/setup.bash ] && source install/setup.bash || echo "workspace не собран: colcon build --symlink-install"
  exec bash'
