# 설치 안내

이 파일들을 GitHub 저장소에 넣고, Claude에게 한 줄만 요청하면 인스타 컨트롤이 작동해요.
GitHub 계정과 Metricool 계정은 어떤 것이든 쓸 수 있어요.

## 준비물

- GitHub 계정
- Metricool 계정 (인스타그램 비즈니스·크리에이터 계정이 연결된 브랜드)
- Claude 계정 (GitHub 연결, Metricool 연결 도구가 켜진 상태)

## 1. 저장소 만들기 (사람)

1. GitHub에서 새 저장소를 **Public**으로 만들어요. 이름은 자유예요. (예: `my-insta`)
2. 이 묶음의 파일을 **폴더 구조 그대로** 저장소에 올려요.
   - 웹에서 올릴 때: 저장소 → Add file → Upload files → 압축을 푼 폴더 안의 파일과 폴더를 전부 끌어다 놓기
3. Settings → Pages → Source: **Deploy from a branch**, Branch: **main / (root)** → Save

컨트롤 페이지 주소는 `https://<GitHub 아이디>.github.io/<저장소 이름>/` 이에요.

## 2. 토큰 만들기 (사람)

GitHub → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token

- Repository access: **Only select repositories** → 방금 만든 저장소
- Permissions → **Contents: Read and write**
- 만든 토큰은 안전한 곳에 보관해요. 채팅에는 붙여 넣지 마세요.

## 3. Claude 연결 확인 (사람)

- Claude 설정에서 **GitHub**이 이 저장소를 볼 수 있는 계정으로 연결돼 있어야 해요.
- Claude 설정의 연결 도구에서 **Metricool**을 새 Metricool 계정으로 연결해요.

## 4. Claude에게 요청 (사람 → Claude)

Claude Code(claude.ai/code)에서 아래 문구의 `<GitHub 아이디>/<저장소 이름>`만 바꿔서 보내요.

```
인스타 처리해 줘. GitHub 저장소 <GitHub 아이디>/<저장소 이름>를 연결해서 python3 tools/check.py로 할 일을 확인하고, 할 일이 있으면 CLAUDE.md의 실행 절차대로 처리해 줘.
```

처음에는 Claude가 `CLAUDE.md`의 **처음 설정**을 해요.
- Metricool에서 인스타가 연결된 브랜드를 찾아 `data/config.json`을 채워요 (브랜드가 여러 개면 물어봐요).
- 추천 게시 시간 데이터를 만들어요.
- 컨트롤 페이지 주소를 알려 줘요.

## 5. 컨트롤 페이지 쓰기 (사람)

1. 컨트롤 페이지를 열고 2단계의 토큰을 넣어요.
2. **지침** 탭에서 공방 정보와 캡션 말투를 이 계정에 맞게 고쳐요.
3. **사진 올리기** → "올리고 Claude에서 처리하기" → 열린 Claude에서 보내기

이후로는 컨트롤 페이지의 버튼이 위 요청 문구를 저장소 이름까지 자동으로 채워서 열어 줘요.

## 파일 구성

| 경로 | 내용 |
|---|---|
| `index.html` | 컨트롤 페이지 (저장소 이름은 페이지 주소에서 자동으로 알아내요) |
| `CLAUDE.md` | Claude가 따르는 처리 절차 |
| `guide/business.json`, `guide/brand-tone.md` | 공방 정보와 캡션 말투 (컨트롤 페이지 '지침' 탭에서 수정) |
| `data/config.json` | Metricool 브랜드와 인스타 계정 이름 (처음 설정 때 Claude가 채움) |
| `tools/` | 사진 가공, 할 일 확인, 진행 기록, 저장소 정보 프로그램 |
| `assets/icons/` | 미리보기 아이콘 |
