export const liveContent = {
  mr: {
    weather: 'हवामानाचा अंदाज तपासत आहे…', market: 'बाजारभाव शोधत आहे…',
    official: 'अधिकृत स्रोत तपासत आहे…', agriculture: 'शेतीविषयक माहिती शोधत आहे…',
    fresh: 'स्रोताकडून आत्ता मिळालेली माहिती', cached: 'अलीकडे जतन केलेली माहिती', unavailable: 'थेट माहिती उपलब्ध नाही',
    retrieved: 'मिळाल्याची वेळ', dataDate: 'माहितीचा दिनांक', zone: 'वेळ क्षेत्र',
    tools: {
      get_weather: 'हवामानाचा अंदाज', geocode_location: 'ठिकाण शोध', get_market_price: 'अधिकृत बाजारभाव',
      search_government_schemes: 'सरकारी योजना', search_agricultural_sources: 'अधिकृत कृषी स्रोत',
      lookup_reference: 'विकिपीडिया संदर्भ',
    },
  },
  hi: {
    weather: 'मौसम का पूर्वानुमान देख रहा हूँ…', market: 'मंडी भाव ढूँढ़ रहा हूँ…',
    official: 'आधिकारिक स्रोत देख रहा हूँ…', agriculture: 'खेती की जानकारी ढूँढ़ रहा हूँ…',
    fresh: 'स्रोत से अभी मिली जानकारी', cached: 'हाल में सहेजी गई जानकारी', unavailable: 'लाइव जानकारी उपलब्ध नहीं है',
    retrieved: 'मिलने का समय', dataDate: 'जानकारी की तारीख', zone: 'समय क्षेत्र',
    tools: {
      get_weather: 'मौसम पूर्वानुमान', geocode_location: 'स्थान खोज', get_market_price: 'आधिकारिक मंडी भाव',
      search_government_schemes: 'सरकारी योजनाएँ', search_agricultural_sources: 'आधिकारिक कृषि स्रोत',
      lookup_reference: 'विकिपीडिया संदर्भ',
    },
  },
  en: {
    weather: 'Checking the weather forecast…', market: 'Fetching market prices…',
    official: 'Checking official sources…', agriculture: 'Searching agricultural information…',
    fresh: 'Retrieved from the source', cached: 'Recently cached data', unavailable: 'Live information unavailable',
    retrieved: 'Retrieved', dataDate: 'Data date', zone: 'Time zone',
    tools: {
      get_weather: 'Weather forecast', geocode_location: 'Location search', get_market_price: 'Official market prices',
      search_government_schemes: 'Government schemes', search_agricultural_sources: 'Official agricultural sources',
      lookup_reference: 'Wikipedia reference',
    },
  },
}

export function lookupStatus(question, previous) {
  if (/government scheme|crop insurance|pm[ -]?kisan|सरकारी योजन|शेतकरी योजन|कृषी योजन|पीक विमा|फसल बीमा/iu.test(question)) return 'official'
  if (/बाजारभाव|बाजार भाव|मंडी|market price|mandi|कांद्याचा भाव|onion price/iu.test(question)) return 'market'
  if (/हवामान|मौसम|पाऊस|बारिश|weather|forecast|\brain\b|temperature|humidity|तापमान|आर्द्रता|\btapman\b/iu.test(question)) return 'weather'
  if (previous?.needs_clarification && previous.intent === 'weather') return 'weather'
  if (previous?.needs_clarification && previous.intent === 'market_prices') return 'market'
  if (/शेती|कृषी|कृषि|खेती|agricultur|किसान|शेतकरी|\bICAR\b/iu.test(question)) return 'agriculture'
  return null
}
