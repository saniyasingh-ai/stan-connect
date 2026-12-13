import { ChevronDown, Send, UserRound } from "lucide-react";

const FACTORS = [
  ["niche", "Niche compatibility"],
  ["location", "Location compatibility"],
  ["collaboration_goals", "Collaboration goals"],
  ["availability", "Availability"],
  ["content_style", "Content style"],
];

function formatNumber(value) {
  return new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(value);
}

export default function CreatorCard({
  match,
  currentCreatorId,
  requestsLoading,
  hasPendingRequest,
  onConnect,
  onViewProfile,
}) {
  const { creator } = match;
  const location = creator.locality
    ? `${creator.city} | ${creator.locality}`
    : creator.city;

  return (
    <article className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm transition hover:border-blue-200 hover:shadow-md">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h3 className="truncate text-lg font-semibold text-slate-950">{creator.name}</h3>
          <p className="mt-0.5 truncate text-sm text-slate-500">@{creator.username}</p>
        </div>
        <div className="shrink-0 text-right">
          <p className="text-2xl font-bold tabular-nums text-blue-800">
            {formatNumber(match.score)}
            <span className="ml-1 text-xs font-medium text-slate-400">/ 100</span>
          </p>
          <p className="mt-1 text-xs font-semibold uppercase text-slate-500">
            {match.match_type} match
          </p>
        </div>
      </div>

      <p className="mt-4 text-sm leading-6 text-slate-600">{creator.bio}</p>

      <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 border-y border-slate-100 py-4 text-sm sm:grid-cols-4">
        <div className="col-span-2 sm:col-span-2">
          <dt className="text-xs font-medium uppercase text-slate-400">Location</dt>
          <dd className="mt-1 truncate font-medium text-slate-800">{location}</dd>
        </div>
        <div>
          <dt className="text-xs font-medium uppercase text-slate-400">Niche</dt>
          <dd className="mt-1 truncate font-medium text-slate-800">{creator.niche}</dd>
        </div>
        <div>
          <dt className="text-xs font-medium uppercase text-slate-400">Platform</dt>
          <dd className="mt-1 truncate font-medium text-slate-800">{creator.platform}</dd>
        </div>
        <div className="col-span-2 sm:col-span-4">
          <dt className="text-xs font-medium uppercase text-slate-400">Followers</dt>
          <dd className="mt-1 font-medium tabular-nums text-slate-800">
            {creator.follower_count.toLocaleString()}
          </dd>
        </div>
      </dl>

      <div className="flex flex-wrap justify-end gap-2 border-b border-slate-100 pb-4">
        <button
          className="inline-flex min-h-10 items-center gap-2 rounded-md border border-slate-300 px-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-100"
          type="button"
          onClick={() => onViewProfile(creator.id)}
        >
          <UserRound size={15} aria-hidden="true" />
          View Profile
        </button>
        <button
          className="inline-flex min-h-10 items-center gap-2 rounded-md bg-blue-700 px-4 text-sm font-semibold text-white transition hover:bg-blue-800 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-200 disabled:cursor-not-allowed disabled:bg-slate-300"
          type="button"
          disabled={
            creator.id === currentCreatorId || requestsLoading || hasPendingRequest
          }
          onClick={() => onConnect(creator)}
        >
          <Send size={15} aria-hidden="true" />
          {creator.id === currentCreatorId
            ? "Your profile"
            : hasPendingRequest
              ? "Request pending"
              : "Connect"}
        </button>
      </div>

      <div className="py-4">
        <p className="mb-2 text-sm font-semibold text-slate-800">Match reasons</p>
        <ul className="grid gap-2 text-sm text-slate-600 sm:grid-cols-2">
          {match.reasons.map((reason, index) => (
            <li className="flex gap-2" key={`${reason}-${index}`}>
              <span className="mt-2 size-1.5 shrink-0 rounded-full bg-blue-600" aria-hidden="true" />
              <span>{reason}</span>
            </li>
          ))}
        </ul>
      </div>

      <details className="group border-t border-slate-100 pt-3">
        <summary className="flex cursor-pointer list-none items-center justify-between gap-3 rounded-md py-2 text-sm font-semibold text-blue-800 outline-none focus-visible:ring-4 focus-visible:ring-blue-100 [&::-webkit-details-marker]:hidden">
          Why this match?
          <ChevronDown className="transition-transform group-open:rotate-180" size={18} aria-hidden="true" />
        </summary>
        <div className="mt-2 grid gap-3">
          {FACTORS.map(([key, label]) => {
            const factor = match.breakdown[key];
            if (!factor) return null;

            return (
              <div className="rounded-md bg-slate-50 p-3" key={key}>
                <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
                  <h4 className="text-sm font-semibold text-slate-800">{label}</h4>
                  <span className="text-xs font-medium tabular-nums text-slate-500">
                    Weight {formatNumber(factor.weight)}%
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs tabular-nums text-slate-600">
                  <span>Factor score {formatNumber(factor.score)}%</span>
                  <span>Weighted score {formatNumber(factor.weighted_score)} points</span>
                </div>
                <p className="mt-2 text-sm leading-5 text-slate-600">{factor.reason}</p>
              </div>
            );
          })}
        </div>
      </details>
    </article>
  );
}
