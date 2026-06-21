export function StatCard({ label, value, detail, tone = "cyan" }: { label: string; value: string; detail?: string; tone?: string }) {
  return <article className={`stat-card ${tone}`}><span>{label}</span><strong>{value}</strong>{detail && <small>{detail}</small>}</article>;
}

