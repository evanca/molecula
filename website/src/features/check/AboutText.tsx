// The About dialog: who built Molecula and the credits. Credits live only here, never on the landing or the check's steps.
const contest = 'https://firebasehybridaihackathon.devpost.com/';
const ogl = 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/';

export function AboutText() {
  return <>
    <h2>About Molecula</h2>
    <p>Ivanna Kaceviča built Molecula and submitted it to the <a href={contest} target="_blank" rel="noreferrer">#BuildHybridAI 2026</a> hackathon.</p>
    <h3>Credits</h3>
    <p>The hero video, the example photo and the sample photo were generated with Gemini.</p>
    <p>The cloud conversation reads pages from the NHS and the National Institute on Aging and replies in its own words, not theirs.</p>
    <p>NHS pages: Contains public sector information licensed under the <a href={ogl} target="_blank" rel="noreferrer">Open Government Licence v3.0</a>.</p>
  </>;
}
