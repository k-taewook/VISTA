"""생성된 CSV 검증: 형식, 주기, 정상 구간 통계, 이상 주입/임계 초과 확인.
LabVIEW 출력 CSV(라벨 파일 없음)도 검사 가능.

사용:  python vista_validate.py ../data/sample_anomaly.csv
"""
import csv, json, os, statistics as st, sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(os.path.dirname(HERE), "config", "channels.json")
FMT = "%Y-%m-%d %H:%M:%S.%f"


def main(path):
    with open(CFG, encoding="utf-8") as f:
        cfg = json.load(f)
    chs = cfg["channels"]
    with open(path, encoding="utf-8") as f:
        rows = list(csv.reader(f))
    hdr, data = rows[0], rows[1:]
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + msg)
        ok = ok and bool(cond)

    check(hdr == ["Timestamp"] + [c["name"] for c in chs], f"헤더 = {hdr}")
    check(all(len(r) == len(hdr) for r in data), f"모든 행 컬럼 수 {len(hdr)}개 ({len(data)}행)")

    ts = [datetime.strptime(r[0], FMT) for r in data]
    dts = [(b - a).total_seconds() for a, b in zip(ts, ts[1:])]
    check(all(d > 0 for d in dts), "타임스탬프 단조 증가")
    print(f"     평균 주기 {st.mean(dts) * 1000:.0f} ms (설정 {cfg['period_ms']} ms)")

    lab_path = os.path.splitext(path)[0] + "_labels.csv"
    lab = set()
    has_labels = os.path.exists(lab_path)
    if has_labels:
        with open(lab_path, encoding="utf-8") as f:
            for r in list(csv.reader(f))[1:]:
                lab.add((r[0], r[1]))
        row_ts = {r[0] for r in data}
        names = {c["name"] for c in chs}
        missing = [k for k in lab if k[0] not in row_ts or k[1] not in names]
        check(not missing, f"라벨 {len(lab)}건 모두 데이터의 시각/채널과 일치 (불일치 {len(missing)}건)")
        n_kinds = {}
        with open(lab_path, encoding="utf-8") as f:
            for r in list(csv.reader(f))[1:]:
                n_kinds[r[2]] = n_kinds.get(r[2], 0) + 1
        print(f"     라벨 종류별 샘플 수: {n_kinds}")
        # 이상 구간 길이: 상태(ChState)가 다음 주기로 이어지는지 확인
        an = cfg["anomaly"]
        pos = {r[0]: k for k, r in enumerate(data)}
        typ = {}
        with open(lab_path, encoding="utf-8") as f:
            for r in list(csv.reader(f))[1:]:
                if r[0] in pos:
                    typ[(pos[r[0]], r[1])] = r[2]
        for kind, (lo, hi) in (("spike", an["spike_len_samples"]), ("drift", an["drift_len_samples"])):
            lens = []
            for c in chs:
                run = 0
                for k in range(len(data) + 1):
                    if typ.get((k, c["name"])) == kind:
                        run += 1
                    elif run:
                        lens.append(run)
                        run = 0
            if lens:
                med = st.median(lens)
                check(lo <= med <= hi * 2, f"{kind} 구간 길이 중앙값 {med:g}샘플 (설정 {lo}~{hi}, 구간 {len(lens)}개)")
    else:
        print("     (라벨 파일 없음: 전체 구간을 정상으로 간주하여 통계 검사)")

    for i, c in enumerate(chs, start=1):
        vals = [float(r[i]) for r in data]
        clean = [float(r[i]) for r in data if (r[0], c["name"]) not in lab]
        over = sum(not (c["low"] <= v <= c["high"]) for v in vals)
        print(f"[{c['name']}] 이상주입 {len(vals) - len(clean)}/{len(vals)}샘플, 임계초과 {over}샘플")
        m, s = st.mean(clean), st.stdev(clean)
        tol = 4 * c["sigma"] / len(clean) ** 0.5
        check(abs(m - c["mean"]) < tol, f"  정상구간 평균 {m:.3f} (설정 {c['mean']}, 허용 ±{tol:.3f})")
        check(abs(s - c["sigma"]) < 0.2 * c["sigma"], f"  정상구간 σ {s:.3f} (설정 {c['sigma']})")
        fp = sum(1 for v in clean if not (c["low"] <= v <= c["high"]))
        check(fp == 0, f"  정상구간 임계 초과 {fp}건")

    print("\n결과:", "ALL PASS" if ok else "FAIL 있음")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "data", "vista_data.csv"))
