// Only the current language's form messages travel to the browser.
const raw = document.querySelector<HTMLFormElement>('form.inquiry')?.dataset.messages;
const messages: Record<string, string> = raw ? JSON.parse(raw) : {};
export const translated = Boolean(raw);
export const msg = (text: string) => Object.hasOwn(messages, text) ? messages[text] : text;
