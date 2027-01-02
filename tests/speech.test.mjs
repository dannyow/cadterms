import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {pick, speaker, spoken} from '../src/speech.mjs'

const voice = (name, lang, localService = true) => ({name, lang, localService})

test('every English name becomes plain words', () => {
  for (const {term} of Object.values(JSON.parse(readFileSync('locales/en.json')).terms)) {
    assert.doesNotMatch(spoken(term), /[()]|[A-Z]{2}/, term)
    assert.equal(spoken(term).replace(/[^a-z]/gi,''), term.replace(/[^a-z]/gi,''))
  }
  assert.equal(spoken('Spacer (standoff)'), 'Spacer, standoff')
  assert.equal(spoken('PCD (pitch circle diameter)'), 'P C D, pitch circle diameter')
  assert.equal(spoken('T-slot'), 'T-slot')
})
test('the voice: on the device, British, never a joke', () => {
  const best = (...voices) => pick(voices)?.name
  assert.equal(best(voice('Samantha','en-US'), voice('Daniel','en-GB'), voice('Zosia','pl-PL')), 'Daniel')
  assert.equal(best(voice('Eddy (English (UK))','en-GB'), voice('Samantha','en-US')), 'Samantha')
  assert.equal(best(voice('Google UK English Female','en-GB',false), voice('Microsoft David','en-US')), 'Microsoft David')
  assert.equal(best(voice('Google US English','en-US',false), voice('Google UK English Male','en-GB',false)), 'Google UK English Male')
  assert.equal(best(voice('Daniel','en-GB'), voice('Kate (Enhanced)','en-GB')), 'Kate (Enhanced)')
  assert.equal(best(voice('English United Kingdom','en_GB'), voice('English United States','en_US')), 'English United Kingdom')
  assert.equal(best(voice('Zosia','pl-PL')), undefined)
})
test('reports a missing voice, speaks the name and stops', () => {
  const log = []
  let voices = [], arrived, on, speaking = false
  const synth = {getVoices: () => voices, speak: u => log.push(u), cancel: () => log.push('cancel'), addEventListener: (_, f) => { arrived = f }}
  class Utterance { constructor(text) { this.text = text } }
  const make = (...browser) => speaker(x => { on = x }, x => { speaking = x }, ...browser)
  make(null, null).ready()
  assert.equal(on, false)
  const speech = make(synth, Utterance)
  speech.ready()
  assert.equal(on, false)
  voices = [voice('Daniel','en-GB')]
  arrived()
  assert.equal(on, true)
  speech.say('Lug (ear)')
  assert.equal(log[0].text, 'Lug, ear')
  assert.equal(log[0].voice.name, 'Daniel')
  assert.ok(speaking)
  speech.say('Lug (ear)')
  log[0].onend()
  assert.ok(speaking, 'the end of the first run must not end the second')
  log[2].onend()
  assert.ok(!speaking)
  speech.say('Rib')
  speech.stop()
  assert.equal(log.at(-1), 'cancel')
  assert.ok(!speaking)
})
