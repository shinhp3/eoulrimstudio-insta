# eoulrimstudio-insta 자동화 규칙

이 저장소는 어울림 스튜디오 인스타그램 게시물을 관리해요. 사람은 컨트롤 페이지(`index.html`, GitHub Pages)에서 사진을 올리고 컨펌해요. Claude는 예약 작업으로 이 저장소를 주기적으로 처리해요. 실행할 때마다 아래 절차를 그대로 따르세요.

## 기본 정보

- 저장소: `shinhp3/eoulrimstudio-insta` (branch `main`, 공개)
- 이미지 공개 주소: `https://shinhp3.github.io/eoulrimstudio-insta/<경로>`
  (Pages 반영 전이면 `https://raw.githubusercontent.com/shinhp3/eoulrimstudio-insta/main/<경로>`)
- Metricool 브랜드: `eoulrimstudio` (blogId `8350716`), 시간대 `Asia/Seoul`, 네트워크 instagram
- 캡션 지침: `guide/brand-tone.md` (캡션을 쓰기 전에 반드시 읽기)
- 사진 가공: `python3 tools/make_ig.py SRC OUT [--focus-x X --focus-y Y] [--mode crop|pad]`

## 데이터 구조

게시물마다 `posts/<id>/` 폴더가 있어요.

- `src-1.jpg`, `src-2.jpg` …: 원본 사진 (컨트롤 페이지가 올림, 순서 = 게시 순서)
- `ig-1.jpg`, `ig-2.jpg` …: 인스타용 4:5 사진 (Claude가 만듦)
- `post.json`: 상태 기록. 필드:
  - `id`, `createdAt`, `updatedAt`, `product`(제품명), `memo`, `preferredAt`(업로드 때 정한 희망 시간, `YYYY-MM-DDTHH:mm` 서울 시간, 빈 값 가능)
  - `originals`, `images`: 사진 경로 목록
  - `caption`, `rewriteNote`(다시 쓰기 요청 내용), `publishAt`(게시 시간)
  - `status`, `metricool`(`{ "id": ..., "plannerUrl": ... }`), `error`, `retryStatus`
  - `log`: `[{ "at", "by", "msg" }]`. Claude가 바꿀 때는 `"by": "claude"`로 한 줄 추가

`post.json`이 없는 폴더는 업로드 중인 것이니 건드리지 마세요.

## 상태 흐름

```
uploaded ──(Claude: 사진 가공 + 캡션)──> draft ──(사람: 수락)──> accepted ──(Claude: Metricool 등록)──> scheduled ──(Claude: 게시 확인)──> published
   ▲                                       │
   └──── rewrite <──(사람: 다시 쓰기)────────┘
excluded: 사람이 제외 (처리하지 않음)
error: 처리 실패. retryStatus에 실패한 단계(uploaded / rewrite / accepted)를 적음
```

Claude가 처리하는 상태는 `uploaded`, `rewrite`, `accepted`, `scheduled` 네 가지뿐이에요. `draft`, `excluded`, `error`, `published`는 건드리지 마세요.

## 실행 절차

### 1. 준비

1. 저장소를 받아요 (이미 있으면 `git pull`).
2. `guide/brand-tone.md`를 읽어요.
3. `posts/*/post.json`을 모두 읽고 처리할 게시물이 있는지 봐요. 없으면 7단계(게시 확인)만 하고 끝내요.

### 2. `uploaded` 처리: 사진 가공과 캡션 작성

게시물마다:

1. `originals`의 사진을 하나씩 직접 열어 봐요 (Read 도구).
2. 사진마다 `tools/make_ig.py`로 `ig-N.jpg`를 만들어요.
   - 잔(주인공)이 잘리지 않도록 `--focus-x/--focus-y`를 정해요.
   - 가로로 긴 사진이라 잘라 내면 잔이 잘리면 `--mode pad`를 써요.
   - 만든 결과를 열어서 잔이 잘 보이는지 확인해요.
3. 사진, `product`, `memo`를 바탕으로 `guide/brand-tone.md`에 맞춰 캡션을 써요.
   - 메모에 없는 가격·용량·날짜·장소는 쓰지 않아요.
   - 이모지와 해시태그는 넣지 않아요. 2200자를 넘지 않아요.
4. `images`, `caption`을 채우고, `publishAt`이 비어 있으면 `preferredAt`을 넣어요. `status: "draft"`, `rewriteNote: ""`, `error: ""`로 바꾸고 log를 남겨요.

### 3. `rewrite` 처리: 캡션 다시 쓰기

1. 사진과 기존 `caption`, `rewriteNote`를 보고 요청대로 다시 써요. 요청이 비어 있으면 다른 느낌으로 새로 써요.
2. 사진이 없으면 2단계처럼 먼저 만들어요.
3. `status: "draft"`, `rewriteNote: ""`로 바꾸고 log를 남겨요.

### 4. 커밋 (2~3단계 결과)

이미지와 `post.json`을 커밋하고 push해요. (`accepted` 처리 전에 push해서 이미지 주소가 먼저 살아 있게 해요.)

### 5. `accepted` 처리: Metricool 등록

게시물마다:

1. 게시 시간을 정해요.
   - `publishAt`이 지금부터 20분 이후면 그 시간을 써요.
   - 비어 있거나 이미 지났거나 20분 안이면, `getBestTimeToPostByNetwork`(instagram)로 앞으로 3일 안에서 가장 좋은 시간을 골라요. 이미 `scheduled`인 다른 게시물과 3시간 이상 떨어지게 해요.
2. 이미지 주소가 열리는지 확인해요. Pages 주소를 우선 쓰고, 안 되면 raw 주소를 써요.
3. `createScheduledPost`로 등록해요.
   - `blogId`: `8350716`
   - `info.providers`: `[{"network":"instagram"}]`
   - `info.text`: `caption` (수정하지 말고 그대로)
   - `info.media`: `images` 순서대로 공개 주소 목록 (2장 이상이면 캐러셀)
   - `info.publicationDate`: `{"dateTime":"YYYY-MM-DDTHH:mm:00","timezone":"Asia/Seoul"}`
   - `info.autoPublish`: `true`, `info.draft`: `false`
   - `info.instagramData`: `{"type":"POST"}`
4. 성공하면 `metricool`에 응답의 id와 `plannerUrl`을 저장하고, `publishAt`을 실제 등록 시간으로 바꾸고, `status: "scheduled"`로 바꿔요.
5. 실패하면 `status: "error"`, `retryStatus: "accepted"`, `error`에 사람이 이해할 수 있는 한국어 사유를 적어요. 같은 실행에서 다시 시도하지 않아요.

### 6. 커밋 (5단계 결과)

### 7. `scheduled` 처리: 게시 확인

1. `getScheduledPosts`로 지난 7일부터 앞으로 30일까지의 예약 목록을 받아요 (`timezone: Asia/Seoul`).
2. `scheduled` 게시물 중 `publishAt`이 지났고 예약 목록에 더 이상 없으면 `status: "published"`로 바꿔요.
3. `publishAt`이 지나지 않았는데 예약 목록에 없으면 Metricool에서 취소된 거예요. `status: "error"`, `retryStatus: "accepted"`, `error: "Metricool에서 예약이 사라졌어요. 다시 시도하면 새로 등록해요."`로 바꿔요.
4. 바뀐 게 있으면 커밋하고 push해요.

## 커밋 규칙

- 커밋 메시지: `claude: <무엇을 했는지> (<id>)`. 여러 개면 `claude: 캡션 3건 작성` 처럼 요약해요.
- push가 거절되면 `git pull --rebase` 후 다시 push해요. `post.json`이 충돌하면 사람의 변경(status가 excluded로 바뀌었거나 캡션이 수정된 것)을 우선하고, 내 변경은 그 게시물만 다음 실행으로 미뤄요.
- 원본 사진(`src-*.jpg`)은 지우거나 바꾸지 않아요.

## 하지 않을 것

- `draft` 상태의 캡션을 사람 확인 없이 Metricool에 올리지 않기
- 캡션에 이모지·해시태그 넣지 않기
- 사람이 수정한 캡션을 바꾸지 않기 (`accepted`의 `caption`은 그대로 올림)
- 이 저장소 밖의 다른 저장소나 파일 건드리지 않기
