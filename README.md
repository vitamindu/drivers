# DRIVERS

브라우저에서 바로 달리는 실사풍 아케이드 레이싱. 모든 3D 모델, 텍스처, 하늘은 `blender/`의 스크립트로 직접 만듭니다.

- `src/game` 엔진(three.js), `src/app` 화면과 계정, 대전
- `server` Cloudflare Worker: 정적 파일, 회원가입/로그인, 저장, 순위표, 대전방(WebSocket)

## 개발

    npm install
    npm run build && npm run server   # http://localhost:8787 (서버 포함, 배포와 같은 구성)
    npm run dev                       # 코드 수정용, /api 와 /ws 는 위 서버로 넘어갑니다

## 배포

    npx wrangler login
    npm run deploy

`npm run deploy:embed`는 게임 파일을 Worker 안에 담아 올립니다. 정적 파일 업로드가 막힌 환경용이며, 저장된 계정과 기록은 두 방식이 같이 씁니다.

공개 주소: https://drivers.playdrivers.workers.dev
