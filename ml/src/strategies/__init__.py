from strategies.base import Strategy
from strategies.momentum import MomentumStrategy
from strategies.trend_following import TrendFollowingStrategy
from strategies.risk_parity import RiskParityStrategy
from strategies.ml_signal import MLSignalStrategy
from strategies.equal_weight import EqualWeightStrategy


STRATEGY_REGISTRY = {
    "momentum": MomentumStrategy,
    "trend_following": TrendFollowingStrategy,
    "risk_parity": RiskParityStrategy,
    "ml_signal": MLSignalStrategy,
    "equal_weight": EqualWeightStrategy,
}


def get_strategy(template, params=None):
    return STRATEGY_REGISTRY[template](params=params)
