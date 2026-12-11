// All Indian states and union territories. `value` is the English name stored in the
// profile (used by weather, mandi prices and the AI); `mr` and `hi` are distinct Marathi & Hindi labels.
export const INDIAN_STATES = [
  { value: 'Andhra Pradesh', mr: 'आंध्र प्रदेश', hi: 'आंध्र प्रदेश' },
  { value: 'Arunachal Pradesh', mr: 'अरुणाचल प्रदेश', hi: 'अरुणाचल प्रदेश' },
  { value: 'Assam', mr: 'आसाम', hi: 'असम' },
  { value: 'Bihar', mr: 'बिहार', hi: 'बिहार' },
  { value: 'Chhattisgarh', mr: 'छत्तीसगढ', hi: 'छत्तीसगढ़' },
  { value: 'Goa', mr: 'गोवा', hi: 'गोवा' },
  { value: 'Gujarat', mr: 'गुजरात', hi: 'गुजरात' },
  { value: 'Haryana', mr: 'हरियाणा', hi: 'हरियाणा' },
  { value: 'Himachal Pradesh', mr: 'हिमाचल प्रदेश', hi: 'हिमाचल प्रदेश' },
  { value: 'Jharkhand', mr: 'झारखंड', hi: 'झारखंड' },
  { value: 'Karnataka', mr: 'कर्नाटक', hi: 'कर्नाटक' },
  { value: 'Kerala', mr: 'केरळ', hi: 'केरल' },
  { value: 'Madhya Pradesh', mr: 'मध्य प्रदेश', hi: 'मध्य प्रदेश' },
  { value: 'Maharashtra', mr: 'महाराष्ट्र', hi: 'महाराष्ट्र' },
  { value: 'Manipur', mr: 'मणिपूर', hi: 'मणिपुर' },
  { value: 'Meghalaya', mr: 'मेघालय', hi: 'मेघालय' },
  { value: 'Mizoram', mr: 'मिझोराम', hi: 'मिज़ोरम' },
  { value: 'Nagaland', mr: 'नागालँड', hi: 'नागालैंड' },
  { value: 'Odisha', mr: 'ओडिशा', hi: 'ओडिशा' },
  { value: 'Punjab', mr: 'पंजाब', hi: 'पंजाब' },
  { value: 'Rajasthan', mr: 'राजस्थान', hi: 'राजस्थान' },
  { value: 'Sikkim', mr: 'सिक्कीम', hi: 'सिक्किम' },
  { value: 'Tamil Nadu', mr: 'तमिळनाडू', hi: 'तमिलनाडु' },
  { value: 'Telangana', mr: 'तेलंगणा', hi: 'तेलंगाना' },
  { value: 'Tripura', mr: 'त्रिपुरा', hi: 'त्रिपुरा' },
  { value: 'Uttar Pradesh', mr: 'उत्तर प्रदेश', hi: 'उत्तर प्रदेश' },
  { value: 'Uttarakhand', mr: 'उत्तराखंड', hi: 'उत्तराखंड' },
  { value: 'West Bengal', mr: 'पश्चिम बंगाल', hi: 'पश्चिम बंगाल' },
  { value: 'Andaman and Nicobar Islands', mr: 'अंदमान आणि निकोबार', hi: 'अंडमान और निकोबार' },
  { value: 'Chandigarh', mr: 'चंदीगड', hi: 'चंडीगढ़' },
  { value: 'Dadra and Nagar Haveli and Daman and Diu', mr: 'दादरा नगर हवेली आणि दमण दीव', hi: 'दादरा नगर हवेली और दमन दीव' },
  { value: 'Delhi', mr: 'दिल्ली', hi: 'दिल्ली' },
  { value: 'Jammu and Kashmir', mr: 'जम्मू आणि काश्मीर', hi: 'जम्मू और कश्मीर' },
  { value: 'Ladakh', mr: 'लडाख', hi: 'लद्दाख' },
  { value: 'Lakshadweep', mr: 'लक्षद्वीप', hi: 'लक्षद्वीप' },
  { value: 'Puducherry', mr: 'पुदुच्चेरी', hi: 'पुदुच्चेरी' },
]

export function stateLabel(state, lang) {
  if (lang === 'en') return state.value
  const local = lang === 'hi' ? state.hi : state.mr
  return `${local} (${state.value})`
}
