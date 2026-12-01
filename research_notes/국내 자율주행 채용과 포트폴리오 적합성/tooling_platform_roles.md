# 국내 자율주행 툴링·플랫폼·시뮬레이션·데이터 인프라·시각화 SW 채용 공고 (풀스택 개발자 관점)

> 조사 기준일: 2026-12-01. 공고 상태는 각 사이트에 내장된 데이터로 직접 확인함.
> - 원티드: 페이지 내장 JSON의 `status`(active/close), `confirm_time`, `close_time`, `career.annual_from/to` 값을 읽음. "원티드 게시일"이라고 적은 날짜는 `confirm_time`이며, 재게시 때 갱신될 수 있으므로 최초 게시일이 아닐 수 있음.
> - 42dot: Ashby 공개 API(`jobs.ashbyhq.com/42dot`)의 `publishedAt`.
> - 서울로보틱스: Greenhouse 공개 API의 `first_published`/`updated_at`.
> - 스트라드비젼·라이드플럭스·카카오모빌리티: Greeting 채용 페이지 내장 데이터의 `status`/`openDate`.
> - 집계 사이트(inthiswork, startup.jobs, spacecapital 등)에서만 확인한 내용은 따로 표시함.

## 1. 지금 이런 툴링·플랫폼·웹 직무를 뽑는 국내 자율주행 회사는 어디인가?

### Takeaway
2026-12-01 기준으로 **풀스택·웹 개발자가 바로 맞는 자율주행 공고 중 열려 있는 것**은 다음과 같다.
- 모라이: 디지털트윈·시뮬레이션 플랫폼 백엔드 개발자(웹 운영 화면 포함, 계약직)
- 서울로보틱스: Senior Full-Stack Engineer(관제 웹, 3D 지도 편집기, 시나리오 편집기)와 Senior Back End Engineer
- 스트라드비젼 포항: 데이터 파이프라인 백엔드, 데이터 플랫폼 자동화(둘 다 신입 지원 가능)
- 유모스원(42dot 자회사): 차량 관제(FMS) 프론트엔드와 백엔드

반면 2026년에 나왔던 가장 "딱 맞는" 공고들은 이미 마감됐다. 42dot Senior Data Visualization Developer, 42dot Frontend Developer(자율주행), 카카오모빌리티 자율주행 관제 플랫폼 백엔드, 오토노머스에이투지 관제 백엔드, 모라이 Full-stack 서버 개발자가 여기에 해당한다. 이런 자리는 **수시로 열렸다 닫힌다**고 봐야 한다.

### Cited Findings

#### A. 현재 열려 있음 (2026-12-01 확인) — 웹·풀스택과 직접 맞는 공고

- **모라이(MORAI) — 디지털트윈·시뮬레이션 플랫폼 백엔드 개발자 (1년 계약직)**
  - 상태 active. 원티드 게시일 2026-11-25. 경력 5년 이상. 소속 부서 미정. — [원티드 400225](https://www.wanted.co.kr/wd/400225)
  - 주요업무:
    - "디지털트윈 및 시뮬레이션 통합 플랫폼의 백엔드 API와 웹 운영 화면 설계 및 개발"
    - "그래픽 리소스(맵, 3D 모델, 텍스처 등), 시나리오, 데이터셋의 등록 및 버전 관리와 관련 DB 설계 및 운영"
    - "다중 서버 기반 시뮬레이션 작업의 스케줄링, 상태 모니터링, 장애 복구 및 운영 대시보드 개발"
    - "시뮬레이터, 데이터 생성 모듈, AI 학습 및 MLOps 플랫폼 간 API 연동"
    - 출처: [원티드 400225](https://www.wanted.co.kr/wd/400225)
  - 자격요건:
    - "백엔드 또는 풀스택 개발 경력 5년 이상, 또는 이에 준하는 역량"
    - "Node.js/JavaScript/TypeScript와 React, Vue 등 웹 프레임워크를 활용한 관리 화면 개발"
    - REST API, 인증·권한, 비동기 작업 처리
    - 관계형 DB 설계와 SQL 최적화
    - Linux 배포와 장애 분석
    - 출처: [원티드 400225](https://www.wanted.co.kr/wd/400225)
  - 우대사항:
    - "자율주행 또는 차량 도메인 지식 (센서 구성, 차량 제어, 주행 시나리오 등)"
    - "시뮬레이션, 로보틱스, 디지털트윈 또는 MLOps 플랫폼 개발 및 연동 경험"
    - Docker/Kubernetes, 분산 작업 스케줄링
    - "gRPC, WebSocket, ROS2 등을 활용한 시스템 연동 경험"
    - SSO, OAuth2/OIDC, RBAC
    - 3D 리소스·대용량 파일의 버전 관리
    - 출처: [원티드 400225](https://www.wanted.co.kr/wd/400225)

- **서울로보틱스(Seoul Robotics) — Senior Full-Stack Engineer (서울)**
  - Greenhouse 최초 게시 2026-10-02, 마지막 수정 2026-10-07. 기준일에 보드에 올라와 있음. 경력 5년 이상. — [Greenhouse 5442141008](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008)
  - 회사: 공장, 항만, 물류 야드, 공항용 자율주행 시스템을 만들며, 차량 중심 방식과 인프라 중심 방식(LV5 CTRL TWR)을 함께 운영한다. 업무 언어는 영어. — 같은 출처
  - 업무:
    - "the backend responsible for streaming live fleet state to operators and relaying commands to the autonomy stack, as well as the web UI operators use to monitor the fleet, edit maps, and design and run scenarios"
    - "Build and maintain the operator web application in TypeScript, React and Next.js"
    - "Develop interactive tools for operators, such as a 3D map editor and live fleet view (WebGL / Babylon.js) and a node-based scenario editor"
    - "Render high-frequency real-time data (vehicle and perception streams over WebSocket) in the browser"
    - 출처: [Greenhouse 5442141008](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008)
  - 자격요건:
    - 백엔드 경력 5년 이상
    - Go(Fiber/Gin 등)로 만든 REST API
    - PostgreSQL/GORM, 마이그레이션
    - Kafka 같은 이벤트 파이프라인
    - TypeScript/React(Next.js 선호)
    - TanStack Query/Zustand
    - "Fluent in Korean and English"
    - 출처: 같은 공고
  - 우대사항:
    - "Experience with 3D graphics or WebGL in the browser (e.g. Babylon.js, Three.js), or with map and geospatial visualization"
    - "node-based or canvas-based editors (e.g. React Flow)"
    - Protocol Buffers
    - Vitest, Playwright, Storybook
    - "Background or interest in robotics, autonomous driving, or fleet management systems"
    - 출처: 같은 공고

- **서울로보틱스 — Senior Back End Engineer (서울)**
  - Greenhouse 최초 게시 2026-09-10, 수정 2026-10-23. 경력 5년 이상, 실무 Go 경험 필수. — [Greenhouse 5421503008](https://job-boards.greenhouse.io/seoulrobotics/jobs/5421503008)
  - 업무: 운영자에게 실시간 차량 상태를 스트리밍하고 자율주행 스택으로 명령을 전달하는 백엔드. — 같은 공고
  - 자격요건:
    - "real-time state to clients over WebSockets, SSE, or gRPC streaming, including reconnection and backpressure handling"
    - 메시지 기반 시스템, 버전 관리되는 REST API, PostgreSQL
    - 우대: "Familiarity with TypeScript and ability to support the frontend team"
    - 출처: 같은 공고

- **스트라드비젼(STRADVISION) — Backend Engineer (Pohang / Data Pipeline Team / 전문연구요원 지원 가능)**
  - Greeting 상태 OPEN. openDate 2026-09-07. 경력 조건 '무관'(NOT_MATTER). — [Greeting 236007](https://stradvision.career.greetinghr.com/o/236007)
  - 팀 미션: "차량에서 수집된 Petabyte 규모의 원시 데이터를 고품질 학습 데이터로 변환하는 전체 DataOps 생명주기"를 맡는다. — 같은 공고
  - 업무: ETL 파이프라인, 실시간 데이터 품질 모니터링, "메타데이터를 관리하고 효율적인 데이터 탐색을 위한 검색 서비스", 자동 레이블링·데이터 보강 워크플로. — 같은 공고
  - 자격요건:
    - "1년 이상의 백엔드/데이터 엔지니어링 경험 또는 그에 준하는 경험이 있으신 분 (신입 가능)"
    - "한 가지 언어를 능숙하게"
    - RDBMS/NoSQL, Linux
    - 출처: 같은 공고
  - 우대사항: AWS EKS 병렬 파이프라인, 마이크로서비스, 대용량 비디오·이미지 처리, "LiDAR, RADAR, CAN 등 차량 센서 데이터". — 같은 공고
  - 제출 서류: "필수 : 이력서 및 경력기술서 / 선택 : 포트폴리오 또는 논문". — 같은 공고

- **스트라드비젼 — Data Platform & System Automation Engineer (Pohang / 전문연구요원 지원 가능)**
  - 상태 OPEN. openDate 2026-08-24. — [Greeting 234290](https://stradvision.career.greetinghr.com/o/234290)
  - 업무: 데이터 ELT, 운영 자동화, Linux 시스템 제어 에이전트, "작업 관리, 상태 조회, 이력 관리와 외부 시스템 연동을 위한 API 및 백엔드 서비스". SVDataFlow 제품화 뒤에는 Field Deployment Engineer 역할로 넓어진다. — 같은 공고
  - 자격요건:
    - "신입 또는 관련 개발 경력이 6년 이하이신 분"
    - Python, C++, Go, Java 중 하나
    - REST API·RDB 기반 백엔드
    - 동시성과 비동기 처리
    - 포항 근무
    - 출처: 같은 공고
  - 우대사항: Airflow, 대용량 파일 전송·스토리지, Docker/K8s/AWS, "자동차·센서 데이터 또는 AI/ML 데이터 파이프라인에 대한 관심이나 경험". — 같은 공고

- **유모스원(UMOS ONE, 현대자동차그룹 42dot 자회사) — Frontend Engineer (Fleet Management System)**
  - 상태 active. 원티드 게시일 2026-10-28. 경력 4년 이상. 차량 관제·운영 시스템 'Pleos Fleet'과 '잇플릿'을 담당하며, 물류·모빌리티 회사라서 자율주행 SW 자체를 만드는 곳은 아니다. — [원티드 395053](https://www.wanted.co.kr/wd/395053)
  - 업무: "대규모 IoT/텔레매틱스 데이터의 실시간 시각화 및 지도 기반 차량 관제 UI 개발", "차량 운행 데이터 대시보드 및 통계 차트 시각화". — 같은 공고
  - 우대사항: "WebGL 기반 지도 라이브러리를 활용한 GeoJSON 데이터 시각화 경험", "대규모 실시간 데이터 기반 대시보드 및 모니터링 시스템", "모빌리티, 물류, 차량 관제 등 관련 도메인 경험". — 같은 공고
  - 이전 공고: 같은 직무의 원티드 공고(373485)는 2026-10-28에 닫히고 395053으로 다시 올라왔다. — [원티드 373485](https://www.wanted.co.kr/wd/373485)

- **유모스원 — Backend Engineer (Fleet Management System)**
  - 상태 active. 원티드 게시일 2026-10-28. 경력 4년 이상. — [원티드 395057](https://www.wanted.co.kr/wd/395057)
  - 기술: Kotlin/Spring Boot, "Kafka 기반 이벤트 드리븐 아키텍처 설계 및 대규모 차량 텔레매틱스 데이터 처리 파이프라인". — 같은 공고
  - 우대사항: WebSocket, "PostGIS 등 Geospatial 데이터 처리". — 같은 공고

#### B. 현재 열려 있음 — 시뮬레이션·데이터·MLOps·평가 인프라 (웹과 가깝거나 인접한 직무)

- **모라이 — Forward Deployed Simulation Software Engineer**
  - 정규직, 서울. 상태 active. 원티드 게시일 2026-11-25. 경력 3–5년 이상. — [원티드 400157](https://www.wanted.co.kr/wd/400157)
  - 필수: "Strong Python programming skills", MORAI Python API 스크립팅, Pandas/NumPy로 시뮬레이션 결과 처리, Linux/Git. — 같은 공고
  - 선호(Preferred): C++, Unreal Engine, Docker("headless simulation environments in CI/CD pipelines"). — 같은 공고
  - 있으면 좋음(Nice to have): "TypeScript, JavaScript, Web development". — 같은 공고
  - 우대사항: 시나리오 표준과 가상 테스트, 센서 모델링, "ROS / ROS2", Co-Simulation(Simulink, AVxcelerate). — 같은 공고
  - 제약:
    - "Korean nationality required"(국방 과제 보안 때문)
    - 영어는 원어민에 가까운 수준
    - 국내외 출장 가능해야 함
    - 출처: 같은 공고

- **모라이 — 디지털트윈 저작 도구 개발자 (Python / 1년 계약직)**
  - 상태 active. 원티드 게시일 2026-11-03. 경력 2–7년. — [원티드 355071](https://www.wanted.co.kr/wd/355071)
  - 업무: PCD, HDMap, CAD를 입력으로 받아 3D(USD)를 자동 생성하는 파이프라인. — 같은 공고
  - 자격요건: "Open3D, Trimesh, NumPy", "NVIDIA Omniverse Kit / Extension 개발 또는 USD 기반 개발 역량". — 같은 공고
  - 우대사항: "Isaac Sim, Gazebo 등 로봇 시뮬레이터 연동". — 같은 공고
  - 자매 공고: Omniverse 버전(355072)도 active이며 경력 2–7년이다. — [원티드 355072](https://www.wanted.co.kr/wd/355072)

- **모라이 — Application Engineer (1년 계약직)**
  - 상태 active. 원티드 게시일 2026-11-04. 경력 3–8년(본문에는 3–5년). — [원티드 396261](https://www.wanted.co.kr/wd/396261)
  - 업무: 디지털트윈 실증 플랫폼(모니터링 시스템, 시뮬레이터, 데이터 서버)을 현장에서 운용하고, 스크립트·툴을 개발한다. — 같은 공고
  - 자격요건: "모니터링/관제 시스템 구축 프로젝트 수행 경험". — 같은 공고
  - 우대사항: Python, "ROS2, DDS, Zenoh", "영상 스트리밍(RTSP 등), 시계열 데이터 저장·시각화 경험". — 같은 공고

- **42dot — AI Agent Engineer (Autonomous Driving)**
  - 자율주행 VLA 팀. Ashby 게시 2026-10-13, 원티드 게시일 2026-10-16, 상태 active. — [Ashby](https://jobs.ashbyhq.com/42dot/133bd359-f3b9-463d-870b-ae2e6ed9b3b1); [원티드 392728](https://www.wanted.co.kr/wd/392728)
  - 업무:
    - "VLM이 주행 영상, simulation log와 평가 지표를 조회하는 도구를 선택하고 호출할 수 있도록 agent의 reasoning loop와 실행 구조를 설계"
    - workflow를 "closed-loop evaluation pipeline에 통합"
    - 출처: [원티드 392728](https://www.wanted.co.kr/wd/392728)
  - 자격요건: "Software Engineering, Machine Learning 또는 AI application 관련 경력 3년 이상 또는 이에 준하는 연구/개발 역량", Python 데이터 파이프라인, tool calling. — 같은 공고
  - 우대사항: "자율주행 데이터 또는 closed-loop simulation을 활용한 scene understanding과 failure analysis 경험". — 같은 공고
  - 경력 표기 불일치: 원티드 헤더는 5–11년이고 본문은 "3년 이상"이다. — 같은 공고

- **42dot — Senior ML Engineer (AI Data)**
  - 자율주행(AD) 조직. Ashby 게시 2026-07-20. 기준일에 보드에 올라와 있음. 경력 7년 이상. — [Ashby](https://jobs.ashbyhq.com/42dot/4e0a3e0c-ad0e-47e2-b937-cdc9633fd52b)
  - 업무: "AD Data Ontology, canonical data model, SDK/API", 데이터 탐색 자동화(semantic retrieval, LLM/VLM, Agent). — 같은 공고
  - 자격요건: Python, C++, PyTorch, K8s. — 같은 공고
  - 우대사항: "multimodal sensor data 및 map data", "coordinate transformation, camera geometry, point cloud processing", MCP 기반 데이터 서비스 연동. — 같은 공고

- **42dot — AI Infrastructure Engineer**
  - Infrastructure 조직. Ashby 게시 2026-07-20, 원티드 게시일 2026-10-16. 경력 3–8년. — [원티드 392726](https://www.wanted.co.kr/wd/392726); [Ashby](https://jobs.ashbyhq.com/42dot/fa24b02d-a231-4e0c-affa-319d47c19b58)
  - 업무: Kubernetes와 Slurm으로 수천 개 GPU 클러스터를 운영하고, "대규모 자율주행 모델 학습을 위한 분산 학습 환경". — 같은 공고
  - 자격요건: Linux, Docker/K8s, Python 또는 Shell. — 같은 공고

- **42dot — Software Engineer (AD Framework)**
  - Ashby 게시 2026-10-27. — [Ashby](https://jobs.ashbyhq.com/42dot/e7cc48d8-398f-4106-b25b-635e81936721)
  - 업무: "Debugging, Testing 및 Validation을 위한 개발 도구 설계 및 개발"이 들어 있다. — 같은 공고
  - 자격요건(필수): "ROS/ROS2 또는 Automotive·Robotics Middleware Framework 개발 경험", "C/C++ 기반 Software 개발 역량". 웹 직무가 아니라 C++ 미들웨어 직무다. — 같은 공고

- **42dot — Test Engineer (자율주행)와 Autonomous Driving V&V Engineer (Vehicle/SIL)**
  - Test Engineer: 원티드 게시일 2026-11-13, 경력 3–8년. — [원티드 398193](https://www.wanted.co.kr/wd/398193)
  - V&V Engineer: Ashby 게시 2026-07-21. — [Ashby](https://jobs.ashbyhq.com/42dot/1beaadca-80ff-46a7-90c2-f3973f732848)
  - 공통 필수: 자율주행·ADAS·차량 시험 경험 3년 이상. — 두 공고
  - V&V 우대사항: "dSPACE, Vector, RT 장비, Driving Robot, Applied Intuition 등 테스트 장비/도구 활용", "Python 등 테스트 자동화 또는 데이터 분석 역량". 툴을 만드는 쪽이 아니라 쓰는 쪽이다. — [Ashby](https://jobs.ashbyhq.com/42dot/1beaadca-80ff-46a7-90c2-f3973f732848)

- **42dot — Data Engineer (Data Governance & Analytics)**
  - Ashby 게시 2026-11-19. — [Ashby](https://jobs.ashbyhq.com/42dot/70c5a672-9bd9-4195-a305-245b578a35dc)
  - 자격요건: "소프트웨어 개발 경력 6년 이상, 이 중 데이터 엔지니어링 경력 5년 이상". — 같은 공고
  - 우대사항: Spark, ClickHouse, Kafka, Grafana, "차량·모빌리티·IoT 관련 프로젝트 경험", "AI 코딩 도구(Cursor, Claude Code, Codex 등)를 활용한 개발 경험". 회사 전체의 데이터 조직이며 자율주행 전담은 아니다. — 같은 공고

- **모티프드라이브(MotifDrive) — MLOps Engineer**
  - 2024년 10월 설립된 E2E 자율주행 스타트업. 상태 active. 원티드 게시일 2026-10-14. 경력 4년 이상. — [원티드 392209](https://www.wanted.co.kr/wd/392209)
  - 업무: 지도 정합, 큐레이션, 측위, 오토라벨을 Airflow로 묶기, ClearML/MLflow, A100/H100 스케줄링, TensorRT 배포 연계. — 같은 공고
  - 자격요건: "ML 학습·서빙 인프라 구축 또는 운영 경력 4년 이상", Airflow, Prefect, Kubeflow. — 같은 공고
  - 우대사항: "자율주행·로보틱스 등 멀티모달 센서 데이터 기반 학습 파이프라인 경험". — 같은 공고

- **에스더블유엠(SWM, 강남 로보택시 운영사) — AI 로그분석 개발자**
  - 상태 active. 원티드 게시일 2026-11-05. 경력 10년 이상. — [원티드 396703](https://www.wanted.co.kr/wd/396703)
  - 업무: "AI 기반 통합 로그 분석 플랫폼 설계 및 개발", "LLM/RAG 기반 로그 이상 탐지 및 원인 분석", Python 백엔드. — 같은 공고

- **라이드플럭스(RideFlux) — [서울] 자율주행 시스템 Engineer (경력)**
  - Greeting 상태 OPEN. openDate 2026-08-13. 경력 2년 이상. — [Greeting 226286](https://rideflux.career.greetinghr.com/o/226286)
  - 업무: "HMI, 관제시스템, 원격지원 시스템 및 운행 플랫폼과 연계되는 기능과 인터페이스 요구사항을 정의". — 같은 공고
  - 자격요건: "C++, Python 또는 MATLAB/Simulink" 구현. — 같은 공고
  - 우대사항: "ROS/ROS2 기반 분산 소프트웨어", "HMI, 관제, 원격지원 또는 차량 운행 플랫폼의 요구사항 및 인터페이스 설계 경험". — 같은 공고
  - 현재 라이드플럭스 보드에는 웹·백엔드 직무가 없다. — [라이드플럭스 채용](https://rideflux.career.greetinghr.com)

- **카카오모빌리티 — 백엔드 개발자(공간정보 시스템 개발)**
  - 상태 OPEN. openDate 2026-09-11. 경력 조건 '무관'(NOT_MATTER). — [Greeting 236791](https://kakaomobility.career.greetinghr.com/o/236791)
  - 업무: 경로 탐색 네트워크, 배경 지도, 주소 등 공간정보 데이터의 "수집, 검수, 가공, 배포를 위한 백엔드 시스템". 내비게이션 지도 쪽이며 자율주행 HD맵과는 다르다. — 같은 공고
  - 우대사항: "Navigation 또는 GIS", Java/Spring, PostgreSQL/MongoDB. — 같은 공고

- **스트라드비젼 — Sr. Simulation/Evaluation Learning Algorithm Engineer**
  - 상태 OPEN. openDate 2025-07-16(2025년 공고가 계속 열려 있는 것). 경력 7년 이상. — [Greeting 166196](https://stradvision.career.greetinghr.com/o/166196)
  - 업무: SIL/HIL/VIL 시뮬레이션 플랫폼과 "Large-Scale Learning and Evaluation Pipeline Construction". 알고리즘 직무다. — 같은 공고

- **(인접 분야: 로봇) 폴라리스쓰리디 — 자율주행로봇 관제 시스템 백엔드 (서울)**
  - 상태 active. 원티드 게시일 2026-08-27. 경력 3–8년. — [원티드 382969](https://www.wanted.co.kr/wd/382969)
  - 자격요건: Java Spring Boot, "MQTT 기반 메시지 브로커 연동 경험". — 같은 공고
  - 우대사항: React/Vue, "VDA5050 기반 AMR/AGV 로봇 연동". — 같은 공고

#### C. 2026년에 게시됐다가 이미 마감된 공고 — 풀스택·시각화와 가장 직접 맞는 사례들

- **42dot — Senior Data Visualization Developer (자율주행), AD Division**
  - 원티드 게시일 2026-07-23, **2026-08-18 마감**. 경력 5–11년. — [원티드 366276](https://www.wanted.co.kr/wd/366276)
  - 업무: 자율주행 데이터 시각화용 풀스택 웹앱, LiDAR, 카메라, 인지 라벨, 궤적 시각화, React 프론트엔드와 Python/Node.js 백엔드, 모델 출력·평가 지표 시각화, "Rerun·Foxglove·WebViz 등 오픈소스 도구 검토 및 커스터마이징". — [원티드 366276](https://www.wanted.co.kr/wd/366276)
  - 자격요건(필수):
    - "5년 이상의 Web Application 개발 경력"
    - "React.js, Next.js, TypeScript"
    - "Python(FastAPI/Flask), Node.js"
    - "WebGL, Three.js 등 3D Visualization 관련 개발 경험"
    - "3D 또는 Sequential Data 기반 Interactive UI/UX"
    - "학사 학위 이상"
    - 출처: [원티드 366276](https://www.wanted.co.kr/wd/366276)
  - 우대사항(집계 사이트 기준): 자율주행, 로봇, 드론 시각화 프로젝트, 센서·궤적·라벨 데이터, Rerun/Foxglove/WebViz 커스터마이징, "Rosbag data formats", WebSocket/gRPC/SSE, AWS/ArgoCD/Helm. — [spacecapital 미러](https://jobs.spacecapital.com/companies/42dot-2/jobs/80391809-senior-data-visualization-developer-autonomous-driving)
  - 현재 42dot Ashby 보드(114건)에 이 직무는 없다. — [42dot Ashby](https://jobs.ashbyhq.com/42dot)

- **42dot — Frontend Developer (Autonomous Driving)**
  - 마감. 원문은 직접 열지 못했다(tsenta는 HTTP 410, startup.jobs는 403).
  - 검색 스니펫 기준 내용:
    - "자율주행 데이터를 위한 고성능 웹 시각화 개발"
    - React, Next.js, TypeScript, REST API 필수
    - "WebGL·Three.js 기반 2D/3D 시각화" 우대
    - "Sensor Data, Trajectory Data, Annotation Label 처리 및 Visualization 경험"
    - tsenta 스니펫에는 "3년 이상의 Web Application 개발 경력"
    - **세부 내용은 확인하지 못함**
    - 출처: [inthiswork](https://inthiswork.com/?p=380899); [startup.jobs](https://startup.jobs/frontend-developer-autonomous-driving-42dot-8148696)

- **카카오모빌리티 — 자율주행 관제 플랫폼 백엔드 엔지니어 (자율주행플랫폼개발팀)**
  - 원티드 게시일 2026-06-09, **2026-08-12 마감**. 경력 7년 이상. — [원티드 366385](https://www.wanted.co.kr/wd/366385)
  - 업무: "자율주행 관제 백엔드 개발", "(In-Vehicle) 자율주행 AV-Edge 플랫폼 개발"(영상 스트리밍 Edge 포함). — 같은 공고
  - 자격요건: "Java/Kotlin, Spring", RDBMS/NoSQL. — 같은 공고
  - 우대사항: "자율주행 또는 위치기반 서비스 개발 경험", "C++/Go", AWS/GCP. — 같은 공고

- **오토노머스에이투지 — 자율주행 정밀지도개발팀원(백엔드 시니어 개발자), 평촌 중앙연구소**
  - 원티드 게시일 2026-09-29, **2026-11-23 마감**. 경력 3–10년. — [원티드 389568](https://www.wanted.co.kr/wd/389568)
  - 업무:
    - "다수의 자율주행차량을 실시간으로 모니터링하고 제어하는 관제 플랫폼"
    - "로보택시 배차 및 목적지 경로 설정 서비스"
    - "WebSocket / MQTT 기반 실시간 스트리밍"
    - Kafka/MQTT 이벤트 기반 아키텍처
    - REST/GraphQL
    - 출처: 같은 공고
  - 자격요건: "벡엔드 개발 경험 3년 이상"(원문 오탈자 그대로), "NestJS", PostgreSQL 튜닝, AWS/Azure. — 같은 공고
  - 우대사항: gRPC, Redis Pub/Sub, MQTT, Kafka, Docker/K8s, "자율주행, 모빌리티, IoT, 커넥티드카", "공간 데이터 처리 경험 (PostGIS 등)". — 같은 공고

- **모라이 — [모라이] Full-stack 서버 개발자 (경력직)**
  - 리멤버. **마감**("채용 시 마감"). 게시일 확인 못 함. 경력 5년 이상, 학력 무관. — [리멤버 287858](https://career.rememberapp.co.kr/job/posting/287858)
  - 업무: "로그인 서버 개발", "Backoffice Front-end 및 Back-end 개발", "웹 기반 자율주행 맵/시나리오 에디터 개발". — 같은 공고
  - 자격요건:
    - Java/Spring Boot, Python/Django, Go, Node.js 중 하나
    - RDBMS/NoSQL
    - React/Vue 백오피스
    - OAuth 2.0, JWT, OIDC
    - "복잡한 시나리오 데이터를 효율적으로 처리하고 에디터 상에 구현할 수 있는 논리적 사고력"
    - 출처: 같은 공고
  - 우대사항:
    - "Canvas API, SVG, WebGL, Three.js 등을 활용해 웹 기반 2D/3D 그래픽 도구를 개발해 본 경험 (에디터 개발)"
    - "WebSocket, gRPC"
    - "오픈스트리트맵(OSM)이나 고정밀 지도(HD Map) 데이터 구조"
    - Docker/K8s
    - 유닛·E2E 테스트
    - 출처: 같은 공고

- **모라이 — 자율주행 시뮬레이터 플랫폼 기획자 (시스템/UI·UX/백오피스)**
  - 원티드 게시일 2026-06-15, 2026-08-18 마감. 기획 직무, 경력 3년 이상. — [원티드 368375](https://www.wanted.co.kr/wd/368375)
  - 업무: "시뮬레이션 설정, 실행, 결과 분석을 위한 애플리케이션 설계 및 화면 기획", "시뮬레이션 결과 데이터를 분석하여 시각화 기획". — 같은 공고

- **모라이 — 언리얼엔진 기반 자율주행 시뮬레이터 개발자**
  - 원티드 게시일 2026-07-01, 2026-08-18 마감. 경력 5–10년. — [원티드 371908](https://www.wanted.co.kr/wd/371908)

- **42dot — Senior ML Platform Engineer**
  - 원티드 게시일 2026-07-24, 2026-10-27 마감. 경력 7년 이상. — [원티드 293656](https://www.wanted.co.kr/wd/293656)
  - 같은 이름의 Sunnyvale(미국) 공고는 Ashby에 열려 있다(국내 아님). — [42dot Ashby](https://jobs.ashbyhq.com/42dot/44a90406-9eef-495b-b994-c28a64e2be83)

- **라이드플럭스 — [서울] 백엔드 개발 Engineer (정규직, 채용연계형 인턴)**
  - 집계 사이트에만 있고 게시일은 확인 못 함. 현재 라이드플럭스 Greeting 보드에 없으므로 마감으로 추정. — [inthiswork 389234](https://inthiswork.com/archives/389234); [라이드플럭스 보드](https://rideflux.career.greetinghr.com)
  - 스니펫 내용:
    - Infra SW Unit 소속
    - "자율주행 차량과 실시간으로 통신하며 필요한 정보를 주고받는 원격서버인 '원격 운영 환경'과 'Fleet management system'"
    - 보안 지식(VPN, OAuth, RBAC) 우대
    - 출처: 위 inthiswork 페이지의 검색 스니펫(본문은 잘려 있음)

- **스트라드비젼 — Frontend Engineer (3D Graphics)**
  - 집계 사이트에만 있음. 현재 스트라드비젼 Greeting 보드(35건)에 없으므로 마감으로 추정. — [inthiswork 380806](https://inthiswork.com/archives/380806); [스트라드비젼 보드](https://stradvision.career.greetinghr.com)
  - 스니펫 내용:
    - "3D Point Cloud 기반 레이블링 도구 개발"
    - "3D Geometry에 대해 이해"
    - 다중 센서 좌표계 변환과 Homography
    - "THREE JS 등 3차원 라이브러리를 실무에서 활용해 본 경험"
    - 포트폴리오는 선택 제출
    - **본문은 직접 확인하지 못함**

- **서울로보틱스 — Software Engineer - Front-End (점핏)**
  - 지금은 404이고 게시일은 알 수 없다. — [점핏 4280](https://jumpit.saramin.co.kr/position/4280)
  - 스니펫 내용: 3D 컴퓨터 비전 SW의 "JavaScript 프론트엔드(C++ 백엔드)", "3D 그래픽·게임·비전 응용 분야" 개발 경험, 영문 이력서 필수. — 검색 스니펫 기준

- **참고(국외, 범위 밖): 42dot — Senior Frontend Engineer, API/Interface Design**
  - 바르샤바(폴란드). 2026-07-07 게시, 마감. — [spacecapital](https://jobs.spacecapital.com/companies/42dot-2/jobs/85414970-senior-frontend-engineer-api-interface-design)
  - 내용: 가상 차량 플랫폼용 React/TS, OpenAPI, SSE, three.js와 react-three-fiber로 glTF 다루기. — 같은 공고

### Inferences
- 현재 열려 있는 공고 가운데 "자율주행 회사의 웹 풀스택" 정의에 가장 정확히 맞는 것은 세 개다.
  1. **서울로보틱스 Senior Full-Stack**: 관제 웹 + 3D 지도 편집기 + 노드 기반 시나리오 편집기 + WebSocket 스트리밍
  2. **모라이 플랫폼 백엔드**: 시뮬레이션 작업 관리 웹, 시나리오·데이터셋 버전 관리, 운영 대시보드
  3. **유모스원 FMS 프론트엔드**: 지도 기반 관제 UI. 다만 자율주행보다는 물류 관제에 가깝다.
- 42dot은 2026년에 국내 AD 조직에서 시각화 프론트엔드·풀스택을 두 번 뽑았지만 둘 다 닫혔다. 기준일 Ashby 보드의 국내 AD 직무는 ML, 프레임워크(C++), 테스트, 인프라 쪽에 몰려 있다.
- 업계 전반에서 "관제(원격 운영) 백엔드" 수요는 꾸준하다. 2026년에 카카오모빌리티, 오토노머스에이투지, 서울로보틱스, 유모스원이 냈고, 라이드플럭스도 비슷한 공고를 낸 적이 있다(게시 시기는 확인 못 함). 다만 공고 하나가 열려 있는 기간은 대략 2–3개월로 짧다(원티드 confirm_time→close_time 기준 예: 2026-06-09→08-12, 2026-09-29→11-23).
- 스트라드비젼 포항 데이터 플랫폼 두 직무는 웹 프론트엔드가 아니라 백엔드·데이터 엔지니어링이다. 그래도 신입을 받고 메타데이터 "검색 서비스"와 API를 만든다는 점에서 풀스택 개발자가 들어가기 쉬운 쪽에 속한다.

### Gaps
- **네이버랩스**: 채용 페이지(recruit.naverlabs.com)가 JS로 렌더링돼서 공고 목록을 확인하지 못했다.
- **현대자동차·현대모비스·HL클레무브·LG전자 VS**: 자체 채용 사이트는 조사하지 않았다. 원티드 검색에 나온 현대자동차그룹 공고는 SDV, 로보틱스, 달 탐사 모빌리티 쪽이었고 툴링·웹 직무는 없었다. — [원티드 검색 결과 기준](https://www.wanted.co.kr/wd/388767)
- **오토노머스에이투지, 마스오토, 뷰런테크놀로지, 토르드라이브**: 원티드 검색으로는 현재 열린 웹·툴링 공고를 찾지 못했다. 마스오토의 "차량 관제 시스템 개발" 공고는 검색 요약에 언급만 있고 원문은 확인하지 못했다.
- **잡코리아, 사람인, LinkedIn, 프로그래머스**: 검색하지 않았다. 리멤버는 일부만 확인했다.
- 원티드 `confirm_time`이 최초 게시일인지 재확인일인지 확실하지 않다.

## 2. 무엇을 필수로 요구하고 무엇을 우대하는가? (자율주행 도메인, ROS, C++, 3D/WebGL, Python, 시뮬레이션의 빈도)

### Takeaway
웹·풀스택·플랫폼 직무에서 **필수로 요구하는 것**은 다음과 같다.
- 일반 웹·백엔드 역량: React/TS, Node, Go, Kotlin/Spring, Python 백엔드, REST, RDB, 인증
- 실시간 스트리밍: WebSocket, SSE, gRPC, MQTT
- 경력 3–7년 이상

**자율주행 도메인 지식, ROS/ROS2, 시뮬레이션 경험은 거의 항상 '우대'**에 들어가 있다. 3D/WebGL(Three.js, Babylon.js)은 시각화 전담 직무에서는 필수(42dot 시각화, 스트라드비젼 3D 프론트)이고 나머지에서는 우대다. C++는 웹 직무에서는 드물고, ROS/미들웨어·시스템 직무에서 필수다.

### Cited Findings
- **자율주행·차량 도메인 = 우대**:
  - 모라이 플랫폼 백엔드: "자율주행 또는 차량 도메인 지식 (센서 구성, 차량 제어, 주행 시나리오 등)" — [원티드 400225](https://www.wanted.co.kr/wd/400225)
  - 서울로보틱스 풀스택: "Background or interest in robotics, autonomous driving, or fleet management systems" — [Greenhouse](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008)
  - 카카오모빌리티 관제: "자율주행 또는 위치기반 서비스 개발 경험" — [원티드 366385](https://www.wanted.co.kr/wd/366385)
  - 에이투지: "자율주행, 모빌리티, IoT, 커넥티드카 관련 도메인 경험자 우대" — [원티드 389568](https://www.wanted.co.kr/wd/389568)
  - 유모스원: "모빌리티, 물류, 차량 관제 등 관련 도메인 경험" — [원티드 395053](https://www.wanted.co.kr/wd/395053)
  - 42dot 시각화: AV, 로봇, 드론 시각화 프로젝트 — [spacecapital](https://jobs.spacecapital.com/companies/42dot-2/jobs/80391809-senior-data-visualization-developer-autonomous-driving)
  - 스트라드비젼 백엔드: "LiDAR, RADAR, CAN 등 차량 센서 데이터" — [Greeting 236007](https://stradvision.career.greetinghr.com/o/236007)
- **자율주행·ADAS 도메인 = 필수**인 경우는 테스트·검증 직무뿐이다(42dot Test Engineer와 V&V: "3년 이상의 자율주행, ADAS…" 경험). — [원티드 398193](https://www.wanted.co.kr/wd/398193); [Ashby V&V](https://jobs.ashbyhq.com/42dot/1beaadca-80ff-46a7-90c2-f3973f732848)
- **ROS/ROS2**:
  - 웹·플랫폼 직무에서는 우대다.
    - 모라이 플랫폼 백엔드: "gRPC, WebSocket, ROS2 등을 활용한 시스템 연동 경험" — [원티드 400225](https://www.wanted.co.kr/wd/400225)
    - 모라이 Application Engineer: "ROS2, DDS, Zenoh" — [원티드 396261](https://www.wanted.co.kr/wd/396261)
    - 42dot 시각화: "Rosbag data formats" — [spacecapital](https://jobs.spacecapital.com/companies/42dot-2/jobs/80391809-senior-data-visualization-developer-autonomous-driving)
    - 모라이 FDE: "ROS / ROS2" 우대이면서 본문에 "system integration (especially ROS2)" — [원티드 400157](https://www.wanted.co.kr/wd/400157)
  - 필수인 경우: 42dot AD Framework("ROS/ROS2 또는 Automotive·Robotics Middleware Framework 개발 경험"). — [Ashby](https://jobs.ashbyhq.com/42dot/e7cc48d8-398f-4106-b25b-635e81936721)
  - 라이드플럭스 시스템 엔지니어에서는 우대다. — [Greeting 226286](https://rideflux.career.greetinghr.com/o/226286)
- **C++**:
  - 웹 직무에서는 우대 정도이거나 아예 없다.
    - 카카오 관제 "C++/Go 언어 개발 경험" 우대 — [원티드 366385](https://www.wanted.co.kr/wd/366385)
    - 모라이 FDE "(Preferred) C++ for customer integrations" — [원티드 400157](https://www.wanted.co.kr/wd/400157)
  - 필수인 경우: 42dot AD Framework, 카카오모빌리티 자율주행 시스템 엔지니어("C/C++ 기반 시스템 프로그래밍", 경력 5년 이상), 스트라드비젼 Platform Engineer(임베디드 SoC). — [Ashby](https://jobs.ashbyhq.com/42dot/e7cc48d8-398f-4106-b25b-635e81936721); [Greeting 230974](https://kakaomobility.career.greetinghr.com/o/230974); [Greeting 112968](https://stradvision.career.greetinghr.com/o/112968)
- **3D/WebGL 시각화**:
  - 필수인 경우:
    - 42dot Senior Data Viz: "WebGL, Three.js 등 3D Visualization 관련 개발 경험" — [원티드 366276](https://www.wanted.co.kr/wd/366276)
    - 스트라드비젼 Frontend (3D Graphics): THREE JS 실무 경험(스니펫 기준) — [inthiswork](https://inthiswork.com/archives/380806)
  - 우대인 경우:
    - 서울로보틱스: Babylon.js/Three.js, 지도·지리공간 시각화(업무 자체에 WebGL 3D 지도 편집기가 들어 있음) — [Greenhouse](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008)
    - 모라이 풀스택(마감): Canvas, SVG, WebGL, Three.js — [리멤버 287858](https://career.rememberapp.co.kr/job/posting/287858)
    - 유모스원: WebGL 지도와 GeoJSON — [원티드 395053](https://www.wanted.co.kr/wd/395053)
    - 42dot Frontend (AD): 스니펫 기준
- **Python**:
  - 데이터·시뮬레이션·ML 쪽에서 필수다.
    - 모라이 FDE "(Must have) Python" — [원티드 400157](https://www.wanted.co.kr/wd/400157)
    - 모라이 디지털트윈 Python — [원티드 355071](https://www.wanted.co.kr/wd/355071)
    - 42dot AI Agent — [원티드 392728](https://www.wanted.co.kr/wd/392728)
    - 42dot 시각화 백엔드 "Python(FastAPI/Flask), Node.js" — [원티드 366276](https://www.wanted.co.kr/wd/366276)
  - 관제·플랫폼 백엔드는 Go(서울로보틱스), NestJS(에이투지), Kotlin/Java Spring(카카오, 유모스원), Node/TS(모라이)를 쓴다. — 각 공고
- **시뮬레이션 경험**:
  - 웹·플랫폼 직무에서는 우대다(모라이 플랫폼 백엔드 "시뮬레이션, 로보틱스, 디지털트윈 또는 MLOps 플랫폼 개발 및 연동 경험"). — [원티드 400225](https://www.wanted.co.kr/wd/400225)
  - 42dot AI Agent에서는 "closed-loop simulation을 활용한 … failure analysis"가 우대다. — [원티드 392728](https://www.wanted.co.kr/wd/392728)
  - 시뮬레이션 알고리즘·검증 직무(스트라드비젼 Sr. Simulation/Evaluation, 42dot Test·V&V)에서는 필수다. — [Greeting 166196](https://stradvision.career.greetinghr.com/o/166196); [원티드 398193](https://www.wanted.co.kr/wd/398193)
- **실시간 스트리밍(WebSocket, SSE, gRPC, MQTT)**:
  - 필수: 서울로보틱스 백엔드("WebSockets, SSE, or gRPC streaming … reconnection and backpressure"), 에이투지("WebSocket / MQTT 기반 실시간 스트리밍"이 주요업무), 폴라리스쓰리디(MQTT). — [Greenhouse BE](https://job-boards.greenhouse.io/seoulrobotics/jobs/5421503008); [원티드 389568](https://www.wanted.co.kr/wd/389568); [원티드 382969](https://www.wanted.co.kr/wd/382969)
  - 우대: 모라이 플랫폼 백엔드, 모라이 풀스택(마감), 42dot 시각화, 유모스원 백엔드. — [원티드 400225](https://www.wanted.co.kr/wd/400225); [리멤버 287858](https://career.rememberapp.co.kr/job/posting/287858); [spacecapital](https://jobs.spacecapital.com/companies/42dot-2/jobs/80391809-senior-data-visualization-developer-autonomous-driving); [원티드 395057](https://www.wanted.co.kr/wd/395057)
- **지도·지리공간(GIS, HD Map, PostGIS, GeoJSON)**: 에이투지(PostGIS), 모라이 풀스택(OSM/HD Map), 유모스원 FE(GeoJSON)와 BE(PostGIS), 서울로보틱스(지리공간 시각화, 3D 지도 편집기), 카카오 공간정보(GIS)에서 우대 또는 업무로 반복해서 나온다. — 각 공고(위 URL)
- **인증·권한(OAuth/OIDC, RBAC, SSO)**: 모라이 플랫폼 백엔드(우대), 모라이 풀스택(필수 "OAuth 2.0, JWT, OpenID Connect"), 라이드플럭스 백엔드(스니펫 "VPN, OAuth, RBAC"), 유모스원 FE(SSO/OAuth 우대). — [원티드 400225](https://www.wanted.co.kr/wd/400225); [리멤버 287858](https://career.rememberapp.co.kr/job/posting/287858); [inthiswork 389234](https://inthiswork.com/archives/389234); [원티드 395053](https://www.wanted.co.kr/wd/395053)
- **학위**: 42dot Senior Data Viz는 "학사 학위 이상"이 필수다. 서울로보틱스는 "Bachelor's degree … or equivalent work experience"이고, 모라이 풀스택은 "학력 무관"이다. — [원티드 366276](https://www.wanted.co.kr/wd/366276); [Greenhouse](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008); [리멤버 287858](https://career.rememberapp.co.kr/job/posting/287858)
- **언어**: 서울로보틱스는 영어가 업무 언어이고 풀스택은 "Fluent in Korean and English"다. 모라이 FDE는 영어가 원어민에 가까운 수준이어야 하고 한국 국적이 필수다. — [Greenhouse](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008); [원티드 400157](https://www.wanted.co.kr/wd/400157)

### Inferences
- 대략 15개 웹·플랫폼 직무 공고를 보면, 우대사항에 가장 자주 나오는 자율주행 특화 키워드는 이 순서다.
  1. 실시간 스트리밍(WebSocket/gRPC/MQTT)
  2. 지도·지리공간
  3. 3D/WebGL
  4. 자율주행·모빌리티 도메인
  5. ROS2·rosbag
  6. 시뮬레이션
  
  C++는 웹 직무에서는 드물다.
- 따라서 풀스택 개발자는 C++나 ROS를 깊게 파기보다 다음 두 가지를 보여주는 편이 우대 항목을 더 많이 채운다.
  - "ROS2/rosbag(MCAP) 데이터를 브라우저로 스트리밍하고 3D로 렌더링해 본 경험"
  - "WebSocket/gRPC 실시간 상태 스트리밍과 재연결 처리"

### Gaps
- 공고 수가 적어서(웹 직무 약 15건) 키워드 빈도는 정량 통계가 아니라 정성적인 경향으로만 봐야 한다.
- 42dot Frontend Developer (AD)와 스트라드비젼 Frontend (3D Graphics)는 원문을 직접 열지 못해서 필수와 우대를 정확히 나누지 못했다.

## 3. 신입이나 직무 전환자를 받는가, 아니면 대부분 N년 이상을 요구하는가?

### Takeaway
자율주행 회사의 웹·풀스택·관제 직무는 **대부분 경력 4–7년 이상**이다. 예: 서울로보틱스 5년+, 모라이 5년+, 42dot 시각화 5년+, 카카오 관제 7년+, 유모스원 4년+.

**신입을 명시적으로 받는 공고**는 스트라드비젼 포항 데이터 플랫폼 두 건과 카카오모빌리티 공간정보 백엔드('경력 무관')뿐이다. 다만 여러 공고에 "또는 이에 준하는 역량"이라는 단서가 붙어 있어서, 포트폴리오로 경력 연수를 대신할 여지가 있다.

### Cited Findings
- 신입 가능(명시):
  - 스트라드비젼 Backend Engineer (Data Pipeline): "1년 이상의 백엔드/데이터 엔지니어링 경험 또는 그에 준하는 경험이 있으신 분 (신입 가능)" — [Greeting 236007](https://stradvision.career.greetinghr.com/o/236007)
  - 스트라드비젼 Data Platform & System Automation: "신입 또는 관련 개발 경력이 6년 이하이신 분" — [Greeting 234290](https://stradvision.career.greetinghr.com/o/234290)
- 경력 무관: 카카오모빌리티 백엔드(공간정보)의 경력 조건이 NOT_MATTER이고, 자격요건도 "하나 이상의 객체지향 언어", CS 기본기, "공간정보·지도·이동 데이터에 관심"뿐이다. — [Greeting 236791](https://kakaomobility.career.greetinghr.com/o/236791)
- 인턴 경로: 라이드플럭스 백엔드는 "채용연계형 인턴"으로도 모집했지만 지금은 마감으로 추정된다. — [inthiswork 389234](https://inthiswork.com/archives/389234)
- 42dot AD의 정규직 전환형 인턴은 석·박사 AI 엔지니어 대상이라 웹 직무와는 무관하다. — [42dot Ashby](https://jobs.ashbyhq.com/42dot/c4af7536-c24f-4754-9fe9-d92d237403f3)
- "이에 준하는 역량" 단서가 붙은 공고:
  - 모라이 플랫폼 백엔드: "5년 이상, 또는 이에 준하는 역량" — [원티드 400225](https://www.wanted.co.kr/wd/400225)
  - 유모스원 FE: "4년 이상 … 또는 이에 준하는 역량" — [원티드 395053](https://www.wanted.co.kr/wd/395053)
  - 유모스원 BE: "이에 준하는(언어 무관) 역량" — [원티드 395057](https://www.wanted.co.kr/wd/395057)
  - 42dot AI Agent: "3년 이상 또는 이에 준하는 연구/개발 역량" — [원티드 392728](https://www.wanted.co.kr/wd/392728)
  - 폴라리스쓰리디: "3년 이상 또는 그에 준하는 분" — [원티드 382969](https://www.wanted.co.kr/wd/382969)
  - 서울로보틱스: "Bachelor's degree … or equivalent work experience" — [Greenhouse](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008)
- 연수가 엄격한 공고:
  - 카카오 관제: "백엔드 시스템 개발 및 운영 경력이 7년 이상" — [원티드 366385](https://www.wanted.co.kr/wd/366385)
  - 42dot Senior ML Engineer (AI Data): 7년 이상 — [Ashby](https://jobs.ashbyhq.com/42dot/4e0a3e0c-ad0e-47e2-b937-cdc9633fd52b)
  - 42dot Data Engineer: 6년 이상(데이터 엔지니어링 5년 이상) — [Ashby](https://jobs.ashbyhq.com/42dot/70c5a672-9bd9-4195-a305-245b578a35dc)
  - SWM 로그분석: 10년 이상 — [원티드 396703](https://www.wanted.co.kr/wd/396703)
  - 42dot 시각화: 5년 이상 — [원티드 366276](https://www.wanted.co.kr/wd/366276)
- 계약직 진입로: 모라이의 웹·툴링 관련 공고 다수가 "1년 계약직"이다(플랫폼 백엔드, 디지털트윈 저작 도구, Application Engineer). — [원티드 400225](https://www.wanted.co.kr/wd/400225); [원티드 355071](https://www.wanted.co.kr/wd/355071); [원티드 396261](https://www.wanted.co.kr/wd/396261)
- 전문연구요원: 스트라드비젼 데이터 직무 두 건은 "전문연구요원(병역특례) 지원 가능 (신규 편입 가능)"이다. — [Greeting 236007](https://stradvision.career.greetinghr.com/o/236007)

### Inferences
- 경력이 짧거나 다른 분야에서 넘어오는 풀스택 개발자가 현실적으로 노려볼 수 있는 길은 세 가지다.
  1. 신입·저연차를 받는 데이터 플랫폼 백엔드: 스트라드비젼 포항(포항 근무 조건 있음), 카카오 공간정보
  2. 계약직 플랫폼·툴링 직무: 모라이 1년 계약직
  3. "이에 준하는 역량" 단서를 노리고 강한 도메인 포트폴리오로 연수를 보완하기
- 이미 일반 웹 경력 4–5년 이상이 있는 사람이라면, 자율주행 도메인은 대부분 '우대'라서 도메인 포트폴리오가 결정적인 차별점이 될 수 있다.

### Gaps
- "이에 준하는 역량"을 실제 서류 심사에서 어떻게 판단하는지(포트폴리오를 연수 대신 인정하는지)는 공고에서 알 수 없다.
- 직무 전환자 채용 사례나 합격 후기는 조사하지 않았다.

## 4. "웹 기반 주행 로그 리플레이·평가 대시보드"나 "시뮬레이션 평가 파이프라인" 같은 포트폴리오를 명시적으로 높이 사는 곳이 있는가?

### Takeaway
그런 포트폴리오를 **문구 그대로 요구하거나 우대한 공고는 찾지 못했다.** 그러나 여러 공고의 **주요업무가 그런 포트폴리오와 거의 1:1로 겹친다**.
- 42dot Senior Data Viz: LiDAR, 카메라, 라벨, 궤적 시각화, 모델 출력·평가 지표, Rerun/Foxglove/WebViz 커스터마이징
- 서울로보틱스: 실시간 차량·인지 스트림 렌더링, 3D 지도 편집기, 시나리오 편집기
- 모라이: 시뮬레이션 작업 스케줄링·모니터링 대시보드, 시나리오·데이터셋 버전 관리, 웹 맵·시나리오 에디터
- 42dot AI Agent: 주행 영상, 시뮬레이션 로그, 평가 지표 조회, closed-loop 평가 파이프라인

포트폴리오 제출 자체는 스트라드비젼(선택)과 카카오모빌리티(1차 면접이 이력서·포트폴리오 기반)에서 명시돼 있다.

### Cited Findings
- 42dot Senior Data Visualization Developer(마감) 업무 — [원티드 366276](https://www.wanted.co.kr/wd/366276)
  - 자율주행 데이터 시각화 풀스택 웹앱
  - LiDAR, 카메라, 인지 라벨(bounding box, 차선, 신호등), 궤적 시각화
  - 모델 출력과 평가 지표 시각화
  - Rerun, Foxglove, WebViz 검토와 커스터마이징
  - 대용량 데이터 렌더링 최적화
  - 우대사항: "Rosbag data formats", 실시간 스트리밍 — [spacecapital](https://jobs.spacecapital.com/companies/42dot-2/jobs/80391809-senior-data-visualization-developer-autonomous-driving)
- 서울로보틱스 Senior Full-Stack 업무 — [Greenhouse](https://job-boards.greenhouse.io/seoulrobotics/jobs/5442141008)
  - "3D map editor and live fleet view (WebGL / Babylon.js) and a node-based scenario editor"
  - "Render high-frequency real-time data (vehicle and perception streams over WebSocket) in the browser while keeping the UI responsive"
  - "Own features end to end, from the database schema and API through to the screen"
- 모라이 플랫폼 백엔드 업무 — [원티드 400225](https://www.wanted.co.kr/wd/400225)
  - "다중 서버 기반 시뮬레이션 작업의 스케줄링, 상태 모니터링, 장애 복구 및 운영 대시보드 개발"
  - 시나리오와 데이터셋의 "등록 및 버전 관리"
- 모라이 풀스택(마감) — [리멤버 287858](https://career.rememberapp.co.kr/job/posting/287858)
  - 업무: "웹 기반 자율주행 맵/시나리오 에디터 개발"
  - 우대: "웹 기반 2D/3D 그래픽 도구를 개발해 본 경험 (에디터 개발)"
- 42dot AI Agent Engineer (AD) — [원티드 392728](https://www.wanted.co.kr/wd/392728)
  - 업무: "주행 영상, simulation log와 평가 지표를 조회하는 도구", "주행 결과 평가, failure triage", "closed-loop evaluation pipeline에 통합"
  - 우대: "closed-loop simulation을 활용한 scene understanding과 failure analysis 경험"
- 모라이 FDE: 시뮬레이션 결과(API/Telemetry) 데이터를 Pandas로 처리하고, "headless simulation environments in CI/CD pipelines"를 다룬다. 시뮬레이션 평가 자동화 파이프라인과 직접 맞닿아 있다. — [원티드 400157](https://www.wanted.co.kr/wd/400157)
- 스트라드비젼 Sr. Simulation/Evaluation: "Large-Scale Learning and Evaluation Pipeline Construction", SIL/HIL/VIL 플랫폼. 경력 7년 이상의 알고리즘 직무다. — [Greeting 166196](https://stradvision.career.greetinghr.com/o/166196)
- 모라이 플랫폼 기획자(마감): "시뮬레이션 설정, 실행, 결과 분석을 위한 애플리케이션 설계", "시뮬레이션 결과 데이터를 분석하여 시각화 기획". 시뮬레이션 결과 분석 UI가 제품 기능이라는 근거다. — [원티드 368375](https://www.wanted.co.kr/wd/368375)
- 포트폴리오 제출 명시:
  - 스트라드비젼 "선택 : 포트폴리오 또는 논문" — [Greeting 236007](https://stradvision.career.greetinghr.com/o/236007)
  - 카카오모빌리티 "1차 인터뷰는 이력서 및 포트폴리오 기반으로 함께 일하는 동료들이 참석하여 진행" — [Greeting 236791](https://kakaomobility.career.greetinghr.com/o/236791); [Greeting 230974](https://kakaomobility.career.greetinghr.com/o/230974)
  - 42dot Senior Atria Product Planner(기획 직무) "서류 전형 (포트폴리오 필수)" — [Ashby](https://jobs.ashbyhq.com/42dot/d4aa2060-bb6c-4ce0-bedb-91b11fd286ce)
- 관제·차량 데이터 대시보드:
  - 유모스원 FE: "차량 운행 데이터 대시보드 및 통계 차트 시각화 개발", "지도 기반 차량 관제 UI" — [원티드 395053](https://www.wanted.co.kr/wd/395053)
  - 모라이 Application Engineer 우대: "시계열 데이터 저장·시각화 경험" — [원티드 396261](https://www.wanted.co.kr/wd/396261)

### Inferences
- "웹 기반 주행 로그 리플레이·평가 대시보드"는 42dot 시각화 직무와 서울로보틱스 풀스택 직무의 업무 설명을 사실상 그대로 구현해 보는 포트폴리오다. 포트폴리오의 무게를 더하려면 아래를 넣는 것이 좋다.
  - rosbag/MCAP 같은 실제 형식 다루기
  - LiDAR 포인트클라우드와 3D bbox·궤적 렌더링(Three.js/Babylon.js)
  - WebSocket 스트리밍과 재연결·backpressure 처리
  - 평가 지표 오버레이
  - Foxglove/Rerun과의 비교나 확장
- "시뮬레이션 평가 파이프라인"은 다음 공고와 맞닿아 있다.
  - 모라이: 시뮬레이션 작업 스케줄링, 시나리오·데이터셋 버전 관리, 운영 대시보드, headless 시뮬레이션 CI
  - 42dot: closed-loop 평가, failure triage
  
  CARLA나 MORAI SIM을 headless로 돌리고, 시나리오 실행 → 지표 계산 → 웹 대시보드까지 이어지는 흐름을 보여주면 두 회사의 업무 설명과 겹친다. 이는 공고 문구에서 끌어낸 추론이며, 포트폴리오를 명시적으로 우대한다는 근거는 아니다.
- 시나리오 편집기(노드 기반, React Flow)와 3D 지도 편집기도 서울로보틱스와 모라이에서 반복해서 나오는 업무라서 포트폴리오 차별점이 될 수 있다.

### Gaps
- 어떤 공고도 "주행 로그 리플레이 대시보드"나 "시뮬레이션 평가 파이프라인"을 포트폴리오 예시로 직접 들지 않았다. 채용 담당자가 실제로 이를 어떻게 평가하는지는 공고만으로 알 수 없다.
- CARLA, MORAI, Isaac 같은 시뮬레이터 이름을 웹·플랫폼 직무 우대사항에 넣은 공고는 찾지 못했다. Isaac Sim은 모라이 디지털트윈(Python) 우대에만 나온다. — [원티드 355071](https://www.wanted.co.kr/wd/355071)
