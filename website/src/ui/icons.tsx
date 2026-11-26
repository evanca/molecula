import type { ReactNode } from 'react';

/** 24 px stroke icons drawn as on the wireframe boards. They are decorative. */
function StrokeIcon({ size = 24, fill = false, width = 1.8, children }: { size?: number; fill?: boolean; width?: number; children: ReactNode }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill={fill ? 'currentColor' : 'none'} stroke={fill ? 'none' : 'currentColor'}
    strokeWidth={width} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">{children}</svg>;
}

type IconProps = { size?: number };

export const CameraIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <path d="M4 8h3l2-3h6l2 3h3v11H4z" /><circle cx="12" cy="13" r="3.5" />
</StrokeIcon>;

export const LockIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" />
</StrokeIcon>;


export const SparkleIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" />
</StrokeIcon>;

export const UploadIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <path d="M12 15V4" /><path d="M7.5 8.5L12 4l4.5 4.5" /><path d="M4 15v5h16v-5" />
</StrokeIcon>;

export const FrameIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <circle cx="12" cy="12" r="4" /><path d="M3 8V3h5m8 0h5v5m0 8v5h-5m-8 0H3v-5" />
</StrokeIcon>;

export const LightIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <circle cx="12" cy="12" r="4" /><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2m0-14-2 2M7 17l-2 2" />
</StrokeIcon>;

export const CheckCircleIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <circle cx="12" cy="12" r="9" /><path d="M8 12.5l2.5 2.5L16 9.5" />
</StrokeIcon>;

export const InfoIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <circle cx="12" cy="12" r="9" /><path d="M12 11v5" /><path d="M12 7.5h.01" />
</StrokeIcon>;

export const AlertIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <circle cx="12" cy="12" r="9" /><path d="M12 7.5v5.5" /><path d="M12 16.5h.01" />
</StrokeIcon>;

export const PersonIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <circle cx="12" cy="8" r="4" /><path d="M4 20c1.5-4 4.5-6 8-6s6.5 2 8 6" />
</StrokeIcon>;

export const BackIcon = ({ size }: IconProps) => <StrokeIcon size={size}>
  <path d="M19 12H5" /><path d="m11 6-6 6 6 6" />
</StrokeIcon>;

export const ArrowIcon = ({ size = 18 }: IconProps) => <StrokeIcon size={size}><path d="M5 12h14" /><path d="m13 6 6 6-6 6" /></StrokeIcon>;
export const MenuIcon = ({ size = 20 }: IconProps) => <StrokeIcon size={size}><line x1="4" y1="8" x2="20" y2="8" /><line x1="4" y1="16" x2="20" y2="16" /></StrokeIcon>;
export const CloseIcon = ({ size = 20 }: IconProps) => <StrokeIcon size={size}><path d="M6 6l12 12" /><path d="M18 6 6 18" /></StrokeIcon>;
export const PlayIcon = ({ size = 20 }: IconProps) => <StrokeIcon size={size} fill><path d="M8 5.5v13l11-6.5z" /></StrokeIcon>;
export const PauseIcon = ({ size = 20 }: IconProps) => <StrokeIcon size={size} fill>
  <rect x="6.5" y="5" width="3.6" height="14" rx="1" /><rect x="13.9" y="5" width="3.6" height="14" rx="1" />
</StrokeIcon>;
export const SoundOffIcon = ({ size = 22 }: IconProps) => <StrokeIcon size={size}>
  <path d="M11 5 6 9H2v6h4l5 4z" /><line x1="22" y1="9" x2="16" y2="15" /><line x1="16" y1="9" x2="22" y2="15" />
</StrokeIcon>;
export const SoundOnIcon = ({ size = 22 }: IconProps) => <StrokeIcon size={size}>
  <path d="M11 5 6 9H2v6h4l5 4z" /><path d="M15.5 8.5a5 5 0 0 1 0 7" /><path d="M19 5a10 10 0 0 1 0 14" />
</StrokeIcon>;
export const DownloadIcon = ({ size = 18 }: IconProps) => <StrokeIcon size={size}>
  <circle cx="12" cy="12" r="9" /><path d="M12 7.5v8" /><path d="m8.5 12.5 3.5 3.5 3.5-3.5" />
</StrokeIcon>;
export const LaptopIcon = ({ size = 22 }: IconProps) => <StrokeIcon size={size}><rect x="4" y="5" width="16" height="11" rx="1.5" /><path d="M2 19h20" /></StrokeIcon>;
export const LinkIcon = ({ size = 18 }: IconProps) => <StrokeIcon size={size}>
  <path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5" /><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5" />
</StrokeIcon>;
export const ChevronIcon = ({ size = 18 }: IconProps) => <StrokeIcon size={size}><path d="m9 6 6 6-6 6" /></StrokeIcon>;
export const CheckIcon = ({ size = 18 }: IconProps) => <StrokeIcon size={size} width={2}><path d="m5 12.5 4.5 4.5L19 7.5" /></StrokeIcon>;
