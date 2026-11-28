#!/usr/bin/env python3
"""ПР11: табличное Q-learning на дискретной полосе (LaneEnv из course kit).

Параметры из условия: Q с нуля, α=0.20, γ=0.95, 2000 эпизодов со seed 0…1999,
отдельный генератор выбора действий с seed 12, ε=max(0.05, 1 − i/1200), при
равных Q — первое действие порядка ('straight','left','right','stop').
Результат: {"schema_version": 1, "q": [remaining-1][offset+3][action]}.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from lane_env import ACTIONS, LANE_LIMIT, ROUTE_LENGTH, LaneEnv

ALPHA = 0.20
GAMMA = 0.95
EPISODES = 2000
ACTION_SEED = 12
EPS_DECAY = 1200
EPS_MIN = 0.05


def epsilon_for(episode_index: int) -> float:
    return max(EPS_MIN, 1 - episode_index / EPS_DECAY)


def greedy_index(scores) -> int:
    """Жадный выбор: при равных Q — первое действие заданного порядка."""
    best = 0
    for i in range(1, len(scores)):
        if scores[i] > scores[best]:
            best = i
    return best


def q_update(q_value: float, reward: float, terminated: bool, max_next: float) -> float:
    """Q(s,a) ← Q(s,a) + α·(цель − Q(s,a)); цель = r при terminated,
    иначе r + γ·max Q(s′,·) — включая truncated."""
    target = reward if terminated else reward + GAMMA * max_next
    return q_value + ALPHA * (target - q_value)


def empty_table():
    return [[[0.0] * len(ACTIONS) for _ in range(2 * LANE_LIMIT + 1)]
            for _ in range(ROUTE_LENGTH)]


def table_lookup(table, state):
    offset, remaining = state
    return table[remaining - 1][offset + LANE_LIMIT]


def train(rng) -> list:
    env = LaneEnv()
    table = empty_table()
    for episode in range(EPISODES):
        state, _ = env.reset(seed=episode)
        epsilon = epsilon_for(episode)
        while True:
            scores = table_lookup(table, state)
            if rng.random() < epsilon:
                action = rng.choice(ACTIONS)
            else:
                action = ACTIONS[greedy_index(scores)]
            next_state, reward, terminated, truncated, _ = env.step(action)
            q_row = table_lookup(table, state)
            # бутстрап нужен только когда эпизод продолжается (terminated=False);
            # терминальные состояния (remaining=0, |offset|>3) вне таблицы — не читаем
            max_next = 0.0 if terminated else max(table_lookup(table, next_state))
            q_row[ACTIONS.index(action)] = q_update(
                q_row[ACTIONS.index(action)], reward, terminated, max_next)
            if terminated or truncated:
                break
            state = next_state
    return table


def main() -> None:
    from random import Random

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    table = train(Random(ACTION_SEED))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps({'schema_version': 1, 'q': table}, allow_nan=False) + '\n',
        encoding='utf-8')
    print(f'q-table saved: {args.output}')


if __name__ == '__main__':
    main()
