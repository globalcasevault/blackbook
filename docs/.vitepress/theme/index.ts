import DefaultTheme from 'vitepress/theme'
import { onMounted } from 'vue'

export default {
  extends: DefaultTheme,
  setup() {
    onMounted(() => {
      const style = document.createElement('style')
      style.textContent = `
        :root {
          --vp-c-brand-1: #facc15;
          --vp-c-brand-2: #eab308;
          --vp-c-brand-3: #ca8a04;
          --vp-c-bg: #09090b;
          --vp-c-bg-alt: #0d0d10;
          --vp-c-bg-soft: #121216;
          --vp-button-brand-bg: #facc15;
          --vp-button-brand-text: #09090b;
          --vp-button-brand-hover-bg: #fde047;
          --vp-button-brand-hover-text: #09090b;
        }
        .VPNavBarTitle .title {
          font-family: monospace;
          letter-spacing: 1px;
          color: #facc15 !important;
        }
      `
      document.head.appendChild(style)
    })
  }
}
