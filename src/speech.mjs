// What to say for an English name. A name in brackets follows after a pause, and initials are spelled out.
export function spoken(name) {
  return name.replace(/\s*\(([^)]*)\)/g, ', $1').replace(/\b[A-Z]{2,}\b/g, word => word.split('').join(' '))
}

// Joke and robot voices that come with Apple devices.
const ODD = /^(albert|bad news|bahh|bells|boing|bubbles|cellos|deranged|eddy|flo|fred|good news|grandma|grandpa|hysterical|jester|junior|kathy|organ|ralph|reed|rocko|sandy|shelley|superstar|trinoids|whisper|wobble|zarvox)\b/i

// The best English voice: on the device before online, British before American, natural before plain.
export function pick(voices) {
  const score = voice => {
    const lang = voice.lang.replace('_', '-').toLowerCase()
    return (ODD.test(voice.name) ? 0 : 1000) + (voice.localService ? 100 : 0)
      + (lang.startsWith('en-gb') ? 20 : lang.startsWith('en-us') ? 10 : 0)
      + (/premium|enhanced|natural|siri/i.test(voice.name) ? 5 : 0) + (voice.default ? 1 : 0)
  }
  return Array.from(voices).filter(voice => /^en\b/i.test(voice.lang.replace('_', '-')))
    .sort((a, b) => score(b) - score(a))[0]
}

// Speaks with the browser's own voice. Reports whether there is one, and when speech starts and ends.
export function speaker(available, speaking, synth = window.speechSynthesis, Utterance = window.SpeechSynthesisUtterance) {
  let voice, current
  const ready = () => {
    voice = synth && Utterance && pick(synth.getVoices())
    available(Boolean(voice))
  }
  const stop = () => {
    if (!current) return
    current = undefined
    speaking(false)
    synth.cancel()
  }
  // Voices can arrive after the page has loaded.
  synth?.addEventListener?.('voiceschanged', ready)
  return {
    stop,
    ready,
    say(name) {
      stop()
      if (!voice) return
      const words = current = new Utterance(spoken(name))
      words.voice = voice
      words.lang = voice.lang.replace('_', '-')
      words.rate = .9
      words.onend = words.onerror = () => { if (current === words) { current = undefined; speaking(false) } }
      speaking(true)
      synth.speak(words)
    }
  }
}
