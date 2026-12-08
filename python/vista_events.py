"""VISTA 이벤트 로그 (LabVIEW Logger의 참조 구현, 11주차).

샘플마다 나오는 판정(_detect.csv)을 '이상 이벤트' 단위로 묶는다.
  - 알람이 꺼져 있다가 켜지는 순간  -> START (시각, 채널, 판정 근거, 값)
  - 알람이 hold 샘플보다 오래 꺼지면  -> END   (종료가 확정된 시각, 그때의 값)
hold를 두는 이유: 드리프트 도중 알람이 1~2샘플 깜빡여도 이벤트가 쪼개지지 않게.

결과: <data>_events.csv  (Timestamp,Channel,Event,Rule,Value)

사용:  python vista_events.py ../data/week9_test.csv            (판정은 <data>_detect.csv 사용)
       python vista_events.py ../data/week9_test.csv --hold 0   (깜빡임 비교용)
"""
import argparse, csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(os.path.dirname(HERE), "config", "channels.json")


def build_events(rows, detects, names, hold):
    """rows: 데이터 행, detects: {(ts, ch): (rule, value)} -> 이벤트 목록"""
    out = []
    state = {n: {"on": False, "off": 0, "last": None} for n in names}
    for r in rows:
        ts = r[0]
        for n in names:
            s = state[n]
            d = detects.get((ts, n))
            if d:
                if not s["on"]:
                    out.append((ts, n, "START", d[0], d[1]))
                    s["on"] = True
                s["off"] = 0
                s["last"] = (ts, d)
            elif s["on"]:
                s["off"] += 1
                if s["off"] > hold:
                    k = names.index(n) + 1
                    out.append((ts, n, "END", "", r[k]))
                    s["on"] = False
    return out                           # 끝까지 켜져 있으면 END 없이 남는다 (LabVIEW도 동일)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--detect", help="판정 파일 (기본: <data>_detect.csv)")
    p.add_argument("--hold", type=int, default=5, help="알람이 이 샘플 수보다 오래 꺼져야 이벤트 종료")
    p.add_argument("--suffix", default="_events_py")
    a = p.parse_args()
    with open(CFG, encoding="utf-8") as f:
        names = [c["name"] for c in json.load(f)["channels"]]
    base = os.path.splitext(a.path)[0]
    with open(a.path, encoding="utf-8") as f:
        rows = [r for r in list(csv.reader(f))[1:] if r]
    with open(a.detect or base + "_detect.csv", encoding="utf-8") as f:
        detects = {(r[0], r[1]): (r[2], r[3]) for r in list(csv.reader(f))[1:] if r}
    ev = build_events(rows, detects, names, a.hold)
    dst = base + a.suffix + ".csv"
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Timestamp", "Channel", "Event", "Rule", "Value"])
        w.writerows(ev)
    starts = sum(1 for e in ev if e[2] == "START")
    print(f"이벤트 {starts}개 (판정 {len(detects)}줄, hold {a.hold}) -> {dst}")


if __name__ == "__main__":
    main()
