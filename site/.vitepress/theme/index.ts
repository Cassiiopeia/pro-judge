import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import './custom.css'

// 사이트 맨 위는 VitePress 페이지가 아닌 소개 페이지(site/landing/)다.
// 제목 링크처럼 맨 위로 가는 이동은 화면 전환 대신 페이지를 새로 열어야 소개 페이지가 보인다.
const LANDING = ['/pro-judge/', '/pro-judge/index', '/pro-judge/index.html']

export default {
  extends: DefaultTheme,
  enhanceApp({ router }) {
    if (typeof window === 'undefined') return
    const before = router.onBeforeRouteChange
    router.onBeforeRouteChange = (to) => {
      if (LANDING.includes(new URL(to, window.location.href).pathname)) {
        window.location.assign(to)
        return false
      }
      return before?.(to)
    }
  },
} satisfies Theme
