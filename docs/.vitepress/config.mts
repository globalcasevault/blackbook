import { defineConfig } from 'vitepress'
import fs from 'fs'
import path from 'path'

function getArchiveSidebar() {
  const continents = ['亞洲', '歐洲', '北美洲', '南美洲', '非洲', '大洋洲', '南極洲']
  const docsDir = path.resolve(__dirname, '..')
  const sidebar: any[] = [
    {
      text: '🌐 全球檔案櫃總覽',
      items: [
        { text: '七大洲卷宗入口', link: '/continents' }
      ]
    }
  ]

  for (const continent of continents) {
    const cPath = path.join(docsDir, continent)
    if (!fs.existsSync(cPath)) continue
    const countries = fs.readdirSync(cPath).filter(f => fs.statSync(path.join(cPath, f)).isDirectory())
    const countryItems: any[] = [
      { text: `${continent}區域總覽`, link: `/${continent}/` }
    ]

    for (const country of countries) {
      const countryPath = path.join(cPath, country)
      const files = fs.readdirSync(countryPath)
        .filter(f => f.endsWith('.md') && f !== 'index.md')
        .sort()
        .reverse()
      const fileItems = files.map(file => ({
        text: file.replace('.md', ''),
        link: `/${continent}/${country}/${file.replace('.md', '')}`
      }))
      if (fileItems.length > 0) {
        countryItems.push({ text: `[ ${country} ] (${fileItems.length})`, collapsed: false, items: fileItems })
      }
    }

    sidebar.push({ text: `// ${continent}`, collapsed: false, items: countryItems })
  }
  return sidebar
}

export default defineConfig({
  base: '/blackbook/',
  title: 'BLACKBOOK 全球重大事件檔案庫',
  description: '全球重大刑事案件與世紀災難全自動紀實檔案庫',
  appearance: 'force-dark',
  themeConfig: {
    nav: [
      { text: '機密檔案庫首頁', link: '/' },
      { text: '進入卷宗目錄（七大洲）', link: '/continents' }
    ],
    sidebar: getArchiveSidebar(),
    search: { provider: 'local' },
    outline: { label: '本案卷宗目錄' },
    docFooter: { prev: '上一份卷宗', next: '下一份卷宗' }
  }
})
