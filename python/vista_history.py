"""VISTA 이력 조회 (LabVIEW HistoryViewer의 참조 구현, 12주차).

데이터 파일과 이벤트 로그를 불러와 기간을 골라 그래프로 다시 보여 주고,
이벤트 구간(START~END)을 빨간색으로 하이라이트한다.
라벨 파일이 있으면 '실제 이상 구간'을 회색 배경으로 함께 그려, 로그가 실제 이상 시점과 맞는지 확인한다.

사용:  python vista_history.py ../data/week9_test.csv
       python vista_history.py ../data/week9_test.csv --start "2026-10-28 17:12:00" --end "2026-10-28 17:13:00"
"""
import argparse, csv, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(os.path.dirname(HERE), "config", "channels.json")
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def runs(flags):
    out, s = [], None
    for i, f in enumerate(flags + [False]):
        if f and s is None:
            s = i
        elif not f and s is not None:
            out.append((s, i - 1)); s = None
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--events", help="이벤트 로그 (기본: <data>_events.csv, 없으면 _events_py.csv)")
    p.add_argument("--start", default="", help="조회 시작 시각 (문자열 비교, 비우면 처음부터)")
    p.add_argument("--end", default="9999", help="조회 끝 시각")
    p.add_argument("--out", help="그림 파일 (기본: <data>_history.png)")
    a = p.parse_args()
    with open(CFG, encoding="utf-8") as f:
        chs = json.load(f)["channels"]
    base = os.path.splitext(a.path)[0]
    ev_path = a.events or (base + "_events.csv" if os.path.exists(base + "_events.csv") else base + "_events_py.csv")
    with open(a.path, encoding="utf-8") as f:
        rows = [r for r in list(csv.reader(f))[1:] if r and a.start <= r[0] <= a.end]
    with open(ev_path, encoding="utf-8") as f:
        ev = [r for r in list(csv.reader(f))[1:] if r]
    lab = {}
    if os.path.exists(base + "_labels.csv"):
        with open(base + "_labels.csv", encoding="utf-8") as f:
            lab = {(r[0], r[1]) for r in list(csv.reader(f))[1:] if r}
    ts = [r[0] for r in rows]
    pos = {t: i for i, t in enumerate(ts)}

    fig, axes = plt.subplots(len(chs), 1, figsize=(12, 2.4 * len(chs)), sharex=True)
    n_ev = 0
    for k, (ax, c) in enumerate(zip(axes, chs), start=1):
        y = [float(r[k]) for r in rows]
        for s, e in runs([(t, c["name"]) in lab for t in ts]):
            ax.axvspan(s - 0.5, e + 0.5, color="#D5DDE3", lw=0)
        ax.plot(y, color="#0B6E8A", lw=0.8)
        on = None                         # 창 밖에서 시작/끝난 이벤트도 창 경계로 잘라 그린다
        for r in ev:
            if r[1] != c["name"]:
                continue
            if r[2] == "START":
                on = r[0]
            elif on is not None:
                i0 = next((i for i, t in enumerate(ts) if t >= on), None)
                i1 = max((i for i, t in enumerate(ts) if t <= r[0]), default=None)
                if i0 is not None and i1 is not None and i0 <= i1:
                    ax.plot(range(i0, i1 + 1), y[i0:i1 + 1], color="#C8553D", lw=1.6, marker="o", ms=2.5)
                    n_ev += 1
                on = None
        ax.axhline(c["high"], color="#C8553D", ls="--", lw=0.6)
        ax.axhline(c["low"], color="#C8553D", ls="--", lw=0.6)
        ax.set_ylabel(f"{c['name']} ({c['unit']})")
    tick = list(range(0, len(ts), max(1, len(ts) // 6)))
    axes[-1].set_xticks(tick)
    axes[-1].set_xticklabels([ts[i][11:19] for i in tick])
    axes[0].set_title(f"이력 조회: {os.path.basename(a.path)}  (빨강: 로그된 이상 이벤트, 회색: 실제 이상 구간, 점선: 임계값)")
    fig.tight_layout()
    out = a.out or base + "_history.png"
    fig.savefig(out, dpi=130)
    print(f"{len(rows)}행, 이벤트 {n_ev}개 표시 -> {out}")


if __name__ == "__main__":
    main()
