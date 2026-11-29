# Names that must stay: the class name, template_name, default_params keys, and generate_signals. Names that can change: the local names.
from strategies.base import Strategy, TradeSignal


class EqualWeightStrategy(Strategy):
    template_name = "equal_weight"
    default_params = {"rebalance_threshold": 0.01, "invest_fraction": 0.94}

    def generate_signals(self, history, current_holdings):
        k = list(history.keys())
        if not k:
            return []
        w = self.params["invest_fraction"] / len(k)
        out = []
        for x in k:
            s, t = x.split("|")
            c = current_holdings.get(s, 0.0)
            if abs(w - c) < self.params["rebalance_threshold"]:
                continue
            out.append(TradeSignal(symbol=s, asset_type=t, side="buy" if w > c else "sell", target_weight=w,
                                   rationale=f"Equal weight rebalance: {s} target {w*100:.1f}%."))
        return out
