import { useId } from 'react';

export type HorizonKind = 'photo' | 'signs' | 'size' | 'questions' | 'summary';

/** A dome standing on the horizon line, with its soft blue reflection below the line. */
function Dome({ cx, line, r, blur, clip }: { cx: number; line: number; r: number; blur: string; clip: string }) {
  return <>
    <g clipPath={`url(#${clip})`}><circle cx={cx} cy={line} r={r} className="horizon-glow" filter={`url(#${blur})`} /></g>
    <path d={`M${cx - r} ${line}a${r} ${r} 0 0 1 ${2 * r} 0z`} className="horizon-shape" />
  </>;
}

const letters = (text: string, centres: number[], y: number) => centres.map((x, i) =>
  <text key={text[i]} x={x} y={y} textAnchor="middle" className="horizon-letter">{text[i]}</text>);

/** The decorative Horizon drawing for each check step: black shapes above a thin line, blue glow below it. */
export function HorizonGraphic({ kind }: { kind: HorizonKind }) {
  const id = useId().replace(/:/g, ''), blur = `${id}-blur`, clip = `${id}-clip`;
  const wide = kind === 'summary', [width, height, line] = wide ? [460, 190, 110] : [240, 248, 150];
  const dome = (cx: number, r: number) => <Dome key={cx} cx={cx} line={line} r={r} blur={blur} clip={clip} />;
  return <svg aria-hidden="true" focusable="false" className={wide ? 'horizon-graphic horizon-graphic-wide' : 'horizon-graphic'} viewBox={`0 0 ${width} ${height}`}>
    <defs>
      <filter id={blur} x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation={kind === 'photo' || kind === 'size' || kind === 'questions' ? 12 : 7} /></filter>
      <clipPath id={clip}><rect x="-48" y={line} width={width + 96} height={height - line + 48} /></clipPath>
    </defs>
    {kind === 'photo' && <>{dome(120, 88)}<rect x="12.75" y="30.75" width="214.5" height="214.5" className="horizon-stroke" /><circle cx="26" cy="44" r="3.5" className="horizon-accent" /></>}
    {kind === 'signs' && <>{[40, 120, 200].map(cx => dome(cx, 32))}{letters('ABC', [40, 120, 200], 106)}</>}
    {kind === 'size' && <>{dome(120, 88)}<rect x="32" y={line - 1} width="176" height="3" className="horizon-accent" /><circle cx="32" cy={line} r="6.5" className="horizon-accent" /><circle cx="208" cy={line} r="6.5" className="horizon-accent" /></>}
    {kind === 'questions' && <>{dome(120, 36)}{[58, 80].map(r => <path key={r} d={`M${120 - r} ${line}a${r} ${r} 0 0 1 ${2 * r} 0`} className="horizon-stroke" />)}<path d={`M16 ${line}a104 104 0 0 1 208 0`} className="horizon-stroke horizon-dashed" /></>}
    {wide && <>{[44, 136, 230, 324, 416].map(cx => dome(cx, 38))}{letters('ABCDE', [44, 136, 230, 324, 416], 58)}</>}
    <line x1="0" x2={width} y1={line + 0.5} y2={line + 0.5} className="horizon-line" />
  </svg>;
}
