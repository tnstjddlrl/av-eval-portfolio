# 국내 E2E·학습 기반 자율주행 채용 현황과 요구 수준 (기준일 2026-12-01)

> 조사 범위: 한국 내 E2E 주행 모델, 모방학습/행동 복제, 주행 강화학습, 학습형 플래너, 월드 모델, VLA, 자율주행 ML 엔지니어 공고. 인지 전용 직무는 제외.
> 출처 표기 원칙: 공고 원문(회사 채용 페이지)을 직접 연 경우와 집계 사이트(freehire.me, gridresume, catch, inthiswork)를 거친 경우를 구분해 적었다. freehire는 점핏·잡코리아·Ashby 공고를 옮겨 온 집계 사이트이고, 상태(열림/마감)는 수집 시점 기준이다.
> "현재 열림"은 2026-12-01에 확인한 사이트 표시 기준이다. 회사가 일찍 마감했을 수 있다.

---

## 1. 지금 한국에서 E2E·학습 기반 주행 인력을 뽑는 곳은 어디인가

### Takeaway
2026-12-01에 열려 있는 것으로 확인된 E2E 직접 공고는 많지 않다. **모티프드라이브(E2E/VLA Engineer, Planning Engineer, 둘 다 12-27 마감)**와 **포티투닷 [MS/PhD Intern] AI Engineer(Physical AI 트랙: 모방·강화학습 E2E 플래닝)** 정도다. 2026년에 E2E 공고를 냈다가 마감한 곳은 포티투닷(Physical AI Engineer/Senior), 뷰런테크놀로지, 카카오모빌리티, 현대모비스, 라이드플럭스다. 수요는 분명히 있지만 대부분 경력직 중심의 상시·집중 채용이고, 공고가 열리고 닫히는 주기가 짧다.

### Cited Findings

**A. 현재 열려 있는 것으로 확인된 공고 (2026-12-01 기준)**

| 회사 | 직무 | 팀 | 경력/학위 | 게시일 → 마감 | URL |
|---|---|---|---|---|---|
| ㈜모티프드라이브 (서울 삼성동, 스타트업) | **E2E/VLA Engineer** | E2E 팀 | "대학원(석사)이상", 연차 미기재. 연봉 4,000만~9,001만 원 표기 | 2026-11-27 → 2026-12-27 (잡코리아 경유) | [freehire](https://freehire.me/jobs/e2e-vla-engineer-ju-motipeudeuraibeu-unhlwfm7) |
| ㈜모티프드라이브 | **Planning Engineer** (모방학습 기반 플래너) | E2E 팀 | "대학원(석사)이상 (…또는 그에 준하는 실무 경험)" | 2026-11-27 → 2026-12-27 | [freehire](https://freehire.me/jobs/planning-engineer-ju-motipeudeuraibeu-27xuap25) |
| 포티투닷 (현대차그룹, 판교) | **[MS/PhD Intern] AI Engineer (정규직 전환형)**: Physical AI 트랙에서 모방학습·강화학습·생성형 AI로 E2E 플래닝 모델 개발 | 인턴 중 배치 결정 (AD 직군) | 석·박사 졸업예정자/기졸업자 또는 경력 1년 미만 | 2026-07-20 게시, 마감일 미기재, "Apply Now" 표시 | [42dot 공식](https://www.42dot.ai/en/careers/open-roles/c4af7536-c24f-4754-9fe9-d92d237403f3) |
| 뷰런테크놀로지 (서울 서초) | 자율주행 Planning 엔지니어(모빌리티). **학습 기반 언급 없음**(규칙·알고리즘형으로 보임), 참고용 | Mobility팀 | 석사 이상 또는 상응 실무 경력, Planning 개발 경험 | 2026-11-17 → 2026-12-17 (점핏 경유) | [freehire](https://freehire.me/jobs/jayuljuhaeng-planning-enjinieo-mobilriti-byureontekeunolroji-ejnpfi33) |
| 포티투닷 | Edge AI SW Engineer (Autonomous Driving), AI Infrastructure Engineer (판교): 배포·인프라 쪽 인접 직무. 상세 미확인 | – | – | 공식 open-roles 목록에 있음 | [42dot open roles](https://42dot.ai/en/careers/open-roles) |

- 포티투닷 공식 채용 목록의 자율주행 ML 핵심 직무(Technical Lead, Machine Learning, Autonomy / Senior ML Platform Engineer / Senior AI Data Pipeline Engineer 등)는 대부분 **미국 Sunnyvale 근무**다. 판교 근무 목록은 Intern, Edge AI SW, AI Infrastructure 정도다. — [42dot open roles](https://42dot.ai/en/careers/open-roles)
- 검색 요약에 따르면 포티투닷의 2026년 10월 공고(Sunnyvale)는 새 자율주행 조직이 트럭·버스·승용·로보택시용 L4를 목표로 하고 "ML-first, centered around end-to-end learning, foundation models, VLA, world models"라고 설명한다. 원문은 직접 확인하지 못했다. — [42dot Senior ML Platform Engineer](https://42dot.ai/en/careers/open-roles/44a90406-9eef-495b-b994-c28a64e2be83)
- 모티프드라이브의 원티드 공고 "자율주행 AI 모델 연구 엔지니어 (E2E / VLM)"는 경력 3~8년이다. 페이지에 "마감된 공고"와 "상시채용"이 함께 표시돼 상태가 불명확하다. — [원티드 372005](https://www.wanted.co.kr/wd/372005)

**B. 2026년에 게시됐다가 마감된 E2E·학습형 공고 (수요 신호)**

| 회사 | 직무 | 경력/학위 | 게시 → 마감 | URL |
|---|---|---|---|---|
| 뷰런테크놀로지 | **AI Engineer (E2E 자율주행)**: End-to-End AV 2.0용 VLM/MLLM·VLA, SFT/RFT(GRPO), 월드 모델·3DGS 시나리오 | 석사 또는 준하는 경력 (우대 4~8년) | 2026-10-21 → 2026-11-20 마감 | [freehire](https://freehire.me/jobs/ai-engineer-e2e-jayuljuhaeng-byureontekeunolroji-2ip3khen) |
| 포티투닷 | **Physical AI Engineer**: E2E planning model, closed-loop simulation, 실차 실험 | 학사 + 2년 이상 또는 상응 역량 | 2026-07-20 → 2026-10-02 마감 | [freehire](https://freehire.me/jobs/physical-ai-engineer-42dot-7pgl6w6r) |
| 포티투닷 | **Senior Physical AI Engineer** | 학사+8년 / 석사+5년 | 2026-07-20 → 2026-10-02 마감 | [freehire](https://freehire.me/jobs/senior-physical-ai-engineer-42dot-st6qcrjm) |
| 포티투닷 | Physical AI Engineer (점핏): Isaac Lab/Sim 모션 데이터, Robomimic·LeRobot, IL·VLA 학습. 로봇 쪽 성격이 강함 | 3~5년 | 마감 2026-03-06 (검색 요약 기준, 원문 미열람) | [점핏](https://jumpit.saramin.co.kr/position/53022805) |
| 카카오모빌리티 | **자율주행 AI 엔지니어 (R&D)**: "Perception, Prediction, Planning을 포함한 E2E 로직", "AI 기반 플래닝 모델" | 5년 이상 | 2026-03-10 게시 (집계 사이트 gridresume) | [gridresume](https://gridresume.com/hiring-analysis/kakaomobility/autonomous-driving-ai-engineer) |
| 카카오모빌리티 | [집중채용] 자율주행 Research Engineer (MS) | 경력, 석사 이상 | 2026-09-08 → (~09/28) 마감 | [catch 570234](https://m.catch.co.kr/NCS/RecruitInfoDetails/570234) |
| 카카오모빌리티 | [집중채용] **자율주행 Research Engineer (Internship)** | 신입, 석사 이상 | 2026-09-08 → (~09/28) 마감 | [catch 570231](https://m.catch.co.kr/NCS/RecruitInfoDetails/570231) |
| 현대모비스 (전장BU, 마북연구소) | **VLA 기반 자율주행 AI 알고리즘 개발**: End-to-End 모델 설계·고도화 포함 | 6년 이상 (석사는 4년 이상) 또는 박사 | 2026-07-23 → 2026-08-05 마감 | [현대모비스 채용](https://careers.mobis.com/jobs-view?seq=3935) |
| 라이드플럭스 | 2026 하반기 엔지니어 모집에 **자율주행 AI 모델 Engineer (신입)** 포함. 검색 요약상 "카메라, 라이다, 차량 모션 정보를 활용해 차량의 미래 경로를 예측하는 End-to-End 주행 모델" 개발 | 신입 | 마감 2026-09-27 (원문 미열람, 검색 요약 기준) | [inthiswork](https://inthiswork.com/archives/393239) |
| 스트라드비젼 | 11개 부문 집중채용(11/2~15). "멀티카메라 비전 기반 경로 계획 알고리즘 엔지니어" 포함. **E2E·VLA 언급 없음** | 미기재 | 마감 | [메트로신문 2026-10-29](https://www.metroseoul.co.kr/article/20261029500163) |
| HD한국조선해양 (참고, 주행 아님) | 2026년 AIX 경력: 자율작업/주행 E2E 학습 알고리즘 개발 (굴착기 등 건설장비) | 경력 | 마감 11/30 (검색 요약) | [freehire](https://freehire.me/jobs/2026nyeon-aix-gyeongryeog-caeyong-jayuljageob-juhaeng-e2e-hagseub-algorijeum-gaebal-eicidihangugjoseonhaeyang-ju-r5zqd54w) |

- 포티투닷 규모 채용: 2026-01 보도 기준 "아트리아 AI" 고도화를 위해 경력 개발자 약 50명, 10여 개 직무(ML플랫폼·AI·피지컬AI·VLA·보안), 경력 3~20년. — [Seoul Economic Daily 2026-01-27](https://en.sedaily.com/finance/2026/01/27/42dot-recruits-50-autonomous-driving-experts-to-advance-ai)
- 포티투닷은 2026-07 7개 부문 30여 개 직무로 최대 70명을 뽑는 집중 채용을 했고, "올해 말까지 약 200명을 새롭게 선발할 방침"이라고 밝혔다(경력직). — [스타뉴스 2026-07-23](https://www.starnewskorea.com/business-life/2026/07/23/2026072309504470184)
- 카카오모빌리티는 2026-03 채용 페이지에 '피지컬 AI' 탭을 만들고 4개 직무(자율주행 AI·SLAM·HW·E/E, 모두 5년 이상)를 "채용 규모와 기간 제한 없이" 뽑는다고 발표했다. 집중 채용 기간은 3/29까지였다. AI 엔지니어 직무 설명은 "VLA 모델과 머신러닝 운영 최적화로 E2E 통합 AI 두뇌"다. — [AI타임스 2026-03-20](https://www.aitimes.com/news/articleView.html?idxno=208129); [디지털데일리](https://www.ddaily.co.kr/page/view/2026032010105544809)

### Inferences
- **현재 지원할 수 있는 E2E 직접 공고는 모티프드라이브 2건과 포티투닷 석·박사 인턴 1건뿐**이다. 2026년 공고 흐름을 보면 포티투닷·카카오모빌리티·현대모비스·뷰런이 각각 연 1~2회 집중 채용 형태로 E2E 직무를 연다. 기회를 잡으려면 공고를 상시로 지켜보는 것이 중요하다.
- 포티투닷의 핵심 ML-autonomy 리드 직무가 Sunnyvale에 몰려 있다. 그래서 판교 쪽은 플래닝·시뮬레이션(Physical AI), 엣지 배포, 인프라, 인턴 직무 위주로 열리는 것으로 보인다.

### Gaps
- 네이버랩스의 2026년 E2E 자율주행 공고나 전략 발표는 찾지 못했다. 검색에 나온 네이버랩스 자율주행 인턴 공고는 2020년 전후 것이다. — [theteams 네이버랩스 인턴](https://www.theteams.kr/recruit/wanted/25261)
- 엔비디아코리아, 퀄컴코리아 등 외국계의 한국 사무소에서는 E2E 주행 공고를 찾지 못했다.
- 오토노머스에이투지, 서울로보틱스, 마스오토는 E2E 명시 공고가 검색되지 않았다. 마스오토는 카메라 기반 트럭 자율주행 회사지만 공개 공고는 SW 최적화·필드·HW 직무뿐이었다. — [원티드 마스오토](https://www.wanted.co.kr/company/2602)
- 현대자동차 본사(AVP본부) E2E 딥러닝 공고의 상세 요건은 찾지 못했다. 확인된 2026-01 공고는 기능안전(ISO 26262) 직무였다. — [헤럴드경제/다음 2026-01-15](https://v.daum.net/v/20260115113037451)
- 라이드플럭스 E2E 신입 직무의 원문(자격·우대 요건 전문)은 공식 페이지 404와 집계 페이지 잘림 때문에 직접 확인하지 못했다.
- LinkedIn 공고는 직접 조회하지 못했다.

---

## 2. 요구 수준은 얼마나 높은가 (학위, 논문, 대규모 GPU 학습)

### Takeaway
정규직 E2E 직무의 공통 기준선은 **"석사 이상 또는 그에 준하는 실무 경험"**과 **PyTorch**다. 대기업·플랫폼(카카오 5년+, 모비스 6년+/석사 4년+/박사, 포티투닷 시니어 석사+5년)은 연차 요건이 높다. **CVPR/NeurIPS/ICRA/CoRL 논문은 모든 공고에서 '필수'가 아니라 '우대'**다. "대규모 학습"을 필수로 명시한 곳은 모티프드라이브 E2E/VLA Engineer뿐이다. nuPlan/NAVSIM/CARLA(Bench2Drive) 경험은 스타트업 공고에 우대 또는 선택 필수 항목으로 직접 나온다.

### Cited Findings

**모티프드라이브 E2E/VLA Engineer** — [freehire](https://freehire.me/jobs/e2e-vla-engineer-ju-motipeudeuraibeu-unhlwfm7)
- 필수: "대학원(석사)이상 (머신러닝, 컴퓨터 비전, 로보틱스 관련 석사 이상 또는 그에 준하는 실무 경험)", E2E 주행 모델 또는 **로봇 정책 학습** 모델 연구·개발 경험, **통합 E2E 모델의 closed-loop vs open-loop 평가 이해**, Transformer 기반 멀티모달 아키텍처의 깊은 이해, **PyTorch 기반 대규모 학습 경험**.
- 우대: **nuPlan, NAVSIM, CARLA** E2E/closed-loop 벤치마크 경험, VLM/LLM 파인튜닝(SFT, RLHF/DPO)이나 VLA 연구(RT-2, OpenVLA, π0), 양자화·증류·추론 최적화, CVPR/NeurIPS/ICML/ICLR/CoRL 논문.
- 업무: encoder-planner 공동 학습, loss 설계, 학습 안정화, closed-loop 검증, 실차 지연·연산 예산을 고려한 경량화.

**모티프드라이브 Planning Engineer** — [freehire](https://freehire.me/jobs/planning-engineer-ju-motipeudeuraibeu-27xuap25)
- 필수: "학습 기반 Motion Planning, Trajectory Prediction, **Imitation Learning 중 하나 이상**의 연구·개발 경험", "차량 동역학과 기본적인 주행 계획 기법에 대한 이해", "**PyTorch 기반 모델 학습 및 실험 설계 능력**", 석사 이상 또는 준하는 실무 경험.
- 우대: "**nuPlan, NAVSIM, CARLA 등 벤치마크에서 플래너를 개발한 경험**", "**Reinforcement Learning 또는 Offline RL을 주행·로봇 정책에 적용한 경험**", "**Rule-based 또는 Optimization 기반 Planner 실무 경험**", CVPR/ICRA/IROS/CoRL/NeurIPS 논문.
- 업무: 모방학습 기반 플래닝 모델 설계, 생성형(Diffusion/Flow) 플래너와 회귀형 플래너 비교, prediction-planning 공동 학습, closed-loop RL 파인튜닝·보상 설계. 전형에 **기술 과제**가 있다.

**모티프드라이브 자율주행 AI 모델 연구 엔지니어 (E2E/VLM), 경력 3~8년** — [원티드 372005](https://www.wanted.co.kr/wd/372005)
- 필수: "Python 및 PyTorch 기반 ML 연구 개발 역량", Transformer·멀티모달 학습 이해. 아래 중 하나 이상: nuScenes/Waymo/**CARLA(Bench2Drive)**에서 인지·예측·플래닝 작업, **RL 기반 경로 생성**, 대규모 주행 QA 데이터셋 구축, PPO/GRPO 학습.
- 회사가 밝힌 팀 구성: 박사급 7, 석사급 9, 10년 이상 전문가 3, 학사급 6.

**뷰런테크놀로지 AI Engineer (E2E 자율주행)** — [freehire](https://freehire.me/jobs/ai-engineer-e2e-jayuljuhaeng-byureontekeunolroji-2ip3khen)
- 필수: "컴퓨터공학 또는 관련 분야 석사 학위를 보유하셨거나, 그에 준하는 실무 경력", "End-to-End 기반의 논문과 아이디어를 자율주행 차량에 적용", "Python, Rust 프로그래밍 및 PyTorch/JAX 사용 경험".
- 우대: "관련 분야에서 4~8년의 경력", "CVPR, ECCV, ICCV, ICLR, NeurIPS 등 주요 학회 논문 게재 경험", AV Challenge/Open Dataset 경험, SFT/RFT 실무. 제출 서류에 포트폴리오가 있고 코딩테스트를 본다.

**포티투닷 Physical AI Engineer (2년 이상)** — [freehire](https://freehire.me/jobs/physical-ai-engineer-42dot-7pgl6w6r)
- 필수: "Bachelor's degree … with **2+ years** of professional experience, **or equivalent practical expertise**", Python/C++ 구현·디버깅, "**Academic, project, or professional experience in at least one of**": ML/DL 모델 개발·학습 / motion planning, decision-making, robotics / CV·3D reconstruction / 차량·로봇 동역학 모델링·시뮬레이션.
- 우대: "**Project experience in E2E planning, trajectory generation, decision-making, or simulation** for autonomous driving or robotics", 실차·로봇·하드웨어 검증 경험. **논문이나 벤치마크 언급은 없다.**
- 팀 기술 범위: 생성형 AI, 모방학습, 강화학습, 3D 환경 복원, 물리 기반 시뮬레이션.

**포티투닷 Senior Physical AI Engineer** — [freehire](https://freehire.me/jobs/senior-physical-ai-engineer-42dot-st6qcrjm)
- 필수: 학사+8년 / 석사+5년, 실제 시스템에 적용한 ML 기반 플래닝·모션 플래닝·3D 복원·동역학 중 하나의 깊은 전문성.
- 우대: E2E 플래닝 모델과 closed-loop 시뮬레이션을 잇는 학습·평가 파이프라인 운영, 실차 통합·검증 주도, ICRA/IROS/CVPR/NeurIPS/RSS 논문.

**카카오모빌리티 자율주행 AI 엔지니어 (R&D)** (집계 사이트 기준) — [gridresume](https://gridresume.com/hiring-analysis/kakaomobility/autonomous-driving-ai-engineer)
- 필수: "유관 업무 경험이 **5년 이상**", "**실제 차량 기반**의 자율주행 기술을 개발해 본 경험".
- 우대: "Path_Planning, Motion_Planning이나 E2E, VLM, VLA를 주제로 프로젝트를 수행했거나 특허·논문 보유", "Learning 기반 Prediction이나 Planning 개발 경험", CUDA/TensorRT, ONNX/ROS 통합, 석·박사.

**현대모비스 VLA 기반 자율주행 AI 알고리즘 개발** — [현대모비스 채용](https://careers.mobis.com/jobs-view?seq=3935)
- 필수: "관련 직무 6년 이상 경력자 (석사 학위 소지한 경우 4년 이상 경력자)" 또는 "2026년 8월 박사 졸업예정자 혹은 기졸업자".
- 우대: PyTorch로 최신 논문 구현, "**대규모 데이터 기반 AI 모델 학습 및 성능 개선 경험**", VLA/VLM/LLM, 트랜스포머 멀티모달 또는 E2E 연구, FP8/INT8 양자화, TensorRT/ONNX/CUDA, NVIDIA Drive OS/QNX. 논문 실적·CARLA 언급은 없다. 영어 면접이 있다.

**대규모 GPU 경험의 위치**
- 모티프드라이브 E2E/VLA는 "PyTorch 기반 대규모 학습 경험"을 **필수**로 두고, 복지에 GPU 서버 제공을 적었다. — [freehire](https://freehire.me/jobs/e2e-vla-engineer-ju-motipeudeuraibeu-unhlwfm7)
- 현대모비스는 "대규모 데이터 기반 AI 모델 학습"을 **우대**로만 둔다. — [현대모비스](https://careers.mobis.com/jobs-view?seq=3935)
- 포티투닷 Physical AI Engineer와 뷰런 E2E 공고는 대규모 학습이나 GPU 클러스터를 명시하지 않는다. — [42dot PAE](https://freehire.me/jobs/physical-ai-engineer-42dot-7pgl6w6r); [뷰런](https://freehire.me/jobs/ai-engineer-e2e-jayuljuhaeng-byureontekeunolroji-2ip3khen)

**학위 구성 신호**
- 라이드플럭스는 전체 엔지니어 중 석·박사 비율이 60%라고 밝혔다(검색 요약, 과거 기사 기준). — [ZDNet 2024-08-30](https://zdnet.co.kr/view/?no=20240830103947)
- 포티투닷은 "석·박사 연구 배경을 가진 경력직"이 연구 검증과 커리어 성장을 함께 추구할 수 있다고 홍보한다. — [Seoul Economic Daily](https://en.sedaily.com/finance/2026/01/27/42dot-recruits-50-autonomous-driving-experts-to-advance-ai)

### Inferences
- 요구 수준은 세 층으로 나뉜다. (1) **대기업·플랫폼 경력직**: 5~6년 이상, 실차 경험 필수. 학부생·신입에게는 사실상 닫혀 있다. (2) **스타트업 정규직**(모티프드라이브, 뷰런): 석사 또는 "준하는 실무 경험" + PyTorch + IL/학습형 플래닝 연구 경험. 논문은 우대다. (3) **인턴·전환형**(포티투닷 MS/PhD 인턴, 카카오 Research Engineer 인턴): 석사 이상 재학·졸업이 출입 조건이다.
- "또는 그에 준하는 실무 경험" 문구가 거의 모든 스타트업 공고에 있다. 학사라도 강한 포트폴리오로 서류를 넘길 여지는 문구상 남아 있다. 다만 실제 합격 사례 데이터는 확인하지 못했다.
- 공고 다수가 closed-loop 평가, 실차 지연·경량화(TensorRT, 양자화), 실차 검증을 강조한다. 모델 정확도만이 아니라 **배포 가능성과 closed-loop 성능**이 평가 축이다.

### Gaps
- 실제 서류 통과자나 합격자의 학위·논문 분포 같은 통계는 공개 자료에서 찾지 못했다.
- 카카오모빌리티 Research Engineer (MS/Internship) 공고의 상세 업무·요건은 catch 페이지에 없어 확인하지 못했다. Ph.D. 버전 공고가 있다는 검색 요약도 있었지만 열람하지 못했다.

---

## 3. "노트북에서 학습한 소형 CNN 카메라→조향 모방학습 + DAgger(MetaDrive) vs 수작업 모듈형 플래너 비교" 포트폴리오는 관련성이 있는가

### Takeaway
**주제 자체는 공고 문구와 직접 맞닿아 있다.** 모방학습, closed-loop 평가, 시뮬레이션, 규칙 기반 플래너 경험이 실제 필수·우대 항목에 나온다. 다만 **규모와 벤치마크 면에서는 정규직 기준에 한참 못 미친다.** 공고가 요구하는 것은 Transformer 멀티모달, 궤적(trajectory) 출력, nuPlan/NAVSIM/CARLA(Bench2Drive), "대규모 학습", 실차 검증이다. 현실적인 위치는 **인턴·신입·채용연계 대회 지원용 '기초 역량 증명'**이다. 경력직 E2E 직무를 단독으로 뚫기는 어렵다.

### Cited Findings
- 포티투닷 Physical AI Engineer는 "Academic, **project**, or professional experience"를 인정하고, 우대에 "Project experience in **E2E planning**, trajectory generation, decision-making, or **simulation**"을 둔다. 프로젝트 경험이 명시적으로 평가 대상이다. 단, 같은 공고가 "2+ years professional experience, or equivalent"를 요구한다. — [freehire 42dot PAE](https://freehire.me/jobs/physical-ai-engineer-42dot-7pgl6w6r)
- 모티프드라이브 Planning Engineer의 필수 "Imitation Learning 중 하나 이상의 연구·개발 경험"과 우대 "Rule-based 또는 Optimization 기반 Planner 실무 경험", "RL 또는 Offline RL을 주행·로봇 정책에 적용"은 포트폴리오의 IL/DAgger·모듈형 플래너 비교와 주제가 겹친다. 반면 우대 벤치마크는 "nuPlan, NAVSIM, CARLA"로 MetaDrive는 언급되지 않는다. — [freehire MotifDrive Planning](https://freehire.me/jobs/planning-engineer-ju-motipeudeuraibeu-27xuap25)
- 모티프드라이브 E2E/VLA Engineer 필수 "closed-loop vs open-loop 평가 이해"는 DAgger(공변량 이동 대응, closed-loop 롤아웃)를 다루는 프로젝트가 직접 보여줄 수 있는 개념이다. 같은 공고는 "PyTorch 기반 대규모 학습 경험"과 Transformer 멀티모달도 필수로 둔다. — [freehire MotifDrive E2E/VLA](https://freehire.me/jobs/e2e-vla-engineer-ju-motipeudeuraibeu-unhlwfm7)
- 포티투닷 [MS/PhD Intern] Physical AI 트랙 업무는 "모방학습, 강화학습, 생성형 AI로 E2E 플래닝 모델 개발·실험, 시뮬레이션·차량 시스템과 통합"이다. 포트폴리오 주제와 가장 가깝다. 다만 석·박사 재학·졸업 요건이 있다. — [42dot 공식](https://www.42dot.ai/en/careers/open-roles/c4af7536-c24f-4754-9fe9-d92d237403f3)
- 현대모비스 2025 상반기 연구장학생(석·박사 재학생 대상, **마감된 과거 공고**) 필수에 "ROS 및 자율주행 시뮬레이션 환경(예: CARLA, LGSVL) 경험"이 있고, 우대에 "모방학습 및 강화학습 알고리즘에 대한 이해"가 있다. 대학원생 단계에서는 시뮬레이터+IL/RL 경험이 실제 평가 요소였다. — [현대모비스 seq=2591](https://careers.mobis.com/jobs-view?seq=2591)
- 모티프드라이브 경력 공고는 CARLA(**Bench2Drive**)와 **RL 기반 경로 생성**을 "하나 이상" 충족 항목으로 둔다. 업계가 쓰는 표준 벤치마크는 CARLA/Bench2Drive, nuPlan, NAVSIM이다. — [원티드 372005](https://www.wanted.co.kr/wd/372005)
- 업무 내용의 출력 형태는 "궤적 생성"이다(포티투닷 "trajectory generation", 모티프 "센서 입력부터 주행 궤적까지", 라이드플럭스 "미래 경로 예측"). 조향각 직접 회귀보다 궤적·웨이포인트 출력이 주류다. — [42dot PAE](https://freehire.me/jobs/physical-ai-engineer-42dot-7pgl6w6r); [MotifDrive E2E/VLA](https://freehire.me/jobs/e2e-vla-engineer-ju-motipeudeuraibeu-unhlwfm7); [inthiswork 라이드플럭스](https://inthiswork.com/archives/393239)
- 포트폴리오 제출 경로: 뷰런(이력서·포트폴리오 제출), 라이드플럭스(이력서·**포트폴리오·성적증명서 필수**, 3차 면접 발표 가능), 포티투닷(포트폴리오 선택 제출). — [뷰런](https://freehire.me/jobs/ai-engineer-e2e-jayuljuhaeng-byureontekeunolroji-2ip3khen); [리멤버 라이드플럭스](https://career.rememberapp.co.kr/job/posting/342552); [42dot Senior PAE](https://freehire.me/jobs/senior-physical-ai-engineer-42dot-st6qcrjm)

### Inferences
- **관련성은 있다.** 모방학습, DAgger, closed-loop 평가, 학습형 vs 규칙형 플래너 비교는 공고 키워드(IL, closed-loop vs open-loop, rule-based planner 경험, simulation)와 1:1로 대응한다. 면접에서 "왜 open-loop 지표가 closed-loop 성능을 대변하지 못하는가", "공변량 이동과 DAgger" 같은 논의를 끌어낼 수 있는 소재다.
- **부족한 점(공고 대비 격차)**:
  1. 벤치마크: MetaDrive는 어떤 공고에도 나오지 않는다. 우대 벤치마크는 nuPlan/NAVSIM/CARLA(Bench2Drive)다.
  2. 모델: 소형 CNN 대신 Transformer/멀티모달(멀티카메라 BEV 등)이 기본 요구다.
  3. 출력: 조향 회귀 대신 궤적·웨이포인트 생성(회귀형 vs Diffusion/Flow 생성형 비교)이 업무 표준이다.
  4. 규모: "대규모 학습 경험"(모티프 E2E/VLA 필수, 모비스 우대)을 노트북 학습으로는 보여줄 수 없다.
  5. 배포: TensorRT, 양자화, 지연 예산 언급이 반복적으로 나온다.
- 보강하면 관련성이 크게 높아질 항목(공고 문구에서 역산): (a) 같은 실험을 NAVSIM 또는 CARLA Bench2Drive로 이식, (b) 출력을 궤적으로 바꾸고 회귀형 vs 생성형 플래너 비교, (c) closed-loop RL 파인튜닝·보상 설계 추가(모티프 Planning 업무), (d) ONNX/TensorRT 변환과 추론 지연 측정. 이는 공고 문구에서 끌어낸 추론이고, 채용 담당자의 직접 발언은 아니다.

### Gaps
- 한국 기업 채용 담당자가 "시뮬레이터 소규모 프로젝트"를 어떻게 평가하는지에 대한 직접 발언(인터뷰, 기술 블로그)은 찾지 못했다.
- MetaDrive 경험을 명시적으로 언급한 국내 공고는 찾지 못했다.

---

## 4. 진입 장벽이 낮은 신입·리서치 엔지니어·인턴 자리가 있는가

### Takeaway
있지만 **대부분 석사 이상을 조건으로 하거나 2026년 회차가 이미 마감됐다.** 학사 신입에게 실제로 열렸던 E2E 관련 경로는 **라이드플럭스 '자율주행 AI 모델 Engineer (신입)'**(2026-09-27 마감)과 **과기정통부 2026 자율주행 AI 챌린지(E2E 드라이빙 과제, 15개 기업 채용연계, 누구나 3~4인 팀)**가 확인된다. 지금 열려 있는 저연차 E2E 자리는 포티투닷 MS/PhD 인턴뿐이다.

### Cited Findings
- **포티투닷 [MS/PhD Intern] AI Engineer (정규직 전환형)**: 자격 "석사·박사과정 졸업 예정자 및 기졸업자, 또는 경력 1년 미만", 3개월 풀타임, 평가 결과에 따라 정규직 전환을 검토한다. 전형은 서류 → 코딩테스트 → 1차(화상 1시간) → 2차(약 3시간)다. PyTorch나 논문 요건은 명시되지 않았다. 2026-07-20에 게시됐고 마감일은 없으며 "Apply Now"가 표시돼 있다. — [42dot 공식](https://www.42dot.ai/en/careers/open-roles/c4af7536-c24f-4754-9fe9-d92d237403f3)
- **카카오모빌리티 [집중채용] 자율주행 Research Engineer (Internship)**: 신입, 석사 이상, 2026-09-08 게시, (~09/28) 마감. — [catch 570231](https://m.catch.co.kr/NCS/RecruitInfoDetails/570231)
- **라이드플럭스 2026 하반기 엔지니어 모집**: '자율주행 AI 모델 Engineer (신입)' 포함, 마감 2026-09-27. 검색 요약상 업무는 E2E 주행 모델(미래 경로 예측), 우대는 센서 데이터 모델 개발과 실차 데이터 수집·검증 경험이다. 원문은 직접 열람하지 못했다. — [inthiswork](https://inthiswork.com/archives/393239)
- 라이드플럭스는 과거(2024-08)에도 신입 자율주행 SW 엔지니어를 두 자릿수로 뽑았고, 겨울 방학 인턴(SW Engineer, 인지 유닛 AI/ML 포함)을 정기적으로 운영한다. — [ZDNet 2024-08-30](https://zdnet.co.kr/view/?no=20240830103947); [서울대 CSE 공지](https://cse.snu.ac.kr/community/notice/24393)
- 현대모비스 연구장학생(석·박사 재학생, 2025 상반기, 마감): 자율주행 판단 로직 DL/ML, 시뮬레이터(CARLA/LGSVL) 필수, IL/RL 이해 우대. — [현대모비스 seq=2591](https://careers.mobis.com/jobs-view?seq=2591)
- **과기정통부 '2026 자율주행 인공지능 챌린지'**: 모션 플래닝, 주변 미래 궤적 예측, **E2E 드라이빙**("카메라 화면만으로 주행 경로를 생성하는 AI 모델") 3개 과제, 상금 총 2,250만 원(9팀), "국내 선도기업 15곳 채용연계 프로그램", 참가 자격은 3~4인 팀이면 누구나, 모집 7/1~31, 본대회 8/10~9/23. 2026년 회차는 끝났다. — [뉴스1 2026-07-01](https://www.news1.kr/it-science/general-science/6213896); [데일리안](https://www.dailian.co.kr/news/view/1662116/)
- 포티투닷 일반 정규직 Physical AI Engineer의 최소선은 "학사 + 2년 또는 상응 역량"이다. 석사가 필수가 아닌, 확인된 유일한 E2E 플래닝 정규직이었다(2026-10-02 마감). — [freehire](https://freehire.me/jobs/physical-ai-engineer-42dot-7pgl6w6r)

### Inferences
- 학사 졸업 직후라면 현실적인 경로는 세 가지다. (1) 라이드플럭스 같은 스타트업 신입 공채(연 1회 하반기 패턴), (2) 정부 챌린지 E2E 트랙 수상 → 채용연계, (3) 대학원 진학 후 포티투닷·카카오 석사 인턴 전환. 포트폴리오는 (1)·(2)에서 가장 효과가 클 것으로 보인다.
- 2026년 회차 패턴(라이드플럭스 9월, 카카오 9월, 포티투닷 7월, 정부 챌린지 7월)으로 보면 **2027년 여름~가을**이 다음 저연차 채용 창구일 가능성이 높다. 패턴에 근거한 추정이다.

### Gaps
- 2026-12-01 기준 학사 신입에게 열린 E2E 직무 공고는 찾지 못했다.
- 정부 챌린지 채용연계 15개 기업 명단과 2026 대회에 쓴 시뮬레이터·데이터 형식은 확인하지 못했다. 대회 데이터는 종료 후 ETRI 플랫폼에 공개될 예정이라는 검색 요약만 있다. — [데일리안](https://www.dailian.co.kr/news/view/1662116/)

---

## 5. 2025~2026 국내 E2E 전환 동향과 채용 수요에 대한 함의

### Takeaway
**현대차그룹(아트리아 AI), 카카오모빌리티, 현대모비스가 E2E/데이터 중심 전환을 공식화**했다. 스타트업(모티프드라이브)과 기존 LiDAR·인지 회사(뷰런)도 E2E·VLA 직무를 냈다. 수요는 실재하지만 **양산 실차 경험을 가진 경력직, 석·박사 연구자, 배포 최적화 인력에 집중**돼 있다.

### Cited Findings
- **현대차그룹/포티투닷 (Atria AI)**: 2026-09-11 '자율주행 미디어 데이'에서 아트리아 AI 로드맵을 공개했다. AVP본부와 포티투닷이 함께 개발하는 E2E 시스템으로, 카메라·레이더·내비 입력에서 조향·가감속 명령을 내고 규칙 입력 대신 주행 데이터로 학습한다. 2028년 상반기 엔비디아 기반 L2+, **2029년 하반기 아트리아 AI 기반 L2++ 양산**이 목표다. **VLA를 병행 개발 중이며 현재 시뮬레이션 검증 단계**다. — [모터매거진](https://www.motormag.co.kr/news/articleView.html?idxno=22094); [스포츠월드](https://www.sportsworldi.com/newsView/20260913508283?OutUrl=google); [네이트/서울 도심 아트리아](https://news.nate.com/view/20260913n04365)
- 2026-01-13 전 엔비디아 부사장 박민우가 AVP본부장 겸 포티투닷 대표로 영입됐다. AVP·포티투닷·모셔널은 역할을 나눠 L4로 통합한다는 구상이다. — [헤럴드경제/다음](https://v.daum.net/v/20260115113037451)
- 2026-07 권정현 부사장(인식·딥러닝 경력)이 AVP본부 자율주행개발센터장으로 합류했다(검색 요약). — [스타뉴스](https://www.starnewskorea.com/business-life/2026/07/30/2026073010453316627)
- 검색 요약에 현대차가 "자율주행 개발 체계도 E2E 기반으로 재편했다"는 보도 문구가 있었다. 원문 기사와 날짜는 직접 확인하지 못했다(아시아투데이 2026-06-23 AVP 조직개편 기사로 추정). — [아시아투데이](https://www.asiatoday.co.kr/kn/view.php?key=20260623010007912)
- **카카오모빌리티**: 2026-01 '피지컬 AI 부문'을 신설했고 부문장은 김진규(웨이모 출신)다. 2026-03 E2E 인재를 5년 이상 경력 중심으로 무제한 채용한다고 발표했다. 2026-08-27 AME 2026에서 "연말에는 E2E 모델을 실제 차에 넣어 공도에서 돌릴 수 있을 정도까지 갈 것"이라고 밝혔다. 강남 심야 자율주행(서울자율차 6대)의 가동률은 84.2%다. — [AI타임스](https://www.aitimes.com/news/articleView.html?idxno=208129); [바이라인네트워크](https://byline.network/2026/08/28_2918273/)
- **현대모비스**: VLA 공고의 조직 소개에 "룰 기반 개발에서 데이터 중심 AI 개발로 전환하여 Lv2++ 수준의 딥러닝 자율주행 기술"을 개발한다고 적혀 있다. — [현대모비스 seq=3935](https://careers.mobis.com/jobs-view?seq=3935)
- **모티프드라이브**: 2024-08 설립(venturesquare 기준, freehire 공고에는 2024-10로 표기돼 **불일치**). CEO 조석환(현대차·LG전자·스트라드비젼 ADAS 양산 경력). 2026-10 65억 원 투자 유치(MYSC 등). E2E(실시간 주행)와 VLAM(맥락 해석)을 결합하고, 월드 모델로 희귀 시나리오를 재현한다. 2027-01 글로벌 OEM·Tier1 대상 실차 시연 예정. — [벤처스퀘어 2026-10-14](https://www.venturesquare.net/1119889/); [freehire](https://freehire.me/jobs/planning-engineer-ju-motipeudeuraibeu-27xuap25)
- **뷰런테크놀로지**(LiDAR 인지 회사): "End-to-End AV 2.0"용 VLA·월드 모델 직무를 2026-10에 게시했다. — [freehire](https://freehire.me/jobs/ai-engineer-e2e-jayuljuhaeng-byureontekeunolroji-2ip3khen)
- **라이드플럭스**: 2026 하반기 공채에 E2E 주행 모델 신입 직무를 넣었다(검색 요약). — [inthiswork](https://inthiswork.com/archives/393239)
- **스트라드비젼**: 2026-11 집중채용에서 인지를 넘어 경로 계획·제어로 확장했고 입사 보너스 2,000만 원을 걸었다. E2E 전략 언급은 없다. — [메트로신문](https://www.metroseoul.co.kr/article/20261029500163)
- **정부**: 과기정통부 2026 자율주행 AI 챌린지에 E2E 드라이빙 과제를 신설하고 E2E 데이터 구축 가이드라인을 마련했다(검색 요약). — [뉴스1](https://www.news1.kr/it-science/general-science/6213896); [데일리안](https://www.dailian.co.kr/news/view/1662116/)
- 인재 경쟁: 완성차, 테슬라, 플랫폼, 반도체·클라우드·로봇 기업이 같은 인재군을 놓고 경쟁하며 "양산차 적용 경력자는 제한적"이라는 업계 보도가 있다(검색 요약, 원문 미열람). — [아이뉴스24](https://m.inews24.com/v/2011039)
- 모셔널(현대차 계열, 미국)도 ML 기반 E2E로 단계적으로 전환하는 로드맵을 갖고 있다는 검색 요약이 있다(원문 미확인). 반면 모셔널 CEO는 카메라 단독 방식을 거부하고 30개 이상 센서를 쓴다고 밝혔다. — [헤럴드경제/다음](https://v.daum.net/v/20260115113037451)

### Inferences
- 수요 구조: E2E 전환을 공식화한 곳(현대차그룹, 카카오, 모비스)은 모두 **경력 3~20년, 실차 경험**을 채용 조건으로 내걸었다. 학습형 주행 인력은 국내에서 아직 공급이 얇고, 기업은 먼저 리더급·경력직을 확보하는 단계로 보인다. 신입 대량 채용 단계는 아니다.
- 저연차 기회는 (a) 스타트업(모티프드라이브, 라이드플럭스, 뷰런)과 (b) 대기업 석·박사 인턴 전환형에서 나온다. 2029년 양산 목표(현대차) 전후로 데이터·평가·시뮬레이션·배포 직무가 늘어날 가능성이 있다. 아직 일어나지 않은 미래에 대한 추정이다.
- 포티투닷 ML 리드 직무가 Sunnyvale에 집중된 점을 보면, 국내 E2E 핵심 모델링 일부는 미국 조직과 나눠 맡는 구조일 수 있다(추정).

### Gaps
- 네이버랩스의 E2E 주행 전환 여부를 뒷받침하는 공식 자료는 찾지 못했다. ECCV 2026 논문 23편 중 자율주행 미지 객체 인식 연구가 있다는 보도만 확인됐다. — [바이라인네트워크](https://byline.network/?p=9004111222617179)
- 국내 E2E 인력의 수요·공급 수치(필요 인원, 연봉 수준)를 다룬 공식 통계는 찾지 못했다.
- 카카오모빌리티가 2026년 말 E2E 공도 시험 목표를 달성했는지는 2026-12-01 기준으로 확인하지 못했다.
