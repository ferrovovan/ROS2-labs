# GUIDE ПР11 — команды для терминала

Табличное Q-learning на дискретной полосе. Без ROS и Docker: чистый Python
3.10+, среда и оценщик из `.course-kit/v1/rl_intro/` (в git не входит).
Все команды — для **хоста**, из каталога `~/NSU/ROS2-course/ros2-pr11`.

## 1. Тесты

```bash
cd ~/NSU/ROS2-course/ros2-pr11
PYTHONPATH=../.course-kit/v1/rl_intro python3 -B -m unittest discover -s labs/pr11/tests -v
# ожидаем: Ran 6 tests ... OK
# (эталонный переход seed=12, числа обновления 1.20/1.96, ε-расписание,
#  порядок действий при равных Q)
```

## 2. Обучение

```bash
PYTHONPATH=../.course-kit/v1/rl_intro python3 -B labs/pr11/train.py --output evidence/pr11/q-table.json
# ожидаем: q-table saved: evidence/pr11/q-table.json
# 2000 эпизодов, α=0.20, γ=0.95, Random(12) — обучение детерминировано,
# файл побайтово совпадает на любой машине
```

## 3. Оценка

```bash
python3 -B ../.course-kit/v1/rl_intro/evaluate.py --policy evidence/pr11/q-table.json --output evidence/pr11/evaluation.json
# ожидаем ровно эти строки (10 фиксированных EVAL_SEEDS, в обучении не участвовали):
# straight: финиши 6/10, сходы 4, лимит 0, return 7.04 ± 9.16
# q_learning: финиши 10/10, сходы 0, лимит 0, return 15.18 ± 0.29
```

## 4. Регенерация логов (по желанию)

```bash
PYTHONPATH=../.course-kit/v1/rl_intro python3 -B -m unittest discover -s labs/pr11/tests -v > evidence/pr11/tests-after.txt 2>&1; echo exit=$?   # ожидаем: exit=0
```

## 5. Разбор

Числа зачёта и пределы применимости — [evidence/pr11/interpretation.md](evidence/pr11/interpretation.md).
Терминальные состояния (remaining=0, |offset|>3) вне таблицы — бутстрап
Q читается только при `terminated=False`.
