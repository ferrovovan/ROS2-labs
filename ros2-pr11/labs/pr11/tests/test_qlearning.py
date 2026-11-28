"""Юнит-тесты ПР11: обновление Q различает terminated и truncated."""
import sys
import unittest
from pathlib import Path

_HERE = Path(__file__).resolve().parents[1]            # labs/pr11 — там train.py
_REPO = Path(__file__).resolve().parents[5]            # корень репозитория (ROS2-course)
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_REPO / '.course-kit' / 'v1' / 'rl_intro'))

from lane_env import ACTIONS, LaneEnv  # noqa: E402

from train import epsilon_for, greedy_index, q_update  # noqa: E402


class TestQUpdate(unittest.TestCase):
    def test_terminated_ignores_bootstrap(self):
        # r=2, Q=1, terminated → 1 + 0.2·(2−1) = 1.20 (max Q(s′) не участвует)
        self.assertAlmostEqual(q_update(1.0, 2.0, True, 4.0), 1.20, places=9)

    def test_truncated_bootstraps(self):
        # truncated → цель = 2 + 0.95·4 = 5.8; Q = 1 + 0.2·4.8 = 1.96
        self.assertAlmostEqual(q_update(1.0, 2.0, False, 4.0), 1.96, places=9)


class TestEnvTransition(unittest.TestCase):
    def test_first_transition_seed12(self):
        env = LaneEnv()
        state, _ = env.reset(seed=12)
        nxt, reward, terminated, truncated, _ = env.step('straight')
        self.assertEqual((state, 'straight', reward, nxt), ((1, 8), 'straight', 0.85, (1, 7)))
        self.assertFalse(terminated or truncated)

    def test_off_lane_terminates_with_penalty(self):
        env = LaneEnv()
        env.reset(seed=12)
        env.step('left')  # offset 1 → -1 + снос
        nxt, reward, terminated, _, info = env.step('left')
        self.assertLess(abs(nxt[0]), 99)
        self.assertIsInstance(info['off_lane'], bool)
        self.assertLessEqual(reward, 1.0 + 8.0)  # штраф/бонус конечны
        if info['off_lane']:
            self.assertTrue(terminated)


class TestPolicy(unittest.TestCase):
    def test_greedy_ties_pick_first_action(self):
        self.assertEqual(ACTIONS[greedy_index([0.0, 5.0, 5.0, 1.0])], 'left')
        self.assertEqual(ACTIONS[greedy_index([0.0, 0.0, 0.0, 0.0])], 'straight')

    def test_epsilon_schedule(self):
        self.assertAlmostEqual(epsilon_for(0), 1.0, places=9)
        self.assertAlmostEqual(epsilon_for(600), 0.5, places=9)
        self.assertAlmostEqual(epsilon_for(1500), 0.05, places=9)
        self.assertAlmostEqual(epsilon_for(99999), 0.05, places=9)


if __name__ == '__main__':
    unittest.main()
