"""VISTA 가상 데이터 생성기 (LabVIEW VI의 참조 구현).

사용:  python vista_generator.py --samples 2000 --fast
       python vista_generator.py --period 200          (실시간, Ctrl+C로 종료)
"""
import argparse, csv, json, os, random, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


class ChannelGen:
    """채널 1개의 값 생성. 정상=가우시안, 이상=스파이크/드리프트 주입."""

    def __init__(self, ch, an, rng):
        self.ch, self.an, self.rng = ch, an, rng
        self.left = 0          # 진행 중인 이상 구간의 남은 샘플 수
        self.kind = None       # spike | drift
        self.total = 0
        self.sign = 1

    def _start(self):
        a, r = self.an, self.rng
        self.kind = "spike" if r.random() < a["spike_ratio"] else "drift"
        lo, hi = a["spike_len_samples"] if self.kind == "spike" else a["drift_len_samples"]
        self.total = self.left = r.randint(lo, hi)
        self.sign = r.choice([1, -1])

    def next(self):
        """(값, 이상종류 또는 빈 문자열)"""
        c, r = self.ch, self.rng
        base = r.gauss(c["mean"], c["sigma"])
        if self.left == 0 and r.random() < self.an["start_prob"]:
            self._start()
        if self.left == 0:
            return base, ""
        margin = (c["high"] - c["mean"]) if self.sign > 0 else (c["mean"] - c["low"])
        if self.kind == "spike":
            # 임계값을 확실히 넘는 값 (margin의 1.1~1.5배)
            base = c["mean"] + self.sign * margin * r.uniform(1.1, 1.5)
        else:
            # 드리프트: 구간 끝에서 margin의 1.3배까지 선형 변화
            step = self.total - self.left + 1
            base += self.sign * margin * 1.3 * step / self.total
        kind = self.kind
        self.left -= 1
        return base, kind


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", default=os.path.join(ROOT, "config", "channels.json"))
    p.add_argument("--out", default=os.path.join(ROOT, "data", "vista_data.csv"))
    p.add_argument("--labels", default=None, help="정답 라벨 파일(기본: <out>_labels.csv)")
    p.add_argument("--period", type=int, help="생성 주기(ms), 기본은 config 값")
    p.add_argument("--samples", type=int, default=0, help="0이면 무한")
    p.add_argument("--fast", action="store_true", help="대기 없이 가상 시간으로 즉시 생성")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--normal-only", action="store_true", help="이상 주입 없음")
    a = p.parse_args()

    with open(a.config, encoding="utf-8") as f:
        cfg = json.load(f)
    period = (a.period or cfg["period_ms"]) / 1000
    an = dict(cfg["anomaly"])
    if a.normal_only:
        an["start_prob"] = 0
    rng = random.Random(a.seed)
    gens = [ChannelGen(c, an, rng) for c in cfg["channels"]]
    names = [c["name"] for c in cfg["channels"]]
    labels_path = a.labels or os.path.splitext(a.out)[0] + "_labels.csv"

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    new = not os.path.exists(a.out) or os.path.getsize(a.out) == 0
    t = time.time()
    n = 0
    with open(a.out, "a", newline="", encoding="utf-8") as f, \
         open(labels_path, "a", newline="", encoding="utf-8") as lf:
        w, lw = csv.writer(f), csv.writer(lf)
        if new:
            w.writerow(["Timestamp"] + names)
            lw.writerow(["Timestamp", "Channel", "Type"])
            f.flush(); lf.flush()
        try:
            while a.samples == 0 or n < a.samples:
                if not a.fast:
                    time.sleep(period)
                    t = time.time()
                else:
                    t += period
                ts = datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S.") + f"{int(t * 1000) % 1000:03d}"
                row = []
                for g, nm in zip(gens, names):
                    v, kind = g.next()
                    row.append(f"{v:.3f}")
                    if kind:
                        lw.writerow([ts, nm, kind])
                w.writerow([ts] + row)
                f.flush(); lf.flush()   # 리더가 바로 읽을 수 있도록 매 줄 flush
                n += 1
        except KeyboardInterrupt:
            pass
    print(f"{n} rows -> {a.out}")


if __name__ == "__main__":
    main()
