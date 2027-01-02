import {listen, search} from './search.mjs'
import {speaker} from './speech.mjs'

const $ = s => document.querySelector(s)
const {root, ui, sections, rows} = window.catalog
const lang = document.documentElement.lang
const dialog = $('dialog'), query = $('#query'), filter = $('#filter')
const params = new URLSearchParams(location.search)
const sectionsDOM = Array.from(document.querySelectorAll('main section'))
const cards = new Map(Array.from(document.querySelectorAll('.card'), a => [a.hash.slice(1),a]))
const grid = document.createElement('div')
grid.className = 'grid'
$('main').append(grid)

function overview() {
  // The poster follows the section filter.
  $('.poster').href = root+'posters/cadterms-'+lang+(filter.value && '-'+filter.value)+'.png'
  $('.poster span').textContent = ui.poster+(filter.value && ': '+sections[filter.value])
  const hits = search(rows, query.value, lang, filter.value)
  const searching = Boolean(query.value.trim())
  $('.matches').hidden = !searching
  $('.matches h2').textContent = hits.length ? ui.results + ' (' + hits.length + ')' : ui.none
  grid.hidden = !searching
  for (const section of sectionsDOM) {
    section.hidden = searching || (filter.value && filter.value !== section.dataset.section)
  }
  if (searching) {
    grid.replaceChildren(...hits.map(r => cards.get(r.id)))
  } else {
    for (const section of sectionsDOM)
      section.querySelector('.grid').replaceChildren(...rows
        .filter(row => row.section === section.dataset.section).map(row => cards.get(row.id)))
  }
}
function update() {
  overview()
  window.scrollTo(0,0)
}
query.value = params.get('q') || ''
filter.value = params.get('s') || ''
if (filter.selectedIndex < 0) filter.selectedIndex = 0
listen(query, update)
filter.onchange = update
$('#clear').onclick = () => {
  filter.value = query.value = ''
  query.dispatchEvent(new Event('input'))
  query.focus()
}
function theme(choice) {
  if (choice === 'system') delete document.documentElement.dataset.theme
  else document.documentElement.dataset.theme = choice
  const media = {light: 'not all', dark: 'all', system: '(prefers-color-scheme:dark)'}[choice]
  for (const source of document.querySelectorAll('.card source')) source.media = media
  const [day, night] = document.querySelectorAll('meta[name=theme-color]')
  day.content = choice === 'dark' ? '#000000' : '#ffffff'
  night.content = choice === 'light' ? '#ffffff' : '#000000'
  for (const button of document.querySelectorAll('.theme button')) button.ariaPressed = button.value === choice
}
theme(document.documentElement.dataset.theme || 'system')
$('.theme ul').onclick = e => {
  const button = e.target.closest('button')
  if (!button) return
  theme(button.value)
  try { localStorage.setItem('cadterms-theme', button.value) } catch {}
  $('.theme').open = false
  $('.theme summary').focus()
}
// The header keeps its height in the page, so changing state never moves the content.
const phone = matchMedia('(max-width:740px)')
function header() {
  const compact = document.documentElement.classList
  // Typing scrolls the results to the top. Do not unfold the header under the cursor.
  if (scrollY <= (phone.matches ? 60 : 16) && document.activeElement === query && compact.contains('compact')) return
  compact.toggle('compact', scrollY > (phone.matches ? 60 : 16))
}
window.addEventListener('scroll', header, {passive: true})
query.addEventListener('blur', header)
phone.addEventListener('change', header)
header()
const menus = Array.from(document.querySelectorAll('.menu'))
for (const link of document.querySelectorAll('.language a')) {
  // Keep the open term, the search and the section when changing language.
  link.onclick = e => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return
    e.preventDefault()
    const target = new URL(link.href)
    if (location.protocol !== 'file:') target.pathname = target.pathname.replace(/index\.html$/, '')
    if (query.value) target.searchParams.set('q', query.value)
    if (filter.value) target.searchParams.set('s', filter.value)
    target.hash = location.hash
    for (const menu of menus) menu.open = false
    location.assign(target)
  }
}
document.addEventListener('pointerdown', e => {
  for (const menu of menus) if (!menu.contains(e.target)) menu.open = false
})
document.addEventListener('keydown', e => {
  const menu = menus.find(m => m.open)
  if (e.key !== 'Escape' || !menu) return
  e.preventDefault()
  menu.open = false
  menu.querySelector('summary').focus()
}, true)
if (query.value || filter.value) overview()

let index, viewer
const say = $('#say')
// Without an English voice the button is only the English name.
const speech = speaker(on => {
  const name = rows[index]?.english
  say.disabled = !on
  say.title = on ? ui.listen : ui.english
  say.ariaLabel = say.title+': '+name
}, on => say.classList.toggle('speaking', on))
say.onclick = () => speech.say(rows[index].english)
window.addEventListener('pagehide', speech.stop)
function loadViewer() {
  if (!viewer) viewer = new Promise((resolve,reject) => {
    const script = document.createElement('script')
    script.src = root+'viewer.js'
    script.onload = () => resolve(window.viewer)
    script.onerror = reject
    document.body.append(script)
  })
  return viewer
}
async function route() {
  window.viewer?.free()
  speech.stop()
  index = rows.findIndex(r=>r.id===location.hash.slice(1))
  if (index<0) {
    dialog.close()
    document.body.style.overflow = ''
    return
  }
  const row = rows[index]
  $('#heading').textContent = row.term
  $('#english').textContent = row.english===row.term ? '' : row.english
  speech.ready()
  $('#group span').textContent = row.id+'　/　'
  $('#group button').textContent = sections[row.section]
  $('#group button').title = ui.filter+': '+sections[row.section]
  $('#desc').textContent = row.definition + ([63,64,65].includes(+row.id) ? ' '+ui.finish : '')
  $('.download').href = root+'stl/'+row.id+'.stl'
  const source = cards.get(row.id).querySelector('source')
  $('#still').src = source && matchMedia(source.media).matches ? source.srcset : cards.get(row.id).querySelector('img').src
  $('#still').hidden = false
  $('#guide').textContent = ''
  $('#reset').hidden = false
  if (!dialog.open) dialog.showModal()
  dialog.scrollTop = 0
  document.body.style.overflow = 'hidden'
  try {
    const api = await loadViewer()
    if (dialog.open && rows[index] === row) api.open(row.id)
  } catch {
    $('#guide').textContent = ui.still
    $('#reset').hidden = true
  }
}
function step(n) {
  location.hash = rows[(index+n+rows.length)%rows.length].id
}
$('#prev').onclick = () => step(-1)
$('#next').onclick = () => step(1)
$('#close').onclick = () => {
  history.replaceState(null,'',location.href.split('#')[0])
  route()
}
$('#group button').onclick = () => {
  // Show the whole section, so an earlier search must not narrow it.
  filter.value = rows[index].section
  query.value = ''
  $('#close').click()
  query.dispatchEvent(new Event('input'))
  update()
}
dialog.oncancel = e => {
  e.preventDefault()
  const menu = menus.find(m => m.open)
  if (menu) menu.open = false
  else $('#close').click()
}
dialog.addEventListener('keydown', e => {
  if (e.target.tagName === 'SELECT') return
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault()
    step(e.key === 'ArrowRight' ? 1 : -1)
  }
})
window.addEventListener('hashchange',route)
route()

// Count visits on the published site only, never in local copies or forks.
if (location.hostname === 'cadterms.com') {
  window.va = (...args) => { (window.vaq ||= []).push(args) }
  // Search text can be in the address, so send the page address without it.
  window.va('beforeSend', event => ({...event, url: event.url.split(/[?#]/)[0]}))
  const script = document.createElement('script')
  script.src = '/_vercel/insights/script.js'
  script.defer = true
  document.head.append(script)
}
