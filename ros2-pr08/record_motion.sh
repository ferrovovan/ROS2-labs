#!/usr/bin/env bash
# Запись движения для ПР08 в СВОЁМ контейнере/домене/партиции (изоляция!).
# Внутри pr08-humble. Bag: fixtures/pr08-run (не должен существовать).
set -x
cd /work/ros2-pr08
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=15
export GZ_PARTITION=pr08
unset DISPLAY
mkdir -p evidence/pr08

ros2 launch course_simulation simulation.launch.py headless:=true \
  > evidence/pr08/run_record_sim.log 2>&1 &
SIM=$!

# ждём появления /clock (gz сервер поднялся)
for i in $(seq 1 60); do
  ros2 topic info /clock >/dev/null 2>&1 && break
  sleep 2
done

ros2 bag record --storage mcap --use-sim-time -o fixtures/pr08-run \
  /vehicle/scan /vehicle/odom /tf /tf_static /clock \
  > evidence/pr08/run_record_bag.log 2>&1 &
BAG=$!

sleep 5
# едем вперёд ~25 real-с (RTF~0.5 -> ~12 sim-с -> ~4 м при 0,35 м/с)
ros2 run course_simulation drive_source --speed 0.35 \
  > evidence/pr08/run_record_drive.log 2>&1 &
DRIVE=$!
sleep 25
kill -INT $DRIVE 2>/dev/null
ros2 run course_simulation drive_source --speed 0.0 --once \
  >> evidence/pr08/run_record_drive.log 2>&1
# дописываем запись до >=50 sim-секунд
sleep 75
kill -INT $BAG 2>/dev/null
sleep 5
kill -INT $SIM 2>/dev/null
wait $BAG 2>/dev/null
wait $SIM 2>/dev/null
echo RECORD_SCRIPT_DONE
