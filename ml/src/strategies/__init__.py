from strategies.base import Strategy
from strategies.momentum import MomentumStrategy
from strategies.trend_following import TrendFollowingStrategy
from strategies.risk_parity import RiskParityStrategy
from strategies.ml_signal import MLSignalStrategy, MLWideStrategy
from strategies.equal_weight import EqualWeightStrategy
from strategies.ml_tilt import MLTiltStrategy


STRATEGY_REGISTRY = {
    "momentum": MomentumStrategy,
    "trend_following": TrendFollowingStrategy,
    "risk_parity": RiskParityStrategy,
    "ml_signal": MLSignalStrategy,
    "ml_wide": MLWideStrategy,
    "equal_weight": EqualWeightStrategy,
    "ml_tilt": MLTiltStrategy,
}


def get_strategy(template, params=None):
    return STRATEGY_REGISTRY[template](params=params)
