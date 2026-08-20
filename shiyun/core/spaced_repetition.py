"""SM-2 间隔重复算法（纯函数，无副作用）。

评分（grade）：
    0 完全忘记    1 只记得一点    2 记错
    3 想起来了但勉强  4 记得清楚  5 非常流利
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

# 首轮间隔天数
_FIRST_INTERVAL = 1.0
_SECOND_INTERVAL = 6.0
_MIN_EASE = 1.3


@dataclass
class ReviewResult:
    interval_days: float   # 下次复习间隔（天）
    ease: float            # 易度因子
    reps: int              # 连续答对次数
    due_at: datetime       # 下次到期时间


def sm2(grade: int, interval_days: float = 0.0, ease: float = 2.5, reps: int = 0) -> tuple[float, float, int]:
    """经典 SM-2 更新公式，返回 (新间隔天数, 新易度, 新连续答对数)。"""
    if grade < 0 or grade > 5:
        raise ValueError(f"grade 必须在 0..5，收到 {grade}")

    if grade >= 3:
        if reps == 0:
            new_interval = _FIRST_INTERVAL
        elif reps == 1:
            new_interval = _SECOND_INTERVAL
        else:
            new_interval = round(interval_days * ease)
        new_reps = reps + 1
        new_ease = ease + (0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02))
    else:
        new_interval = _FIRST_INTERVAL
        new_reps = 0
        new_ease = ease

    new_ease = max(_MIN_EASE, new_ease)
    new_interval = max(_FIRST_INTERVAL, new_interval)
    return new_interval, new_ease, new_reps


def next_due_at(interval_days: float, now: datetime | None = None) -> datetime:
    """由间隔天数算出到期时间。"""
    now = now or datetime.now()
    return now + timedelta(days=interval_days)


def review(grade: int, interval_days: float, ease: float, reps: int, now: datetime | None = None) -> ReviewResult:
    """一次评分 → 完整的新状态（含到期时间）。"""
    new_interval, new_ease, new_reps = sm2(grade, interval_days, ease, reps)
    return ReviewResult(
        interval_days=new_interval,
        ease=new_ease,
        reps=new_reps,
        due_at=next_due_at(new_interval, now),
    )
