import type { FeatureObservation } from '../domain/observations';
import { validatePhoto } from '../domain/photo';

export interface LocalMoleAnalyzer {
  /** `cancel` stops the attempt when the person clears the photo or leaves the step. */
  analyze(photo: Blob, progress?: (fraction: number) => void, cancel?: AbortSignal): Promise<FeatureObservation[]>;
}

export async function analyzePhoto(
  analyzer: LocalMoleAnalyzer,
  photo: Blob,
  progress?: (fraction: number) => void,
  cancel?: AbortSignal,
): Promise<FeatureObservation[]> {
  await validatePhoto(photo);
  cancel?.throwIfAborted();
  return analyzer.analyze(photo, progress, cancel);
}
