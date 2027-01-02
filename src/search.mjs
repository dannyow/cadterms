export function fold(value, lang, keepLong = false) {
  let text = value.normalize('NFKC').toLowerCase()
    .replace(/[ァ-ヶ]/g, c => String.fromCodePoint(c.codePointAt(0) - 0x60))
    .replace(/ー/g, keepLong ? 'ー' : '')
    // Remove Latin accents without dropping Japanese voiced marks.
    .normalize('NFD').replace(/([a-z])\p{M}+/gu, '$1').normalize('NFC')
    .replaceAll('ł', 'l').replaceAll('ß', 'ss')
    .replace(/[\s‐‑-]+/g, ' ').trim()
  if (lang === 'ru') text = text.replaceAll('ё', 'е')
  if (lang === 'de') text = text.replace(/([aou])e/g, '$1')
  // One spelling for both sides of the Atlantic.
  if (lang === 'en') text = text.replace(/mold/g, 'mould').replace(/center/g, 'centre').replace(/color/g, 'colour').replace(/gray/g, 'grey')
  return text
}

const STOP = {
  ru: 'а в во и или из к на от по под при с со у за между для как что это чтобы чем где куда какой какая какие называется который которая которые ли насколько сколько какую какое каком которому которого которое чего они после перед через потом откуда почему',
  en: 'a an the of for to in on at and or that this it its is are be so with into from by you your i my how what which where when does do not no as up out can one thing something part',
  pl: 'w we z ze na do i o u a sie jest sa to ten ta te od po pod nad za przy przez jak co ktory ktora ktore ktorym zeby aby by nie dla lub jaki jaka jakie gdzie czesc element cos',
  de: 'der die das den dem des ein eine einen einem einer eines und oder in im an am auf mit von vom zu zum zur fur ist sind wie was wo damit dass nicht bei aus als sich es man wird teil etwas'
}
const stops = Object.fromEntries(Object.entries(STOP).map(([lang, words]) =>
  [lang, new Set(words.split(' ').map(word => fold(word, lang)))]))

const GRAMMAR = new Set('する した して ため ある ない から まで よう った って れる いる ます です には とき こと もの など との での への たり なる られ せる きる'.split(' '))

// Words separated by spaces. Japanese has no spaces: pairs of characters and single kanji.
function pieces(text, lang) {
  if (lang === 'ja' && /[^\x00-\x7f]/.test(text)) {
    const out = []
    for (const run of text.split(/[^\p{L}\p{N}]+/u))
      for (let i = 0; i < run.length; i++) {
        if (/\p{Script=Han}/u.test(run[i])) out.push(run[i])
        const pair = run.slice(i, i + 2)
        if (pair.length === 2 && !GRAMMAR.has(pair) && !/^[はがをにのでと]|[はがをにのでと]$/.test(pair)) out.push(pair)
      }
    return out
  }
  const words = text.split(/[^\p{L}\p{N}]+/u).filter(Boolean)
  const kept = words.filter(word => !stops[lang]?.has(word))
  return kept.length ? kept : words
}

// How well two words agree, from 0 to 1. Endings differ, and German joins words.
function agree(a, b, lang) {
  if (a === b) return 1
  if (lang === 'ja' && /[^\x00-\x7f]/.test(a)) return 0
  const [short, long] = a.length < b.length ? [a, b] : [b, a]
  if (short.length < 3) return 0
  let same = 0
  while (same < short.length && short[same] === long[same]) same++
  const ending = lang === 'pl' || lang === 'ru' ? 2 : 1
  if (same >= 3 && same >= short.length - ending && long.length - same <= 3) return .9
  if (same >= 4 && same >= long.length * .6) return .7
  if (lang === 'de' && short.length >= 4 && long.includes(short)) return .6
  return 0
}

const indexes = new WeakMap()
function index(rows, lang) {
  if (indexes.get(rows)?.lang === lang) return indexes.get(rows)
  const docs = rows.map(row => [[row.term, 1], [row.english, 1], ...(row.search || []).map(s => [s, 1]), [row.definition, .8]]
    .filter(([text]) => text).map(([text, weight]) => ({weight, words: pieces(fold(text, lang), lang)})))
  const built = {lang, docs}
  indexes.set(rows, built)
  return built
}

// Rows sharing the most telling words with a description, best first.
function describe(rows, q, lang) {
  const words = [...new Set(pieces(q, lang))]
  if (!words.length) return []
  const {docs} = index(rows, lang)
  const table = docs.map(fields => fields.map(field =>
    words.map(word => field.weight * Math.max(0, ...field.words.map(other => agree(word, other, lang))))))
  const worth = words.map((_, w) => {
    const seen = table.filter(fields => fields.some(field => field[w] > .5)).length
    return Math.log(1 + rows.length / (1 + seen))
  })
  const total = worth.reduce((a, b) => a + b, 0)
  const scored = table.map((fields, i) => {
    const sum = values => values.reduce((all, value, w) => all + value * worth[w], 0) / total
    const anywhere = sum(words.map((_, w) => Math.max(0, ...fields.map(field => field[w]))))
    // Words found together in one phrase say more than words scattered over several.
    const together = Math.max(0, ...fields.map((field, f) => {
      const extra = Math.max(0, docs[i][f].words.length - words.length)
      return sum(field) / (1 + .04 * extra)
    }))
    return {row: rows[i], score: .5 * anywhere + .5 * together}
  }).sort((a, b) => b.score - a.score)
  const best = scored[0]?.score || 0
  return scored.filter(hit => hit.score >= (lang === 'ja' ? .13 : .2) && hit.score >= best * .55).slice(0, 12)
}

export function search(rows, query, lang, section = '') {
  // A single kana with a long mark, such as キー, would match far too much without it.
  const keepLong = fold(query, lang).length === 1 && fold(query, lang, true).length > 1
  const q = fold(query, lang, keepLong)
  const number = /^\d{1,3}$/.test(q) ? q.padStart(3, '0') : null
  const hits = []
  for (const row of rows) {
    if (section && row.section !== section) continue
    const names = [row.term, row.english].filter(Boolean).map(s => fold(s, lang, keepLong))
    let rank
    if (!q || row.id === number) rank = 0
    else if (number && row.id.startsWith(q)) rank = 1
    // In Russian, keep a complete name or symbol (e.g. Ra) ahead of English fragments.
    else if (lang === 'ru' && names.includes(q)) rank = 0
    else if (lang === 'ru' && row.search?.some(t => fold(t, lang) === q)) rank = 1
    else if (names.some(t => t.startsWith(q))) rank = 2
    else if (names.some(t => t.includes(q))) rank = 3
    else if (row.search?.some(t => fold(t, lang, keepLong).includes(q))) rank = 4
    else if (fold(row.definition, lang, keepLong).includes(q)) rank = 5
    else continue
    hits.push({row, rank})
  }
  const exact = hits.sort((a,b) => a.rank-b.rank).map(hit => hit.row)
  if (!q || number) return exact
  // A single word that is found as written needs no guessing.
  if (exact.length && pieces(q, lang).length < 2) return exact
  const near = describe(rows, q, lang).map(hit => hit.row).filter(row => !section || row.section === section)
  return [...new Set([...exact, ...near])]
}

export function listen(input, update) {
  let composing = false
  let last = input.value
  function commit(event) {
    if (composing || event.isComposing || last === input.value) return
    last = input.value
    update()
  }
  input.addEventListener('compositionstart', () => { composing = true })
  input.addEventListener('compositionend', () => { composing = false; commit({}) })
  input.addEventListener('input', commit)
}
