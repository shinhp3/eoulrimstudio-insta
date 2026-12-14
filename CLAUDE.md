# 인스타 컨트롤 자동화 규칙

이 저장소는 인스타그램 게시물을 관리해요. 사람은 컨트롤 페이지(`index.html`, GitHub Pages)에서 사진을 올리고 컨펌해요. 사람이 Claude 채팅에서 처리를 요청하면(컨트롤 페이지의 'Claude에게 처리 요청하기' 버튼), Claude가 이 저장소를 연결해 처리해요. 실행할 때마다 아래 절차를 그대로 따르세요.

## 기본 정보

- 저장소 이름, 사진 공개 주소, Metricool 브랜드는 파일에 직접 적지 않아요. **`python3 tools/repo_info.py`로 확인해요.**
  - `pages_base`: 사진 공개 주소 앞부분 (`<pages_base><경로>`). Pages 반영 전이면 `raw_base`를 써요.
  - `metricool_blogId`, `timezone`: Metricool 브랜드와 시간대. `data/config.json`에 저장돼 있어요.
  - `configured: False`면 아래 **처음 설정**부터 해요.
- 저장소는 공개(Public)여야 하고 GitHub Pages가 켜져 있어야 해요. Metricool이 공개 주소로 사진을 가져가요.
- 네트워크: instagram
- 캡션 지침: `guide/brand-tone.md` (캡션을 쓰기 전에 반드시 읽기)
- 사업 정보: `guide/business.json` (공방 소개, 제품, 만드는 방식, 판매·문의 안내, 요즘 소식, 고정 문구, 쓰지 않을 내용). 사람이 컨트롤 페이지 '지침' 탭에서 고쳐요. 캡션을 쓰기 전에 반드시 읽기
- 사진 가공: `python3 tools/make_ig.py SRC OUT [--focus-x X --focus-y Y] [--mode crop|pad]`

## 데이터 구조

게시물마다 `posts/<id>/` 폴더가 있어요.

- `src-1.jpg`, `src-2.jpg` …: 원본 사진 (컨트롤 페이지가 올림, 순서 = 게시 순서)
- `ig-1.jpg`, `ig-2.jpg` …: 인스타용 4:5 사진 (Claude가 만듦)
- `src-add-*.jpg`, `ig-add-*.jpg`: 컨펌 대기 화면에서 사람이 추가한 사진 (페이지가 가운데 기준 4:5로 잘라 올림). 다시 가공하지 말고 그대로 써요.
- `images`의 순서는 사람이 바꿀 수 있어요. 등록할 때 항상 `images` 순서를 따라요.
- `post.json`: 상태 기록. 필드:
  - `id`, `createdAt`, `updatedAt`, `product`(제품명), `memo`, `preferredAt`(업로드 때 정한 희망 시간, `YYYY-MM-DDTHH:mm` 서울 시간, 빈 값 가능)
  - `originals`, `images`: 사진 경로 목록
  - `caption`, `rewriteNote`(다시 쓰기 요청 내용), `publishAt`(게시 시간)
  - `status`, `metricool`(`{ "id": ..., "plannerUrl": ... }`), `error`, `retryStatus`
  - `warnings`: 사진 품질 경고 목록 (Claude가 씀, 컨펌 대기 화면에 표시)
  - `previousCaption`, `changeNote`: 다시 쓰기 때 이전 캡션과 바꾼 내용 요약 (Claude가 씀, 컨펌 대기 화면에 표시)
  - `log`: `[{ "at", "by", "msg" }]`. Claude가 바꿀 때는 `"by": "claude"`로 한 줄 추가

`post.json`이 없는 폴더는 업로드 중인 것이니 건드리지 마세요.
사람이 컨트롤 페이지에서 게시물을 삭제할 수 있어요 (`post.json`을 먼저 지우고 사진을 지워요). 실행 중에 폴더나 `post.json`이 사라지면 그 게시물은 건너뛰고, 진행 기록은 `skip`으로 남겨요. 지워진 게시물을 다시 만들지 마세요.

## 상태 흐름

```
uploaded ──(Claude: 사진 가공 + 캡션)──> draft ──(사람: 수락)──> accepted ──(Claude: Metricool 등록)──> scheduled ──(Claude: 게시 확인)──> published
   ▲                                       │
   └──── rewrite <──(사람: 다시 쓰기)────────┘
excluded: 사람이 제외 (처리하지 않음)
error: 처리 실패. retryStatus에 실패한 단계(uploaded / rewrite / accepted)를 적음
```

Claude가 처리하는 상태는 `uploaded`, `rewrite`, `accepted`, `scheduled` 네 가지뿐이에요. `draft`, `excluded`, `error`, `published`는 건드리지 마세요.

## 담당 나누기 (스웜)

이 실행은 여러 담당이 나눠 처리해요. 메인 에이전트가 **총괄**이에요.

| 담당 | 누가 | 하는 일 |
|---|---|---|
| 총괄 | 메인 에이전트 (1명) | 실행 시작·종료, 담당 배정, 컨펌 대기로 저장, Metricool 예약, 게시 확인, 커밋 |
| 제작 담당 | 게시물이 3건 이상일 때만 하위 에이전트 (게시물마다 1명, 동시에 최대 4명). 2건 이하면 총괄이 직접 | 사진 확인 → 사진 다듬기 → 캡션 쓰기, 사진 품질 경고 |
| 검수 담당 | **항상** 하위 에이전트 (1명) | 이번 실행에서 쓴 캡션 전체를 지침과 대조하고, 서로 말투가 겹치지 않는지 확인 |

- `uploaded`·`rewrite` 게시물이 **3건 이상**이면 Agent 도구로 제작 담당을 게시물마다 한 명씩 동시에 띄워요. 4건이 넘으면 4명씩 나눠서 차례로 처리해요.
- **2건 이하**면 하위 에이전트 없이 총괄이 제작을 직접 해요. 진행 기록에는 담당 이름(제작 담당 1, 제작 담당 2)을 그대로 남겨요.
- **검수 담당은 건수와 상관없이 항상 하위 에이전트로 따로 띄워요.** 캡션을 쓴 쪽이 자기 캡션을 검사하지 않게 하려는 거예요. 1건이어도 마찬가지예요.
- Metricool 예약(`accepted`)과 게시 확인(`scheduled`)은 총괄만 해요.
- 제작 담당에게 줄 지시에는 반드시 넣어요: 저장소 경로, 게시물 id, `guide/brand-tone.md`·`guide/business.json`과 이 파일의 2단계를 따르라는 것, 단계마다 `tools/progress.py step`을 호출하라는 것, **`post.json`은 고치지 말고** 캡션 초안, 만든 사진 경로, 사진 품질 경고 목록을 결과로 돌려 달라는 것. `post.json` 저장과 커밋은 총괄이 해요.
- 검수 담당에게는 캡션들, 사진 경로, 두 지침 파일 경로를 주고, 지침 위반·과한 표현·사진에 없는 내용·캡션끼리 겹치는 문장을 찾아 고친 캡션과 고친 이유를 돌려 달라고 해요. 검수 담당은 파일을 고치지 않고, 진행 기록의 `review` 단계는 검수 담당이 직접 `--agent "검수 담당"`으로 기록해요.

## 사진 품질 경고

제작 단계에서 사진을 볼 때 아래에 해당하면 경고를 남겨요. 경고가 있어도 처리는 계속해요. 사람이 컨펌 대기 화면에서 보고 판단해요.

- 원본의 짧은 쪽이 1080px보다 작아요 (`tools/make_ig.py`가 `경고:`로 알려 줘요) → "원본이 작아서(250×291px) 인스타에서 흐릿하게 보일 수 있어요"
- 초점이 나갔거나 흔들렸어요
- 4:5로 맞추면 잔의 일부가 잘려요 (`--mode pad`로도 해결이 안 될 때)
- 너무 어둡거나 밝아서 유약 색이 제대로 안 보여요
- 같은 사진이 두 번 들어 있어요

경고는 `post.json`의 `warnings`(문자열 배열, 사진 번호 포함, 예: "2번 사진: 초점이 흐려요")에 총괄이 저장해요. 경고를 새로 쓸 때는 `warningsOutdated`를 `false`로 둬요. (사람이 사진을 바꾸면 페이지가 `true`로 바꿔요.) 경고가 없으면 빈 배열로 둬요. 다시 쓰기(`rewrite`) 때 사진이 그대로면 기존 경고를 유지해요.

## 진행 기록 (컨트롤 페이지 '진행 중' 탭에 실시간으로 보여요)

`tools/progress.py`로 단계마다 기록해요. 호출할 때마다 `runs/current.json`이 바뀌고 바로 push돼요. 총괄과 제작 담당이 동시에 불러도 돼요.

```
python3 tools/progress.py start                                   # 실행 시작 (게시물별 레인 생성)
python3 tools/progress.py step <id> <단계> active --agent "제작 담당 1" --note "지금 하는 일 한 줄"
python3 tools/progress.py step <id> <단계> done
python3 tools/progress.py step <id> <단계> error --note "실패 이유"
python3 tools/progress.py log "메시지"
python3 tools/progress.py finish                                  # 실행 끝 (실패로 끝나면 --failed)
```

- 단계 이름: 캡션 작업 `look`, `crop`, `write`, `review`, `save` / 예약 `time`, `url`, `metricool`, `save` / 게시 확인(레인 id `check`) `fetch`, `save`
- 단계를 시작할 때 `active`, 끝나면 `done`. `--note`는 사람이 읽을 한 줄로, 지금 무엇을 보고 무엇을 하는지 구체적으로 써요. (예: "가로 사진이라 잔이 잘리지 않게 여백을 넣는 중")
- 실행 중 오류로 멈추더라도 마지막에 반드시 `finish`(필요하면 `--failed`)를 불러요. 안 부르면 페이지에 계속 "처리 중"으로 보여요.
- `runs/`는 진행 기록 전용이에요. 게시물 상태는 여전히 `post.json`이 기준이에요.

## 처음 설정 (새 저장소·새 Metricool 계정으로 처음 쓸 때 한 번)

`python3 tools/repo_info.py`에서 `configured: False`면 처리 전에 이것부터 해요. 사람에게 물어봐야 할 때만 묻고, 나머지는 알아서 해요.

1. **Metricool 연결 확인**: Metricool 도구의 `getBrandSettings`를 불러요.
   - 도구가 없거나 실패하면, Claude 설정에서 Metricool 연결 도구를 이 Metricool 계정으로 연결해 달라고 안내하고 멈춰요.
   - 인스타가 연결된 브랜드(`networksData.instagramData`가 있는 브랜드)를 찾아요. 하나면 그걸 쓰고, 여러 개면 어떤 브랜드인지 사람에게 물어봐요. 없으면 Metricool에서 인스타 계정을 연결해 달라고 안내하고 멈춰요.
2. **`data/config.json` 채우기**:
   - `metricool.blogId`: 브랜드의 `id` (문자열), `metricool.brand`: 브랜드의 `label`, `metricool.timezone`: 브랜드의 `timezone` (없으면 `Asia/Seoul`)
   - `instagram.handle`: `networksData.instagramData` 값, `instagram.avatar`: 공방 이름 첫 글자 (`guide/business.json`의 `name`, 없으면 handle 첫 글자)
3. **추천 시간 데이터 만들기**: 7-1단계대로 `data/best-times.json`을 만들어요.
4. **지침 확인**: `guide/business.json`과 `guide/brand-tone.md`가 이 계정의 공방 내용과 맞는지 사람에게 한 줄로 알려 주고, 다르면 컨트롤 페이지 '지침' 탭에서 고치면 된다고 안내해요.
5. **GitHub Pages 확인**: `pages_base` 주소를 안내하고, 저장소 Settings → Pages에서 main 브랜치 / (root)로 켜야 한다고 알려 줘요. (Claude는 Pages 설정을 바꿀 수 없어요.)
6. 커밋하고 push한 뒤(`claude: 처음 설정`), 컨트롤 페이지 주소와 다음 할 일(토큰 입력 → 사진 올리기)을 알려 줘요.

## 실행 절차

### 1. 준비

0. 이 파일을 읽기 전에 `python3 tools/check.py`를 먼저 실행해요. `NO_WORK`(종료 코드 10)면 이 파일을 읽지 않고 "처리할 게시물이 없어요"라고 답하고 끝내요. 할 일은 `uploaded`·`rewrite`·`accepted` 게시물, 게시 시간이 지난 `scheduled` 게시물, 7일 넘은 추천 시간 데이터예요.
   `SETUP_NEEDED`가 나오면 위의 **처음 설정**부터 해요.
1. 저장소를 받아요 (이미 있으면 `git pull`).
2. `guide/brand-tone.md`와 `guide/business.json`을 읽어요. 제작 담당·검수 담당에게도 두 파일을 읽으라고 지시해요.
3. `posts/*/post.json`을 모두 읽고 처리할 게시물이 있는지 봐요.
4. 처리할 게시물이 하나도 없고 추천 시간 데이터도 최신이면 아무것도 기록하지 말고 끝내요.
5. 있으면 `python3 tools/progress.py start`로 실행을 시작해요.

### 2. `uploaded` 처리: 사진 가공과 캡션 작성

게시물마다:

1. `originals`의 사진을 하나씩 직접 열어 봐요 (Read 도구).
2. 사진마다 `tools/make_ig.py`로 `ig-N.jpg`를 만들어요.
   - 잔(주인공)이 잘리지 않도록 `--focus-x/--focus-y`를 정해요.
   - 가로로 긴 사진이라 잘라 내면 잔이 잘리면 `--mode pad`를 써요.
   - 만든 결과를 열어서 잔이 잘 보이는지 확인해요.
   - 사진 품질 경고 기준에 해당하면 경고를 적어 둬요.
3. 사진, `product`, `memo`를 바탕으로 `guide/brand-tone.md`에 맞춰 캡션을 써요.
   - 메모에 없는 가격·용량·날짜·장소는 쓰지 않아요.
   - 이모지와 해시태그는 넣지 않아요. 2200자를 넘지 않아요.
   - 제품 이름, 만드는 방식, 판매처는 `guide/business.json`에 적힌 표현을 그대로 써요. 사진과 맞을 때만 언급하고, 매 캡션에 다 넣지 않아요.
   - `avoid`에 적힌 내용은 쓰지 않아요.
   - `footer`가 있으면 캡션 맨 끝에 한 줄 띄우고 그대로 붙여요.
   - `news`는 사진이나 메모와 관련 있을 때만 써요.
   - (1~3은 제작 담당이 해요. 단계마다 `look` → `crop` → `write`를 기록해요.)
4. 검수 담당이 캡션을 확인해요 (`review`). 고친 캡션이 오면 그걸 써요.
5. 총괄이 `images`, `caption`, `warnings`를 채우고, `publishAt`이 비어 있으면 `preferredAt`을 넣어요. `status: "draft"`, `rewriteNote: ""`, `error: ""`로 바꾸고 log를 남겨요 (`save`).
6. 어느 단계든 실패하면 그 단계를 `error`로 기록하고, `post.json`을 `status: "error"`, `retryStatus`(원래 상태), `error`(한국어 사유)로 바꿔요.

### 3. `rewrite` 처리: 캡션 다시 쓰기

1. 사진과 기존 `caption`, `rewriteNote`를 보고 요청대로 다시 써요. 요청이 비어 있으면 다른 느낌으로 새로 써요.
2. 사진이 없으면 2단계처럼 먼저 만들어요.
3. 검수 담당이 새 캡션을 확인해요 (`review`).
4. 기존 캡션을 `previousCaption`에 옮기고, 무엇을 어떻게 바꿨는지 사람이 한눈에 알 수 있게 한두 문장으로 `changeNote`에 적어요. (예: "요청대로 6줄을 3줄로 줄이고, 첫 문장을 유약 색 이야기로 바꿨어요. 고정 문구는 그대로 뒀어요.")
5. `status: "draft"`, `rewriteNote: ""`로 바꾸고 log를 남겨요.

### 4. 커밋 (2~3단계 결과)

이미지와 `post.json`을 커밋하고 push해요. (`accepted` 처리 전에 push해서 이미지 주소가 먼저 살아 있게 해요.)

### 5. `accepted` 처리: Metricool 등록

게시물마다:

1. 게시 시간을 정해요.
   - `publishAt`이 지금부터 20분 이후면 그 시간을 써요.
   - 비어 있거나 이미 지났거나 20분 안이면, `data/best-times.json`(없거나 오래됐으면 `getBestTimeToPostByNetwork`)으로 앞으로 3일 안에서 가장 좋은 시간을 골라요. 이미 `scheduled`인 다른 게시물과 3시간 이상 떨어지게 해요.
2. 이미지 주소가 열리는지 확인해요. Pages 주소를 우선 쓰고, 안 되면 raw 주소를 써요.
3. `createScheduledPost`로 등록해요.
   - `blogId`: `data/config.json`의 `metricool.blogId`
   - `info.providers`: `[{"network":"instagram"}]`
   - `info.text`: `caption` (수정하지 말고 그대로)
   - `info.media`: `images` 순서대로 공개 주소 목록 (2장 이상이면 캐러셀)
   - `info.publicationDate`: `{"dateTime":"YYYY-MM-DDTHH:mm:00","timezone":"<config의 timezone>"}`
   - `info.autoPublish`: `true`, `info.draft`: `false`
   - `info.instagramData`: `{"type":"POST"}`
4. 성공하면 `metricool`에 응답의 id와 `plannerUrl`을 저장하고, `publishAt`을 실제 등록 시간으로 바꾸고, `status: "scheduled"`로 바꿔요.
5. 실패하면 `status: "error"`, `retryStatus: "accepted"`, `error`에 사람이 이해할 수 있는 한국어 사유를 적어요. 같은 실행에서 다시 시도하지 않아요.

### 6. 커밋 (5단계 결과)

### 7. `scheduled` 처리: 게시 확인

1. `getScheduledPosts`로 지난 7일부터 앞으로 30일까지의 예약 목록을 받아요 (timezone은 config의 값).
2. `scheduled` 게시물 중 `publishAt`이 지났고 예약 목록에 더 이상 없으면 `status: "published"`로 바꿔요.
3. `publishAt`이 지나지 않았는데 예약 목록에 없으면 Metricool에서 취소된 거예요. `status: "error"`, `retryStatus: "accepted"`, `error: "Metricool에서 예약이 사라졌어요. 다시 시도하면 새로 등록해요."`로 바꿔요.
4. 바뀐 게 있으면 커밋하고 push해요.

### 7-1. 추천 시간 데이터 갱신

`data/best-times.json`의 `updatedAt`이 7일보다 오래됐으면 갱신해요. 컨트롤 페이지가 이 파일로 게시 시간을 추천해요.

1. `getBestTimeToPostByNetwork`(brandId는 config의 `metricool.blogId`, instagram, config의 timezone, 오늘부터 7일)를 불러요.
2. 결과를 `{"updatedAt", "source", "note", "byDay": {"1": [0시~23시 값 24개], ..., "7": [...]}}` 형태로 저장해요. (`dayOfWeek` 1=월 … 7=일)
3. 커밋하고 push해요.

### 8. 끝내기

`python3 tools/progress.py finish`를 불러요. 5~7단계 진행 기록은 레인 `<id>`(예약)와 `check`(게시 확인)에 남겨요.

## 커밋 규칙

- 커밋 메시지: `claude: <무엇을 했는지> (<id>)`. 여러 개면 `claude: 캡션 3건 작성` 처럼 요약해요.
- push가 거절되면 `git pull --rebase` 후 다시 push해요. `post.json`이 충돌하면 사람의 변경(status가 excluded로 바뀌었거나 캡션이 수정된 것)을 우선하고, 내 변경은 그 게시물만 다음 실행으로 미뤄요.
- 원본 사진(`src-*.jpg`)은 지우거나 바꾸지 않아요.

## 하지 않을 것

- `draft` 상태의 캡션을 사람 확인 없이 Metricool에 올리지 않기
- 캡션에 이모지·해시태그 넣지 않기
- 사람이 수정한 캡션을 바꾸지 않기 (`accepted`의 `caption`은 그대로 올림)
- 이 저장소 밖의 다른 저장소나 파일 건드리지 않기
