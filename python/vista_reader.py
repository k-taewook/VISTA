"""VISTA 실시간 스트림 리더 (LabVIEW StreamReader의 참조 구현, 7주차).

생성기가 이어 쓰는 CSV에서 '새로 추가된 완성된 줄'만 읽어 큐로 넘긴다.
프로듀서(파일 폴링) - 컨슈머(파싱/처리) 두 스레드 구조.

사용:  python vista_reader.py ../data/live.csv --duration 30 --echo ../data/live_echo.csv --verify
"""
import argparse, os, queue, threading, time


class StreamReader:
    """마지막으로 읽은 바이트 위치(offset)를 기억하고, 개행으로 끝난 줄만 돌려준다."""

    def __init__(self, path):
        self.path = path
        self.offset = 0          # 다음에 읽을 바이트 위치
        self.retries = 0         # 파일 열기 실패(잠금 등)로 재시도한 횟수

    def poll(self):
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return []
        if size < self.offset:   # 파일이 새로 만들어졌거나 잘림 -> 처음부터
            self.offset = 0
        if size == self.offset:
            return []
        try:
            with open(self.path, "rb") as f:
                f.seek(self.offset)
                chunk = f.read(size - self.offset)
        except OSError:
            self.retries += 1    # 쓰는 쪽이 잡고 있으면 다음 주기에 재시도
            return []
        end = chunk.rfind(b"\n")
        if end < 0:              # 아직 완성된 줄이 없음 (쓰는 중인 마지막 줄)
            return []
        self.offset += end + 1   # 완성된 줄까지만 소비, 나머지는 다음에 다시 읽음
        lines = chunk[: end + 1].decode("utf-8").split("\n")
        return [l.rstrip("\r") for l in lines if l.strip() and not l.startswith("Timestamp")]


def parse(line):
    """'시각,값1,값2,값3' -> (시각, [값1, 값2, 값3])"""
    parts = line.split(",")
    return parts[0], [float(v) for v in parts[1:]]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--poll", type=int, default=100, help="폴링 주기(ms)")
    p.add_argument("--duration", type=float, default=0, help="실행 시간(초), 0이면 Ctrl+C까지")
    p.add_argument("--echo", help="컨슈머가 받은 줄을 그대로 기록할 파일")
    p.add_argument("--verify", action="store_true", help="종료 후 원본과 받은 줄을 비교")
    a = p.parse_args()

    q = queue.Queue()
    stop = threading.Event()
    reader = StreamReader(a.path)
    got = []

    def producer():
        while not stop.is_set():
            for line in reader.poll():
                q.put(line)
            time.sleep(a.poll / 1000)
        for line in reader.poll():   # 종료 직전 남은 줄까지 회수
            q.put(line)
        q.put(None)

    def consumer():
        echo = open(a.echo, "w", encoding="utf-8", newline="") if a.echo else None
        while True:
            line = q.get()
            if line is None:
                break
            ts, vals = parse(line)
            got.append(line)
            if echo:
                echo.write(line + "\n")
        if echo:
            echo.close()

    threads = [threading.Thread(target=producer), threading.Thread(target=consumer)]
    for t in threads:
        t.start()
    t0 = time.time()
    try:
        while not a.duration or time.time() - t0 < a.duration:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    stop.set()
    for t in threads:
        t.join()
    print(f"읽은 행 {len(got)}개, 파일 열기 재시도 {reader.retries}회")

    if a.verify:
        with open(a.path, encoding="utf-8") as f:
            src = [l.rstrip("\r\n") for l in f if l.strip() and not l.startswith("Timestamp")]
        src = src[: len(got)] if len(src) >= len(got) else src
        ok_count = len(got) == len(src)
        ok_same = got == src
        ok_dup = len(set(got)) == len(got)
        print(("PASS" if ok_count else "FAIL") + f" 행 수 일치 (원본 {len(src)} / 수신 {len(got)})")
        print(("PASS" if ok_same else "FAIL") + " 순서와 내용 일치 (누락·변형 없음)")
        print(("PASS" if ok_dup else "FAIL") + " 중복 없음")


if __name__ == "__main__":
    main()
