const messages = {
  'invalid-photo': 'Choose a readable JPEG, PNG or HEIC/HEIF photo, up to 10 MB.',
  'invalid-heic': 'This HEIC/HEIF photo could not be opened. Try another photo or export it as a JPEG.',
  'heic-too-large': 'The decoded photo is too large. Export a smaller copy and try again.',
  'firebase-config': 'Firebase configuration is incomplete. Add your web app keys to website/.env.development.local and restart the dev server.',
  'local-unavailable': 'Chrome’s built-in AI isn’t available in this browser.',
  'local-init': 'Chrome could not prepare its built-in AI. Keep this tab open and try again. If Chrome is still downloading it, check your connection.',
  'local-timeout': 'Local photo analysis timed out. Try again or use a smaller JPEG or PNG image.',
  'local-failure': 'Local analysis stopped. Try the photo again.',
  'invalid-output': 'Chrome’s built-in AI returned an unusable answer. Try again.',
  'cloud-timeout': 'Cloud AI didn’t respond in time. Check your connection and try again.',
  'cloud-unavailable': 'Cloud AI isn’t available right now. Check your connection and try again.',
  'cloud-offline': 'You’re offline. Nothing was sent.',
} as const;

export type AppErrorCode = keyof typeof messages;

export class AppError extends Error {
  constructor(readonly code: AppErrorCode) {
    super(messages[code]);
  }
}
