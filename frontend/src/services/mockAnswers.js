// Flip to true to preview all 6 answer shapes without hitting the live backend.
export const USE_MOCK_ANSWERS = false

function makeSpeech({ headline, steps = [], context_note = null, question = null }) {
  const segs = []
  if (headline) segs.push({ key: 'headline', text: headline })
  steps.forEach((s, i) => {
    if (s) segs.push({ key: `step-${i}`, text: s })
  })
  if (context_note) segs.push({ key: 'context', text: context_note })
  if (question) segs.push({ key: 'question', text: question })
  return segs
}

export const MOCK_ANSWERS = {
  chat: (() => {
    const base = {
      kind: 'chat',
      headline: 'नमस्कार! मी तुमचा किसान मित्र आहे, आज शेतीबाबत कोणती मदत करू?',
      steps: [],
      question: null,
      context_note: null,
      follow_ups: [],
      needs_expert: false,
      language: 'mr',
      mode: 'normal',
      sources: [],
      tool_errors: [],
      tools_used: [],
      conversation_id: 1,
      message_id: 101,
    }
    const speech = makeSpeech(base)
    return { ...base, speech, spoken_text: speech.map(s => s.text).join(' ') }
  })(),

  answer: (() => {
    const base = {
      kind: 'answer',
      headline: 'नाशिक बाजार समितीत आज कांद्याचा सरासरी भाव एक हजार आठशे पन्नास रुपये प्रति क्विंटल आहे.',
      steps: [],
      question: null,
      context_note: 'लासलगाव बाजारात आज ९ डिसेंबर २०२६ रोजी आवक स्थिर आहे.',
      follow_ups: ['टोमॅटोचा भाव काय आहे?', 'पुढचे तीन दिवस पाऊस आहे का?'],
      needs_expert: false,
      language: 'mr',
      mode: 'normal',
      sources: [
        {
          ref: 'S1',
          title: 'Agmarknet (data.gov.in) - Lasalgaon',
          url: 'https://data.gov.in',
          domain: 'data.gov.in',
          date: '2026-12-09',
          official: true,
        },
      ],
      tool_errors: [],
      tools_used: ['get_mandi_prices'],
      conversation_id: 1,
      message_id: 102,
    }
    const speech = makeSpeech(base)
    return { ...base, speech, spoken_text: speech.map(s => s.text).join(' ') }
  })(),

  advice: (() => {
    const base = {
      kind: 'advice',
      headline: 'टोमॅटोच्या जुन्या पानांवर पिवळे डाग जास्त ओलावा किंवा बुरशीमुळे येऊ शकतात.',
      steps: [
        'खूप पिवळी व खराब झालेली खालची पाने काढून शेताबाहेर नष्ट करा.',
        'संध्याकाळी पानांवर वरून पाणी देणे टाळा आणि मुळांजवळ निचरा ठेवा.',
        'कोणतीही फवारणी करण्यापूर्वी जवळच्या कृषी विज्ञान केंद्राचा सल्ला घ्या.',
      ],
      question: null,
      context_note: 'नाशिकमध्ये ९ डिसेंबर २०२६ रोजी कमाल तापमान एकतीस अंश सेल्सिअस आहे.',
      follow_ups: ['पानांचा फोटो कसा काढावा?', 'पाणी देण्याची योग्य वेळ कोणती?'],
      needs_expert: true,
      language: 'mr',
      mode: 'normal',
      sources: [
        {
          ref: 'S1',
          title: 'ICAR Tomato Disease Guide',
          url: 'https://icar.org.in/tomato-care',
          domain: 'icar.org.in',
          date: '2026-11-20',
          official: true,
        },
        {
          ref: 'S2',
          title: 'Open-Meteo',
          url: 'https://open-meteo.com',
          domain: 'open-meteo.com',
          date: '2026-12-09',
          official: false,
        },
      ],
      tool_errors: [],
      tools_used: ['web_search', 'get_weather'],
      conversation_id: 1,
      message_id: 103,
    }
    const speech = makeSpeech(base)
    return { ...base, speech, spoken_text: speech.map(s => s.text).join(' ') }
  })(),

  clarify: (() => {
    const base = {
      kind: 'clarify',
      headline: 'तुमच्या पिकासाठी अचूक सल्ला देण्यासाठी मला आणखी एक माहिती हवी आहे.',
      steps: [],
      question: 'तुमचे पीक कोणत्या अवस्थेत आहे आणि जमीन किती एकर आहे?',
      context_note: null,
      follow_ups: ['रोप लावून वीस दिवस झाले', 'फुलोरा अवस्था आहे'],
      needs_expert: false,
      language: 'mr',
      mode: 'normal',
      sources: [],
      tool_errors: [],
      tools_used: [],
      conversation_id: 1,
      message_id: 104,
    }
    const speech = makeSpeech(base)
    return { ...base, speech, spoken_text: speech.map(s => s.text).join(' ') }
  })(),

  detail: (() => {
    const base = {
      kind: 'advice',
      headline: 'रब्बी हंगामात कांदा लागवडीसाठी संपूर्ण टप्प्याटप्प्याची मार्गदर्शिका खालीलप्रमाणे आहे.',
      steps: [
        'चांगला निचरा होणारी मध्यम काळी जमीन निवडून दोन वेळा नांगरणी करा.',
        'लागवडीपूर्वी एकरी आठ ते दहा टन चांगले कुजलेले शेणखत मिसळा.',
        'पाच बाय चार फुटांचे सपाट वाफे किंवा गादीवाफे तयार करा.',
        'चांगल्या प्रतीची चाळीस ते पंचेचाळीस दिवसांची निरोगी रोपे निवडा.',
        'रोपे लावताना पंधरा बाय दहा सेंटीमीटर अंतर ठेवून उथळ लागवड करा.',
        'लागवडीनंतर लगेच हलके पाणी द्या आणि पुढे आठवड्यातून एकदा सिंचन करा.',
        'तण नियंत्रणासाठी लागवडीनंतर वीस दिवसांनी खुरपणी करा.',
        'कीड किंवा करपा रोग दिसताच जवळच्या कृषी विज्ञान केंद्राची मदत घ्या.',
      ],
      question: null,
      context_note: null,
      follow_ups: ['कांद्याची साठवणूक कशी करावी?'],
      needs_expert: false,
      language: 'mr',
      mode: 'detail',
      sources: [
        {
          ref: 'S1',
          title: 'DOGR Onion Cultivation Guide',
          url: 'https://dogr.icar.gov.in/onion',
          domain: 'dogr.icar.gov.in',
          date: '2026-10-15',
          official: true,
        },
      ],
      tool_errors: [],
      tools_used: ['web_search', 'read_page'],
      conversation_id: 1,
      message_id: 105,
    }
    const speech = makeSpeech(base)
    return { ...base, speech, spoken_text: speech.map(s => s.text).join(' ') }
  })(),

  tool_error: (() => {
    const base = {
      kind: 'answer',
      headline: 'सध्या बाजारभावाची थेट माहिती मिळू शकली नाही, कृपया स्थानिक बाजार समितीशी संपर्क साधा.',
      steps: [],
      question: null,
      context_note: null,
      follow_ups: ['हवामान तपासा'],
      needs_expert: false,
      language: 'mr',
      mode: 'normal',
      sources: [],
      tool_errors: ['get_mandi_prices'],
      tools_used: ['get_mandi_prices'],
      conversation_id: 1,
      message_id: 106,
    }
    const speech = makeSpeech(base)
    return { ...base, speech, spoken_text: speech.map(s => s.text).join(' ') }
  })(),
}

export function pickMockAnswer(text, detail) {
  const q = (text || '').toLowerCase()
  if (detail) return MOCK_ANSWERS.detail
  if (q.includes('नमस्कार') || q.includes('hello') || q.includes('धन्यवाद')) return MOCK_ANSWERS.chat
  if (q.includes('भाव') || q.includes('price') || q.includes('mandi')) {
    return q.includes('error') ? MOCK_ANSWERS.tool_error : MOCK_ANSWERS.answer
  }
  if (q.includes('लागवड') || q.includes('clarify')) return MOCK_ANSWERS.clarify
  return MOCK_ANSWERS.advice
}
