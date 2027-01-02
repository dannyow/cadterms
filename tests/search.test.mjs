import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {fold, search, listen} from '../src/search.mjs'

const terms = lang => JSON.parse(readFileSync('locales/' + lang + '.json')).terms
const english = terms('en')
const sections = JSON.parse(readFileSync('src/sections.json'))
function find(lang, query, section) {
  const rows = Object.entries(terms(lang)).map(([id, t]) =>
    ({...t,id,english:english[id].term,section:Object.keys(sections).find(s => sections[s].includes(id))}))
  return search(rows, query, lang, section).map(t => t.id)
}

test('numbers, English terms and section filters', () => {
  for (const l of ['en','pl','de','ja','ru']) {
    assert.equal(find(l,'24')[0], '024')
    assert.equal(find(l,'０２４')[0], '024')
    assert.equal(find(l,'Counterbore')[0], '024')
    assert.deepEqual(find(l,'Counterbore','07'), [])
    assert.equal(find(l,'','07').length,20)
  }
})
test('Latin diacritics, transliteration and aliases', () => {
  assert.ok(find('pl','skok').includes('091'))
  assert.equal(find('pl','otwór luzowy')[0],'026')
  assert.equal(find('de','Anodisieren')[0],'074')
  assert.equal(find('pl','zebro')[0], '005')
  assert.ok(find('pl','lozysko').includes('127'))
  for (const q of ['tuleja','LOZYSKO slizgowe']) assert.ok(find('pl',q).includes('129'))
  for (const q of ['uebermass','ubermass','Übermaß','ÜBERMASS'])
    assert.equal(find('de',q)[0], '160')
  assert.equal(find('en','allen bolt')[0], '082')
  // British text, with the American spellings still found.
  for (const [us,gb] of [['mold','mould'],['center','centre']]) assert.deepEqual(find('en',us).sort(),find('en',gb).sort())
  assert.equal(find('en','anodizing')[0],'074')
  assert.equal(find('en','center distance')[0],'145')
  assert.equal(find('de','Inbusschraube')[0], '082')
  assert.equal(find('de','flaChSenkung')[0], '024')
})
test('kana, voicing, readings, widths and romanized threads', () => {
  for (const q of ['ねじ','ネジ','ﾈｼﾞ','neji']) {
    const ids=find('ja',q)
    for (const id of ['027','083','091','092']) assert.ok(ids.includes(id))
  }
  assert.notEqual(fold('ネジ'),fold('ねし'))
  assert.equal(find('ja','ろっかくあなつきぼると')[0],'082')
  assert.equal(find('ja','ﾌﾟｰﾘｰ')[0],'136')
  assert.equal(find('ja','ぷり')[0],'136')
  assert.equal(find('ja','たまじくうけ')[0],'127')
  // Everyday names are shown, the textbook names still lead to them.
  for (const [q,id] of [['軸継手','126'],['直動案内','130'],['歯付きベルト','137'],['陽極酸化処理','074'],['ざぐり穴','024'],['平キー','124'],['PCD','144']]) assert.equal(find('ja',q)[0],id,q)
  for (const q of ['キー','ｷｰ','きー']) assert.deepEqual(find('ja',q).slice(0,2).sort(),['036','124'])
  assert.ok(find('ja','キー').length < 6)
})
test('number, prefix, substring, alternate word, definition', () => {
  const rows = [
    {term:'a',definition:'24'}, {term:'b',search:['24']}, {term:'c24'},
    {term:'24d'}, {term:'24e',id:'024'}
  ].map((r,i)=>({definition:'',id:String(i),...r}))
  assert.deepEqual(search(rows,'24','en').map(r=>r.id), ['024','3','2','1','0'])
})
test('a composition commits once', () => {
  const input = new EventTarget()
  const seen = []
  listen(input,()=>seen.push(input.value))
  input.dispatchEvent(new Event('compositionstart'))
  input.value='n'
  input.dispatchEvent(new Event('input'))
  assert.equal(seen.length,0)
  input.value='ねじ'
  input.dispatchEvent(new Event('compositionend'))
  input.dispatchEvent(new Event('input'))
  assert.deepEqual(seen,['ねじ'])
})

test('everyday descriptions lead to the term', () => {
  const all = JSON.parse(readFileSync('tests/descriptions.json'))
  for (const [lang, set] of Object.entries(all)) {
    const missed = Object.entries(set).filter(([id, {q, also = []}]) =>
      !find(lang, q).slice(0,5).some(hit => hit === id || also.includes(hit))).map(([id]) => id)
    assert.ok(missed.length <= 5, lang + ' misses ' + missed)
  }
  assert.deepEqual(find('en','rounded corner').slice(0,2),['014','015'])
  assert.deepEqual(find('en','xyzzy'),[])
  for (const [q,id] of [['tab','161'],['opposite of a notch','161'],['protrusion','161'],['lug','162'],['tongue','163'],['threaded rod','192'],['hex cap screw','081'],['HHCS','081'],['flathead screw','083'],['grub screw','085'],['stud','087']]) assert.equal(find('en',q)[0],id,q)
})

test('Russian spelling, inflections and workshop vocabulary', () => {
  assert.deepEqual(find('ru','РЁБРА ЖЁСТКОСТИ'),find('ru','ребра жесткости'))
  assert.equal(find('ru','ребро жесткости')[0],'005')
  assert.equal(find('ru','бобышки')[0],'006')
  assert.equal(find('ru','подшипник с роликами')[0],'128')
  assert.equal(find('ru','гайка под паяльник')[0],'178')
  assert.equal(find('ru','ШВП')[0],'131')
  assert.equal(find('ru','Шаг')[0],'143')
  assert.equal(find('ru','Ra')[0],'066')
  assert.deepEqual(find('ru','скруглить угол').slice(0,2).sort(),['014','015'])
  assert.deepEqual(find('ru','отверстие под головку винта').slice(0,2).sort(),['024','025'])
  assert.equal(find('ru','зазор между деталями')[0],'156')
})
