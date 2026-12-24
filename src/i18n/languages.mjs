export const languages = [
  { code:'en', name:'English', flag:'us' },
  { code:'es', name:'Español', flag:'es' },
  { code:'it', name:'Italiano', flag:'it' },
  { code:'fr', name:'Français', flag:'fr' },
  { code:'tr', name:'Türkçe', flag:'tr' },
  { code:'hi', name:'हिन्दी', flag:'in' },
  { code:'vi', name:'Tiếng Việt', flag:'vn' },
  { code:'ko', name:'한국어', flag:'kr' },
  { code:'ja', name:'日本語', flag:'jp' },
];
export const translations = languages.filter(l => l.code !== 'en');
export const localPath = (code, path) => code === 'en' ? path : '/' + code + path;
