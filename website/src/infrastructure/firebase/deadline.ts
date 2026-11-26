import { AppError, type AppErrorCode } from '../../domain/errors';

// Some SDK work (e.g. Chrome's availability check) ignores an AbortSignal.
export async function withDeadline<T>(
  timeoutMs: number,
  errorCode: AppErrorCode,
  run: (signal: AbortSignal, renew: (nextTimeoutMs?: number) => boolean) => Promise<T>,
  cancel?: AbortSignal,
): Promise<T> {
  const controller = new AbortController();
  let active = true;
  let limit = timeoutMs;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let stop: (() => void) | undefined;
  try {
    return await new Promise<T>((resolve, reject) => {
      stop = () => {
        if (!active) return;
        active = false;
        clearTimeout(timer);
        reject(cancel!.reason);
        controller.abort(cancel!.reason);
      };
      if (cancel?.aborted) { stop(); return; }
      cancel?.addEventListener('abort', stop, { once: true });
      function renew(nextTimeoutMs = limit) {
        if (!active) return false;
        limit = nextTimeoutMs;
        clearTimeout(timer);
        timer = setTimeout(() => {
          active = false;
          const error = new AppError(errorCode);
          reject(error);
          controller.abort(error);
        }, limit);
        return true;
      }
      renew();
      run(controller.signal, renew).then(resolve, reject);
    });
  } finally {
    active = false;
    clearTimeout(timer);
    if (stop) cancel?.removeEventListener('abort', stop);
  }
}
