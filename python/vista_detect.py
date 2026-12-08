"""VISTA 이상 감지 (LabVIEW Detector의 참조 구현, 9주차).

샘플마다 채널별로 두 기준을 OR로 결합한다.
  ① 정적 임계값: 값 < 하한 또는 값 > 상한            -> THRESHOLD
  ② 동적 변화율: |최근 short_n 평균 - 최근 long_n 평균| > rate_limit  -> RATE
결과는 <data>_detect.csv (Timestamp,Channel,Rule,Value) 로 저장한다.

사용:  python vista_detect.py ../data/sample_anomaly.csv
       python vista_detect.py ../data/week9_test.csv --suffix _detect_py   (LabVIEW 결과와 비교용)
"""
import argparse, csv, json, os
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(os.path.dirname(HERE), "config", "channels.json")


class ChannelDetector:
    """채널 1개의 판정기. LabVIEW에서는 Mean PtByPt 두 개(short_n, long_n)로 같은 계산을 한다."""

    def __init__(self, ch, short_n, long_n):
        self.ch = ch
        self.s = deque(maxlen=short_n)
        self.l = deque(maxlen=long_n)

    def update(self, v):
        self.s.append(v)
        self.l.append(v)
        c = self.ch
        thr = v < c["low"] or v > c["high"]
        diff = abs(sum(self.s) / len(self.s) - sum(self.l) / len(self.l))
        rate = diff > c["rate_limit"]
        rule = "+".join(r for r, on in (("THRESHOLD", thr), ("RATE", rate)) if on)
        return rule, diff


def load_cfg(path=CFG):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def detect_file(path, cfg, rate_override=None):
    """CSV 전체를 샘플 순서대로 흘려 보내며 판정. [(ts, ch, rule, value)] 반환"""
    d = cfg["detect"]
    chs = cfg["channels"]
    if rate_override:
        chs = [dict(c, rate_limit=rate_override[c["name"]]) for c in chs]
    dets = [ChannelDetector(c, d["short_n"], d["long_n"]) for c in chs]
    out = []
    with open(path, encoding="utf-8") as f:
        rows = list(csv.reader(f))[1:]
    for r in rows:
        for i, (c, det) in enumerate(zip(chs, dets), start=1):
            v = float(r[i])
            rule, _ = det.update(v)
            if rule:
                out.append((r[0], c["name"], rule, v))
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--suffix", default="_detect", help="출력 파일 접미사 (LabVIEW 결과와 비교할 때 _detect_py 등)")
    a = p.parse_args()
    cfg = load_cfg()
    out = detect_file(a.path, cfg)
    dst = os.path.splitext(a.path)[0] + a.suffix + ".csv"
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Timestamp", "Channel", "Rule", "Value"])
        for ts, ch, rule, v in out:
            w.writerow([ts, ch, rule, f"{v:.3f}"])
    print(f"이상 판정 {len(out)}건 -> {dst}")


if __name__ == "__main__":
    main()
