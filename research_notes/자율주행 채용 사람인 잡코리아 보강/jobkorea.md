# 잡코리아(jobkorea.co.kr) 자율주행·ADAS·모빌리티 로봇 SW 채용 공고 보강 조사 (기준일 2026-12-01)

> **조사 방법과 접근 결과**
> - **성공**: 데스크톱 검색 페이지 `https://www.jobkorea.co.kr/Search/?stext=<검색어>&tabType=recruit&Page_No=<n>`. 서버에서 렌더링된 HTML이라 curl로 공고 카드(회사·제목·지역·경력)를 바로 뽑을 수 있었다. "자율주행"은 6페이지(120건)를 봤고, 나머지 검색어 약 40개는 1~2페이지씩 봤다.
> - **성공**: 상세 페이지 `/Recruit/GI_Read/<id>`. 페이지에 schema.org `JobPosting` JSON-LD가 들어 있어 `datePosted`, `validThrough`, `experienceRequirements`, `educationRequirements`, `employmentType`를 읽었다. meta description의 "마감일"도 함께 확인했다. 본문은 `/Recruit/GI_Read_Comt_Ifrm?Gno=<id>`에서 텍스트로 받을 수 있었다.
> - **부분 실패**: 모바일 검색 `m.jobkorea.co.kr/Search/`. 응답(약 180KB)은 왔지만 공고 ID가 HTML에 없었다(클라이언트 렌더링으로 보임). 그래서 쓰지 않았다.
> - **부분 실패**: 헤드헌팅 공고. 상세 iframe에는 요약(경력·학력·근무지·스킬·마감)만 있고 본문 상세요강은 별도 프레임이라 받지 못했다.
> - **이미지형 공고**: 본문이 이미지뿐인 공고가 있다. 이 중 3건(아데코 Test Engineer, 뷰런 Planning 신입 가능판, AR247)은 이미지를 직접 열어 읽었다. 3건(에스유엠 50415799, 모빌에이트 50454404, 아데코 VIE 50363192)은 읽지 못했다.
> - 검색엔진 `site:` 검색과 사람인은 쓰지 않았다(사람인은 이 노트의 범위 밖).
> - "게시일/마감일"은 각 공고 JSON-LD의 `datePosted`/`validThrough`다. "상시채용" 공고는 `validThrough`가 1년 뒤로 자동 설정돼 있어 실제 마감일로 보면 안 된다.

## 질문 1. 이전 조사(원티드·Greeting·Ashby·Greenhouse·리멤버·점핏)에 없던 잡코리아 공고는 무엇인가

### Takeaway
잡코리아에서는 이전 노트에 없던 열린 공고를 **약 30건** 찾았다. 그룹별로는 (a) 웹·풀스택·관제·시뮬레이션·데이터 플랫폼, (b) 경로계획·제어, (c) 학습 기반 주행이다. 새 공고의 상당수는 다음 세 부류다.
- **로봇·AMR·지게차·사족보행 쪽 관제·풀스택 공고**: 디스펙터, 랩투마켓, 비전스페이스, 아이모브
- **차량 자율주행 중소·스타트업의 신규 직무**: 뷰런 Control, 에이스웍스 OS·네트워크, 모티프드라이브 Back-end·Evaluation&Simulation·World Model, 소네트 통합채용, 유아이네트웍스, 이노시뮬레이션
- **대기업 중 네이버랩스 Robot Software Engineer (Platform & Operations)**

현대차·현대모비스·HL클레무브·LG전자·삼성전자·카카오모빌리티가 잡코리아에 직접 올린 공고 중에는 **자율주행 SW 직무가 없었다**.

### Cited Findings

#### (a) 웹·풀스택·프론트·백엔드·데이터 플랫폼·시뮬레이션 플랫폼·관제·MLOps

- **네이버랩스: Robot Software Engineer (Platform & Operations)** [이전 노트에 없음, **오늘(12-01) 마감**]
  - 신입·경력: "경력 구분 : 무관 (신입 및 경력 - 연내 입사 가능자 선호)". 학력무관(JSON-LD). 정규직, 성남.
  - 일정: 게시 2026-11-25, 접수기간 "2026. 11. 24 ~ 2026. 12. 01 23:59". 접수는 "당사 채용 홈페이지 지원"이다.
  - 업무
    - "Linux, ROS 2 기반 로봇 소프트웨어 플랫폼 개발 및 운영 환경 구축"
    - "로봇 원격제어 시스템 개발(실시간 영상/제어 전송…)"
    - "로봇 상태, 센서 데이터, 주행 기록의 수집/재생 파이프라인 및 웹 기반 관제/모니터링 도구 개발"
    - "Docker 기반 패키징, 원격 배포/업데이트 및 CI/CD", "주행 시뮬레이터와 로봇 SW 스택 연동", "외부 관제 플랫폼 및 AI 서비스와의 API 연동"
  - 자격
    - "Linux 시스템(프로세스, 네트워크, systemd)에 대한 이해 및 운영 능력"
    - "Python 기반 소프트웨어 개발 능력", "Docker 기반 서비스 구성 및 배포 능력"
    - "ROS 2 또는 이에 준하는 분산 메시징 시스템에 대한 지식"
    - "로그와 측정 데이터를 근거로 문제의 원인을 좁혀 가는 분석 능력"
  - 우대: WebRTC·H.264, Jetson, VPN/이동통신 네트워크 분석, 시뮬레이터 연동·테스트 자동화, "실제 로봇 또는 차량의 현장 운영 경험", "**React/TypeScript 기반 웹 도구 개발 경험**", "AI 코딩 에이전트를 활용한 개발 경험", ICRA/CoRL 등 학술활동
  - 전형: 본문에 없음
  - [잡코리아 50432017](https://www.jobkorea.co.kr/Recruit/GI_Read/50432017)

- **모티프드라이브: Back-end Engineer (Data Engine)** [이전 노트에 없음]
  - 경력 4년 이상, "학력 : 학력무관". 게시 2026-11-27, 마감 2026-12-27. 합격축하금 50만원.
  - 업무
    - "수백 TB 규모 주행 데이터(카메라 6채널, LiDAR, CAN, GNSS/IMU)를 위한 오브젝트 스토리지(MinIO/S3 호환) 및 NAS 아키텍처 설계·이전·운영"
    - "세션 단위 데이터 원장(catalog)과 lifecycle 상태 모델", "데이터 버전·계보(lineage) 관리"
    - "데이터 현황 대시보드 백엔드 구축", "라벨링 도구 및 외주 데이터 교환 인터페이스 백엔드"
  - 자격
    - "Python 또는 Go 기반 백엔드 개발 경력 4년 이상"
    - "PostgreSQL 등 RDBMS 스키마 설계 및 대용량 메타데이터 운영 경험"
    - "S3 호환 오브젝트 스토리지, NAS/NFS… 이해", "Docker 기반 서비스 배포 및 Linux 서버 운영", "REST/gRPC API 설계"
  - 우대: "자율주행, 로보틱스, 미디어 등 대용량 센서·영상 데이터 플랫폼 구축 경험", Kubernetes·MinIO, DataHub/OpenLineage, "ROS bag, MCAP, LAS/LAZ 등 센서 로그 포맷 처리 경험"
  - 전형: "서류 전형 ㆍ이력서 및 포트폴리오 검토 ㆍGitHub 링크 또는 관련 프로젝트 설명 포함" → "기술 과제 및 실무진 1차 면접" → 임원진 2차(화상) → 처우 협의
  - [잡코리아 50442414](https://www.jobkorea.co.kr/Recruit/GI_Read/50442414)

- **모티프드라이브: Evaluation&Simulation 엔지니어** [이전 노트에 없음]
  - 경력 3년 이상, 학력무관. 2026-11-27 → 12-27.
  - 자격: "자율주행 또는 로보틱스 시뮬레이션 환경 개발 및 운영 경험", "Closed-loop 평가 및 자율주행 모델 평가 방법론·지표 설계에 대한 이해", "Python 기반 대규모 평가 파이프라인 구축 경험"
  - 우대: "CARLA, nuPlan, NAVSIM, HUGSIM 등…", "3DGS, NeRF 등 Neural Rendering 기반 센서 시뮬레이션"
  - 전형은 위 Back-end과 같다(포트폴리오/GitHub, 기술 과제).
  - [잡코리아 50441786](https://www.jobkorea.co.kr/Recruit/GI_Read/50441786)

- **모티프드라이브: Auto Labeling Developer** [이전 노트에 없음]
  - 경력 3년 이상, 학력무관. 2026-11-27 → 12-27.
  - 자격: "Python… PyTorch 또는 TensorFlow", "Object Detection 및 Image Segmentation 모델… 실무 경험", "데이터 전처리 및 어노테이션 파이프라인 구축 경험"
  - 스택: YOLO·DETR/DINO·SAM·Grounding DINO, DVC·MLflow·CVAT·Labelbox
  - [잡코리아 50442641](https://www.jobkorea.co.kr/Recruit/GI_Read/50442641)

- **모티프드라이브: MLOps Engineer** [이전 노트에 있음, 잡코리아에도 게재]
  - 경력 4년 이상, 학력무관. 2026-11-27 → 12-27.
  - "ML 학습·서빙 인프라 구축 또는 운영 경력 4년 이상", "Airflow, Prefect, Kubeflow…"
  - [잡코리아 50442283](https://www.jobkorea.co.kr/Recruit/GI_Read/50442283)
  - 참고: 모티프드라이브는 2026-11-27에 잡코리아에 13개 직무를 한꺼번에 올렸다. Planning, Perception, Back-end, Evaluation&Simulation, Research Engineer, Generative World Model, Research Scientist, E2E/VLA, Data-Centric ML, Data Analyst, Auto Labeling, MLOps, 차량 제어이며 모두 12-27 마감이다. — [잡코리아 검색 "자율주행 MLOps" 결과 카드 기준](https://www.jobkorea.co.kr/Search/?stext=%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89%20MLOps)

- **유아이네트웍스: 자율주행 디지털트윈 시뮬레이션 엔지니어** [이전 노트에 없음]
  - 경력무관·학력무관(JSON-LD). 정규직/계약직, 연봉 5,000만원~, 안양. 게시 2026-11-24, 상시채용.
  - 업무
    - "CARLA 기반 시뮬레이션 개발 - 실증 구역 도로를 CARLA에 구성하고, SUMO와 연동해… 코시뮬레이션 환경 구축 (TraCI)"
    - "ScenarioRunner로 대량 반복 실행"
    - "실제 주행 로그, 카메라와 LiDAR 센서 데이터… 정제, 관리", "GPU 서버에서 시뮬레이션 실행 환경 운영"
  - 자격
    - "Python이나 C++로 데이터를 처리하거나 프로그램끼리 연동하는 코드를 작성할 수 있는 분"
    - "**자율주행 시뮬레이터 개발 경험이 있는 분**"
    - "카메라, LiDAR 등의 센서 데이터를 통계 분석해 본 분"
    - "ChatGPT, Claude, Cursor 등 AI 도구를… 활용해 본 분"
    - "국가과제 R&D 사업 참여를 한 경력이 있는 분"
  - 우대: 자율주행/교통/로보틱스/통계 전공·프로젝트, "**포트폴리어(원문 그대로) 제출하시는 분**", 관련 전공 석사 이상
  - 전형: 서류 > 1차면접 > 2차면접 > 임원면접
  - [잡코리아 50426331](https://www.jobkorea.co.kr/Recruit/GI_Read/50426331)

- **이노시뮬레이션: Physical AI 시뮬레이션 플랫폼 개발 엔지니어** [이전 노트에 없음]
  - 경력무관·학력무관. 게시 2026-11-09, 마감 2026-12-09. 서울 강서구.
  - INNO ALPS는 "로봇·자율주행차·드론·국방·무인체계 등 Physical AI를 가상환경에서 학습하고 검증"하는 플랫폼이다.
  - 업무: Omniverse·Cosmos·PhysX·Isaac·OpenUSD 기반 개발, "GPU 자원 풀에서 시뮬레이션 환경을 실행하고 **웹 브라우저로 실시간 스트리밍**", 환경 카탈로그·등록 파이프라인, 강화학습·합성데이터 서비스
  - 자격
    - "DevOps와 MLOps의 개념을 정확히 이해하고 실제 개발에 적용해 본 분"
    - "Python, C++, C# 중 하나 이상… 하드웨어와 연동되는 시뮬레이션 시스템을 직접 구축해 본 분"
    - "로봇·산업 자동화 분야의 개발·검증 흐름을 이해하는 분 (예: ROS 2, Isaac Sim·Lab, URDF…, SIL·HIL…)"
    - "AI 코딩 에이전트를… 활용"
  - 우대: NVIDIA 스택, "클라우드 기반 서비스를 제공하는 기능이나 제품을 개발해 본 분", 물리 시뮬레이션, RL/합성데이터
  - 전형: 서류 → (필요 시 전화 인터뷰) → 면접, "자유양식 이력서"
  - [잡코리아 50331096](https://www.jobkorea.co.kr/Recruit/GI_Read/50331096)

- **디스펙터: 풀스택 SW개발자 (경력, 정규직)** [이전 노트에 없음, 인접: 사족보행 로봇 관제]
  - 카드에는 경력 3년 이상, JSON-LD는 학력무관이지만 본문은 "학사 이상 (관련 전공 우대)"다. 연봉 5,000~9,000만원, 사원 11명. 게시 2026-10-28, 상시채용.
  - 업무: "FMS 개발 및 관제 시스템 구축 - AI 로봇 관제 시스템 프론트엔드/백엔드 개발 - 실시간 모니터링 및 제어 기능 구현 - 관제 데이터 수집, 처리 및 시각화", "엣지-SW 인터페이스 설계", "React 기반 관제 UI/UX"
  - 자격
    - "React 기반 프로젝트 개발 경험 (3년 이상)", "TypeScript"
    - "Node.js (Fastify, Express 등) 또는 Python (FastAPI, Django 등) 기반 API 개발… (3년 이상)"
    - RDB/NoSQL
    - "Claude Code, Codex, Cursor 등 AI 코딩 도구를 활용해 개발 생산성을 높인 경험"
  - 우대: "로봇/자율주행 시스템 개발 경험 RMF", "ROS", "IoT/엣지", "WebSocket, MQTT, gRPC 등… 관제/모니터링 시스템 개발 경험", Docker/K8s, CI/CD
  - 전형: 서류 > 1차 > 2차 > 임원면접
  - [잡코리아 50260973](https://www.jobkorea.co.kr/Recruit/GI_Read/50260973)

- **랩투마켓: 풀스택 로봇 관리 플랫폼 개발자 (nodejs, 전문연구요원 가능)** [이전 노트에 없음, 인접: 물류 AMR 관제]
  - **신입·경력**: "신입 / 경력 6년 이하". 학력은 "전문대 / 학사", 전문연은 석사 이상. 게시 2026-11-29, 마감 2026-12-29. 고양시.
  - 업무: "TypeScript로 백엔드·풀스택 개발", "물류 자동화의 두뇌를 만들어요 (WCS · ACS · RMS)… 물류 로봇(AMR), 로봇 관제 시스템", "TCP/IP, PLC, MQTT, SECS/GEM… 인터페이스", "현장 운영자가 쓰는 화면"
  - 기술스택: "typescript, node.js, React / redis, sequelize, nestjs, postgresQL / tcp/ip, modbus / Python, ROS2, Yolo"
  - 자격: "ES6/Typescript에 진지하게 관심", "Node.js 기반 개발 경험"
  - 우대: "ACS, RMS, OCS 등 자율 주행 로봇 어플리케이션 개발 경험"
  - 전형: "서류전형 → 인적성 검사 → 전화면접 → 기술면접 → 임원면접". "출장이 잦을 수 있어요"
  - [잡코리아 50449259](https://www.jobkorea.co.kr/Recruit/GI_Read/50449259)

- **비전스페이스: AI & 웹3D 기반 로봇 시뮬레이션 풀스택 개발자 (경력)** [이전 노트에 없음, 인접: 공장·물류 로봇 시뮬레이션/관제]
  - 경력 표기가 서로 다르다. 카드는 "경력10년↑", 본문은 "백엔드 중심 풀스텍 개발 경력 3년 이상 또는 이에 준하는 경력"이다. 대졸 이상. 정규직·계약직·인턴. 게시 2026-10-07, 상시.
  - 업무: "TESSERACT 플랫폼 웹 서비스를 프론트엔드부터 백엔드까지 End-to-End로 설계·개발", "로봇 시뮬레이션 및 관제 서비스를 위한 웹 플랫폼 기능"
  - 자격: React/TypeScript, "Python (FastAPI), Java (Spring)", REST·RDBMS, "WebSocket 및 또는 SSE 기반 실시간 통신", 클라우드
  - 전형: "[과제전형(필요시)] 서류 전형 (이력서, **포트폴리오**) → 대면/과제 진행 → 인터뷰(팀 커피챗 2차) → 최종 합격"
  - [잡코리아 50127391](https://www.jobkorea.co.kr/Recruit/GI_Read/50127391)

- **아이모브: Mobility AI IoT Full-Stack 서버 개발 및 AI운영 담당자** [이전 노트에 없음, 인접: 지게차·산업용 이동체 관제]
  - 경력 3년 이상, 대졸 이상. 연봉 5,000만원~, 사원 7명. 게시 2026-11-30, 마감 2026-12-30.
  - 업무: IMSURE(FMS/VMS) 서버 백엔드, "REST API 및 WebSocket", Edge Device 통신, "IMSURE Web 관제 시스템", "지도 및 실내 위치 기반 장비 표시", Vision AI, MLOps
  - 스킬: "Git, Docker, JAVA, MariaDB, Kafka, kubernetes, MongoDB"
  - 우대: "34세 (군필 35세) 이하 청년 채용 해당자", "AI/MLOps 경험자"
  - [잡코리아 50451706](https://www.jobkorea.co.kr/Recruit/GI_Read/50451706)

- **에이스웍스코리아: 자율주행 SW 엔지니어 (OS, 네트워크)** [이전 노트에 없음. 같은 회사의 AI·알고리즘 공고만 있었음]
  - 카드는 "경력2년↑"지만 본문은 "**신입 및 경력 2년 이상 지원 가능**"이다. 대졸 이상, 정규직, 서울 강남. 게시 2026-11-02, **마감 2026-12-02**. 합격축하금 100만원.
  - 본문 문구
    - "운영체제(OS), 네트워크, C++ 프로그래밍에 관심과 역량이 있다면 **자율주행 분야 경험 유무와 관계없이 지원할 수 있습니다**."
    - "※ 자율주행이나 차량 소프트웨어 개발 경험은 필수가 아닙니다. 학교 프로젝트, 캡스톤 디자인, 개인 프로젝트 경험은 물론, 유관 분야 실무 경험도 모두 의미 있게 평가합니다."
  - 업무: "차량 내 여러 컴퓨터 간 데이터 통신을 위한 시스템 소프트웨어 개발", "카메라, LiDAR 등 센서 데이터를 연결·관리하는 기능", "실차 수집 데이터 저장 및 분석 기능"
  - 자격: "C++ 또는 Python 개발 경험, Linux 사용/개발 경험", "운영체제, 네트워크 등 컴퓨터 시스템에 대한 기본적인 이해"
  - 우대: ROS2/DDS, CAN, Jetson, Linux 커널/RTOS
  - 석사는 전문연구요원 가능. 전형: … → 실무·임원면접 → 채용검진 → 최종합격
  - [잡코리아 50281296](https://www.jobkorea.co.kr/Recruit/GI_Read/50281296)

- **아데코코리아: [NVIDIA 자율주행 프로젝트] Test Engineer 대규모 채용** [이전 노트에 없음, 비개발 진입 경로]
  - 신입·경력, 대졸 이상. 게시 2026-11-04, 마감 2026-12-31. 본문은 이미지다.
  - 이미지 내용: "아데코코리아 소속 도급계약직 1년 (프로젝트 기반, 연장 가능)", 근무지 "경기도 성남시 중원구"
  - 업무: "실제 도로 환경에서 자율주행차(AV) 테스트를 수행", "자율주행 시스템 관련 기본 캘리브레이션", "Test Operator Handbook(TOH) 기준에 맞는 테스트 절차 운영", "Drive Ops 팀과 협업", "필요할 경우 주 40시간 이상 근무 및 추가 현장근무"
  - 자격: "운전면허 소지 및 최소 3년 이상 운전 경력", "최근 10년간 DUI 전과 없음", "Linux / QNX / Unix 환경에 대한 기본 활용 능력", "기본적인 Shell Script 사용 가능"
  - 우대: "자율주행(ADAS 기능 포함: ACC, LKAS, Active Safety, Parking 등) 경험", "영어 활용"
  - 지원: 이메일(Word 국영문 이력서). 이미지 제목은 "[자율주행 테스트 프로젝트]"이고 고객사명은 잡코리아 공고 제목에만 있다.
  - [잡코리아 50305271](https://www.jobkorea.co.kr/Recruit/GI_Read/50305271)

- **에이치엘로보틱스: '자율주행로봇 시스템 평가' 계약직** [이전 노트에 없음]
  - **신입**, "학사(공학) 이상", 계약직, 성남. 접수기간 2026-11-26 ~ 2026-12-06.
  - 업무: "S/W 배포 시 주행 시나리오 기반 NRT 수행(Non regression Test)", "시험 데이터 정리 및 Trace 분석", "SAT(Service Acceptance Test)", H/W EOL Test
  - 자격: "로봇 H/W 및 S/W 공학 지식", "AI Tool 또는 로그 분석을 통한 데이터 해석 경험", 운전면허
  - 우대: Jira, "Ubuntu 및 ROS2 환경 기반의 로봇 시스템 이해도"
  - [잡코리아 50451953](https://www.jobkorea.co.kr/Recruit/GI_Read/50451953)

- **헤드헌팅(회사 비공개, "중견기업·임베디드 전문 기업"): [통합 관제 시스템(IT)/판교] 자율주행팀장 or SW팀원 (2명)**
  - 경력 10년 이상, 대졸 이상, 과장~부장급, 마감 2026-12-09. 본문은 받지 못했다.
  - [잡코리아 49967084](https://www.jobkorea.co.kr/Recruit/GI_Read/49967084)

#### (b) 경로계획·판단·제어

- **뷰런테크놀로지: 자율주행 Control 엔지니어(모빌리티)** [이전 노트에 없음. Planning만 있었음]
  - "경력무관"이지만 "대학원(석사)이상"이다("또는 그에 상응하는 실무 경험"). 게시 2026-11-18, 마감 2026-12-18. 합격축하금 100만원.
  - 업무
    - "종방향(속도·가감속) 및 횡방향(조향) 제어 알고리즘"
    - "MPC, LQR, Pure Pursuit/Stanley 등… 설계, 구현 및 실차 튜닝"
    - "차량 동역학 모델링 및 파라미터 식별(Model Identification)"
    - "차량 인터페이스(CAN) 연동 및 제어 안전 로직(Fail-safe…)", "시뮬레이션(SIL/HIL) 및 실차 기반 제어 성능 검증"
  - 자격: "제어 이론… 이해와 실제 구현 경험", "차량 또는 로봇 플랫폼의 제어 알고리즘을 개발하고 실제 하드웨어에서 검증한 경험", "C/C++"
  - 우대: 석·박사, 실차 ADAS 제어 튜닝, CAN/ECU, 실시간 임베디드, ROS/ROS2, "Planning 모듈과의 인터페이스 설계 경험"
  - [잡코리아 50392589](https://www.jobkorea.co.kr/Recruit/GI_Read/50392589)

- **뷰런테크놀로지: 자율주행 Planning 엔지니어(모빌리티)** [이전 노트에 있음(점핏/원티드)]
  - 잡코리아판은 경력무관, 석사 이상, 2026-11-18 → 12-18이다. 업무·자격·우대 문구(Autoware/Apollo Planning 분석·개조, 자율주행 챌린지 참여 우대)는 이전 노트와 같다.
  - [잡코리아 50392595](https://www.jobkorea.co.kr/Recruit/GI_Read/50392595)
  - 잡코리아에는 **별도 공고 "자율주행 Planning Engineer(Mobility) 채용(전문연구요원 가능)"**도 있다. **신입·경력**, 석사 이상, 게시 2026-11-04, **마감 2027-01-03**이다. 본문 이미지의 업무·자격·우대는 위 공고와 같다. — [잡코리아 50301561](https://www.jobkorea.co.kr/Recruit/GI_Read/50301561)

- **모티프드라이브: 차량 제어 Engineer** [이전 노트에 있음(원티드 wd/382734), 잡코리아판은 경력 요건이 다름]
  - 잡코리아판: 카드 "경력1년↑", 본문 "관련 분야 1년 이상의 연구 또는 개발 경험", "학력 : 대졸이상(…또는 이에 준하는 경험)". 2026-11-27 → 12-27. 이전 노트(원티드판)는 2년 이상이었다.
  - 자격: "칼만 필터… 기반 파라미터 추정 경험", "실차 기반 차량 제어 테스트 및 평가 경험", "Python 및 C++"
  - [잡코리아 50442882](https://www.jobkorea.co.kr/Recruit/GI_Read/50442882)

- **에이스웍스코리아: 자율주행 SW 엔지니어 (AI, 알고리즘)** [이전 노트에 있음, 단 상태가 다름]
  - 이전 노트는 점핏 기준 "마감: 2026-11-14"로 적었다. 잡코리아판은 게시 2026-11-02, **마감 2026-12-02로 아직 열려 있다**.
  - 세부 포지션: Perception / Planning / Control
  - 자격: "경력 2년 이상 (석사 신입 가능)", "C++ 및 Python 사용이 능숙", 차량 동역학·최적화·현대제어 이론
  - [잡코리아 50281307](https://www.jobkorea.co.kr/Recruit/GI_Read/50281307)

- **소네트(대구, 자율주행 셔틀·로보택시·제철소 기관차): R&D 엔지니어 (2026년 하반기 통합)** [이전 노트에 없음]
  - "신입 / 경력 (연수 무관)", "대학교졸업(4년)이상". 고용형태는 "계약직 12개월(정규직 전환 가능), 병역특례, 정규직(수습 3개월)"이다. 게시 2026-11-06, 마감 2026-12-06.
  - 회사 소개: "2021년 한국 최초 유상 자율주행 운송 서비스"
  - ① 자율주행 SW 엔지니어
    - 업무: "E2E AI(Sonnet Drive): 차세대 End-to-End 자율주행 모델 개발 - Teacher 모델 증류, 학습·데이터 파이프라인", "인지·판단·계획·제어: AutoDrive™ 자율주행 풀스택", "**원격관제(Remote Assistance)** 및 시뮬레이션·검증: 통신 링크 품질 기반 tiered authority 설계, Reality-gap…(XiL ↔ 실차)", "차량 포팅: 승용, 승합, 셔틀, 기관차, 지게차, 항만 AMR", "실증·운영: 공공 도로, 제철소, 항만"
    - 자격: 관련 전공 학사 이상(졸업예정자 가능), "위 전문 분야 중 1개 이상 실무/연구 경험", "C++/Python, ROS/ROS2", "AI 툴(Claude Code 등) 업무 활용 가능자", 운전 가능자
  - ⑤ **SW 보조 업무 인턴 (채용연계형, 1년)**
    - 업무: "자율주행 SW 테스트·검증 보조(시뮬레이션 시나리오 실행 및 결과 정리)", "데이터 라벨링·정합성 검증 보조", "AI 툴… 반복 업무 자동화 보조"
    - 자격: "학사 이상(졸업예정자·재학생 가능)", "Python 기초 · Git 기본 사용 가능자", 운전 가능자
  - 그 밖에 광양 현장 엔지니어, 전장·제어, 주니어 기구설계, PM(5년+) 포지션이 있다.
  - 전형: "서류전형 → 화상면접 → 대면면접 → 처우 협의 → 최종합격", 잡코리아 온라인 이력서로 지원
  - [잡코리아 50320131](https://www.jobkorea.co.kr/Recruit/GI_Read/50320131)

- **씨에스엘로(CSL로보틱스): 자율주행 차량 SW 개발자 (경력)** [이전 노트에 없음]
  - 경력 1년 이상, 학사 이상. 게시 2026-10-08, 상시. 안양.
  - 업무: "신호등·차선 인식", "Planning 모듈이 생성한 궤적… 추종하는 제어기(Pure Pursuit, Stanley 등)", "CAN 통신 기반 차량 상태 수신 및 제어 명령 송신", "실차 저속 시험"
  - 자격: "자율주행 차량 또는 AMR/AGV/자율주행 로봇 관련 개발 경력 1년 이상", C++/Python, 운전면허
  - 우대: "Autoware, Apollo 등… 스택 내에서의 개발 경험", "CARLA 기반 시뮬레이션 환경 구축 경험"
  - [잡코리아 50135136](https://www.jobkorea.co.kr/Recruit/GI_Read/50135136)
  - 같은 회사의 모바일 로봇 자율주행 SW 개발자 공고: AMR/AGV 경력 1년 이상, SLAM·Localization·Path Planning·도킹 제어 — [잡코리아 50135125](https://www.jobkorea.co.kr/Recruit/GI_Read/50135125)

- **에이알247(AR247): 자율주행 로봇 Motion Planning Engineer** [이전 노트에 없음, 실외 AMR·무인지게차]
  - 경력 표기가 서로 다르다. 카드·meta는 "경력 3년이상, 대졸↑, 상시채용"이고 게시일은 2026-11-27이다.
  - 본문 이미지: "Motion Control & Path Planning Engineer – Outdoor AMRs and Driverless Forklifts"
    - 업무: "Develop PID, Pure Pursuit and MPC controllers for path tracking and precise pallet approaches", "**Explore reinforcement learning for motion control and path planning**", "Build ROS 2 modules in C++"
    - 자격: "Associate degree or higher", "**Early-career applicants welcome. Coursework, capstones and lab projects count.**"
    - "Visa sponsorship is available"
  - [잡코리아 50442271](https://www.jobkorea.co.kr/Recruit/GI_Read/50442271)

- **모빌에이트(아산): AI 자율주행 운반 로봇 제어(ROS) 팀원** [이전 노트에 없음]
  - **신입·경력**, "대졸이상 (졸업예정자 가능)". 게시 2026-11-30, 마감 2026-12-30. 본문 포지션명은 "실외 자율주행 로봇 ROS2 소프트웨어 개발"이다.
  - 업무: Localization(GNSS, SLAM), 3D Object Detection, Path Planning, HD Map, Local Path Planning, Motor Control
  - 자격: "자율주행에 대해 관심이 있으신 분", "**C / C++ / Python 중 1개 이상 수료**", "Linux, ROS / ROS2 개발 가능자"
  - 우대: 인근거주·운전가능, LiDAR/Camera, HD Map, GPS RTK Path Tracking
  - 서류: 이력서, 자기소개서, "(해당시) 포트폴리오". 서류 > 1차면접 > 최종
  - [잡코리아 50454272](https://www.jobkorea.co.kr/Recruit/GI_Read/50454272)
  - 같은 회사 "자율주행 로봇 소프트웨어 (ROS2)" 공고(신입·경력, 마감 12-31)는 이미지형이라 본문을 읽지 못했다. — [잡코리아 50454404](https://www.jobkorea.co.kr/Recruit/GI_Read/50454404)

- **베스텔라랩(안양): 자율주행(차량/로봇) 연구원** [이전 노트에 없음]
  - 카드는 "경력무관", 본문은 "경력 : 신입·경력"이다. 대졸 이상. 게시 2026-10-22, 마감 2026-12-21.
  - 업무: "자율주행(차량/로봇) 제어 프로그램 개발", "로봇 경로 계획/트래픽 제어 알고리즘 개발 및 검증", "시뮬레이션 및 하드웨어와의 통합테스트", "새로운 기술개발 R&D 사업 기획"
  - 자격: 컴퓨터공학·SW·메카트로닉스·로봇·전자 전공, "국영문 학술논문 등 전문 아티클 리딩 능력", "ROS/ROS2 활용 능력"
  - 우대: ROS 자율주행 패키지, SLAM·Kalman filter·vehicle dynamics
  - [잡코리아 50219455](https://www.jobkorea.co.kr/Recruit/GI_Read/50219455)

- **라이온로보틱스(대전): 자율주행 SW엔지니어** [이전 노트에 없음, 사족보행 로봇]
  - "경력무관 (관련 학위 필수)", 대졸 이상. 게시 2026-11-10, 마감 2026-12-10.
  - 업무: "사족보행 로봇의 자율주행 SW개발 (경로 계획, 장애물 회피, 주행가능성 맵 생성 등)"
  - 자격: "C++ 및 Linux", "경로 계획(RRT*, A* 등), 장애물 회피"
  - 전형: 서류 > 1차 > 2차
  - [잡코리아 50341489](https://www.jobkorea.co.kr/Recruit/GI_Read/50341489)

- **마음AI: Robot Navigation SW 개발자** [이전 노트에 없음]
  - 경력무관·학력무관(JSON-LD)이지만 본문은 "관련 분야 학위 보유자(졸업 예정자 포함)"다. 게시 2026-11-12, 마감 2026-12-12.
  - 업무: "Global Planner 및 Local Planner 기반 경로 생성(Path Planning)", Sensor Fusion 실내·외 자율주행
  - 자격: "Mobile Robot, Autonomous Robot, Path Planning 관련 분야 프로젝트 경험", "C++ 및 ROS2"
  - 우대: "Navigation 관련 개발 경력 3년 이상 또는… 석사·박사"
  - [잡코리아 50357608](https://www.jobkorea.co.kr/Recruit/GI_Read/50357608)

- **참고(인지·센서 중심, 범위 밖에 가까움): 모빌테크 자율주행 SW/AI Engineer 부문별 공개채용**
  - Sensor System / Sensor Calibration / GeoAI 등. 경력 2년 이상, 대졸 이상. 2026-11-30 → 12-30.
  - 우대: "대학생/대학원생 자율주행 대회 경험자"
  - [잡코리아 50452658](https://www.jobkorea.co.kr/Recruit/GI_Read/50452658)

#### (c) E2E·학습 기반 주행

- **모티프드라이브: E2E/VLA Engineer**와 **Planning Engineer(학습 기반)** [둘 다 이전 노트에 있음]
  - 잡코리아판 내용: 석사 이상(또는 준하는 실무 경험), 2026-11-27 → 12-27
  - Planning은 "Imitation Learning 기반 Planning", "Diffusion·Flow 기반 Generative Planner", "Closed-loop 시뮬레이션 기반 Reinforcement Learning"을 다룬다.
  - [잡코리아 50442138](https://www.jobkorea.co.kr/Recruit/GI_Read/50442138), [잡코리아 50442036](https://www.jobkorea.co.kr/Recruit/GI_Read/50442036)

- **모티프드라이브: Generative World Model 연구** [이전 노트에서 이 공고는 확인되지 않음]
  - 경력 3년 이상(카드), 학력무관. 2026-11-27 → 12-27.
  - 업무: "주행 장면용 video diffusion 및 world model의 조건부 생성 연구", "재구성 기반 시뮬레이터와 생성 모델을 결합한 하이브리드 시뮬레이션"
  - 자격: "Diffusion 또는 auto-regressive 기반 이미지·비디오 생성 모델을 직접 학습하거나 파인튜닝해 본 경험", 3DGS/NeRF, 대규모 분산 학습
  - [잡코리아 50441745](https://www.jobkorea.co.kr/Recruit/GI_Read/50441745)

- **플라잎(PLAiF): Learning-based Navigation Engineer(RL)** [이전 노트에는 같은 회사 Mobile Robot Engineer만 있었음]
  - 경력(카드 3년 이상), 대졸 이상. 게시 2026-11-13, 마감 2027-01-12. 모바일 휴머노이드 대상이다.
  - 업무: "강화학습(RL), 모방학습(IL) 등 학습 기반 기술을 활용한… 자율주행 알고리즘", "Sim-to-Real". 장기적으로 "Mapless Navigation, End-to-End Navigation"
  - 자격: "RL, IL 등… 중 하나 이상에 대한 깊이 있는 이해와 모델 구현·학습·평가 경험", Python/PyTorch
  - 우대: 석·박사 또는 3년 이상, "VLN, VLA, World Model", "Isaac Sim, Isaac Lab, MuJoCo", ROS2/Nav2
  - 전형: "서류 전형 > 직무 및 컬쳐핏 인터뷰(1시간) > 처우협의". "포트폴리오 제출은 선택이나… 제출해 주시면 좋습니다"
  - [잡코리아 50363553](https://www.jobkorea.co.kr/Recruit/GI_Read/50363553)
  - 같은 회사의 "Navigation Engineer (RL)" 별도 카드도 있다. — [잡코리아 50357488](https://www.jobkorea.co.kr/Recruit/GI_Read/50357488)

- **티로보틱스: Physical AI 연구원 (석사 이상, RL·VLA)** [인접: 로봇 파운데이션 모델]
  - "석사 이상 또는 경력 3년 이상". 게시 2026-11-30, 마감 2027-01-28.
  - 업무: "로봇 파운데이션 모델 / 강화학습 제어 / 멀티모달 인지·시뮬레이션"
  - [잡코리아 50456088](https://www.jobkorea.co.kr/Recruit/GI_Read/50456088)

- **헤드헌팅(회사 비공개): [국내 주요 모빌리티 플랫폼 기업] 자율주행 AI 엔지니어 (E2E·VLM·VLA)**
  - "대기업 · 코스피", 근무지 성남시 분당구, 경력 3년 이상, 대졸 이상. 스킬 "C++, Python, vlm, VLA". 마감 2027-02-21(같은 헤드헌터 목록상 11/23 등록).
  - 본문은 받지 못했다. 같은 헤드헌터가 같은 회사의 "자율주행 AI Perception 엔지니어"도 올렸다.
  - [잡코리아 50415014](https://www.jobkorea.co.kr/Recruit/GI_Read/50415014)

- **헤드헌팅(회사 비공개): [평촌역] 자율주행 AI 전문가 (경력 10년 이상)**
  - 회사는 "2005년 설립된 대한민국 자율주행 모빌리티 및 인공지능(AI) 풀스택 솔루션 전문기업"으로만 소개돼 있다. 석사 이상, 스킬 "자율주행, 인공지능(AI), HPC, Data Platform, 서버 인프라, Foundation Model", 마감 2026-12-06.
  - 같은 회사의 자율주행 AI PL(7년 이상), 자율주행 TPM(5년 이상), AUTOSAR SW 엔지니어 공고도 있다.
  - [잡코리아 50410450](https://www.jobkorea.co.kr/Recruit/GI_Read/50410450), [50410451](https://www.jobkorea.co.kr/Recruit/GI_Read/50410451), [50410453](https://www.jobkorea.co.kr/Recruit/GI_Read/50410453)

#### 대기업 공채·직접 게시(잡코리아)

- **현대자동차㈜**: 회사명 필드 기준 검색 결과는 모두 비SW 계약직이었다(울산공장 연료시설 관리, 부산·창원·동부·수원 하이테크센터 고객응대·수납). 자율주행 SW 공고는 없었다. — [잡코리아 검색 "현대자동차"](https://www.jobkorea.co.kr/Search/?stext=%ED%98%84%EB%8C%80%EC%9E%90%EB%8F%99%EC%B0%A8), 예: [50339250](https://www.jobkorea.co.kr/Recruit/GI_Read/50339250)
- **현대모비스㈜**: 서비스부품BU 물류현장·부품배송 계약직(울산·경주·양산·전주·김해·대전)과 재경 사무보조 계약직뿐이었다. 이 공고들이 "자율주행" 검색에도 걸렸지만 SW 직무는 아니다. — [잡코리아 50431716](https://www.jobkorea.co.kr/Recruit/GI_Read/50431716), [50431324](https://www.jobkorea.co.kr/Recruit/GI_Read/50431324)
- **HL Klemove(HL클레무브)**: "2026년 12월 해외주재원(인도) 생산기술 경력직(8년 이상)" 1건뿐이었다. — [잡코리아 50456159](https://www.jobkorea.co.kr/Recruit/GI_Read/50456159)
- **LG전자 VS / 삼성전자 전장 / 하만**: "LG전자 VS", "LG전자 자율주행", "삼성전자 전장", "하만"으로 검색하면 해당 회사의 직접 공고는 나오지 않았다. 협력사·교육기관 공고만 나왔다(예: 비에스이 전장개발 HW, 대한상공회의소 교육). — [잡코리아 검색 "삼성전자 전장"](https://www.jobkorea.co.kr/Search/?stext=%EC%82%BC%EC%84%B1%EC%A0%84%EC%9E%90%20%EC%A0%84%EC%9E%A5)
- **카카오모빌리티**: 직접 게시된 공고는 Recruiter(계약직), 보안운영 시니어(10년 이상), 정보보호 컴플라이언스(8년 이상), 인테리어 시설(계약직)이었다. 자율주행 SW는 없었다. — [잡코리아 50311518](https://www.jobkorea.co.kr/Recruit/GI_Read/50311518), [50455860](https://www.jobkorea.co.kr/Recruit/GI_Read/50455860)
- **네이버랩스**: 위 (a)의 Robot Software Engineer (Platform & Operations) 1건이다. — [잡코리아 50432017](https://www.jobkorea.co.kr/Recruit/GI_Read/50432017)
- **포티투닷**: 직접 공고는 없었다. 아웃소싱사(에이스휴먼파워)가 올린 "포티투닷 음성데이터라벨링 담당자"만 있었다. — [잡코리아 50429831](https://www.jobkorea.co.kr/Recruit/GI_Read/50429831)
- **현대오토에버**: "AI플랫폼 연구개발 아키텍트"(경력 5년 이상)가 "자율주행" 검색에 걸렸다. 본문을 열지 않아 자율주행 관련 여부는 확인하지 못했다. — [잡코리아 50300811](https://www.jobkorea.co.kr/Recruit/GI_Read/50300811)

### Inferences
- 잡코리아는 **차량 자율주행 스타트업(모티프드라이브·뷰런·에이스웍스)이 원티드·점핏과 같은 공고를 겹쳐 올리는 채널**이다. 그런데 마감일이나 경력 요건이 다른 경우가 있다.
  - 뷰런 Planning: 2026-12-18판과 2027-01-03 신입 가능판
  - 에이스웍스: 점핏은 11-14 마감, 잡코리아는 12-02 마감
  - 모티프 차량 제어: 2년 → 1년
  - 따라서 같은 회사라도 잡코리아판을 따로 확인할 가치가 있다.
- 잡코리아에서만 보인 새 공고는 두 부류다.
  - **로봇·물류·산업 이동체의 관제/플랫폼 풀스택**: 랩투마켓, 디스펙터, 비전스페이스, 아이모브
  - **지역 실증·셔틀 회사의 통합 채용**: 소네트(대구), 모빌에이트(아산)
- 차량 자율주행 회사의 "웹·프론트" 단독 공고는 잡코리아에서도 찾지 못했다. 가장 가까운 것은 다음과 같다.
  - 모티프드라이브 Back-end: 데이터 플랫폼
  - 네이버랩스: 웹 관제 도구가 업무에 포함되고 React/TS는 우대
  - 소네트 ①: 원격관제 분야
- 대기업 자율주행 SW 채용은 잡코리아에 직접 올라오지 않는다고 보는 것이 맞다. 현대차·모비스·카카오모빌리티는 잡코리아를 계약직·운영직 채널로 쓰는 것으로 보인다. 헤드헌팅 공고로 대기업·중견 자율주행 AI 직무가 간접적으로 보이는 정도다.

### Gaps
- 헤드헌팅 공고 3종(49967084, 50415014, 50410450~453)은 본문 상세요강과 실제 회사명을 확인하지 못했다. "국내 주요 모빌리티 플랫폼 기업(대기업·코스피·분당)", "2005년 설립, 평촌" 같은 단서만 있어 회사를 특정하지 않았다.
- 이미지형 공고 3건(에스유엠 자율주행개발실 연구원 50415799, 모빌에이트 ROS2 SW 50454404, 아데코 Vehicle Integration Engineer 50363192)은 본문을 읽지 못했다. 카드 정보만 있다: 에스유엠 신입·경력 1년 이상·대졸, 마감 12-23 / 아데코 VIE 경력 3년 이상·초대졸·계약직, 마감 12-13.
- "자율주행" 검색은 6페이지(120건)까지만 봤다. 페이지 표시는 10페이지 이상이어서 하위 페이지에 관련 공고가 더 있을 수 있다.
- 잡코리아 검색은 키워드 기반이다. 본문에 "자율주행"이 없는 플랫폼·관제 공고는 일부 놓쳤을 수 있다.
- 현대오토에버 "AI플랫폼 연구개발 아키텍트"의 자율주행 관련성은 확인하지 못했다.

## 질문 2. 잡코리아 공고는 이전 출처와 프로필이 다른가 (대기업 공채, 중소기업, 신입, 계약직, 공공 실증 운영사, 셔틀·배송로봇)

### Takeaway
다르다. 잡코리아에서 "자율주행"으로 나오는 공고는 **현장 운영직·계약직·시급제(안전요원·원격관제요원·라벨러)와 중소 로봇·AMR 기업 공고 비중이 높다**. 신입 허용("신입 지원 가능" 배지), 교육과정·부트캠프 모집, 공공 사업단, 지역 실증 운영사(대전 자율주행버스, 대구 셔틀)도 함께 보인다. 원티드·Greeting 중심이던 이전 조사의 "스타트업·대기업 경력 SW 엔지니어" 프로필과는 다르다.

### Cited Findings
- **운영직·시급제 계약직이 다수다.**
  - 라이드플럭스는 잡코리아에 개발직이 아닌 운영 공고만 냈다.
    - "[서울 당산] 자율주행 자동차 원격관제요원": 시급 12,300원~, 계약직, 경력무관·"신입도 지원 가능", 초대졸 이상, 마감 12-02. 업무는 "대구에서 운행 중인 자율주행 화물트럭을 서울 관제실에서 원격으로 관제", "매뉴얼에 따른 기본 거동 명령 수행 (직접 원격 운전 X)"이고, "자율주행 차량 관제 시스템 조작 방법 등… 교육이 입사 후 진행"된다. — [잡코리아 50286811](https://www.jobkorea.co.kr/Recruit/GI_Read/50286811)
    - 화성 노면청소차 안전요원(시급 14,850원~), 광주 안전요원(시급 13,850원~), 제주 데이터 레이블러(시급 10,850원~) — [50381383](https://www.jobkorea.co.kr/Recruit/GI_Read/50381383), [50399517](https://www.jobkorea.co.kr/Recruit/GI_Read/50399517), [50353494](https://www.jobkorea.co.kr/Recruit/GI_Read/50353494)
  - 에스더블유엠(SWM): 상암·강남·강남야간 "자율주행 안전요원(세이프가드)" — [50195742](https://www.jobkorea.co.kr/Recruit/GI_Read/50195742), [50195406](https://www.jobkorea.co.kr/Recruit/GI_Read/50195406), [50280292](https://www.jobkorea.co.kr/Recruit/GI_Read/50280292)
  - 유니디아: 안양·파주 자율주행 자동차 안전요원(월 250만원~/270만원~) — [50344724](https://www.jobkorea.co.kr/Recruit/GI_Read/50344724), [50345250](https://www.jobkorea.co.kr/Recruit/GI_Read/50345250)
  - 비저너리: 자율주행 3D 데이터 라벨러(월 230만원~) — [50160907](https://www.jobkorea.co.kr/Recruit/GI_Read/50160907)
- **공공 실증·사업단**
  - 무브투: "대전광역시 자율주행버스 안전요원 모집"(계약직 1년, "시범사업 연장 시 근무 연장 가능"). 노선은 "카이스트(기점) ~ 세종시외버스터미널"이고 게시 2026-12-01, 마감 12-31이다. 운전기사 공고도 함께 냈다. — [잡코리아 50460334](https://www.jobkorea.co.kr/Recruit/GI_Read/50460334), [50460299](https://www.jobkorea.co.kr/Recruit/GI_Read/50460299)
  - 재단법인 자율주행기술개발혁신사업단: "직원 채용 공고(제2026-05호)" 사업관리, 경력무관, 초대졸 이상, 계약직, 마감 12-13(사원 19명) — [잡코리아 50390092](https://www.jobkorea.co.kr/Recruit/GI_Read/50390092)
- **셔틀·특수차량 실증 회사**: 소네트는 셔틀·기관차·지게차·항만 AMR 포팅과 "공공 도로, 제철소, 항만 등 실증"을 하며, 신입·경력(연수 무관)을 대구·광양에서 뽑는다. — [잡코리아 50320131](https://www.jobkorea.co.kr/Recruit/GI_Read/50320131)
- **중소 로봇·AMR 기업 비중**: "자율주행" 상위 120건에 유진로봇(AMR 기구·전장·FAE·PM), 시스콘로보틱스, 트위니, 모빌에이트, 씨에스엘로, 라이온로보틱스, 에이알247, 시스윈로보틱스, 빅웨이브로보틱스, 필드로, 코엘아이 등이 다수 포함됐다. — [잡코리아 검색 "자율주행"](https://www.jobkorea.co.kr/Search/?stext=%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89)
- **파견·도급형 프로젝트 채용**: 아데코코리아의 "[NVIDIA 자율주행 프로젝트] Test Engineer 대규모 채용"(신입·경력, "아데코코리아 소속 도급계약직 1년")과 "[글로벌 자율주행 프로젝트] Vehicle Integration Engineer"·"Engineering Technician"(경력 3년 이상, 계약직) — [50305271](https://www.jobkorea.co.kr/Recruit/GI_Read/50305271), [50363192](https://www.jobkorea.co.kr/Recruit/GI_Read/50363192), [50363457](https://www.jobkorea.co.kr/Recruit/GI_Read/50363457)
- **교육과정·부트캠프가 채용 공고 형태로 섞여 있다.**
  - 부경대학교산학협력단 "2027년 AI·SW 취업교육(실무 프로젝트로 준비하는 로봇·스마트 항만물류 개발자)" — [50184136](https://www.jobkorea.co.kr/Recruit/GI_Read/50184136)
  - 애드인에듀 "AI로봇 SW개발 엔지니어 양성 단기 부트캠프" — [50239179](https://www.jobkorea.co.kr/Recruit/GI_Read/50239179)
  - 대한상공회의소 "취업연계 첨단기술 교육생 모집" — [50302486](https://www.jobkorea.co.kr/Recruit/GI_Read/50302486)
  - 삼성에이엑스아이 "피지컬 AI·자율주행/협동로봇 개발자과정 강사" — [50374623](https://www.jobkorea.co.kr/Recruit/GI_Read/50374623)
- **잡코리아 특유의 표시**
  - "합격축하금" 배지: 뷰런·에이스웍스 100만원, 모티프드라이브 50만원
  - "신입 지원 가능" 배지
  - 헤드헌팅 공고는 회사명을 가린다("ㅇㅇㅇㅇ", "대기업", "중견기업(300명이상)").
  - [잡코리아 50392589](https://www.jobkorea.co.kr/Recruit/GI_Read/50392589), [50410450](https://www.jobkorea.co.kr/Recruit/GI_Read/50410450)
- **대기업 공채 부재**: 현대차·현대모비스·HL클레무브·카카오모빌리티의 잡코리아 직접 공고는 계약직(고객응대·물류·사무)과 생산기술 주재원뿐이었다. LG전자·삼성전자는 직접 공고를 찾지 못했다(질문 1 "대기업" 항목 출처 참조). — [잡코리아 50456159](https://www.jobkorea.co.kr/Recruit/GI_Read/50456159), [50431716](https://www.jobkorea.co.kr/Recruit/GI_Read/50431716)
- **카드와 본문의 경력·학력 표기 불일치**가 잦다.
  - AR247: 카드 3년 이상 vs 이미지 "Early-career applicants welcome" — [50442271](https://www.jobkorea.co.kr/Recruit/GI_Read/50442271)
  - 비전스페이스: 카드 10년 이상 vs 본문 3년 이상 — [50127391](https://www.jobkorea.co.kr/Recruit/GI_Read/50127391)
  - 에이스웍스 OS: 카드 2년 이상 vs 본문 "신입 및 경력 2년 이상" — [50281296](https://www.jobkorea.co.kr/Recruit/GI_Read/50281296)
  - 디스펙터: JSON-LD 학력무관 vs 본문 학사 이상 — [50260973](https://www.jobkorea.co.kr/Recruit/GI_Read/50260973)
  - 유아이네트웍스: "경력무관"이지만 자격요건에 "자율주행 시뮬레이터 개발 경험"과 "국가과제 R&D 사업 참여를 한 경력" — [50426331](https://www.jobkorea.co.kr/Recruit/GI_Read/50426331)

### Inferences
- 잡코리아의 "자율주행" 시장은 **"운영·검증·현장" 층이 두텁다**. 안전요원, 원격관제요원, 테스트 엔지니어(도급), 시스템 평가 계약직, 라벨러가 여기에 해당한다. 이 층은 개발직이 아니지만 자율주행 회사 내부에 들어가는 비개발 진입로다.
  - 라이드플럭스 원격관제요원처럼 "관제"라는 단어가 잡코리아에서는 대개 **운영 인력**을 뜻한다. 관제 소프트웨어 개발자를 찾을 때는 "관제 플랫폼", "FMS", "RMS/ACS" 같은 검색어가 더 효과적이었다.
- 개발직 중 "경력무관/신입 가능"은 원티드보다 잡코리아에서 더 많이 보인다. 다만 다음 이유로 **배지와 카드 값만 믿으면 안 되고 본문을 확인해야 한다**.
  - 본문에서 석사·학위·관련 경험을 요구하는 경우가 많다(뷰런 석사 이상, 유아이네트웍스 시뮬레이터 경험, 라이온 "관련 학위 필수").
  - 카드 값 자체가 틀린 경우도 있다.
- 공고 단위로 "교육 과정 수료자 우대"를 명시한 개발 공고는 찾지 못했다. 교육과정은 별도 공고(산학협력단·부트캠프 모집)로 존재한다. 모빌에이트의 "C / C++ / Python 중 1개 이상 수료"가 가장 가까운 표현이다.

### Gaps
- 잡코리아 전체 자율주행 공고에서 운영직과 개발직의 비율은 정량화하지 않았다. 상위 120건을 정성적으로만 봤다.
- 대기업 공채 달력(잡코리아 "공채정보/1000대기업 공채")은 별도로 열람하지 않았다. 검색 결과에 공채 공고가 나오지 않은 것만 확인했다.
- 배송로봇 회사(뉴빌리티·로보티즈 등)의 SW 개발 공고는 "배송로봇" 검색에서 찾지 못했다. 로보티즈는 영업직만 확인됐다. — [잡코리아 50368933](https://www.jobkorea.co.kr/Recruit/GI_Read/50368933)

## 질문 3. 웹·풀스택 경력은 있지만 자율주행 경력이 없는 사람이 현실적으로 지원할 수 있는 잡코리아 공고는

### Takeaway
현실적으로 지원할 수 있는 공고는 세 층으로 나뉜다.
1. **웹·백엔드 역량이 필수이고 자율주행·로봇은 우대에 그치는 공고**: 모티프드라이브 Back-end, 디스펙터·랩투마켓·비전스페이스·아이모브 관제/플랫폼 풀스택
2. **신입·경력무관이고 도메인 경험을 명시적으로 요구하지 않는 공고**: 네이버랩스 Robot SW Engineer(오늘 마감, Linux·Python·Docker·ROS 2 지식 필요), 에이스웍스 OS·네트워크(12-02 마감, C++·OS 필요), 소네트 SW 보조 인턴, 이노시뮬레이션
3. **비개발 진입로**: 아데코 AV Test Engineer, HL로보틱스 시스템 평가, 라이드플럭스 원격관제요원

경로계획·제어와 E2E 직무는 잡코리아판에서도 석사나 실차·로봇 경험을 요구해 무경력자에게는 어렵다.

### Cited Findings
- **층 1: 웹/백엔드 필수, 도메인은 우대**
  - 모티프드라이브 Back-end Engineer
    - 필수: "Python 또는 Go 기반 백엔드 개발 경력 4년 이상", PostgreSQL, S3 호환 스토리지, Docker/Linux, REST/gRPC
    - 자율주행은 "자율주행, 로보틱스, 미디어 등 대용량 센서·영상 데이터 플랫폼 구축 경험"으로 **우대에만** 있다.
    - 전형: 포트폴리오/GitHub 링크 + 기술 과제. 마감 12-27.
    - [잡코리아 50442414](https://www.jobkorea.co.kr/Recruit/GI_Read/50442414)
  - 디스펙터 풀스택
    - 필수: React 3년 이상 + Node.js/Python API 3년 이상
    - "로봇/자율주행 시스템 개발 경험", ROS, WebSocket/MQTT/gRPC 관제는 **우대**다. 상시채용.
    - [잡코리아 50260973](https://www.jobkorea.co.kr/Recruit/GI_Read/50260973)
  - 랩투마켓 풀스택 로봇 관리 플랫폼
    - "신입 / 경력 6년 이하", 스택은 TypeScript·Node.js·NestJS·React·PostgreSQL
    - "ACS, RMS, OCS 등 자율 주행 로봇 어플리케이션 개발 경험"은 **우대**다. 마감 12-29. 인적성 검사·기술면접이 있다.
    - [잡코리아 50449259](https://www.jobkorea.co.kr/Recruit/GI_Read/50449259)
  - 비전스페이스 웹3D 로봇 시뮬레이션 풀스택
    - React/TS, FastAPI/Spring, WebSocket/SSE
    - 서류에 **포트폴리오**를 내고 필요하면 **과제전형**을 본다. "새로운 도메인을 빠르게 이해하고 구조화할 수 있는 분"
    - [잡코리아 50127391](https://www.jobkorea.co.kr/Recruit/GI_Read/50127391)
  - 아이모브 Mobility IoT Full-Stack: Java·Kafka·K8s·MongoDB, Web 관제·Dashboard·지도 기반 장비 표시, 경력 3년 이상, 마감 12-30 — [잡코리아 50451706](https://www.jobkorea.co.kr/Recruit/GI_Read/50451706)
- **층 2: 신입·경력무관, 도메인 경험 불요(단, 시스템 역량 필요)**
  - 네이버랩스 Robot Software Engineer (Platform & Operations)
    - "경력 구분 : 무관 (신입 및 경력…)"
    - 필수: Linux(systemd·네트워크)·Python·Docker·"ROS 2 또는 이에 준하는 분산 메시징 시스템에 대한 지식"
    - 업무에 "웹 기반 관제/모니터링 도구 개발", "외부 관제 플랫폼… API 연동"이 있고, 우대에 "React/TypeScript 기반 웹 도구 개발 경험"이 있다.
    - **마감 2026-12-01 23:59**
    - [잡코리아 50432017](https://www.jobkorea.co.kr/Recruit/GI_Read/50432017)
  - 에이스웍스 OS·네트워크
    - "자율주행 분야 경험 유무와 관계없이 지원할 수 있습니다", "학교 프로젝트, 캡스톤 디자인, 개인 프로젝트 경험은 물론… 의미 있게 평가"
    - 필수: C++ 또는 Python, Linux, OS·네트워크 이해. **마감 2026-12-02**
    - [잡코리아 50281296](https://www.jobkorea.co.kr/Recruit/GI_Read/50281296)
  - 소네트 ⑤ SW 보조 업무 인턴(채용연계형 1년)
    - "Python 기초 · Git 기본 사용 가능자", "재학생 가능", 운전 가능자
    - 업무: 시뮬레이션 시나리오 실행·결과 정리, AI 툴 자동화. 마감 12-06
    - [잡코리아 50320131](https://www.jobkorea.co.kr/Recruit/GI_Read/50320131)
  - 이노시뮬레이션 Physical AI 시뮬레이션 플랫폼
    - 경력무관. 웹 브라우저 실시간 스트리밍, 환경 카탈로그, 클라우드 서비스, DevOps/MLOps가 업무·우대에 있다.
    - 단 "하드웨어와 연동되는 시뮬레이션 시스템을 직접 구축해 본 분"이 자격이다. 마감 12-09
    - [잡코리아 50331096](https://www.jobkorea.co.kr/Recruit/GI_Read/50331096)
- **층 3: 비개발 진입로(신입 허용)**
  - 아데코 AV Test Engineer: 신입·경력, 도급계약직 1년. 운전 경력 3년 이상, Linux/QNX/Unix·Shell Script 기본 — [잡코리아 50305271](https://www.jobkorea.co.kr/Recruit/GI_Read/50305271)
  - 에이치엘로보틱스 자율주행로봇 시스템 평가: 신입 계약직, "S/W 배포 시 주행 시나리오 기반 NRT", 로그 분석, 마감 12-06 — [잡코리아 50451953](https://www.jobkorea.co.kr/Recruit/GI_Read/50451953)
  - 라이드플럭스 원격관제요원: 신입 가능, 입사 후 관제 시스템 교육, 마감 12-02 — [잡코리아 50286811](https://www.jobkorea.co.kr/Recruit/GI_Read/50286811)
- **도메인 경험이 사실상 필수인 공고(무경력자에게 어려움)**
  - 유아이네트웍스: "자율주행 시뮬레이터 개발 경험", "국가과제 R&D 사업 참여를 한 경력" — [50426331](https://www.jobkorea.co.kr/Recruit/GI_Read/50426331)
  - 뷰런 Planning/Control: 석사 이상 + Planning/제어 개발 경험, 제어는 "실제 하드웨어에서 검증한 경험" — [50392595](https://www.jobkorea.co.kr/Recruit/GI_Read/50392595), [50392589](https://www.jobkorea.co.kr/Recruit/GI_Read/50392589)
  - 모티프 Evaluation&Simulation: "자율주행 또는 로보틱스 시뮬레이션 환경 개발 및 운영 경험" — [50441786](https://www.jobkorea.co.kr/Recruit/GI_Read/50441786)
  - 모티프 E2E/VLA·Planning: 석사 이상 + IL/E2E 연구 경험 — [50442138](https://www.jobkorea.co.kr/Recruit/GI_Read/50442138)
  - 씨에스엘로: AMR/자율주행 경력 1년 이상 — [50135136](https://www.jobkorea.co.kr/Recruit/GI_Read/50135136)
  - 플라잎 RL Navigation: RL/IL 구현·학습·평가 경험 — [50363553](https://www.jobkorea.co.kr/Recruit/GI_Read/50363553)
- **신입 허용 로봇 경로계획 공고(ROS 학습이 전제)**
  - 모빌에이트: "자율주행에 대해 관심", "C / C++ / Python 중 1개 이상 수료", "Linux, ROS / ROS2 개발 가능자", (해당시) 포트폴리오 — [50454272](https://www.jobkorea.co.kr/Recruit/GI_Read/50454272)
  - AR247: "Early-career applicants welcome. Coursework, capstones and lab projects count."이지만 C++·planning/control 실습 경험 필요 — [50442271](https://www.jobkorea.co.kr/Recruit/GI_Read/50442271)
  - 베스텔라랩: 신입·경력, ROS/ROS2 활용 능력 — [50219455](https://www.jobkorea.co.kr/Recruit/GI_Read/50219455)
  - 마음AI: 경력무관, Path Planning 프로젝트 경험·C++/ROS2 — [50357608](https://www.jobkorea.co.kr/Recruit/GI_Read/50357608)

### Inferences
- 웹·풀스택 경력자에게 가장 직접적인 잡코리아 공고는 **모티프드라이브 Back-end**다. 차량 E2E 자율주행 데이터 엔진이고, 백엔드 4년 이상이면 도메인은 우대에 그친다. 그다음은 **로봇 관제/FMS 풀스택 4건**(디스펙터·랩투마켓·비전스페이스·아이모브)이다. 다만 이 4건은 차량 자율주행이 아닌 로봇·물류·지게차 도메인이다.
- 네이버랩스 공고는 "웹 관제 도구 + 원격제어 + 배포/CI/CD + ROS 2"를 묶은 **로봇 플랫폼·운영 엔지니어** 직무다. 웹 경력자가 자율주행·로봇 쪽으로 옮겨 갈 때 가장 잘 맞는 직무 형태다. 오늘 마감이라 이번 공고는 사실상 놓쳤고, 같은 유형의 재공고를 지켜볼 가치가 있다.
- 포트폴리오가 전형에 명시된 공고는 다음과 같다. 웹 경력자는 **로그·센서 데이터를 다루는 관제/데이터 플랫폼 포트폴리오**(ROS bag/MCAP 재생, WebSocket 실시간 대시보드, 데이터 카탈로그·lineage)를 준비하면 공고 문구와 직접 맞닿는다.
  - 모티프드라이브: GitHub 링크·포트폴리오 + 기술 과제
  - 비전스페이스: 포트폴리오 + 과제전형
  - 유아이네트웍스: 포트폴리오 우대
  - 플라잎: 포트폴리오 선택
  - 모빌에이트: 해당 시 포트폴리오
- 경로계획·제어·E2E로 바로 가는 것은 잡코리아판에서도 석사·실차 경험 장벽이 높다. 무경력자에게 현실적인 경로는 소네트 인턴, 모빌에이트·AR247 같은 신입 허용 로봇 경로계획 공고, 아데코·HL로보틱스 테스트·평가직을 거쳐 도메인 경험을 쌓는 것이다.

### Gaps
- 각 공고의 실제 합격 사례나, 도메인 무경력 웹 개발자가 붙은 사례는 확인하지 못했다.
- 랩투마켓의 인적성 검사, 모티프드라이브 기술 과제의 구체 내용(범위·기한)은 본문에 없다.
- 네이버랩스 공고의 상세 요강("채용 홈페이지에서 직접 확인")과 전형은 자사 사이트에서 확인하지 못했다.
- 공고 단위로 "자율주행 교육 과정 수료자 우대"를 명시한 개발 공고는 찾지 못했다(검색 범위 내).
