#!/usr/bin/env bash
# Стадия «Доказать»: свежий буфер tf2, эталонный amcl.yaml, измеритель ДО player.
# Внутри pr08-humble: домен 15, без X. Порядок: localization -> measure -> play.
set -x
cd /work/ros2-pr08
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=15
unset DISPLAY

ros2 launch localization_case localization.launch.py \
  map:=/work/ros2-pr08/evidence/pr08/map.yaml \
  > evidence/pr08/fixed-localization.log 2>&1 &
LOC=$!
sleep 8

ros2 run localization_case measure_localization.py \
  --out /tmp/measure_result.json \
  --warmup 10 --duration 20 --hz 10 \
  > evidence/pr08/fixed-measure.log 2>&1 &
MEAS=$!

ros2 bag play fixtures/pr08-run3 > /tmp/fixed-play.log 2>&1 &
PLAY=$!

wait $MEAS 2>/dev/null          # измеритель сам завершится по концу окна
sleep 3
kill -INT $PLAY 2>/dev/null     # player дописывает остаток
wait $PLAY 2>/dev/null
sleep 2
kill -INT $LOC 2>/dev/null      # AMCL при живом времени
wait $LOC 2>/dev/null
cp /tmp/measure_result.json evidence/pr08/measure_result.json
echo FIXED_SCRIPT_DONE
