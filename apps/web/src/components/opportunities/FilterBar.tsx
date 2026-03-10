'use client';

interface FilterBarProps {
  filters: {
    status: string;
    priority: string;
    min_score: string;
    state: string;
  };
  onChange: (key: string, value: string) => void;
  onReset: () => void;
}

const US_STATES = [
  'AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA','HI','ID','IL','IN','IA',
  'KS','KY','LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ',
  'NM','NY','NC','ND','OH','OK','OR','PA','RI','SC','SD','TN','TX','UT','VT',
  'VA','WA','WV','WI','WY','DC',
];

export default function FilterBar({ filters, onChange, onReset }: FilterBarProps) {
  return (
    <div className="flex flex-wrap items-center gap-3 px-6 py-3 bg-gray-50 border-b border-gray-100">
      <select
        className="text-sm border border-gray-300 rounded-lg px-3 py-1.5 bg-white focus:outline-none focus:ring-1 focus:ring-brand-500"
        value={filters.status}
        onChange={(e) => onChange('status', e.target.value)}
      >
        <option value="">All Statuses</option>
        <option value="new">New</option>
        <option value="updated">Updated</option>
        <option value="active">Active</option>
        <option value="under_review">Under Review</option>
        <option value="closed">Closed</option>
      </select>

      <select
        className="text-sm border border-gray-300 rounded-lg px-3 py-1.5 bg-white focus:outline-none focus:ring-1 focus:ring-brand-500"
        value={filters.priority}
        onChange={(e) => onChange('priority', e.target.value)}
      >
        <option value="">All Priorities</option>
        <option value="critical">Critical</option>
        <option value="high">High</option>
        <option value="medium">Medium</option>
        <option value="low">Low</option>
      </select>

      <select
        className="text-sm border border-gray-300 rounded-lg px-3 py-1.5 bg-white focus:outline-none focus:ring-1 focus:ring-brand-500"
        value={filters.min_score}
        onChange={(e) => onChange('min_score', e.target.value)}
      >
        <option value="">Any Score</option>
        <option value="20">Score ≥ 20</option>
        <option value="40">Score ≥ 40</option>
        <option value="60">Score ≥ 60</option>
        <option value="80">Score ≥ 80</option>
      </select>

      <select
        className="text-sm border border-gray-300 rounded-lg px-3 py-1.5 bg-white focus:outline-none focus:ring-1 focus:ring-brand-500"
        value={filters.state}
        onChange={(e) => onChange('state', e.target.value)}
      >
        <option value="">All States</option>
        {US_STATES.map((s) => (
          <option key={s} value={s}>{s}</option>
        ))}
      </select>

      <button
        onClick={onReset}
        className="text-sm text-gray-500 hover:text-gray-700 underline"
      >
        Reset
      </button>
    </div>
  );
}
