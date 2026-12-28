# DRIVERS

브라우저에서 바로 달리는 실사풍 아케이드 레이싱. 모든 3D 모델, 텍스처, 하늘은 `blender/`의 스크립트로 직접 만듭니다.

- `src/game` 엔진(three.js), `src/app` 화면과 계정, 대전
- `server` Cloudflare Worker: 정적 파일, 회원가입/로그인, 저장, 순위표, 친구와 초대, 대전방(WebSocket)

## 맵

로스앤젤레스, 서울, 도쿄, 런던. 맵 하나는 `public/assets/maps/<id>`에 들어가고 `blender/maps/<id>`의 스크립트로 만듭니다. 새 맵이 지켜야 할 규칙은 `docs/world-contract.md`에 있습니다. 목록은 `src/app/maps.js`입니다.
코스 모양은 `blender/lapcheck.py`로 검사합니다(코너 수, 직선 비율, 반경, 경사). 도로 폭은 34 m입니다.
코스 모양을 바꾸면 `src/app/maps.js`의 `CIRCUITS`를 올리고 옛 기록을 비워야 합니다(`src/app/profile.js`, `server/accounts.js`).
맵 파일을 바꾼 뒤에는 `node blender/pack.mjs`로 `manifest.json`을 다시 만들어야 합니다.

## 글꼴

본문은 Wanted Sans, 제목은 그것을 좁고 비스듬하게 가공한 Drivers Display입니다. `scripts/fonts.py`가 `src/fonts`와 `src/styles/fonts.css`를 만듭니다. 둘 다 SIL Open Font License입니다.

## 개발

    npm install
    npm run build && npm run server   # http://localhost:8787 (서버 포함, 배포와 같은 구성)
    npm run dev                       # 코드 수정용, /api 와 /ws 는 위 서버로 넘어갑니다

## 배포

    npx wrangler login
    npm run deploy

`npm run deploy:embed`는 게임 파일을 Worker 안에 담아 올립니다. 정적 파일 업로드가 막힌 환경용이며, 저장된 계정과 기록은 두 방식이 같이 씁니다.

공개 주소: https://drivers.playdrivers.workers.dev
