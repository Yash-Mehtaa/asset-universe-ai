# Names that must stay: the class name, template_name, default_params keys, generate_signals, and the p_up column. Names that can change: the local names.
import numpy as np
from strategies.base import Strategy, TradeSignal
from strategies.risk_parity import RiskParityStrategy


class MLTiltStrategy(Strategy):
    template_name = "ml_tilt"
    default_params = {
        "tilt": 1.0,
        "rebalance_threshold": 0.05,
        "max_position_weight": 0.30,
    }

    def generate_signals(self, history, current_holdings):
        b = RiskParityStrategy(params={"rebalance_threshold": 0.0}).generate_signals(history, {})
        ty = {k.split("|")[0]: k.split("|")[1] for k in history}
        bw = {x.symbol: x.target_weight for x in b}
        p = {k.split("|")[0]: float(d["p_up"].iloc[-1]) for k, d in history.items()}
        v = np.array([p[s] for s in bw])
        z = (v - v.mean()) / v.std() if len(v) > 1 and v.std() > 0 else np.zeros(len(v))
        raw = {s: bw[s] * float(np.exp(self.params["tilt"] * zz)) for s, zz in zip(bw, z)}
        tw = self._normalize_with_cap(raw, self.params["max_position_weight"])
        out = []
        for s, w in current_holdings.items():
            if s not in tw and w > 0.001:
                out.append(TradeSignal(symbol=s, asset_type=ty.get(s, "stock"), side="sell", target_weight=0.0,
                                       rationale=f"{s} no longer in the tilted risk parity universe, exiting position."))
        for s, w in tw.items():
            c = current_holdings.get(s, 0.0)
            if abs(w - c) < self.params["rebalance_threshold"]:
                continue
            out.append(TradeSignal(symbol=s, asset_type=ty[s], side="buy" if w > c else "sell", target_weight=float(w),
                                   rationale=f"Tilted risk parity: {s} target {w*100:.1f}% (inverse vol weight times ML tilt, prob up {p[s]:.3f})."))
        return out
