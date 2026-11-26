/**
 * Chrome's own requirements for its built-in AI on desktop, in plain words (#77, finding 3). Source, checked on
 * 24 November 2026: "Required hardware" on Chrome's Get started page (last updated 20 May 2025) and "Review the hardware
 * requirements" on the Prompt API page (last updated 21 October 2026).
 */
export const chromeRequirementsUrl = 'https://developer.chrome.com/docs/ai/get-started';
export const chromeRequirements = [
  'Windows 10 or 11, macOS 13 or later, Linux, or a Chromebook Plus',
  'At least 22 GB of free storage on the drive that holds your Chrome profile',
  'A graphics processor (GPU) with more than 4 GB of memory, or at least 16 GB of RAM and 4 processor cores',
  'An unmetered internet connection for the one-time download',
];
