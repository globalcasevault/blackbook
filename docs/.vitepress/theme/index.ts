import DefaultTheme from 'vitepress/theme'
import './style.css'

export default {
  extends: DefaultTheme,
  enhanceApp() {
    if (typeof window !== 'undefined') {
      const initBlackbookUI = () => {
        if (!document.getElementById('back-to-top-btn')) {
          const topBtn = document.createElement('button')
          topBtn.id = 'back-to-top-btn'
          topBtn.innerHTML = 'TOP ^'
          topBtn.title = '回到卷宗頂部'
          document.body.appendChild(topBtn)

          window.addEventListener('scroll', () => {
            topBtn.style.display = window.scrollY > 250 ? 'block' : 'none'
          })

          topBtn.addEventListener('click', () => {
            window.scrollTo({ top: 0, behavior: 'smooth' })
          })
        }

        if (sessionStorage.getItem('blackbook_age_verified') === 'true') return
        if (document.getElementById('age-gate-overlay')) return

        const overlay = document.createElement('div')
        overlay.id = 'age-gate-overlay'
        overlay.innerHTML = `
          <div class="age-gate-box">
            <div class="age-gate-tape"></div>
            <div class="age-gate-content">
              <div class="age-stamp">18+ RESTRICTED</div>
              <h2 style="color:#fff;margin:0 0 12px;font-size:20px;">警告：限制級真實罪案與重大災難檔案庫</h2>
              <p style="color:#a1a1aa;font-size:14px;line-height:1.7;margin:0;">
                本檔案庫收錄全球真實刑事案件、暴力犯罪細節、司法判決與重大災難紀實。<br>
                部分文字紀實可能引起心理不適，<b>未滿 18 歲請勿進入瀏覽</b>。
              </p>
              <div class="age-gate-btns">
                <button id="btn-confirm-18" class="btn-enter">[!] 我已滿 18 歲，確認進入檔案室</button>
                <button id="btn-exit-18" class="btn-leave">未滿 18 歲 / 離開</button>
              </div>
            </div>
            <div class="age-gate-tape"></div>
          </div>
        `
        document.body.appendChild(overlay)

        document.getElementById('btn-confirm-18')?.addEventListener('click', () => {
          sessionStorage.setItem('blackbook_age_verified', 'true')
          overlay.remove()
        })

        document.getElementById('btn-exit-18')?.addEventListener('click', () => {
          window.location.href = 'https://google.com'
        })
      }

      if (document.readyState === 'loading') {
        window.addEventListener('DOMContentLoaded', initBlackbookUI)
      } else {
        initBlackbookUI()
      }
    }
  }
}
