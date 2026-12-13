import { LoaderCircle, RefreshCw } from "lucide-react";

const STATUS_OPTIONS = [
  { value: "all", label: "All statuses" },
  { value: "pending", label: "Pending" },
  { value: "accepted", label: "Accepted" },
  { value: "rejected", label: "Rejected" },
];

function formatDate(value) {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function StatusBadge({ status }) {
  const styles = {
    pending: "bg-amber-50 text-amber-800 ring-amber-200",
    accepted: "bg-emerald-50 text-emerald-800 ring-emerald-200",
    rejected: "bg-slate-100 text-slate-700 ring-slate-200",
  };

  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ring-1 ring-inset ${styles[status]}`}>
      {status}
    </span>
  );
}

function RequestColumn({
  direction,
  title,
  requests,
  statusFilter,
  onFilterChange,
  loading,
  error,
  actionError,
  actionRequestId,
  onAccept,
  onReject,
  onRetry,
}) {
  const isReceived = direction === "received";

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm sm:p-5" aria-labelledby={`${direction}-requests-title`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 id={`${direction}-requests-title`} className="text-lg font-semibold text-slate-950">
            {title}
          </h3>
          {!loading && !error && (
            <p className="mt-0.5 text-sm text-slate-500">
              {requests.length} {requests.length === 1 ? "request" : "requests"}
            </p>
          )}
        </div>
        <label>
          <span className="sr-only">Filter {direction} requests by status</span>
          <select
            className="min-h-10 rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            onChange={(event) => onFilterChange(direction, event.target.value)}
            value={statusFilter}
          >
            {STATUS_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {loading && (
        <div className="mt-5 flex min-h-28 items-center justify-center gap-2 text-sm text-slate-500" role="status">
          <LoaderCircle className="animate-spin text-blue-700" size={18} aria-hidden="true" />
          Loading {direction} requests...
        </div>
      )}

      {error && (
        <div className="mt-5 rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800" role="alert">
          <p>{error}</p>
          <button
            className="mt-3 inline-flex items-center gap-2 font-semibold underline underline-offset-2"
            onClick={onRetry}
            type="button"
          >
            <RefreshCw size={14} aria-hidden="true" />
            Retry loading requests
          </button>
        </div>
      )}

      {!loading && !error && requests.length === 0 && (
        <p className="mt-5 rounded-md bg-slate-50 px-4 py-8 text-center text-sm text-slate-500">
          {statusFilter === "all"
            ? `No ${direction} collaboration requests yet.`
            : `No ${statusFilter} ${direction} requests.`}
        </p>
      )}

      {actionError && isReceived && (
        <p className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800" role="alert">
          {actionError}
        </p>
      )}

      {!loading && !error && requests.length > 0 && (
        <ul className="mt-4 space-y-3">
          {requests.map((request) => {
            const creator = isReceived ? request.sender : request.recipient;
            const isActing = actionRequestId === request.id;

            return (
              <li key={request.id}>
                <article className="rounded-md border border-slate-200 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-slate-900">{creator.name}</p>
                      <p className="mt-0.5 truncate text-sm text-slate-500">@{creator.username}</p>
                    </div>
                    <StatusBadge status={request.status} />
                  </div>
                  <p className="mt-3 whitespace-pre-wrap break-words text-sm leading-6 text-slate-700">
                    {request.message}
                  </p>
                  <div className="mt-3 space-y-1 text-xs text-slate-500">
                    <p>{isReceived ? "Received" : "Sent"}: {formatDate(request.created_at)}</p>
                    {request.responded_at && (
                      <p>Responded: {formatDate(request.responded_at)}</p>
                    )}
                  </div>
                  {isReceived && request.status === "pending" && (
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button
                        className="min-h-10 rounded-md bg-emerald-700 px-3 text-sm font-semibold text-white transition hover:bg-emerald-800 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-emerald-100 disabled:opacity-50"
                        disabled={actionRequestId !== null}
                        onClick={() => onAccept(request.id)}
                        type="button"
                      >
                        {isActing ? "Updating..." : "Accept"}
                      </button>
                      <button
                        className="min-h-10 rounded-md border border-slate-300 px-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-slate-100 disabled:opacity-50"
                        disabled={actionRequestId !== null}
                        onClick={() => onReject(request.id)}
                        type="button"
                      >
                        {isActing ? "Updating..." : "Reject"}
                      </button>
                    </div>
                  )}
                </article>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

export default function CollaborationRequestsPanel({
  creator,
  sentRequests,
  receivedRequests,
  status,
  error,
  actionError,
  actionRequestId,
  filters,
  onFilterChange,
  onAccept,
  onReject,
  onRetry,
}) {
  return (
    <section aria-labelledby="collaboration-requests-heading" className="border-t border-slate-200 pt-8">
      <div className="mb-5">
        <h2 id="collaboration-requests-heading" className="text-xl font-bold text-slate-950">
          Collaboration requests
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Managing requests as <span className="font-semibold text-slate-800">{creator.name}</span>.
          Changing your selected profile changes this demo identity.
        </p>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <RequestColumn
          direction="received"
          title="Received"
          requests={receivedRequests}
          statusFilter={filters.received}
          onFilterChange={onFilterChange}
          loading={status === "loading"}
          error={error}
          actionError={actionError}
          actionRequestId={actionRequestId}
          onAccept={onAccept}
          onReject={onReject}
          onRetry={onRetry}
        />
        <RequestColumn
          direction="sent"
          title="Sent"
          requests={sentRequests}
          statusFilter={filters.sent}
          onFilterChange={onFilterChange}
          loading={status === "loading"}
          error={error}
          actionError={actionError}
          actionRequestId={actionRequestId}
          onAccept={onAccept}
          onReject={onReject}
          onRetry={onRetry}
        />
      </div>
    </section>
  );
}