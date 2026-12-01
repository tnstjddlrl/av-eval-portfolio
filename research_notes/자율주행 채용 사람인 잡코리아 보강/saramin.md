# 사람인(saramin.co.kr) 자율주행·ADAS·모빌리티 로봇 SW 채용 공고 보강 조사 (기준일 2026-12-01)

> 표기 규칙
> - URL은 모두 사람인 공고 원문 `https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=번호`이다. 아래에서는 [사람인 번호](URL)로 줄여 쓴다.
> - "목록" 값(경력·학력·고용형태·마감)은 사람인 검색 목록과 공고 메타데이터에 적힌 값이다. "본문" 값은 상세 본문(view-detail)에 적힌 문구다. 둘이 다르면 따로 적었다.
> - 등록일과 수정일은 사람인 검색 목록에 표시된 날짜다. 접수기간은 본문에 적혀 있을 때만 옮겼다.
> - [신규]는 이전 조사(`국내 자율주행 채용과 포트폴리오 적합성/` 아래 tooling_platform_roles.md, planning_control_roles.md, e2e_learning_roles.md)에 없던 공고다. [중복]은 같은 공고가 이전 조사에 다른 출처로 이미 실린 경우다. [상태 갱신]은 이전 조사에서 마감으로 적었지만 사람인에서는 열려 있는 경우다.
> - 모든 공고는 2026-12-01 기준으로 사람인 검색 결과에 노출된 공고다. 사람인 검색은 기본적으로 접수 중인 공고만 보여주므로 이미 마감된 2026년 공고는 이번 표본에 거의 없다.

## 1. 이전 조사에 없던 사람인 공고는 무엇인가 (역할군별 목록)

### Takeaway
사람인에서 열려 있는 관련 공고를 약 60건 확인했다. 이전 조사와 겹치는 것은 6건(모라이 4, 폴라리스쓰리디 1, 뷰런 Planning 1)이고, 이전 조사에서 '마감'으로 적혔지만 사람인에서는 열려 있는 '상태 갱신'이 2건(뷰런 E2E, 에이스웍스 AI·알고리즘)이다. 나머지 50건 안팎은 신규다. 웹·풀스택 관점에서 가장 직접 맞는 신규 공고는 긴트 'SW 플랫폼·데이터 파이프라인 엔지니어'(Next.js·대시보드·MLOps), 인티그리트 '관제 플랫폼 프론트엔드/백엔드', 랩투마켓 '로봇 웹 관제 플랫폼(Node.js/TypeScript)', 유진로봇·시스콘로보틱스 'ACS 백엔드', 네이버랩스 'Robot SW Engineer (Platform & Operations)'다. 다만 대부분은 차량 자율주행 회사가 아니라 AMR·물류로봇·농업로봇 회사 공고다. 경로계획·제어와 E2E 쪽 신규 공고도 로봇(지게차·AMR·휴머노이드) 회사가 다수였다. 차량 자율주행에서는 뷰런 Control, 에이투지 차량제어·원격주행, CSL로보틱스, 소네트, 에이스웍스 정도가 확인됐다.

### Cited Findings

#### 0. 접근 방법과 표본 (어떤 방식이 됐고 어떤 방식이 안 됐는가)
- PC 검색 페이지 `https://www.saramin.co.kr/zf_user/search/recruit?searchword=…&recruitPageCount=100`는 일반 브라우저 UA로 curl을 보내면 HTTP 200과 서버 렌더링 HTML을 돌려줬다. 자바스크립트 실행이나 로그인은 필요 없었다. 검색어 38개로 공고를 수집했고(검색어당 최대 100건), 중복을 빼면 1,089건이다. — [사람인 검색 '자율주행'](https://www.saramin.co.kr/zf_user/search/recruit?searchword=%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89)
- 공고 상세 페이지(`/zf_user/jobs/relay/view?rec_idx=`)는 본문을 iframe으로 불러온다. 본문은 `/zf_user/jobs/relay/view-detail?rec_idx=…&rec_seq=0`에서 텍스트로 받을 수 있었다. 경력·학력·마감일은 view 페이지의 `meta description`에 들어 있다. — 예: [사람인 55699133](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55699133)
- 본문이 이미지 한 장뿐인 공고가 상당수였다(레인보우로보틱스 자율주행SW, 뷰런 Planning 전문연, 에이알247, 모빌에이트, HL로보틱스, 아우토크립트, 펀진, 스피드플로어, 필드로, 대연씨앤아이 등). 이 중 에이알247·뷰런·모빌에이트·HL로보틱스는 이미지를 내려받아 직접 읽었다. 나머지는 상세 요건을 확인하지 못했다(Gaps 참조).
- 모바일 페이지(m.saramin.co.kr)와 검색엔진 `site:` 우회는 PC 페이지가 막히지 않아 시도하지 않았다.
- 사람인에는 점핏 공고가 그대로 실린다. 상세 본문에 "이 포지션의 AI 예상 면접 질문이 궁금하다면 점핏에서 확인해보세요!"라는 문구가 붙은 공고가 그렇다(뷰런·폴라리스쓰리디·베스텔라랩·리보틱스·에이스웍스·인아텍앤코포·시스콘). 네이버랩스·현대모비스 공고에는 "사람인에서 수집한 공고입니다 … 정확한 상세요강은 반드시 채용 홈페이지에서 직접 확인"이라는 문구가 있다. 즉 사람인이 외부 공고를 긁어다 실은 것이다. — [사람인 55605522](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55605522); [사람인 55677820](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55677820)

#### A. (a) 웹·풀스택·백엔드·데이터 플랫폼·시뮬레이션 플랫폼·관제·시각화·MLOps

**A1. 긴트(GINT, 농업 자율주행) — [경력] SW 플랫폼·데이터 파이프라인 엔지니어 [신규]**
- 목록: 경력 3~9년, 대졸↑, 정규직, 성남 분당. 등록일 2026-11-09, 마감 2026-12-09. 본문: "관련 경력 5~7년 차이신 분 (석사 학위 보유 시 경력 2년을 인정해요)". — [사람인 55522828](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55522828)
- 소속팀: 자율지능 개발팀(AID). "농업용 자율주행 로보틱스를 … Physical AI 기반으로 진화"시키는 팀이며 "Real2Sim2Real", "자율 방제와 수확 로봇 등을 실제 양산·현장 배포"한다고 소개한다. — 같은 공고
- 주요업무 인용: "Edge 기체에서 클라우드로 이어지는 데이터 수집 파이프라인", "데이터셋 버저닝", "학습·실험 인프라(MLOps): 오케스트레이션, 실험 추적, 모델 레지스트리", "검증된 모델을 OTA·롤백·카나리로 안전하게 배포 … 현장 실패 케이스를 재학습으로 잇는 closed-loop를 자동화", "인증·인가부터 … 내부 API/SDK까지 백엔드", "기체 상태·모델 성능·검증 시나리오·배포 현황을 다루는 Robotics·시뮬레이션 웹 UI와 운영 대시보드 … 실시간 데이터 스트림·시계열 차트를 시각화". — 같은 공고
- 스택: "Python, PostgreSQL, MinIO, MLOps … CI/CD, OTA", 프론트엔드 "Next.js 14+ (App Router), TanStack Query, Zustand, Plotly/Recharts". — 같은 공고
- 필수: "웹 백엔드 API 설계·개발 경험과 프론트엔드 개발 역량을 함께 갖추신 분 (풀스택 지향)", "백엔드·데이터 엔지니어링 또는 MLOps 실무 경험", "데이터 파이프라인·스토리지 설계 경험", "클라우드 인프라 및 CI/CD 운영 역량". 우대: "ML 학습 인프라 구축·운영 및 모델 배포(OTA)", "로보틱스·IoT 등 Edge-Cloud 데이터 수집", "데이터 시각화(Plotly, Recharts) 및 실시간 대시보드", "디지털 트윈·시뮬레이션 플랫폼 또는 운영관제 시스템 개발 경험". 자율주행 도메인 경험은 필수 요건에 없다. — 같은 공고
- 전형: 본문에 단계명은 이미지로만 있고 텍스트로는 "상황에 따라 전형이 추가 또는 생략"이라고만 적혀 있다. — 같은 공고

**A2. 인티그리트 — [AI 클라우드 SW] 백엔드/프론트엔드/앱 개발자 채용 [신규]**
- 목록: 경력(연수 표기 없음), 학력무관, 정규직. 등록일 2026-11-15, 마감 2026-12-15. 회사 소개는 "온디바이스 AI와 로보틱스 플랫폼"이다. 차량 자율주행 회사는 아니다. — [사람인 55576626](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55576626)
- 백엔드: "로봇 원격 모니터링 및 관제 시스템 백엔드 개발", "로봇 원격 제어 및 미션 수행 기능", "로봇 경로 설계 분석", "로봇의 센서 데이터를 이용한 디지털 트윈 구현", "로봇 WebRTC 영상 데이터 처리". 필수: "SpringBoot 개발 경력 5년 이상", "AWS 환경에서의 서버 시스템 개발 경험", RDBMS. 우대: Node.js, Python, WebRTC, Kafka, Elastic/Kibana, Jenkins, SaaS. — 같은 공고
- 프론트엔드/앱: "로봇 원격 모니터링 및 관제 시스템 프론트엔드 웹 개발", "시각화 기술 개발", "대규모, 대용량 데이터 처리". 필수: "React 개발경력 2년 이상", "Mobile /PC Web 개발 경력 3년 이상", "Node.js등 Server framework에 대한 이해", "WebSocket 혹은 gRPC등 사용 경험자". 우대: "Full-stack 개발자", Python. — 같은 공고
- 전형: 본문에 "채용시 마감" 외 단계 기재 없음. — 같은 공고

**A3. 랩투마켓 — [전문연구요원] 로봇 웹 관제 플랫폼 개발자 모집(nodejs) [신규]**
- 목록: 신입·경력, 석사↑, 정규직, 고양 덕양(DMC). 등록일 2026-11-29, 마감 2026-12-29. 본문 제목은 "자율 주행 로봇 관제 솔루션 개발자 모집 (nodejs)", 모집분야는 "물류 자동화 솔루션 개발"이다. — [사람인 55699133](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55699133)
- 업무: "Back-end or Full-stack Typescript 개발", "WCS, ACS, RMS 개발", "장비 인터페이스 개발 (TCP/IP, PLC, MQTT, SECS/GEM)", "화면 개발 및 공통 컴포넌트 개발". 스택: "typescript, node.js, React", "redis, sequelize, nestjs, postgresQL", "Python, ROS2, Yolo". — 같은 공고
- 자격: "학력: 전문대 / 학사 / 전문연은 석사 이상 (졸업 예정자도 지원 가능)", "신입 / 경력 6년 이하", "Node.js 기반 개발 경험이 있으신 분", "ES6/Typescript에 진지하게 관심". 우대: "ACS, RMS, OCS 등 자율 주행 로봇 어플리케이션 개발 경험". 목록의 '석사↑'는 전문연 기준으로 보이고, 본문은 일반 지원자의 전문대·학사를 허용한다. 두 표기가 서로 다르다. — 같은 공고
- 전형: "서류전형 → 인적성 검사 → 전화면접 → 기술면접 → 임원면접 → 최종합격". 전문연은 "석사/박사 졸업 논문 필수"다. — 같은 공고

**A4. 유진로봇 — 자율주행솔루션사업부 ACS 개발자 [신규]**
- 목록: 경력 3년↑, 대졸↑, 정규직, 인천 송도. 등록일 2026-11-24, 마감 2026-12-24. — [사람인 55654156](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55654156)
- 업무: "물류로봇을 활용한 자동화(ACS) SW 개발업무", "MES, WMS, MCS, WCS, PLC 등 다양한 장치와 인터페이스", "물류로봇 현장설치 및 안정화". 필수: "관련 분야 3년 이상 경력자". 우대: "C#, ASP.Net 기반 백엔드", "node.js 기반 백엔드", "vue.js 기반 프론트엔드", "풀스택 개발 경험자", "Websocket, RESTful, Modbus, SECS/GEM", "RDB(MySql, postgreSQL)와 ORM". — 같은 공고
- 전형: 서류전형 → 1차면접 → 2차면접 → 최종합격, "블라인드 채용". — 같은 공고

**A5. 시스콘로보틱스 — 자율주행로봇 제어소프트웨어 개발 채용 [신규]**
- 목록: 경력 3~20년, 대졸↑, 정규직, 성남 금토. 수정일 2026-11-25, 마감 2026-12-27. — [사람인 55666193](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55666193)
- 업무: "JAVA, Spring Web MVC, Spring Framework 기반 ACS(AMR Control System) 백엔드 개발". 필수: "3년 이상 소프트웨어 개발 경력", "Java, MySQL", "mqtt, kafka 사용 및 연결 개발 경험", "외부 서비스 연동 개발 경험자 (MES, WMS, PLC)". 우대: WebSocket, DB, TCP/IP, 영어회화. — 같은 공고
- 전형: "서류전형 → 1차 면접(실무진) → 2차 면접(임원) → 인적성 검사 → 최종합격". 선택 자료로 "공개 가능한 코드, 설계·기술 문서, 논문 또는 포트폴리오"를 받는다. — 같은 공고

**A6. 인아텍앤코포 — 스마트팩토리 로봇관제 S/W 개발자 [신규]**
- 목록: 경력 1~5년, 대졸↑, 정규직, 인천 남동. 수정일 2026-11-02, 마감 2026-12-01(조사 당일). — [사람인 55415177](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55415177)
- 업무: "로봇과 상위 제어 시스템(FMS/ACS) 간 통신 프로토콜 개발", "VDA5050 기반 MQTT 통신 어댑터", "REST API 또는 gRPC를 통한 외부 시스템 연동", "시뮬레이션 환경 구축 및 테스트 자동화", "필드 테스트". 필수: "Python, Java, C#, javascript 중 하나 이상의 프로그래밍 숙련자", "MQTT, WebSocket, REST, gRPC 중 하나 이상의 경험", "상태관리, 작업 스케줄링 알고리즘에 대한 기본적인 이해", "API 서버 개발 경험". 우대: VDA5050, Modbus/OPC UA, ROS API/SDK, Spring Boot 또는 ASP.NET Core, CI/CD, 석·박사. — 같은 공고

**A7. 나비프라 — 로봇 관제 플랫폼 개발자 [신규]** (이전 조사에는 같은 회사의 'MotionControl & PathPlanning' 공고만 있었다. 출처는 리멤버.)
- 목록: 경력무관, 초대졸↑, 정규직, 수원 영통. 등록일 2026-11-12, 접수 "2026-11-12 15시 ~ 상시". — [사람인 55557267](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55557267)
- 업무: "NaviBrain ACS 코어 엔진 설계 및 개발 — Job/Task 오케스트레이션, 경로/스케줄링, Zone·Traffic 관리", "VDA5050 프로토콜 기반 이기종 로봇 플릿 연동 (MQTT …)", "다중 로봇 충돌 회피(V2V) 및 경로 계획(MAPF)". — 같은 공고
- 자격: "경력 무관 (신입 지원 가능)", "C++ 기반 실무 개발 경험", "멀티스레드/동시성 프로그래밍 경험", "그래프 탐색·최단 경로 등 경로 계획 알고리즘의 기초에 대한 이해", "실시간·고동시성 시스템의 성능 문제를 측정하고 개선해 본 경험". 우대: ACS/FMS, MAPF, VDA5050/OPC UA/MQTT, ROS/Boost/Poco, 수백 대 동시 처리 부하 테스트, Redis/SQLite/시계열 DB. 이 자리는 웹 UI가 아니라 C++ 서버 코어다. — 같은 공고
- 전형: 서류전형 → 1차면접 → 2차면접 → 최종합격. 제출 서류는 "자유양식 이력서". — 같은 공고

**A8. 리보틱스(자율주행 지게차) — FMS System Engineer(경력) [신규]**
- 목록: 경력 3~20년, 대졸↑, 정규직, 시흥(서울대 시흥캠퍼스) 또는 서울. 수정일 2026-11-05, 마감 2026-12-04. — [사람인 55470178](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55470178)
- 업무: 작업 할당·배차 최적화, 스케줄링, 충전·대기 위치 전략, "VDA5050, MQTT, OPC UA … 서버 측 인터페이스", 시뮬레이션 기반 검증. — 같은 공고
- 자격: 다음 중 하나 이상에서 3년 이상이면 된다. "로봇 FMS(AMR/AGV 등) 개발 경험", "**모빌리티 배차(차량 공유, 택시 호출 등), 배달·물류 배차 등 실시간 자원 할당 시스템 개발 경험**", "생산·물류 스케줄링 등 대규모 최적화 시스템 개발 경험". 그 밖에 "C++(필수), Python(경험)", VRP·스케줄링 등 조합 최적화 이해. 우대: OR-Tools/Gurobi/CPLEX, ML 기반 ETA 예측, 대규모 실시간 시스템. — 같은 공고
- 전형: "서류전형 > 코딩테스트(개발직군) > 1차 인터뷰 > 2차 인터뷰 > 레퍼런스 체크(필요시) > 처우 협의". 포트폴리오는 선택이며 "프로젝트/Github 등 포함 시 우대". — 같은 공고

**A9. 네이버랩스 — Robot Software Engineer (Platform & Operations) [신규; 사람인 수집 공고]**
- 목록: 경력무관, 학력무관, 정규직, 성남(1784). 수정일 2026-11-30. 본문 접수기간은 "2026년 11월 24일 ~ 2026년 12월 01일 23시 59분, 채용 시 마감"이며 조사 당일에 마감한다. — [사람인 55677820](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55677820)
- 업무: "로봇 상태, 센서 데이터, 주행 기록의 수집/재생 파이프라인 및 **웹 기반 관제/모니터링 도구 개발**", "로봇 원격제어 시스템 개발(실시간 영상/제어 전송 …)", "Docker 기반 패키징, 원격 배포/업데이트 및 CI/CD", "주행 시뮬레이터와 로봇 SW 스택 연동 및 통합 테스트 자동화", "외부 관제 플랫폼 및 AI 서비스와의 API 연동". — 같은 공고
- 자격: "경력 구분 : 무관 (신입 및 경력 - 연내 입사 가능자 선호)", "Linux 시스템 … 이해 및 운영 능력", "Python 기반 소프트웨어 개발 능력", "Docker 기반 서비스 구성 및 배포 능력", "ROS 2 또는 이에 준하는 분산 메시징 시스템에 대한 지식", "로그와 측정 데이터를 근거로 문제의 원인을 좁혀 가는 분석 능력". — 같은 공고
- 전형: "서류 전형 → 전화면접 (Culture Fit 진단 포함) → 1차면접(사전 코딩테스트) → 2차면접 → 처우협의/채용검진". 접수는 홈페이지에서 받는다. — 같은 공고

**A10. 베스텔라랩(자율주행차·실내 내비게이션) — 백엔드·인프라 풀스택 엔지니어 [신규]**
- 목록: 경력 2~10년, 초대졸↑, 정규직, 안양. 수정일 2026-11-30, 마감 2026-12-29. — [사람인 55693668](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55693668)
- 실제 업무는 서버·네트워크 운영에 가깝다: "리눅스 기반 서버 및 네트워크 구축 및 유지 관리", "가상화 시스템(Proxmox 등)", "로그 기반 장애 원인 분석 자동화". 필수: "Springboot를 이용한 서비스 개발 경험", Rest API, SQL/NoSQL, Git, 네트워크 기본, "차량 운전 가능(현장 대응시 필요)". 우대: React/Angular/Vue, AWS, Prometheus/Grafana. — 같은 공고
- 전형: "서류전형 → 실무면접 → 임원면접 → 최종검토 → 최종합격". 제출 서류는 "이력서, 자기소개서, 포트폴리오"로 포트폴리오가 필수 목록에 들어 있다. — 같은 공고

**A11. 로브로스(휴머노이드) — Robotics Data Solution Engineer [신규]**
- 목록: 신입·경력, 대졸↑, 정규직, 성동. 수정일 2026-11-02, 마감 2026-12-01(메타데이터 기준). — [사람인 55434315](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55434315)
- 업무: "Physical AI 및 VLA 모델 학습에 최적화된 로봇 학습 데이터"를 다루는 "Robot Data Platform", "데이터셋 관리 시스템(Dataset Management System)과 데이터 파이프라인". 필수: "Python 기반 시스템 및 서비스 백엔드 개발 역량", "RDB 기반 메타데이터 모델링 및 이력 관리", "NAS 등 On-premise 스토리지 환경에서 HDF5 기반 대용량 파일 저장 구조 설계 경험", "Docker 및 Observability". 우대: ETL·Backfill·Retry, Data Validation, Dataset Versioning·Search, ROS, "LeRobot 포맷", OpenCV/FFmpeg. — 같은 공고

**A12. 로보티즈 — physical AI 학습 파이프라인 엔지니어 [신규]** (본문 제목은 "Physical AI 로봇시스템·현장통합 엔지니어 모집 (경력)")
- 목록: 경력무관, 대졸↑, 정규직·전문연구요원, 마곡. 수정일 2026-11-18, 마감 2027-01-17. — [사람인 55609731](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55609731)
- 업무: 로봇 데이터 수집 도구, 관측·행동 동기화와 품질 검증, 데이터 분할·버전 관리, 학습 실행·체크포인트·실험 기록 연결, 오프라인·실로봇 회귀 평가 자동화, "추론 패키징·배포·버전 추적·이전 버전 복귀". — 같은 공고
- 자격: "Python과 Linux 기반으로 데이터 처리 및 딥러닝 모델의 학습·평가 파이프라인을 직접 구현하고 운영한 경험", "실제 로봇 또는 다중 센서 시스템에서 데이터를 수집·동기화·검증", "모델을 실제 장비나 운영 시스템에 배포·연동". 우대: VLA·모방학습·강화학습, ROS 2·rosbag2, 실험 추적·모델 레지스트리. 제출 서류는 "이력서, 포트폴리오"이고, 전형은 서류 → 1차면접 → 2차면접이다. — 같은 공고

**A13. 이노시뮬레이션 — Physical AI 시뮬레이션 플랫폼 SW개발 엔지니어 [신규]**
- 목록: 경력 2~5년, 대졸↑, 정규직(시용 6개월), 서울 마곡. 수정일 2026-11-12, 마감 2026-12-09(본문은 "채용시까지"). — [사람인 55520742](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55520742)
- 업무: INNO ALPS 플랫폼("로봇·자율주행차·드론·국방·무인체계 등 Physical AI를 가상환경에서 학습하고 검증"), "GPU 자원 풀에서 시뮬레이션 환경을 실행하고 **웹 브라우저로 실시간 스트리밍**", 3D 자산·디지털트윈 "환경 카탈로그·등록 파이프라인", "강화학습·합성데이터 서비스 개발". — 같은 공고
- 자격: "DevOps와 MLOps의 개념을 정확히 이해하고 실제 개발에 적용해 본 분", "Python, C++, C# 중 하나 이상을 능숙하게 … 하드웨어와 연동되는 시뮬레이션 시스템을 직접 구축해 본 분", 로봇·산업 자동화 개발·검증 흐름 이해(ROS 2, Isaac Sim·Lab, URDF, SIL·HIL, sim-to-real), "AI 코딩 에이전트를 개발·디버깅에 활용". 우대: Omniverse·Isaac·OpenUSD·PhysX, "클라우드 기반 서비스를 제공하는 기능이나 제품을 개발해 본 분", CAE 도구, RL·합성데이터. — 같은 공고

**A14. 모라이 — 물리기반 센서 시뮬레이션 Integration Engineer (1년 계약직) [신규]**
- 목록: '경력', 학력무관, 계약 1년, 강남. 본문 하단은 "경력무관". 접수 "2026-11-18 21시 ~ 2026-12-18 24시". — [사람인 55611952](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55611952)
- 업무: "Unreal Engine 5 기반 자율주행 3D 시뮬레이션과 물리기반 센서 시뮬레이션 간의 연동 시스템 개발". 필수: 열화상·RADAR·LiDAR 동작 원리 이해, "TCP, UDP 등을 활용한 이종 시뮬레이션 간 연계". 우대: "국방 무인무기체계", "Ansys AVxcelerate Sensors". 전형: 서류 → 1차(실무) → 2차(임원) → 처우협의·레퍼런스 체크. — 같은 공고

**A15. 모라이 교차 게시 4건 [중복]** (이전 조사에서 원티드로 확인한 공고와 같은 공고다)
- 디지털트윈·시뮬레이션 플랫폼 백엔드 개발자(1년 계약직): 5년↑, 접수 2026-11-25 ~ 2027-01-24. 필수는 "Node.js/JavaScript/TypeScript와 React, Vue 등 웹 프레임워크를 활용한 관리 화면 개발", REST·인증·권한, RDB. 우대는 "자율주행 또는 차량 도메인 지식", "SSO, OAuth2/OIDC, RBAC". — [사람인 55670116](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55670116)
- 디지털트윈 저작 도구 개발자(Omniverse/1년 계약직): 2~5년, 접수 2026-11-03 ~ 2026-12-03. — [사람인 55472511](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55472511)
- Application Engineer(건양대 글로컬캠퍼스 상주/1년 계약직): 3~5년, 접수 2026-10-30 ~ 2026-12-29. 사람인 본문에 사업명이 나온다. "국방 무인체계 디지털트윈 통합실증 플랫폼 구축 사업 … 실제 UGV, 드론, 사족보행 로봇 등의 실증 데이터를 수집·표출·리플레이". 필수는 "모니터링/관제 시스템 구축 프로젝트 수행 경험", "고객 대응을 포함한 프로젝트 관리(PM/PL) 경험"이다. 공공·국방 실증사업 상주 자리다. — [사람인 55440652](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55440652)
- Forward Deployed Simulation Software Engineer: 3년↑, 대졸↑, 정규직, 마감 2026-12-25. 사람인판은 이미지라 본문을 확인하지 못했다. — [사람인 55669265](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55669265)

**A16. 폴라리스쓰리디(서빙로봇) — 자율주행로봇 관제시스템 백엔드(서울) [중복]**
- 이전 조사의 원티드 382969와 같은 공고다. 사람인판(점핏 연동)에서 추가로 확인한 사항: 마감 2026-12-06, 제출서류 "필수 : 이력서 … 자기소개서 / 선택 : 포트폴리오", "시용 기간 중에는 … 포항 본사에서 근무하며(약 3개월)". 필수 요건에 "MQTT 기반 메시지 브로커 연동 경험 (Mosquitto 등)"이 있다. — [사람인 55502894](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55502894)

**A17. 니어스랩(드론·방산) — 소프트웨어 엔지니어 (GCS) [신규, 드론]**
- 목록: 경력 5년↑, 고졸↑, 정규직, 송파. 수정일 2026-11-17, 마감 2026-12-16. 업무: "C++20 + Qt6/QML 기반 신규 GCS", "실시간 드론 Telemetry 데이터 처리 및 시각화", "Mission Planning / Waypoint / Geofence", "MAVLink", "향후 GCS 플랫폼 확장(Web UI / Cross-platform / Multi-Client)을 고려한 구조 설계". 필수: "C++ 개발 경력 5 년 이상", Qt/QML, Linux. 전형: 방산협력업체라 "서류전형 합격자에 한해 … 신원조회". — [사람인 55599981](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55599981)

#### B. (b) 경로계획·판단·제어

**B1. 뷰런테크놀로지 — 자율주행 Control 엔지니어(모빌리티) [신규]**
- 목록: 경력 1~10년, 고졸↑, 정규직, 서초. 수정일 2026-11-18, 마감 2026-12-17. — [사람인 55605486](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55605486)
- 업무: "종방향(속도·가감속) 및 횡방향(조향) 제어", "MPC, LQR, Pure Pursuit/Stanley 등 … 실차 튜닝", "Model Identification", "차량 인터페이스(CAN) … 제어 안전 로직(Fail-safe)", "SIL/HIL 및 실차". 필수: "석사 이상 학위 또는 그에 상응하는 실무 경험", "제어 이론 … 실제 구현 경험", "차량 또는 로봇 플랫폼의 제어 알고리즘을 개발하고 실제 하드웨어에서 검증한 경험", C/C++. 목록의 '고졸↑'과 본문의 '석사 이상 또는 상응 경험'이 서로 다르다. — 같은 공고

**B2. 뷰런테크놀로지 — 자율주행 Planning 엔지니어(모빌리티) [중복] / Planning Engineer(Mobility)(전문연구요원 가능) [신규 별도 공고]**
- 55605522: 이전 조사의 점핏판과 같은 공고다. 사람인 목록 값은 경력 1~10년·고졸↑, 마감 2026-12-17이다. 본문 필수는 "석사 이상 학위 또는 그에 상응하는 실무 경험", "자율주행 또는 로봇 플랫폼의 Planning … 알고리즘 개발 경험", C/C++이다. 우대는 "Autoware, Apollo 등 오픈소스 자율주행 스택의 Planning 모듈을 분석·개조한 경험", "자율주행 관련 챌린지에 참여한 경험"이다. — [사람인 55605522](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55605522)
- 55479956: 목록 값은 **신입·경력**, 대졸↑, 채용시 마감, 등록일 2026-11-04다. 이미지 본문을 읽어 보니 업무·자격·우대 문구가 위 공고와 같았다(석사 이상 또는 상응 실무 경험, Planning 개발 경험, C/C++). 근무형태는 "정규직 (수습기간 3개월, 급여 100% 지급)"이다. — [사람인 55479956](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55479956)

**B3. 에이스웍스코리아 — 자율주행 SW 엔지니어 (AI, 알고리즘) [상태 갱신]**
- 이전 조사는 이 공고를 "마감: 2026-11-14"로 적었다. 사람인에서는 수정일 2026-11-16, 마감 2026-12-15로 열려 있다. 목록: 경력 2~15년, 초대졸↑, 정규직·전문연구요원, 강남. — [사람인 55585124](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55585124)
- Perception/Planning/Control 통합 채용이다("최종 합격 시 … 한 가지 전문 영역"). Planning 업무: "상용 및 특수 목적 서비스를 위한 주행 경로 생성", "시뮬레이션 환경에서 알고리즘 검증". Control 업무: "차량 동역학 기반 제어 알고리즘", "자동 튜닝 기술". 필수: "경력 2년 이상 (석사 신입 가능)", "C++ 및 Python 사용이 능숙", Linux/Git, CV/DL 또는 "차량 동역학, 선형대수, 최적화 이론, 현대제어 이론" 중 하나. 우대: ROS, PyTorch, 자율주행 스택. — 같은 공고

**B4. 오토노머스에이투지 — [정규직] 차량제어개발 팀원 / 원격주행시스템개발팀 [신규 2건]**
- 차량제어개발: 경력 3년↑, 대졸↑, 정규직, 안양 평촌. 접수 "2026-10-13 10시 ~ 채용시". 업무 "자체개발 차량 VCU SW개발", "차량구동, 제동, 조향 등 샤시 제어", "TMS, OBC/LDC", "고장 검출 및 강제 구동". 필수 "C언어 가능자". 우대 "CAN, UDS". 전형 서류 → 1차면접 → 최종합격. — [사람인 55270826](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55270826)
- 원격주행시스템개발팀(2명): 목록 경력무관, 대졸↑, 정규직, 평촌. 접수 "2026-10-28 10시 ~ 채용시". 업무 "차량 제어 기능 및 fail-safe기능 개발", "Linux 환경 C/C++ 기반 응용 프로그램", "CAN / Ethernet", "UDP/TCP기반 네트워크 통신", "제어기 세팅, 현장 이슈 대응". 자격 "경력 무관 (신입 지원 가능)", "자동차 운전 면허", "C/C++ 개발 역량". 우대 "자율주행 및 차량 관련 경진대회 참가 경험자". 전형 서류 → 1차면접 → 최종합격. — [사람인 55414218](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55414218)
- 두 공고 모두 회사 소개에 "2026년 프리IPO 405억 유치 (누적 1225억)"라고 적혀 있다. — [사람인 55270826](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55270826)

**B5. CSL로보틱스 — 자율주행 차량 SW 개발자 채용(경력) [신규]**
- 목록: 경력 1년↑, 대졸↑, 정규직, 안양. 접수 "2026-10-30 09시 ~ 상시". — [사람인 55435813](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55435813)
- 업무: 신호등·차선 인식(V2I SPaT 교차 검증), "Planning 모듈이 생성한 궤적 … 을 추종하는 제어기", "Pure Pursuit, Stanley", "CAN 통신 기반", "시뮬레이션 기반 제어 파라미터 튜닝", "실차 저속 시험". 필수: "자율주행 차량 또는 AMR/AGV/자율주행 로봇 관련 개발 경력 1년 이상", C++/Python, "자율주행 차량 S/W 개발 경험", 센서 데이터 처리, 운전면허. 우대: "Autoware, Apollo", "**CARLA 기반 시뮬레이션 환경 구축 경험**", "Multi-robot/Vehicle Coordination". — 같은 공고

**B6. 리보틱스(자율주행 지게차) — Robot Planning & Control Engineer(경력) [신규]**
- 목록: 경력 3~20년, 대졸↑, 정규직, 시흥 또는 서울. 마감 2026-12-06. 필수: "경로계획 또는 제어(피드백·최적화) 알고리즘 개발 관련 실무 경험 3년 이상", "C++(능숙), Linux/실시간 환경", 기구학·동역학·최적화. 우대: MPC, 모션 플래닝, AMR/AGV, ROS, 석사. 전형: "서류전형 > 코딩테스트(개발직군) > 1차 인터뷰 > 2차 인터뷰". 포트폴리오는 선택이며 "프로젝트/Github 등 포함 시 우대". — [사람인 55470219](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55470219)

**B7. 에이알247(실외 자율 지게차·중량 AMR·배송로봇) — Robotics Motion Control & Behavior Planning Engineer [신규, 이미지 공고]**
- 목록: 경력 3년↑, 대졸↑, 정규직, 분당. 등록일 2026-11-27, 상시채용. 포지션은 두 개다. "Motion Planning & Control Software Engineer"와 "Behavior Control, FMS & VDA 5050 Software Engineer". — [사람인 55687157](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55687157)
- 공통 필수: "Professional proficiency in C++", "Hands-on ROS 2 robotics software development experience", "Experience developing motion algorithms based on ROS 2 Nav2", "At least 3 years of relevant professional experience", "Experience building and validating real commercial AMRs or robotic systems". 이미지에 다음 문구가 따로 강조돼 있다. "**REQUIRED: RC platforms, scale models, or simulation-only projects do not fulfill the commercial robotic-system experience requirement.**" — 같은 공고

**B8. 베스텔라랩 — 자율주행 연구원(전문연구요원가능) / 자율주행 로봇(자동차) 제어 및 SW 개발자 [신규 2건]**
- 자율주행 연구원: 경력 2~15년, 초대졸↑, 마감 2026-12-11. 업무 "자율주행(차량/로봇) 제어 프로그램 개발", "로봇 경로 계획/트래픽 제어 알고리즘 개발 및 검증", "새로운 기술개발 R&D 사업 기획". 자격은 전공, "국영문 학술논문 … 리딩 능력", "ROS/ROS2 활용 능력"이다. 우대 "SLAM, Kalman filter, 차량 동력학". — [사람인 55557050](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55557050)
- 제어 및 SW 개발자: 경력 3~10년, 마감 2026-12-02. 본문 자격에 "신입: 관련 학과 … 초대졸 이상인 분"도 있다. 업무에 "로봇의 상태 정보 관리 및 주행 제어를 위한 관리 GUI 개발"이 들어 있다. 제출 서류는 "이력서, 자기소개서, 포트폴리오"다. — [사람인 55459778](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55459778)

**B9. 마음에이아이 — Robot Navigation SW 개발자 [신규]**
- 목록: 경력무관, 학력무관, 정규직, 성남 수정. 접수 2026-11-12 ~ 2026-12-12. 업무 "Global Planner 및 Local Planner 기반 경로 생성(Path Planning)", 센서퓨전 기반 실내외 자율주행. 필수: 관련 학위(졸업 예정자 포함), "Mobile Robot, Autonomous Robot, Path Planning 관련 분야 프로젝트 경험 보유자", "C++ 및 ROS2". 우대: "Navigation 관련 개발 경력 3년 이상 또는 관련 석사·박사", GNSS 실외. 전형: 서류 → 1차 → 2차(필요 시). — [사람인 55559020](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55559020)

**B10. 모빌에이트(농업용 이송로봇, 아산) — 자율주행 로봇 제어(ROS2) / AI 자율주행 로봇(ROS2) 소프트웨어 팀원 [신규 2건]**
- 목록: 경력무관, 대졸↑, 정규직, 충남 아산. 수정일 2026-11-30, 채용시. 본문: "신입 / 경력 (연수 무관)", "대학교졸업(4년)이상, 졸업 예정자 지원가능", "Linux, ROS / ROS2 개발 가능자". 전형: 서류 → 1차면접 → 최종합격. — [사람인 55505724](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55505724)
- 제어 공고의 이미지(2026-01 제작 파일): 자격 "자율주행에 대한 관심", "**C / C++ / Python 중 1개 이상 수료**", "Linux, ROS / ROS2 개발 가능자". 담당 업무는 Perception(GNSS·SLAM 측위, 3D detection), Planning("Path Planning, HD Map / Local Map, Navigation, Local Path Planning"), Control("Motor Control")이다. — [사람인 55393524](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55393524)

**B11. 기타 로봇 경로계획·제어 신규 공고 (요약)**
- 시스콘로보틱스 '자율주행로봇소프트웨어 개발(응용)': 5~20년, 마감 2026-12-27. "전역·지역 경로계획, 장애물 회피, 경로 추종, 정밀 정차·도킹". 우대 "VDA5050·MQTT 관제 연동". — [사람인 55666179](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55666179)
- 마젠타로보틱스 'Physical AI / 로봇 모션 플래닝 엔지니어': 대전, 3년↑, 마감 2027-01-09. 필수 "로봇 모션 플래닝 및 제어 개발 경험자", ROS2. 우대 "AI · 강화학습 기반 로봇 개발 경험자". — [사람인 55531633](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55531633)
- 레인보우로보틱스 '자율주행팀 자율주행SW 엔지니어'(세종, 4~10년)와 '멀티로봇SW 엔지니어'(2~10년): 둘 다 채용시 마감, 수정일 2026-12-01. 본문이 이미지라 요건은 확인하지 못했다. — [사람인 54948922](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=54948922); [사람인 54949131](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=54949131)

**B12. 소네트(자율주행 셔틀·기관차·항만, 대구) — R&D 엔지니어 (2026년 하반기 통합) [신규; (a)(b)(c) 모두 걸침]**
- 목록: 경력무관, 대졸↑, 정규직·계약직, 대구 수성알파시티. 등록일 2026-11-06, 마감 2026-12-06. — [사람인 55506089](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55506089)
- ① 자율주행 SW 엔지니어. 다음 중 1~2개 영역을 맡는다. "E2E AI(Sonnet Drive): 차세대 End-to-End 자율주행 모델 개발 — Teacher 모델 증류, 학습·데이터 파이프라인 구축", "인지·판단·계획·제어: AutoDrive™ 자율주행 풀스택", "원격관제(Remote Assistance) 및 시뮬레이션·검증: 통신 링크 품질 기반 tiered authority 설계, Reality-gap·전이성 평가", "차량 포팅: … 승용, 승합, 셔틀, 기관차, 지게차, 항만 AMR", "실증·운영: 공공 도로, 제철소, 항만". — 같은 공고
- 자격: "학사 이상(졸업예정자 가능)", "위 전문 분야 중 1개 이상 실무/연구 경험 (SLAM·인지·계획·제어·통신·ML·데이터 파이프라인 등)", "C++/Python, ROS/ROS2 사용 경험", "AI 툴(Claude Code 등) 업무 활용 가능자", "운전 가능자". 우대: AMR/AGV, PyTorch, Jetson, "정부 R&D 과제 수행 경험", 석사. — 같은 공고
- ② 광양 현장 엔지니어. "자율주행 기관차 SW 튜닝 지원 및 유지보수", "SLA: 장애 2시간 내 착수·4시간 내 복구", 현장 자료를 "철도관제 시뮬레이션(RailFlow) 기준정보로 정리". 자격은 "Linux 환경 기본 사용", "엑셀·CSV 등 표 형태 자료 처리 경험", 광양 상주다. 우대 ROS, Python/C++, "SimPy 등 시뮬레이션 툴". — 같은 공고

#### C. (c) E2E·학습 기반 주행 (모방학습·RL·VLA·learned planner)

**C1. 뷰런테크놀로지 — AI Engineer(E2E 자율주행) [상태 갱신]**
- 이전 조사는 freehire 기준으로 "2026-10-21 → 2026-11-20 마감"이라고 적었다. 사람인에는 수정일 2026-11-18, **마감 2026-12-17**로 다시 올라와 있다. 목록: 경력 1~10년, 대졸↑, 정규직. — [사람인 55605583](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55605583)
- 업무: "End-to-End AV 2.0을 위한 VLM/MLLM, VLA 계열 모델", "SFT, RFT(GDPO, GRPO 등)", "WGM, 3DGS 기반 월드 모델·시나리오", "시뮬레이션(Open/Closed-loop)부터 실차 테스트까지". 필수: "석사 학위를 보유하셨거나, 그에 준하는 실무 경력", "End-to-End 기반의 논문과 아이디어를 자율주행 차량에 적용", "Python, Rust 프로그래밍 및 PyTorch/JAX". 우대: "4~8년의 경력", CVPR·NeurIPS 등 논문, "AV Challenge, Open Dataset을 활용해 VLM/MLLM, VLA 모델을 연구·개발". — 같은 공고

**C2. 플라잎 — Learning-based Navigation Engineer [신규]** (이전 조사에는 같은 회사 'Mobile Robot Engineer'만 있었다)
- 목록: 경력 3~15년, 대졸↑, 정규직, 분당. 수정일 2026-11-17, 마감 2026-12-15. — [사람인 55585983](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55585983)
- 업무: "강화학습(RL), 모방학습(IL) 등 학습 기반 기술을 활용한 모바일 휴머노이드의 자율주행 알고리즘", "학습 기반 Navigation Policy", "Sim-to-Real". 장기 목표는 "Mapless Navigation, End-to-End Navigation, Goal-conditioned Navigation"이다. — 같은 공고
- 필수: "RL, IL 등 학습 방법론 중 하나 이상에 대한 깊이 있는 이해와 모델 구현·학습·평가 경험", "Python 및 PyTorch", "학습 모델의 성능을 분석하고 실험을 통해 개선한 경험". 우대: "석사·박사 학위 또는 3년 이상의 연구·개발 경험", VLN/VLA/World Model, "Isaac Sim, Isaac Lab, MuJoCo", "ROS2, Nav2", 실로봇 배포. — 같은 공고
- 전형: "서류 전형 > 직무 및 컬쳐핏 인터뷰(1시간) > 처우협의 > 최종합격". "포트폴리오 제출은 선택이나 … 제출해 주시면 좋습니다". — 같은 공고

**C3. 퓨처드라이브(대구) — [산학연계] Physical AI 선행연구 개발분야 통합공고 [신규]**
- 목록: 경력무관, 대졸↑, 정규직·기간제, 대구 동구. 접수 2026-11-11 ~ 2026-12-31. 본문 고용형태는 "인턴직 (정규직 전환 가능), 정규직 (수습 3개월), 계약직 …, 파트직 가능"이다. — [사람인 55551301](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55551301)
- 분야: (1) "LLM/VLM/VLA 기반 Physical AI Foundation Model", "World Model", "End-to-End 및 Hybrid 아키텍처", (2) Data & Learning Pipeline("Sim2Real 기반 데이터 생성"), (3) Autonomy Stack("trajectory execution, control, safety/fallback"), (4) Multi-Robot/Fleet("Task Allocation", "Multi-Agent Planning"), (5) On-Device AI(TensorRT/ONNX), (6) Teleoperation/Service("Teleoperation기술을 활용한 Physical AI DataOps"). — 같은 공고
- 자격: "경력 무관 (신입 지원 가능)", "졸업 예정자 지원가능 (재학생은 4학년 1학기 이상 지원가능)", "산학과정(대학원 병행) 희망자", C++/Python/TF/PyTorch, Git, "자율주행 모빌리티/로봇 플랫폼, 센서, 시스템 등 프로젝트 참여 및 활용 경험", "AI Agent 활용 능력 (중상급 이상) : 면접 시 활용능력 검증 必". 우대: "CI/CD, Docker 등 DevOps 경험". — 같은 공고
- 제출: "사람인 온라인 이력서, **기술 포트폴리오**". 전형: 서류전형 → 1차면접 → 최종합격. — 같은 공고

**C4. 테파로보틱스(산업 피킹) — VLA 연구원 (0~3년) [신규]**
- 목록: 신입·경력, 대졸↑, 정규직, 서초. 수정일 2026-11-08, 마감 2026-12-07. 회사는 "70만 에피소드 이상의 모방학습용 데이터", "H100x8 1노드, A6000x8 1노드"를 갖췄다고 적었다. — [사람인 55496512](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55496512)
- "로보틱스나 Action 도메인에 대한 사전지식은 필요하지 않으나 VLM 모델링 및 학습 프로세스에 대한 높은 이해도 혹은 적응력이 필요". 자격 "VLA, VLM, LLM 등의 연구 혹은 실무 경험". 우대 "주저자 논문, 대규모 GPU, 데이터셋 관리 실무 경력". 전형은 서류 → 1차 → 2차 → 레퍼런스 체크이며 "2차 면접의 경우 **과제가 있을 수 있습니다**". — 같은 공고

**C5. 사파이어스트림테크놀로지(SST, 사족보행·휴머노이드) — Robot Learning Engineer 모집(신입/경력) [신규]**
- 목록: 신입·경력, 대졸↑, 정규직, 판교. 수정일 2026-11-27, 마감 2026-12-17. 업무: PPO 대규모 병렬 학습(Isaac Lab, MuJoCo/MJX, Genesis), "Motion imitation: mocap retargeting, AMP", "Teacher-student distillation", Sim-to-real. 필수: "강화학습 기반 로봇 제어 정책 학습 경험(시뮬레이션 포함)", Isaac Lab/MuJoCo/Gazebo, Python과 PyTorch/JAX. 우대: 실로봇 적용, ROS 2, "반복 업무 자동화 도구를 만들어 팀과 공유한 경험 (스크립트, skill, plugin, agent 등)". — [사람인 55591961](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55591961)

**C6. 티로보틱스 — Physical AI 연구원 (석사 이상, RL·VLA) [신규]**
- 목록: 경력 3년↑, 초대졸↑, 정규직, 양재(2027년 초 개소 예정). 접수 2026-11-30 ~ 2027-01-29. 업무는 로봇 파운데이션 모델, 강화학습 제어, 멀티모달 인지·시뮬레이션이다. 요건: "석사 이상 또는 경력 3년 이상", "PyTorch … 최신 로봇 AI 논문 구현 역량", 3D 비전. 우대 "경진대회 수상자". 포트폴리오는 선택("AI 연구 실적·GitHub 링크 등")이다. 전형: 서류 → 1차 직무 면접 → 2차 임원 면접. — [사람인 55706462](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55706462)

**C7. 로브로스 — Robotics Control Software Engineer [신규, 휴머노이드]**
- 신입·경력, 대졸↑, 마감 2026-12-19. 필수 "로봇 제어 관련 실무 경력 2년 이상 또는 그에 준하는 역량", "실제 로봇 하드웨어에 제어 알고리즘을 적용해본 경험". 업무에 "Learning-based policy(IL/RL 등)를 실제 로봇 제어 구조에 적용"이 있다. — [사람인 55615443](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55615443)

**C8. [평촌역] 자율주행 AI 전문가 / 자율주행 AI PL (헤드헌팅: 시니어앤파트너즈) [신규]**
- 채용사는 밝히지 않았다. 소개는 "2005년 설립된 대한민국 자율주행 모빌리티 및 인공지능(AI) 풀스택 솔루션 전문기업", "서울 강남 도심형 로보택시", 근무지는 "에스엘 평촌 R&D 센터"다. 전문가 포지션: 석사↑, 10~20년, 우대 "자율주행 End-to-End 연구 개발 경험". PL 포지션: 석사↑, 7~12년. 둘 다 "포트폴리오(*필수*)"이고 접수 2026-11-22 ~ 2026-12-06이다. — [사람인 55639639](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55639639); [사람인 55639640](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55639640)

#### D. 실증 운영·관제요원·시험·개조 (개발직은 아니지만 자율주행 현장 진입로)
- **에스유엠 — 춘천시 자율주행 시스템 오퍼레이터 신입(경력)**: 경력무관, 학력무관, 계약직 12개월, 춘천 중도(레고랜드 인근). 접수 2026-11-11 ~ 2026-12-11. 업무 "자율주행차 운행", "운행 데이터 수집", "**자율주행차 운행 관련 코드수정(Python)**", 탑승·시승 서비스. 필수 "1종 대형운전면허". 차량은 카운티EV다. 전형 서류 → 1차면접. — [사람인 55542137](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55542137)
- **에스유엠 — 판교 수요응답형 자율주행 안전요원(계약직)**: 연구개발본부 기술운영팀. 경력무관(신입 가능), 학력무관, "운전경력 1년 이상". "자율주행차 필수 유료 교육 수강료 지원 (한국도로교통공단)". 등록일 2026-11-30, 마감 2027-01-29. 제출 "경력기술서 및 포트폴리오 (해당지원자)". — [사람인 55701068](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55701068)
- **라이드플럭스 — [서울 당산] 자율주행 자동차 원격관제요원**: 경력무관(신입 가능), 초대졸↑, 계약직, 시급 12,300원, 14:00~23:00, 마감 2026-12-12. 업무 "대구에서 운행 중인 자율주행 화물트럭을 서울 관제실에서 원격으로 관제", "목적지를 설정", "매뉴얼에 따른 기본 거동 명령 (직접 원격 운전 X)". 요건 "누적 거리 50,000km 이상". 우대 "공학계열 공부 경험", "자율주행에 대한 이해도". 같은 회사는 광주·화성 안전요원 계약직도 사람인에 올렸다. — [사람인 55558119](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55558119)
- **에이스웍스코리아 — 자율주행 시험 엔지니어(화성)·자율주행차 개조 엔지니어(용인)**: 시험은 신입·경력, 고졸↑, 마감 2026-12-15이고 "운전 경력 3년 이상"이 필요하다. 개조는 신입, 초대졸↑이며 센서·제어 장치를 설치한다. 둘 다 포트폴리오는 선택이고 "신입사원 1:1 멘토링 제도"가 있다. — [사람인 55585225](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55585225); [사람인 55439646](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55439646)
- **HL로보틱스 — '자율주행로봇 시스템 평가' 계약직**(이미지 공고): 신입, 학사(공학), 판교, 접수 2026-11-26 ~ 2026-12-06(HL그룹 채용 홈페이지). 업무 "H/W EOL Test", "S/W 배포 시 주행 시나리오 기반 NRT 수행", "Trace 분석", "SAT". 자격 "로봇 H/W 및 S/W 공학 지식", "AI Tool 또는 로그 분석을 통한 데이터 해석 경험", 운전면허. 우대 Jira, Ubuntu/ROS2. 전형 서류 → 면접 → 신체검사. — [사람인 55681736](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55681736)
- **인포매직스 — 자율주행 ADAS.전장.성능시험 엔지니어**: "신입 / 경력 3년 이하", 대졸↑(졸업예정), 연봉 3,700만원, 화성. 접수 2026-10-19 ~ 2026-12-18. 업무 "자율주행·ADAS 차량의 실차 성능시험", "GNSS, CAN 통신 등 차량 데이터 수집 및 분석", "자체 개발 소프트웨어의 기능 검증". 제출 "경력기술서 또는 포트폴리오(해당자에 한해 선택 제출)". — [사람인 55322306](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55322306)
- **아우토크립트 — [계약직/용인근무] 자율주행 운영 서비스 서포터**: 경력무관, 초대졸↑, 마감 2026-12-13. 본문이 이미지라 요건은 확인하지 못했다. — [사람인 55705325](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55705325)

#### E. 농기계·농업 자율주행 (이전 조사에 거의 없던 분야)
- **TYM ICT — 2027년 농기계 자율주행 시스템개발자(경기 성남)**: 경력 5년↑, 대졸↑, 정규직. 접수 "2026-10-19 10시 ~ 채용시". 업무 "자율주행 센서 융합을 통한 인지 모델", "GMSL2 카메라 드라이버", "TSN, PTP, gPTP", "DDS 기반 모듈". 필수 "관련분야 개발 경력 5년 이상 필수 (단,대학원과정 포함)", 임베디드, C/C++. — [사람인 55325802](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55325802)
- **긴트 — 임베디드SW(신입~4년)**: 트랙터·차량 ECU, "CAN / CAN-FD, J1939, ISO 11783(ISOBUS)", "자율주행/원격제어 모듈 연동", "신입 또는 관련 경력 3년 이상". 마감 2026-12-27. 같은 회사가 자율주행 인식, 자율주행 방제기 PM, A1의 플랫폼·데이터 파이프라인 공고도 냈다. — [사람인 55687378](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55687378)

### Inferences
- 사람인 신규 공고 가운데 웹·풀스택과 가장 직접 맞는 것은 차량 자율주행 회사가 아닌 곳에 몰려 있다. AMR·물류로봇 관제(ACS/FMS/WCS) 회사와 농업 자율주행 회사(긴트)다. "자율주행"이 차량이 아니라 물류로봇의 자율주행을 뜻하는 공고가 많다.
- 차량 자율주행의 웹·관제 직무(카카오모빌리티 관제 백엔드, 42dot, 서울로보틱스 풀스택 등)는 사람인 표본에서 보이지 않았다. 대형·유명 스타트업은 원티드·Greeting·Ashby 같은 자체 채널을 쓰고, 사람인에는 중소·지역 기업과 운영·시험 직군이 많이 올라오는 것으로 보인다.
- 뷰런 E2E와 에이스웍스 공고는 이전 조사에서 '마감'으로 적혔지만 사람인에서는 열려 있다. 같은 공고가 채널별로 마감일을 다르게 두거나 다시 게시되는 경우가 있다. 지원하기 전에 채널마다 확인해야 한다.

### Gaps
- 이미지 본문 공고 가운데 레인보우로보틱스(2건), 모라이 FDSE, 아우토크립트, 펀진 관제·통제 팀장, 스피드플로어 주니어 풀스택, 필드로 로봇SW, 대연씨앤아이 FMS PM, 레인보우 모바일로봇 연구지원 테크니션은 요건을 읽지 않았다. 존재와 목록 값만 확인했다.
- 사람인 검색은 접수 중인 공고만 보여준다. 그래서 2026년에 올라왔다가 마감된 사람인 공고(예: 차량 자율주행 회사의 웹·관제 직무)가 있었는지는 이번 방법으로 확인하지 못했다.
- 긴트 A1 공고의 전형 단계는 이미지로만 있어 코딩테스트나 과제가 있는지 확인하지 못했다.
- 잡코리아는 이번 범위(사람인)에 들어가지 않아 조사하지 않았다.

## 2. 사람인 공고는 이전 출처(원티드·Greeting·Ashby·Greenhouse·리멤버·점핏)와 다른 프로필을 보이는가

### Takeaway
그렇다. 사람인 표본에는 다음이 상대적으로 많다. (1) 중소 AMR·물류로봇 관제 회사, (2) 지자체 실증과 로보택시·셔틀 운영사의 계약직 운영 인력(안전요원·오퍼레이터·원격관제요원), (3) 시험·개조·평가 직군, (4) 농기계·농업로봇 회사, (5) 헤드헌팅·대행 공고, (6) 지방 근무지(대구·아산·춘천·광양·논산·세종·대전). 제목에 '자율주행'이 들어간 66건 중 신입 또는 경력무관이 약 36%, 계약·파견직이 약 23%였다. 반면 42dot·서울로보틱스·스트라드비젼·모티프드라이브 같은 대형·유명 자율주행 회사의 개발 공고는 표본에 없었다.

### Cited Findings
- 사람인 '자율주행' 검색 결과는 2026-12-01 기준 "총 607건"이다. 다만 최신순으로 정렬하면 맨 위가 울산 마케팅회사 공고일 만큼 키워드 매칭에 무관한 공고가 섞인다. — [사람인 검색 '자율주행'](https://www.saramin.co.kr/zf_user/search/recruit?searchword=%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89)
- 검색어별 결과 건수(2026-12-01): 자율주행 웹 52, 자율주행 프론트엔드 31, 자율주행 백엔드 61, 자율주행 풀스택 37, 자율주행 관제 59, 자율주행 시뮬레이션 106, 자율주행 플랫폼 214, 원격관제 108, 경로계획 243, 모션플래닝 41, End-to-End 자율주행 41, 모방학습 40, VLA 56, 자율주행 셔틀 16, 자율주행 실증 28, 자율주행 농기계 21, 자율주행 신입 188, 자율주행 교육생 3. 모두 무관 공고가 포함된 원 건수다. — 사람인 검색 페이지(예: [자율주행 관제](https://www.saramin.co.kr/zf_user/search/recruit?searchword=%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89%20%EA%B4%80%EC%A0%9C), [End-to-End 자율주행](https://www.saramin.co.kr/zf_user/search/recruit?searchword=End-to-End%20%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89))
- 직접 집계한 결과다. 38개 검색 결과(중복 제거 1,089건) 중 제목에 '자율주행'이 들어간 공고는 66건이다. 경력 구분은 경력 42, 경력무관 16, 신입·경력 5, 신입 3이다. 계약·파견직은 15건, 안전요원·오퍼레이터·관제요원·시험·개조·현장·유지보수 등 운영형 제목은 15건이다. 지역은 경기 33, 서울 19, 충남 4, 대전 3, 인천 3, 세종 2, 광주 1, 강원 1이다. — 집계 원자료는 위 검색 페이지들(본 노트의 방법 설명 참고)
- 지자체 실증과 운영 인력 공고의 예: 에스유엠 춘천 오퍼레이터와 판교 수요응답형 안전요원, 라이드플럭스 서울 원격관제요원과 광주·화성 안전요원, SWM 강남·상암 안전요원(경력 3년↑ 계약직), 상림기술 '화성시 자율주행 센터 사무/행정'(계약직 4,200만원). — [사람인 55542137](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55542137); [사람인 55701068](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55701068); [사람인 55558119](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55558119); [사람인 검색 '자율주행 실증'](https://www.saramin.co.kr/zf_user/search/recruit?searchword=%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89%20%EC%8B%A4%EC%A6%9D)
- 셔틀·특수차량·공공 실증사업: 소네트는 "공공 도로, 제철소, 항만 등 실증"과 광양 자율주행 기관차 상주 인력을 뽑는다. 모라이 Application Engineer는 "국방 무인체계 디지털트윈 통합실증 플랫폼 구축 사업" 현장(건양대) 상주 계약직이다. — [사람인 55506089](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55506089); [사람인 55440652](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55440652)
- 농기계·농업 자율주행 공고: 긴트(플랫폼·데이터 파이프라인, 임베디드, 인식, 자율주행 방제기 PM), TYM ICT(농기계 자율주행 시스템개발자), 모빌에이트(농업용 이송로봇), 사람인에이치에스 대행 공고(대전 스마트농업 자율주행 로봇 스타트업). — [사람인 55522828](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55522828); [사람인 55325802](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55325802); [사람인 55505724](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55505724); [사람인 55355287](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55355287)
- AMR·물류로봇 관제(ACS/FMS) 공고는 여러 회사에 걸쳐 있다. 나비프라, 유진로봇, 시스콘로보틱스, 인아텍앤코포, 리보틱스, 에이알247, 랩투마켓이 있고, 원익로보틱스 'AMR 어플리케이션(ACS)' 10~20년과 대연씨앤아이 'FMS 시스템 연동 및 현장 PM'도 검색됐다. — [사람인 검색 'FMS 개발'](https://www.saramin.co.kr/zf_user/search/recruit?searchword=FMS%20%EA%B0%9C%EB%B0%9C)
- 헤드헌팅·대행 공고가 섞인다: 시니어앤파트너즈(평촌 자율주행 AI 전문가·PL·TPM·HW·투자유치), 굿커리어, 리더스파인더("[국내 모빌리티 플랫폼 기업] 자율주행 AI Perception엔지니어"), 매버릭컨설팅, 아데코코리아("[글로벌 자율주행 프로젝트] Vehicle Integration Engineer" 계약직), 사람인에이치에스. — [사람인 55639639](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55639639); [사람인 검색 '자율주행 AI'](https://www.saramin.co.kr/zf_user/search/recruit?searchword=%EC%9E%90%EC%9C%A8%EC%A3%BC%ED%96%89%20AI)
- 대형 회사가 거의 보이지 않는다. 수집한 1,089건에서 42dot·서울로보틱스·스트라드비젼·모티프드라이브·유모스원 명의 공고는 0건이었다. 포티투닷은 파견사 에이스휴먼파워의 '음성 데이터라벨링' 2건, 카카오모빌리티는 자회사 케이엠파크(주차 운영) 공고, 현대모비스는 품질·물류 계약직과 'AV 품질분석'(사람인 수집 공고)뿐이었다. — [사람인 55667886](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55667886); [사람인 55665759](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55665759)
- 현대모비스 'AV 품질분석'은 신입(2027년 2월 졸업 예정자 또는 기졸업자), 의왕연구소, 접수 2026-11-18 ~ 2026-12-01 15시다. 전형은 "인적성검사(12/10~12/14) → 1차 면접(12월) → 2차 면접('27.1월)"이고 "2차 면접 시 영어 면접"이 있다. 업무는 "AV(전자제어, 자율주행/주차, 센서/영상) 품질문제 고장 분석"이다. — [사람인 55665759](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55665759)

### Inferences
- 이전 조사는 원티드·Greeting 중심이었고, 서울 기반 스타트업과 대기업 자회사의 정규직 개발 공고(경력 3~7년+)가 주를 이뤘다. 사람인은 그 아래 층을 보여준다. 운영·시험 계약직, 지방 실증 현장, 물류로봇 SI형 관제 SW, 농업로봇, 대행 공고다. 같은 "자율주행" 검색어라도 채널에 따라 회사 규모와 직군 구성이 확연히 다르다.
- 사람인의 '신입' 문은 개발직보다 운영·시험 직군에서 더 넓다. 개발직에서 '경력무관' 표기는 본문을 보면 사실상 석사 신입이나 관련 프로젝트 경험을 전제하는 경우가 많다(뷰런 전문연, 마음에이아이, 나비프라).
- 사람인의 구조화 필드(경력·학력)는 본문과 자주 어긋난다(뷰런 '고졸↑' vs 본문 '석사 이상 또는 상응 경험', 랩투마켓 '석사↑' vs 본문 '전문대/학사'). 목록 값만 보고 판단하면 안 된다.

### Gaps
- 잡코리아와 같은 방식으로 비교하지는 않았다(이번 범위 밖).
- 사람인이 공식으로 내는 직무별·기업규모별 통계는 찾지 못했다. 위 비율은 이번 검색 표본에서 직접 센 값이다. 검색어 선택과 검색당 100건 상한 때문에 편향될 수 있다.
- 기업 규모(중소·중견·대기업)는 공고마다 사람인 기업정보를 열어 보지 않아 체계적으로 집계하지 못했다.

## 3. 웹·풀스택 경력은 있지만 자율주행 경험이 없는 사람에게 현실적으로 지원 가능한 사람인 공고는 무엇인가

### Takeaway
가장 현실적인 것은 로봇·자율주행 회사의 웹·백엔드·데이터 플랫폼 직무다. 자율주행 도메인은 우대일 뿐이고 필수는 웹 스택이다. 긴트 SW 플랫폼·데이터 파이프라인(Next.js·대시보드·MLOps, 5~7년), 인티그리트 관제 프론트엔드(React 2년+, 웹 3년+)·백엔드(Spring 5년+), 유진로봇 ACS(3년+, Node/Vue/풀스택 우대), 시스콘 ACS 백엔드(Java/Spring 3년+), 폴라리스쓰리디 관제 백엔드(Spring 3년+), 모라이 플랫폼 백엔드(5년+, 계약직)가 여기에 해당한다. 경력이 짧으면 다음이 대안이다. 랩투마켓(신입~6년, Node/TS), 네이버랩스(경력무관, 단 조사일 마감), 인아텍앤코포(1~5년), 그리고 교육과정 수료자만 받는 사람인에이치에스 AI 모델 개발자 계약직. 경로계획·제어·E2E 공고는 대부분 실차·실로봇 경험이나 석사를 요구해 현실성이 낮다. 에이알247은 "시뮬레이션만 한 프로젝트는 경력으로 인정하지 않는다"고 명시했다.

### Cited Findings
**3-1. 웹 경력이 필수 요건이고 자율주행·로봇 경험은 우대인 공고 (지원 현실성 높음)**
- 긴트: 필수는 "웹 백엔드 API 설계·개발 경험과 프론트엔드 개발 역량을 함께 갖추신 분 (풀스택 지향)", "클라우드 인프라 및 CI/CD 운영 역량"이다. 로보틱스는 우대("로보틱스·IoT 등 Edge-Cloud 데이터 수집", "디지털 트윈·시뮬레이션 플랫폼 또는 운영관제 시스템 개발 경험")다. 경력은 5~7년차, 석사면 2년을 인정한다. 마감 2026-12-09. — [사람인 55522828](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55522828)
- 인티그리트 프론트엔드: 필수 "React 개발경력 2년 이상", "Mobile /PC Web 개발 경력 3년 이상", "WebSocket 혹은 gRPC등 사용 경험자". 로봇 경험은 요구하지 않는다. 백엔드는 "SpringBoot 개발 경력 5년 이상". 마감 2026-12-15. — [사람인 55576626](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55576626)
- 유진로봇 ACS: 필수는 "관련 분야 3년 이상 경력자" 하나다. 우대가 "node.js 기반 백엔드", "vue.js 기반 프론트엔드", "풀스택 개발 경험자", "Websocket, RESTful". 마감 2026-12-24. — [사람인 55654156](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55654156)
- 시스콘로보틱스 ACS 백엔드: "Java, MySQL", "mqtt, kafka", "외부 서비스 연동 개발 경험자 (MES, WMS, PLC)", 3년↑. 마감 2026-12-27. 산업 연동(MES/WMS/PLC) 경험이 필수라 순수 웹 경력자에게는 이 부분이 걸릴 수 있다. — [사람인 55666193](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55666193)
- 폴라리스쓰리디: "Java Spring Boot 기반 웹 애플리케이션 개발 경험 3년 이상 또는 그에 준하는 분", "MQTT 기반 메시지 브로커 연동 경험". 포트폴리오는 선택이고 마감 2026-12-06이다. — [사람인 55502894](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55502894)
- 모라이 플랫폼 백엔드: "백엔드 또는 풀스택 개발 경력 5년 이상", "Node.js/JavaScript/TypeScript와 React, Vue". 자율주행 도메인은 우대이고, 1년 계약직이다. 마감 2027-01-24. — [사람인 55670116](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55670116)
- 베스텔라랩 백엔드·인프라 풀스택: 필수 Springboot·Rest API·SQL·리눅스·네트워크 기본에 운전 가능이 붙는다. 실무는 서버·네트워크 운영 중심이고 포트폴리오를 제출해야 한다. 마감 2026-12-29. — [사람인 55693668](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55693668)
- 리보틱스 FMS System Engineer: 로봇 FMS 경험이 없어도 "모빌리티 배차(차량 공유, 택시 호출 등), 배달·물류 배차 등 실시간 자원 할당 시스템 개발 경험" 3년이면 자격을 충족한다고 명시했다. 다만 "C++(필수)"이고 전형에 코딩테스트가 있다. 마감 2026-12-04. — [사람인 55470178](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55470178)

**3-2. 신입이나 짧은 경력도 받는 웹·플랫폼형 공고**
- 랩투마켓: "신입 / 경력 6년 이하", 일반 지원은 "전문대 / 학사", "Node.js 기반 개발 경험", TypeScript·React·NestJS·PostgreSQL. 우대 "ACS, RMS, OCS 등 자율 주행 로봇 어플리케이션 개발 경험". 전형은 인적성 → 전화 → 기술 → 임원 면접이다. 공고 제목이 '전문연구요원'이라 일반 지원자를 실제로 얼마나 받는지는 불분명하다. — [사람인 55699133](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55699133)
- 네이버랩스 Platform & Operations: "무관 (신입 및 경력)". 요건은 Python, Docker, Linux, "ROS 2 또는 이에 준하는 분산 메시징 시스템"이다. 웹 기반 관제·모니터링 도구 개발이 업무에 들어 있다. 전형에 "사전 코딩테스트"가 있다. 접수는 2026-12-01 23:59에 끝났다. — [사람인 55677820](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55677820)
- 인아텍앤코포 로봇관제 SW: 경력 1~5년, "Python, Java, C#, javascript 중 하나 이상", "MQTT, WebSocket, REST, gRPC 중 하나 이상", "API 서버 개발 경험". 마감 2026-12-01(조사일). — [사람인 55415177](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55415177)
- 로브로스 Robotics Data Solution Engineer: 신입·경력. 필수 "Python 기반 시스템 및 서비스 백엔드 개발 역량", RDB 메타데이터 모델링, Docker. 다만 "HDF5 기반 대용량 파일 저장 구조 설계 경험"이 필수다. 휴머노이드 회사이고 메타데이터상 마감은 2026-12-01이다. — [사람인 55434315](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55434315)

**3-3. "도메인 무경력 가능"을 사실상 명시한 문구**
- 테파로보틱스 VLA 연구원(0~3년): "로보틱스나 Action 도메인에 대한 사전지식은 필요하지 않으나 VLM 모델링 및 학습 프로세스에 대한 높은 이해도". 웹이 아니라 ML 연구 역량을 요구한다. — [사람인 55496512](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55496512)
- 라이드플럭스 원격관제요원: "자율주행 차량 관제 시스템 조작 방법 등 업무에 필요한 교육이 입사 후 진행됩니다", "경력 : 무관 (신입도 지원 가능)". 개발직이 아닌 운영직이다. — [사람인 55558119](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55558119)

**3-4. 교육 과정 수료자 우대·한정, 교육 경험 인정**
- 사람인에이치에스 대행 공고(대전 스마트농업 자율주행 로봇 스타트업, AI 모델 개발자): "본 채용은 정부 지원사업 연계 포지션으로, 사업 요건에 따라 아래 지정 교육과정 중 하나를 2023~2025년에 수료한 분만 지원 가능합니다 · 이어드림스쿨 3~5기 · 폴리텍 하이테크과정(2023~2025년 수료) · K-디지털 트레이닝 인공지능·로봇·빅데이터 분야 지정 과정(2023~2024년 선정 과정)", "수료증 또는 고용24 훈련이력 등 증빙 제출 필요". 자격 "교육과정 또는 개인·팀 프로젝트를 통해 개발 경험을 쌓으신 분". 업무에 "AI 모델 경량화 및 모바일·웹 서비스 연동", "자율주행 로봇 및 센서 연동 관련 개발 지원"이 있다. 계약직은 월 300만~350만원이다. — [사람인 55355287](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55355287)
- 비스캣 로봇 셋업 엔지니어(신입): "ROS 또는 ROS 2 사용 경험 (**수업·교육 과정·개인 프로젝트 포함**)", "C++ 또는 Python", "AI 개발 도구를 활용해 문제를 풀어 본 경험". 제출 "사람인 온라인 이력서, **포트폴리오**". 전형 "서류전형 → 면접(간단한 실습 포함) → 최종 합격". 셋업에서 시작해 "로봇 기능 개발(C++)까지 역할을 넓혀 갑니다". — [사람인 55689493](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55689493)
- 모빌에이트: 자격 "C / C++ / Python 중 1개 이상 수료", "Linux, ROS / ROS2 개발 가능자", "자율주행에 대한 관심". — [사람인 55393524](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55393524)
- 세인티 로봇 소프트웨어 엔지니어(신입/경력): 자격은 Python, Linux, ROS/ROS2, Git이다. 업무에 "교육과정 실습 콘텐츠 개발"이 있고, 정규직·계약직·인턴 중에서 뽑는다. 제출 이력서와 포트폴리오. — [사람인 55654575](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55654575)
- 교육생 모집(채용 공고는 아님): 전남대 산학협력단 "[교육비 국비지원] 청년도약 미래차 3기 교육생 모집"(마감 2026-12-22), 국립부경대 "[국비지원] 2027년 취업연계형 AI·SW 교육생모집"(마감 2026-12-31). — [사람인 55647261](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55647261); [사람인 55309200](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55309200)

**3-5. 포트폴리오 언급 (제출 필수·선택)**
- 필수: 베스텔라랩(이력서·자기소개서·포트폴리오), 로보티즈(이력서·포트폴리오), 퓨처드라이브("기술 포트폴리오"), 비스캣, 시니어앤파트너즈 평촌 공고("포트폴리오(*필수*)"). — [사람인 55693668](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55693668); [사람인 55609731](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55609731); [사람인 55551301](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55551301); [사람인 55689493](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55689493); [사람인 55639639](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55639639)
- 선택이거나 우대: 폴라리스쓰리디(선택), 리보틱스("프로젝트/Github 등 포함 시 우대"), 플라잎(선택), 티로보틱스("AI 연구 실적·GitHub 링크"), 시스콘("공개 가능한 코드, 설계·기술 문서 … 포트폴리오"), 인포매직스·에이스웍스(선택). — [사람인 55502894](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55502894); [사람인 55470219](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55470219); [사람인 55585983](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55585983); [사람인 55706462](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55706462); [사람인 55666193](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55666193)

**3-6. 코딩테스트·과제 전형**
- 코딩테스트: 리보틱스 2건("서류전형 > 코딩테스트(개발직군)"), 네이버랩스("1차면접(사전 코딩테스트)"). 과제: 테파로보틱스("2차 면접의 경우 과제가 있을 수 있습니다"). 실습 면접: 비스캣("면접(간단한 실습 포함)"). 인적성 검사: 랩투마켓, 시스콘, 현대모비스. — [사람인 55470178](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55470178); [사람인 55677820](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55677820); [사람인 55496512](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55496512); [사람인 55689493](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55689493)

**3-7. 경로계획·제어·E2E 공고가 무경력자에게 어려운 근거**
- 에이알247: "RC platforms, scale models, or simulation-only projects do not fulfill the commercial robotic-system experience requirement." — [사람인 55687157](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55687157)
- 뷰런 Planning·Control은 "석사 이상 학위 또는 그에 상응하는 실무 경험"과 Planning 또는 하드웨어 제어 검증 경험을 요구한다. 플라잎은 "RL, IL … 모델 구현·학습·평가 경험", 로브로스 제어는 "실제 로봇 하드웨어에 제어 알고리즘을 적용해본 경험"을 요구한다. — [사람인 55605522](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55605522); [사람인 55605486](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55605486); [사람인 55585983](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55585983); [사람인 55615443](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55615443)
- 반대로 프로젝트나 대회 경험을 열어 둔 공고도 있다. 뷰런은 우대에 "자율주행 관련 챌린지에 참여한 경험", "Autoware, Apollo … Planning 모듈을 분석·개조한 경험"을 넣었다. CSL로보틱스는 "CARLA 기반 시뮬레이션 환경 구축 경험"을 우대한다. 에이투지 원격주행시스템은 "경력 무관 (신입 지원 가능)"에 "자율주행 및 차량 관련 경진대회 참가 경험자"를 우대한다(C/C++ 필수). 딥퓨전에이아이는 신입 가능에 "Linux 환경 개발 경험 (학부·대학원 연구나 프로젝트 포함)"을 받는다. 마음에이아이는 "Mobile Robot, Autonomous Robot, Path Planning 관련 분야 프로젝트 경험 보유자"를 필수로 둔다. — [사람인 55605522](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55605522); [사람인 55435813](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55435813); [사람인 55414218](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55414218); [사람인 55646632](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55646632); [사람인 55559020](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55559020)
- AI 코딩 도구 활용을 요건에 넣은 공고가 사람인에서 여러 건 보였다. 소네트("AI 툴(Claude Code 등) 업무 활용 가능자"), 퓨처드라이브("AI Agent 활용 능력 (중상급 이상) : 면접 시 활용능력 검증 必"), 이노시뮬레이션("AI 코딩 에이전트를 개발·디버깅에 활용"), 비스캣("AI 개발 도구를 활용해 문제를 풀어 본 경험"), SST("스크립트, skill, plugin, agent 등" 자동화 도구 공유 경험 우대). — [사람인 55506089](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55506089); [사람인 55551301](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55551301); [사람인 55520742](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55520742); [사람인 55689493](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55689493); [사람인 55591961](https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=55591961)

### Inferences
- 웹·풀스택 경력자에게 사람인에서 가장 승산 있는 축은 "로봇·자율주행 관제(ACS/FMS)와 데이터·MLOps 플랫폼"이다. 이 공고들은 웹 기술(React/Vue/Next.js, Spring/Node, REST/WebSocket/gRPC, MQTT, RDB, Docker/CI/CD)을 필수로 두고, 도메인은 VDA5050·MES/WMS·ROS 같은 '우대'로만 건다. 이력서 보강 포인트는 MQTT/WebSocket 실시간 스트리밍, VDA5050 같은 로봇 연동 프로토콜, 시계열 대시보드(Plotly/Recharts), 데이터셋 버전 관리, OTA/롤백 배포다.
- 차량 자율주행 회사에 직접 들어가는 웹 자리는 사람인 표본에서 모라이(계약직)와 베스텔라랩 정도로 좁다. 차량 자율주행에 웹·관제 경력으로 들어가려면 이전 조사의 원티드·Greeting 공고와 함께 봐야 한다.
- 국비 교육 수료 이력이 지원 자격 자체가 되는 공고(사람인에이치에스)와 교육 과정 ROS 경험을 인정하는 신입 공고(비스캣·모빌에이트·세인티)가 사람인에서 확인된다. 이전 조사의 원티드·Greeting 쪽에서는 이런 문구를 보지 못했다. 다만 이 공고들은 웹 직무가 아니라 로봇 셋업·ROS 개발·AI 모델 직무다.
- 포트폴리오 관점에서 보자. 에이알247처럼 "시뮬레이션만 한 프로젝트는 인정하지 않는다"는 곳은 경로계획·제어 직무에서 시뮬레이터 포트폴리오의 한계를 보여준다. 반면 긴트(시뮬레이션 웹 UI·운영 대시보드), 모라이 플랫폼 백엔드, 네이버랩스(주행 기록 수집·재생 파이프라인과 웹 관제)처럼 '주행 로그 리플레이·평가 대시보드' 류 포트폴리오가 업무와 직접 겹치는 웹·플랫폼 공고도 있다.

### Gaps
- 공고 대부분이 연봉을 "면접 후 결정"으로 적어 처우를 비교할 수 없었다. 예외는 인포매직스 3,700만원, 라이드플럭스 시급 12,300원, 사람인에이치에스 월 300만~350만원이다.
- 인티그리트·유진로봇·긴트 플랫폼 공고는 코딩테스트나 과제 여부가 본문에 없거나 이미지에만 있어 확인하지 못했다.
- 사람인 공고만으로는 실제 합격자 중 도메인 무경력자의 비율이나 사례를 알 수 없다. 후기·커뮤니티 자료는 이번 범위에서 조사하지 않았다.
- 시니어앤파트너즈 평촌 공고의 채용사가 어디인지는 확인하지 못했다. 소개 문구("2005년 설립", "서울 강남 도심형 로보택시", "에스엘 평촌 R&D 센터")만 확인했다.
