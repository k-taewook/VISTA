"""VISTA 장시간 실행 분석 (13~14주차 시나리오·내구성 테스트).

LabVIEW로 오래 돌린 결과 파일들을 한 번에 점검한다.
  - 데이터: 행 수, 실행 시간, 주기 평균/최대, 주기의 2배 넘게 비는 구간(끊김)
  - 판정·이벤트: 개수, 실제 이상과 무관한 이벤트(오탐)
  - 처리 완료: 판정·이벤트 파일이 데이터 끝까지 처리됐는지 (Monitor가 따라잡았는지)

사용:  python vista_soak.py ../data/week14_normal.csv
       python vista_soak.py ../data/week14_test.csv --period 200
"""
import argparse, csv, os, statistics as st
from datetime import datetime

FMT = "%Y-%m-%d %H:%M:%S.%f"


def read(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return [r for r in list(csv.reader(f))[1:] if r]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--period", type=int, default=200, help="설정한 생성 주기(ms)")
    a = p.parse_args()
    base = os.path.splitext(a.path)[0]
    rows = read(a.path)
    labels = read(base + "_labels.csv") or []
    detect = read(base + "_detect.csv")
    events = read(base + "_events.csv")

    ts = [datetime.strptime(r[0], FMT) for r in rows]
    dts = [(b - x).total_seconds() * 1000 for x, b in zip(ts, ts[1:])]
    dur = (ts[-1] - ts[0]).total_seconds()
    gaps = [(rows[i][0], d) for i, d in enumerate(dts) if d > 2 * a.period]
    print(f"[데이터] {len(rows)}행, 실행 {dur / 60:.1f}분")
    print(f"  주기 평균 {st.mean(dts):.1f} ms, 표준편차 {st.pstdev(dts):.1f} ms, 최대 {max(dts):.0f} ms (설정 {a.period} ms)")
    print(f"  주기의 2배 넘게 빈 구간: {len(gaps)}개" + (f", 예: {gaps[:3]}" if gaps else ""))
    print(f"[라벨] 이상 샘플 {len(labels)}건")

    if detect is not None:
        last = max((r[0] for r in detect), default="-")
        print(f"[판정] {len(detect)}건, 마지막 판정 {last}")
    if events is not None:
        starts = [r for r in events if r[2] == "START"]
        ends = [r for r in events if r[2] == "END"]
        print(f"[이벤트] START {len(starts)}, END {len(ends)}, 종료 안 된 이벤트 {len(starts) - len(ends)}")
        if not labels:
            print(f"  정상 데이터 → 이벤트가 모두 오탐: {len(starts)}건")
    if detect is not None and not labels:
        print(f"  정상 데이터 → 판정이 모두 오탐: {len(detect)}건")


if __name__ == "__main__":
    main()
