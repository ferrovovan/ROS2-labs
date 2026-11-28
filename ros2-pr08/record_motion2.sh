#!/usr/bin/env bash
# Запись движения №2 для ПР08:闭环 по odom — едем ~4 м, глушим командой 0 в цикле.
set -x
cd /work/ros2-pr08
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=15
export GZ_PARTITION=pr08
unset DISPLAY

# страхуемся от остатков предыдущего прогона (двойной gz-сервер ломает odom)
pkill -9 -f "[i]gn gazebo|[r]obot_state_pub|[p]arameter_bridge|[_]adapter|[d]rive_source|[b]ag record" 2>/dev/null
sleep 2
ros2 daemon stop >/dev/null 2>&1

ros2 launch course_simulation simulation.launch.py headless:=true \
  > evidence/pr08/run_record_sim.log 2>&1 &
SIM=$!
for i in $(seq 1 60); do ros2 topic info /clock >/dev/null 2>&1 && break; sleep 2; done

ros2 bag record --storage mcap --use-sim-time -o fixtures/pr08-run2 \
  /vehicle/scan /vehicle/odom /tf /tf_static /clock \
  > evidence/pr08/run_record_bag.log 2>&1 &
BAG=$!
sleep 5

# Едет ПРОВЕРЕННЫЙ drive_source (ставит stamp из /clock; адаптер отбрасывает
# команды без валидного штампа — самописный нодер без stamp ехал «на месте»).
# Скорость 0.2 -> ~0.45 м/с по sim-времени (RTF~0.5), окно измерений 10..30 с
# симуляции должно попасть на движение. Остановка — по odom x>=7.2 (до стены).
: > /tmp/odom_stop
ros2 run course_simulation drive_source --speed 0.2 > /tmp/drive-run.log 2>&1 &
DRIVE=$!

python3 - <<'PY' > /tmp/odom_mon.log 2>&1
import rclpy, time
from nav_msgs.msg import Odometry
from rclpy.node import Node

class Mon(Node):
    def __init__(self):
        super().__init__('odom_mon')
        self.x = 0.0
        self.create_subscription(Odometry, '/vehicle/odom', self.cb, 10)

    def cb(self, m):
        self.x = m.pose.pose.position.x

rclpy.init()
mon = Mon()
t0 = time.monotonic()
while time.monotonic() - t0 < 120:
    rclpy.spin_once(mon, timeout_sec=0.1)
    if mon.x >= 7.2:
        break
with open('/tmp/odom_stop', 'w') as f:
    f.write(f'x={mon.x:.3f} t={time.monotonic():.1f}\n')
rclpy.shutdown()
PY

kill -INT $DRIVE 2>/dev/null
sleep 1
#series нулевых команд, чтобы плагин не держал последнюю nonzero
ros2 run course_simulation drive_source --speed 0.0 --period 0.2 --once >> /tmp/drive-run.log 2>&1 || true

sleep 45          # дотягиваем запись: окно 10..30 sim-с гарантированно внутри
kill -INT $BAG 2>/dev/null
sleep 5
kill -9 -- -$SIM 2>/dev/null || pkill -9 -f "[i]gn gazebo|[r]obot_state_pub|[p]arameter_bridge|[_]adapter" 2>/dev/null
wait $BAG 2>/dev/null
echo RECORD2_SCRIPT_DONE
