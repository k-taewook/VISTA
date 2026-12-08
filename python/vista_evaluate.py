"""VISTA 감지 성능 평가 (9~10주차): 정답 라벨 vs 판정 결과.

이벤트 = 한 채널에서 라벨이 연속으로 붙은 구간(스파이크 1개, 드리프트 1개).
  감지율      : 구간 시작 ~ 구간 끝 + grace 샘플 안에 판정이 1번이라도 있으면 감지
  반응 지연    : 구간 시작부터 첫 판정까지의 샘플 수
  조기 감지    : 드리프트에서 첫 판정이 '첫 임계 초과'보다 앞선 비율
  오탐        : 어떤 라벨 구간(+ tail 샘플)과도 겹치지 않는 판정 묶음 수

사용:  python vista_evaluate.py ../data/sample_anomaly.csv
       python vista_evaluate.py ../data/week9_test.csv --detect ../data/week9_test_detect_py.csv
       (같은 이름의 _labels.csv, _detect.csv 필요. LabVIEW 출력도 같은 형식이면 그대로 평가 가능)
"""
import argparse, csv, json, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(os.path.dirname(HERE), "config", "channels.json")


def runs(flags):
    """[bool] -> [(start, end)] 연속 True 구간"""
    out, s = [], None
    for i, f in enumerate(flags + [False]):
        if f and s is None:
            s = i
        elif not f and s is not None:
            out.append((s, i - 1))
            s = None
    return out


def evaluate(data_path, labels, detects, cfg):
    with open(data_path, encoding="utf-8") as f:
        rows = list(csv.reader(f))[1:]
    idx = {r[0]: k for k, r in enumerate(rows)}
    n = len(rows)
    grace = cfg["detect"]["grace"]
    tail = cfg["detect"]["long_n"]
    res = {"samples": n, "channels": {}}
    tot = {"events": 0, "detected": 0, "fa": 0, "lat": [], "drift": 0, "early": 0}
    for ci, c in enumerate(cfg["channels"], start=1):
        name = c["name"]
        lab = [None] * n
        for ts, ch, typ in labels:
            if ch == name and ts in idx:
                lab[idx[ts]] = typ
        al = [False] * n
        for ts, ch in detects:
            if ch == name and ts in idx:
                al[idx[ts]] = True
        vals = [float(r[ci]) for r in rows]
        events = []
        for s, e in runs([x is not None for x in lab]):
            typ = lab[s]
            hit = next((k for k in range(s, min(n, e + grace + 1)) if al[k]), None)
            cross = next((k for k in range(s, e + 1) if not (c["low"] <= vals[k] <= c["high"])), None)
            events.append({"type": typ, "start": s, "end": e, "hit": hit, "cross": cross})
        covered = [False] * n
        for ev in events:
            for k in range(ev["start"], min(n, ev["end"] + tail + 1)):
                covered[k] = True
        fa = sum(1 for s, e in runs(al) if not any(covered[k] for k in range(s, e + 1)))
        det = [ev for ev in events if ev["hit"] is not None]
        lat = [ev["hit"] - ev["start"] for ev in det]
        drifts = [ev for ev in det if ev["type"] == "drift" and ev["cross"] is not None]
        early = [ev for ev in drifts if ev["hit"] < ev["cross"]]
        res["channels"][name] = {
            "events": len(events), "detected": len(det), "fa": fa,
            "lat_mean": st.mean(lat) if lat else None,
            "spike": (sum(1 for e in det if e["type"] == "spike"), sum(1 for e in events if e["type"] == "spike")),
            "drift": (sum(1 for e in det if e["type"] == "drift"), sum(1 for e in events if e["type"] == "drift")),
            "early": (len(early), len(drifts)),
        }
        tot["events"] += len(events); tot["detected"] += len(det); tot["fa"] += fa
        tot["lat"] += lat; tot["drift"] += len(drifts); tot["early"] += len(early)
    res["total"] = tot
    return res


def load_csv(path, cols):
    with open(path, encoding="utf-8") as f:
        return [tuple(r[:cols]) for r in list(csv.reader(f))[1:]]


def report(res, period_ms):
    t = res["total"]
    print(f"샘플 {res['samples']}개 (채널당)")
    for name, c in res["channels"].items():
        lat = f"{c['lat_mean']:.1f}" if c["lat_mean"] is not None else "-"
        print(f"[{name}] 감지 {c['detected']}/{c['events']} (spike {c['spike'][0]}/{c['spike'][1]}, "
              f"drift {c['drift'][0]}/{c['drift'][1]}), 평균 지연 {lat}샘플, "
              f"드리프트 조기감지 {c['early'][0]}/{c['early'][1]}, 오탐 {c['fa']}건")
    rate = 100 * t["detected"] / t["events"] if t["events"] else 0
    lat = st.mean(t["lat"]) if t["lat"] else 0
    print(f"전체 감지율 {rate:.1f}% ({t['detected']}/{t['events']}), 평균 반응 지연 {lat:.2f}샘플 "
          f"(약 {lat * period_ms:.0f} ms @ {period_ms} ms), 드리프트 조기감지 {t['early']}/{t['drift']}, "
          f"오탐 {t['fa']}건 (1,000샘플당 {1000 * t['fa'] / (res['samples'] * len(res['channels'])):.2f})")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--period", type=int, default=200, help="반응 지연을 ms로 환산할 주기")
    p.add_argument("--detect", help="판정 파일 경로 (기본: <data>_detect.csv)")
    a = p.parse_args()
    with open(CFG, encoding="utf-8") as f:
        cfg = json.load(f)
    base = os.path.splitext(a.path)[0]
    labels = load_csv(base + "_labels.csv", 3) if os.path.exists(base + "_labels.csv") else []
    detects = [r[:2] for r in load_csv(a.detect or base + "_detect.csv", 2)]
    report(evaluate(a.path, labels, detects, cfg), a.period)


if __name__ == "__main__":
    main()
