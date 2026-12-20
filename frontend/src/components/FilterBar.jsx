const MATCH_TYPES = [
  { value: "all", label: "All" },
  { value: "similar", label: "Similar" },
  { value: "complementary", label: "Complementary" },
  { value: "discovery", label: "Discovery" },
];

const RESULT_LIMITS = [1, 5, 10, 20, 50, 100];

export default function FilterBar({ filters, onChange }) {
  function updateFilter(key, value) {
    onChange({ ...filters, [key]: value });
  }

  return (
    <div className="grid gap-5 rounded-lg border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 sm:items-end lg:grid-cols-[minmax(0,1.2fr)_minmax(12rem,1fr)_minmax(10rem,0.7fr)] lg:p-5">
      <fieldset>
        <legend className="mb-2 text-sm font-medium text-slate-700">Match type</legend>
        <div className="flex rounded-lg border border-slate-200 bg-slate-50 p-1" role="group" aria-label="Match type">
          {MATCH_TYPES.map((type) => (
            <button
              key={type.value}
              aria-pressed={filters.matchType === type.value}
              className={`min-h-10 flex-1 rounded-md px-3 text-sm font-medium transition ${filters.matchType === type.value ? "bg-blue-700 text-white shadow-sm" : "text-slate-600 hover:bg-white hover:text-slate-950"}`}
              onClick={() => updateFilter("matchType", type.value)}
              type="button"
            >
              {type.label}
            </button>
          ))}
        </div>
      </fieldset>

      <label className="block">
        <span className="mb-2 flex items-center justify-between text-sm font-medium text-slate-700">
          Minimum score
          <span className="tabular-nums text-blue-800">{filters.minScore}</span>
        </span>
        <input
          className="h-10 w-full cursor-pointer accent-blue-700"
          type="range"
          min="0"
          max="100"
          step="5"
          value={filters.minScore}
          onChange={(event) => updateFilter("minScore", Number(event.target.value))}
          aria-label="Minimum compatibility score"
        />
        <span className="flex justify-between text-xs text-slate-400">
          <span>0</span>
          <span>100</span>
        </span>
      </label>

      <label className="block">
        <span className="mb-2 block text-sm font-medium text-slate-700">Maximum results</span>
        <select
          className="h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900 outline-none transition focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          value={filters.limit}
          onChange={(event) => updateFilter("limit", Number(event.target.value))}
        >
          {RESULT_LIMITS.map((limit) => (
            <option key={limit} value={limit}>
              {limit} {limit === 1 ? "result" : "results"}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
