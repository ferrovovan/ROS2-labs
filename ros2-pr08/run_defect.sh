#!/usr/bin/env bash
# Стадия «Сломать»: AMCL с дефектной копией конфига (base_frame_id: chassis).
# Внутри pr08-humble. Ошибку наблюдаем несколько секунд; дефектный AMCL
# останавливаем SIGINT'ом, ПОКА player ещё публикует /clock, затем player.
set -x
cd /work/ros2-pr08
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=15
unset DISPLAY

ros2 launch localization_case localization.launch.py \
  map:=/work/ros2-pr08/evidence/pr08/map.yaml \
  params_file:=/work/ros2-pr08/src/localization_case/config/amcl-defect.yaml \
  > evidence/pr08/defect-broken.txt 2>&1 &
LOC=$!

ros2 bag play fixtures/pr08-run3 > /tmp/defect-play.log 2>&1 &
PLAY=$!

sleep 25
kill -INT $LOC 2>/dev/null      # сначала AMCL — время ещё живое
sleep 2
kill -INT $PLAY 2>/dev/null     # потом player
wait $LOC 2>/dev/null
wait $PLAY 2>/dev/null
grep -m3 -i "chassis\|LookupErr\|Could not transform" evidence/pr08/defect-broken.txt \
  > evidence/pr08/defect-symptom.txt
echo DEFECT_SCRIPT_DONE
