#!/usr/bin/env bash
# Запись движения №3 для ПР08. Отличия от №2: запись не считается успешной,
# пока (а)odom НЕ поедает по живой теме и (б)готовый bag НЕ проверен читалкой:
# размах x >= 6 м и x в окне 10..30 с симуляции растёт. №2 оказался стоячим
# (odom x==0 все 94 с) — AMCL от стоячей записи фильтр не обновляет,
# /amcl_pose = одно начальное сообщение, метрик нет.
set -x
cd /work/ros2-pr08
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROS_DOMAIN_ID=15
export GZ_PARTITION=pr08
unset DISPLAY

pkill -9 -f "[i]gn gazebo|[r]obot_state_pub|[p]arameter_bridge|[_]adapter|[d]rive_source|[b]ag record" 2>/dev/null
sleep 3
ros2 daemon stop >/dev/null 2>&1
rm -rf fixtures/pr08-run3

# --- мир ---
ros2 launch course_simulation simulation.launch.py headless:=true \
  > evidence/pr08/run_record3_sim.log 2>&1 &
SIM=$!
for i in $(seq 1 60); do ros2 topic info /clock > /dev/null 2>&1 && break; sleep 2; done
sleep 10   # мир должен сделать несколько шагов физики

X0=$(timeout 8 python3 - <<'PY'
import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
rclpy.init(); n=Node('x0'); box=[0.0]
n.create_subscription(Odometry,'/vehicle/odom',lambda m:box.__setitem__(0,m.pose.pose.position.x),10)
import time; t=time.time()
while time.time()-t<6: rclpy.spin_once(n,timeout_sec=0.1)
print(f'{box[0]:.3f}'); rclpy.shutdown()
PY
)
echo "START_X=$X0"

# --- запись (с самого начала движения) ---
ros2 bag record --storage mcap --use-sim-time -o fixtures/pr08-run3 \
  /vehicle/scan /vehicle/odom /tf /tf_static /clock \
  > evidence/pr08/run_record3_bag.log 2>&1 &
BAG=$!
sleep 5

# --- движение: ПРОВЕРЕННЫЙ drive_source (штампует команды из /clock) ---
ros2 run course_simulation drive_source --speed 0.2 > /tmp/drive3.log 2>&1 &
DRIVE=$!

# живой гейт: ждём фактического разгона (x >= 7.2 сим-метра) до 240 с
timeout 260 python3 - <<'PY'
import rclpy, sys, time
from nav_msgs.msg import Odometry
from rclpy.node import Node
rclpy.init(); n=Node('gate'); box=[0.0,0.0]
def cb(m):
    x=m.pose.pose.position.x
    box[0]=max(box[0],x); box[1]=x
n.create_subscription(Odometry,'/vehicle/odom',cb,10)
t=time.time(); last=t
while time.time()-t<240:
    rclpy.spin_once(n,timeout_sec=0.1)
    if box[0]>=7.2: break
    if time.time()-last>=20:
        last=time.time(); print('gate max_x=%.2f now=%.2f'%(box[0],box[1]),flush=True)
print('GATE max_x=%.2f'%box[0])
sys.exit(0 if box[0]>=7.0 else 1)
PY
GATE=$?
echo "MOTION_GATE=$GATE"

kill -INT $DRIVE 2>/dev/null
sleep 1
ros2 run course_simulation drive_source --speed 0.0 --period 0.2 --once >> /tmp/drive3.log 2>&1 || true
sleep 8
kill -INT $BAG 2>/dev/null
wait $BAG 2>/dev/null
sleep 3
kill -9 $SIM 2>/dev/null
pkill -9 -f "[i]gn gazebo|[r]obot_state_pub|[p]arameter_bridge|[_]adapter" 2>/dev/null
wait 2>/dev/null

# --- валидация записи из самого файла ---
python3 - <<'PY'
import rosbag2_py, sys
from rclpy.serialization import deserialize_message
from nav_msgs.msg import Odometry
r=rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri='fixtures/pr08-run3',storage_id='mcap'),
       rosbag2_py.ConverterOptions('',''))
pts=[]
while r.has_next():
    t,data,_=r.read_next()
    if t!='/vehicle/odom': continue
    o=deserialize_message(data,Odometry)
    pts.append((o.header.stamp.sec+o.header.stamp.nanosec*1e-9,o.pose.pose.position.x))
if not pts:
    print('VALIDATE_FAIL empty odom'); sys.exit(1)
dur=pts[-1][0]-pts[0][0]
xs=[p[1] for p in pts]
mw=max(p[1] for p in pts if p[0]<=32)
lo=min(p[1] for p in pts if 10<=p[0]<=30); hi=max(p[1] for p in pts if 10<=p[0]<=30)
ok = (pts[0][1]<0.5) and (mw>=6.0) and (hi-lo>=2.0) and (dur>=32)
print('VALIDATE n=%d dur=%.1f x0=%.2f max<=32s=%.2f win10_30=[%.2f,%.2f] => %s'
      %(len(pts),dur,pts[0][1],mw,lo,hi,'OK' if ok else 'FAIL'))
sys.exit(0 if ok else 1)
PY
VAL=$?
echo "BAG_VALIDATION=$VAL"
echo RECORD3_SCRIPT_DONE
