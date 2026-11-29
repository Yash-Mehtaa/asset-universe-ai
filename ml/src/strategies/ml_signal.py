# Names that must stay: the class names, template_name, default_params keys, generate_signals, and the p_up column. Names that can change: the local names.
from strategies.base import Strategy, TradeSignal


class MLSignalStrategy(Strategy):
    template_name = "ml_signal"
    default_params = {
        "top_n": 5,
        "min_prob": 0.5,
        "rebalance_threshold": 0.02,
        "max_position_weight": 0.30,
    }

    def generate_signals(self, history, current_holdings):
        r = []
        ty = {}
        for k, d in history.items():
            s, t = k.split("|")
            ty[s] = t
            p = float(d["p_up"].iloc[-1])
            if p == p:
                r.append((s, t, p))
        r.sort(key=lambda x: x[2], reverse=True)
        top = [x for x in r[:self.params["top_n"]] if x[2] >= self.params["min_prob"]]
        ts = {s for s, _, _ in top}
        out = []
        for s, w in current_holdings.items():
            if s not in ts and w > 0.001:
                out.append(TradeSignal(symbol=s, asset_type=ty.get(s, "stock"), side="sell", target_weight=0.0,
                                       rationale=f"{s} dropped out of the ML top {self.params['top_n']}, exiting position."))
        if not top:
            return out
        tw = self._normalize_with_cap({s: p for s, _, p in top}, self.params["max_position_weight"])
        rk = {s: i + 1 for i, (s, _, _) in enumerate(top)}
        for s, t, p in top:
            w = current_holdings.get(s, 0.0)
            if abs(tw[s] - w) < self.params["rebalance_threshold"]:
                continue
            out.append(TradeSignal(symbol=s, asset_type=t, side="buy" if tw[s] > w else "sell", target_weight=tw[s],
                                   rationale=f"#{rk[s]} ML pick: {s} prob up {p:.3f}. Target {tw[s]*100:.1f}% of portfolio."))
        return out


class MLWideStrategy(MLSignalStrategy):
    template_name = "ml_wide"
    default_params = {**MLSignalStrategy.default_params, "top_n": 20}
