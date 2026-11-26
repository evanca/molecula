import { featureNames, type FeatureObservation } from '../../domain/observations';
import { historyQuestions, type CheckReport, type HistoryKey } from '../../domain/report';
import { noticedChange, noticedLabels, noticedSign, noticedSize, type Noticed } from '../../domain/review';
import { Chip, LetterTile } from '../../ui';
import { WhoSaid } from './WhoSaid';

/** The letter, circled in red only when the person noticed the sign, and its name. */
function TileHead({ letter, name, noticed }: { letter: string; name: string; noticed?: Noticed | null }) {
  return <>
    <span className="tile-figure"><LetterTile letter={letter} large marked={noticed === 'noticed'} /></span>
    <h3 className="tile-title"><span className="tile-letter">{letter}</span> {name}</h3>
    {noticed && <Chip onCard dot={noticed === 'noticed' ? 'ink' : 'hollow'}>{noticedLabels[noticed]}</Chip>}
  </>;
}

function ObservationTile({ item }: { item: FeatureObservation }) {
  return <article className="report-tile">
    <TileHead letter={item.feature} name={featureNames[item.feature]} noticed={noticedSign(item)} />
    <WhoSaid item={item} />
  </article>;
}

/** A to E side by side. A, B and C keep the AI's line and the person's; D and E are the person's answers. */
export function ReportTiles({ report }: { report: CheckReport }) {
  const keys = Object.keys(historyQuestions) as HistoryKey[];
  return <div className="report-tiles">
    {report.observations.map(item => <ObservationTile key={item.feature} item={item} />)}
    <article className="report-tile">
      <TileHead letter="D" name="Diameter" noticed={noticedSize(report.sizeAnswer)} />
      <p className="tile-answer"><span aria-hidden="true" className="dot dot-ink" />Your size answer: <strong>{report.sizeAnswer}</strong></p>
    </article>
    <article className="report-tile">
      <TileHead letter="E" name="Evolving" noticed={noticedChange(report.history)} />
      <ul className="tile-history">{keys.map(key => <li key={key}>{historyQuestions[key]} <strong>{report.history[key]}</strong></li>)}</ul>
      <Chip onCard dot="ink" className="tile-foot">Your answers</Chip>
    </article>
  </div>;
}
