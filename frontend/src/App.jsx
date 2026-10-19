const focusCards = [
  {
    label: 'Quality First',
    value: '4 pillars',
    note: 'EPS, revenue, equity, FCF — separated from valuation noise.',
  },
  {
    label: 'Discipline',
    value: 'Checklist',
    note: 'A guided flow that slows decisions before fair value is shown.',
  },
  {
    label: 'Live Mode',
    value: 'Market data',
    note: 'Real data when available, fallback logic when providers degrade.',
  },
];

const navigation = ['Overview', 'Metrics', 'Valuation', 'Screener', 'Data Quality'];

export default function App() {
  const streamlitUrl = 'http://localhost:8501';

  return (
    <iframe
      title="BestInvest Live App"
      src={streamlitUrl}
      style={{
        width: '100vw',
        height: '100vh',
        border: 'none',
        display: 'block',
        margin: 0,
        padding: 0,
        overflow: 'hidden'
      }}
    />
  );
}
