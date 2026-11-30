// The 22 scheduled languages + English. `speech` is the BCP-47 tag we try with the browser speech APIs
// (availability depends on browser/OS; see LANGUAGES.md for what was actually tested).
export type Lang = { code: string; name: string; native: string; rtl?: boolean; speech?: string; script: string };

export const LANGS: Lang[] = [
  { code: "en", name: "English", native: "English", speech: "en-IN", script: "Latin" },
  { code: "as", name: "Assamese", native: "অসমীয়া", speech: "as-IN", script: "Bengali" },
  { code: "bn", name: "Bengali", native: "বাংলা", speech: "bn-IN", script: "Bengali" },
  { code: "brx", name: "Bodo", native: "बड़ो", script: "Devanagari" },
  { code: "doi", name: "Dogri", native: "डोगरी", script: "Devanagari" },
  { code: "gu", name: "Gujarati", native: "ગુજરાતી", speech: "gu-IN", script: "Gujarati" },
  { code: "hi", name: "Hindi", native: "हिन्दी", speech: "hi-IN", script: "Devanagari" },
  { code: "kn", name: "Kannada", native: "ಕನ್ನಡ", speech: "kn-IN", script: "Kannada" },
  { code: "ks", name: "Kashmiri", native: "کٲشُر", rtl: true, script: "Perso-Arabic" },
  { code: "kok", name: "Konkani", native: "कोंकणी", script: "Devanagari" },
  { code: "mai", name: "Maithili", native: "मैथिली", script: "Devanagari" },
  { code: "ml", name: "Malayalam", native: "മലയാളം", speech: "ml-IN", script: "Malayalam" },
  { code: "mni", name: "Manipuri (Meitei)", native: "ꯃꯦꯇꯦꯏ", script: "Meitei Mayek" },
  { code: "mr", name: "Marathi", native: "मराठी", speech: "mr-IN", script: "Devanagari" },
  { code: "ne", name: "Nepali", native: "नेपाली", speech: "ne-NP", script: "Devanagari" },
  { code: "or", name: "Odia", native: "ଓଡ଼ିଆ", speech: "or-IN", script: "Odia" },
  { code: "pa", name: "Punjabi", native: "ਪੰਜਾਬੀ", speech: "pa-IN", script: "Gurmukhi" },
  { code: "sa", name: "Sanskrit", native: "संस्कृतम्", script: "Devanagari" },
  { code: "sat", name: "Santali", native: "ᱥᱟᱱᱛᱟᱲᱤ", script: "Ol Chiki" },
  { code: "sd", name: "Sindhi", native: "سنڌي", rtl: true, script: "Perso-Arabic" },
  { code: "ta", name: "Tamil", native: "தமிழ்", speech: "ta-IN", script: "Tamil" },
  { code: "te", name: "Telugu", native: "తెలుగు", speech: "te-IN", script: "Telugu" },
  { code: "ur", name: "Urdu", native: "اردو", rtl: true, speech: "ur-IN", script: "Perso-Arabic" },
];

export const langByCode = (c: string) => LANGS.find((l) => l.code === c) ?? LANGS[0];
