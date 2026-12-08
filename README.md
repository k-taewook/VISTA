# VISTA

**Virtual Instrumentation System for Telemetry & Anomaly-detection**

실제 센서 없이 파일 스트리밍으로 3채널(온도, 압력, 진동) 계측 데이터를 만들고, LabVIEW 애플리케이션이 이를 실시간으로 읽어 **모니터링, 이상 감지, 알람, 로깅, 이력 조회**까지 수행하는 가상 계측 시스템입니다.

인하공업전문대학 디지털시스템설계 프로젝트 (2026년 2학기)

| 구분 | 내용 |
|---|---|
| 구현 | LabVIEW 2026 Q3 (시스템 전체), Python (검증용 참조 구현) |
| 하드웨어 | 사용하지 않음 (DAQ 없이 소프트웨어로 전 과정 구현) |
| 발표 자료 | [VISTA_발표자료.pdf](docs/presentation/VISTA_발표자료.pdf) |
| 시연 영상 | (링크 추가 예정) |

![Monitor 대시보드](docs/images/monitor_alarm.png)

## 결과 요약

| 검증 시나리오 | 결과 |
|---|---|
| 정상 데이터 32분 연속 운전 | **오탐 0건** |
| 이상 주입 (스파이크·드리프트 127개) | **감지율 100%**, 평균 반응 지연 약 0.9초, 드리프트 95%를 임계값 도달 전에 감지 |
| 내구성 | 큐 적체 최대 2개, 메모리 증가 없음, 파일 I/O 오류 없음 |
| 이력 조회 | 실제 이상 130개 모두 이벤트 로그에 기록, 무관한 이벤트 0개 |
| 구현 정확성 | LabVIEW 판정·이벤트 로그가 파이썬 참조 구현과 **줄 단위로 완전히 일치** (최대 2,116건) |

## 시스템 구조

```mermaid
flowchart LR
    G["① 가상 데이터 생성기<br/>Generator.vi"] -->|CSV 한 줄씩 append| F[("data.csv<br/>labels.csv")]
    F -->|새로 추가된 줄만 읽기| R["② 스트림 리더<br/>프로듀서 루프"]
    R -->|Queue| C["③ 모니터링·상태 판단<br/>컨슈머 루프"]
    C --> D["④ 이상 감지·알람<br/>Detect.vi, EventState.vi"]
    D --> L[("detect.csv<br/>events.csv")]
    L --> H["⑤ 이력 조회<br/>HistoryViewer.vi"]
    M(["Main.vi: 한 번 실행, 정지 순서 자동"]) -.-> G
    M -.-> R
    M -.-> H
```

| 모듈 | 하는 일 | 핵심 구현 |
|---|---|---|
| ① 가상 데이터 생성기 | 정규분포 노이즈 + 스파이크·드리프트 이상 주입, 정답 라벨 기록 | Box-Muller, 이상 상태 클러스터를 시프트 레지스터로 유지, Formula Node |
| ② 실시간 스트림 리더 | 생성기가 쓰는 파일에서 새 줄만 읽어 큐로 전달 | 읽은 위치(offset) 기억, 줄바꿈으로 끝난 줄만 처리, 프로듀서-컨슈머 |
| ③ 모니터링·상태 판단 | 실시간 그래프, 정상/주의/이상 3단계, 이동 통계 | 20샘플 이동평균·표준편차 |
| ④ 이상 감지·알람 | 정적 임계값 OR 동적 변화율, 판정 근거 기록, 알람 | \|최근 5개 평균 − 최근 20개 평균\| > kσ, START/END 이벤트(5샘플 hold) |
| ⑤ 로깅·이력 조회 | 판정·이벤트 로그, 기간 조회와 이상 구간 하이라이트 | 시각 문자열 비교, NaN 하이라이트 |

## 화면

| 실시간 대시보드 | 알람과 이벤트 |
|---|---|
| ![대시보드](docs/images/monitor_dashboard.png) | ![알람](docs/images/alarm_event.png) |

| 이력 조회 (빨강: 이상 이벤트 구간) | 생성기와 모니터 동시 실행 |
|---|---|
| ![이력 조회](docs/images/history_viewer.png) | ![동시 실행](docs/images/generator_monitor.png) |

## 블록 다이어그램

`.vi` 파일은 바이너리라 GitHub에서 열리지 않아서, 주요 블록 다이어그램을 이미지로 함께 둡니다.

| Monitor.vi 프로듀서 루프 (스트림 리더) | Monitor.vi 컨슈머 루프 |
|---|---|
| ![프로듀서](docs/images/diagram_monitor_producer.png) | ![컨슈머](docs/images/diagram_monitor_consumer.png) |

| Generator.vi | 정답 라벨 기록 |
|---|---|
| ![Generator](docs/images/diagram_generator.png) | ![라벨](docs/images/diagram_label.png) |

**GenChannel.vi 리팩터링**: 처음에는 Select 노드 약 50개로 만들었다가 버그(이상 구간이 1샘플로 끝남)를 찾기 어려워 Formula Node 약 20줄로 다시 구성했습니다.

| 수정 전 | 수정 후 |
|---|---|
| ![수정 전](docs/images/genchannel_before.png) | ![수정 후](docs/images/genchannel_formula.png) |

## 검증 방법

시스템은 LabVIEW로만 구현했고, **같은 알고리즘을 파이썬으로 따로 구현해 LabVIEW 결과를 검증**했습니다.

1. Generator가 이상을 주입할 때마다 정답 라벨(`*_labels.csv`)을 남깁니다.
2. LabVIEW Monitor가 만든 판정·이벤트 파일을 라벨과 비교해 감지율, 오탐, 반응 지연을 계산합니다.
3. 같은 데이터에 파이썬 참조 구현을 돌려 LabVIEW 결과와 줄 단위로 비교합니다.

| 주차 | 비교 대상 | LabVIEW = 파이썬 |
|---|---|---|
| 9 | 판정 | 1,063 / 1,063 |
| 10 | 판정 (Pressure 기준 조정 후) | 1,105 / 1,105 |
| 11 | 판정 / 이벤트 | 661 / 661, 88 / 88 |
| 14 | 판정 / 이벤트 | 2,116 / 2,116, 230 / 230 |

변화율 기준(kσ)은 파이썬으로 이상 데이터 10세트와 정상 100,000샘플을 돌려, 오탐 0을 유지하면서 반응이 가장 빠른 값으로 정했습니다 (Temp·Vibration 2.0σ, Pressure 1.8σ).

![이력 조회 참조 그림](docs/images/history_python.png)

## 폴더 구조

```
VISTA/
├── src/                  LabVIEW 프로젝트
│   ├── VISTA.lvproj      프로젝트 파일
│   ├── Main.vi           실행 시작점 (통합)
│   ├── Generator.vi      ① 가상 데이터 생성기
│   ├── GenChannel.vi     채널 1개 값 생성 (Formula Node)
│   ├── Monitor.vi        ②③④ 리더, 대시보드, 감지, 로그
│   ├── ChStatus.vi       정상/주의/이상 판정
│   ├── Detect.vi         임계값 + 변화율 판정
│   ├── EventState.vi     이벤트 START/END 판정
│   ├── HistoryViewer.vi  ⑤ 이력 조회
│   ├── ChState.ctl       이상 상태 타입 정의
│   ├── VISTA_Stop.vi     정지 신호 전역 변수
│   └── archive/          리팩터링 전 GenChannel
├── python/               검증용 참조 구현
│   ├── vista_generator.py  데이터 생성
│   ├── vista_validate.py   생성 데이터 검증
│   ├── vista_reader.py     스트림 리더
│   ├── vista_detect.py     이상 판정
│   ├── vista_events.py     이벤트 로그
│   ├── vista_evaluate.py   감지율·오탐·지연 평가
│   ├── vista_history.py    이력 그래프
│   └── vista_soak.py       장시간 실행 분석
├── config/channels.json  채널 파라미터, 판정 기준
├── data/                 실험 데이터와 결과 (week9~14)
└── docs/
    ├── weekly/           주차별 진행보고 (5~15주차)
    ├── images/           README 이미지
    └── presentation/     발표 자료 (PDF, PPTX)
```

## 실행 방법

### LabVIEW

1. **LabVIEW 2026 Q3 이상**에서 `src/VISTA.lvproj`를 엽니다 (낮은 버전에서는 열리지 않습니다).
2. `Main.vi`를 열어 File Path에 새 데이터 파일 경로를 지정합니다.
3. 실행하면 Generator와 Monitor 화면이 열립니다.
4. Main의 STOP을 누르면 생성기 → 1초 뒤 모니터 순서로 멈추고, 이력 조회 화면이 열립니다.

생성 주기, 이상 확률 등은 `Generator.vi`의 기본값으로 정합니다 (Main에서 서브 VI로 호출되므로 저장된 기본값을 사용).

### Python (검증)

Python 3 표준 라이브러리만 사용합니다. 이력 그래프만 `matplotlib`이 필요합니다.

```bash
python python/vista_validate.py data/week14_test.csv          # 생성 데이터 검증
python python/vista_evaluate.py data/week14_test.csv          # LabVIEW 판정의 감지율·오탐·지연
python python/vista_detect.py data/week14_test.csv --suffix _detect_py   # 파이썬 참조 판정
python python/vista_soak.py data/week14_normal.csv            # 장시간 실행 분석
python python/vista_history.py data/week14_test.csv           # 이력 그래프
```

## 한계와 개선 방향

| 한계 | 개선 방향 |
|---|---|
| PC 부하가 있으면 생성 주기가 끊김 (32분 중 1.8%) | 끊김을 감지해 이벤트 로그에 기록, 우선순위 높은 Timed Loop |
| 이상이 촘촘하면 이벤트 하나가 쪼개짐 | 판정 근거별 종료 조건 |
| 이벤트 끝이 실제보다 2~3초 늦게 기록됨 | 정상 범위 복귀 조건 추가 |
| 가상 데이터로만 검증 | 실제 DAQ 연동 (생성기 모듈만 교체) |

## 진행 기록

주차별 설계, 구현 가이드, 실험 결과, 이슈와 해결 과정은 [docs/weekly](docs/weekly)에 있습니다.

| 주차 | 내용 |
|---|---|
| [5](docs/weekly/05주차_진행보고.md)·[6](docs/weekly/06주차_진행보고.md) | 가상 데이터 생성기, 정답 라벨 |
| [7](docs/weekly/07주차_진행보고.md)·[8](docs/weekly/08주차_진행보고.md) | 스트림 리더와 큐, 실시간 대시보드 |
| [9](docs/weekly/09주차_진행보고.md)·[10](docs/weekly/10주차_진행보고.md) | 이상 감지, 기준 튜닝 |
| [11](docs/weekly/11주차_진행보고.md)·[12](docs/weekly/12주차_진행보고.md) | 알람·이벤트 로그, 이력 조회 |
| [13](docs/weekly/13주차_진행보고.md)·[14](docs/weekly/14주차_진행보고.md) | 통합, 시나리오 테스트 |
| [15](docs/weekly/15주차_진행보고.md) | 결과 정리, 설계 변경, 한계 |
