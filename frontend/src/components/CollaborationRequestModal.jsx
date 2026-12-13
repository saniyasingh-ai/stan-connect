import { useState } from "react";
import { LoaderCircle, Send, X } from "lucide-react";

function creatorLocation(creator) {
  return creator.locality
    ? `${creator.city} | ${creator.locality}`
    : creator.city;
}

export default function CollaborationRequestModal({
  sender,
  recipient,
  status,
  error,
  onSubmit,
  onClose,
}) {
  const [message, setMessage] = useState("");
  const [validationError, setValidationError] = useState("");
  const isSending = status === "loading";

  function handleSubmit(event) {
    event.preventDefault();
    const trimmedMessage = message.trim();
    if (!trimmedMessage) {
      setValidationError("Write a short personal message before sending.");
      return;
    }

    setValidationError("");
    onSubmit(trimmedMessage);
  }

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-slate-950/45 p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !isSending) onClose();
      }}
    >
      <section
        aria-labelledby="request-modal-title"
        aria-modal="true"
        className="my-auto w-full max-w-lg rounded-xl border border-slate-200 bg-white p-5 shadow-2xl sm:p-6"
        role="dialog"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold text-blue-700">Collaboration request</p>
            <h2 id="request-modal-title" className="mt-1 text-xl font-bold text-slate-950">
              Connect with {recipient.name}
            </h2>
          </div>
          <button
            aria-label="Close request form"
            className="rounded-md p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-100 disabled:opacity-50"
            disabled={isSending}
            onClick={onClose}
            type="button"
          >
            <X size={19} aria-hidden="true" />
          </button>
        </div>

        <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4">
          <p className="font-semibold text-slate-900">{recipient.name}</p>
          <p className="mt-0.5 text-sm text-slate-500">@{recipient.username}</p>
          <p className="mt-3 text-sm text-slate-700">
            {recipient.niche} · {creatorLocation(recipient)} · {recipient.platform}
          </p>
        </div>

        {status === "success" ? (
          <div className="mt-5" role="status">
            <p className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
              Your collaboration request was sent to {recipient.name}.
            </p>
            <button
              className="mt-5 min-h-11 w-full rounded-md bg-blue-700 px-4 text-sm font-semibold text-white transition hover:bg-blue-800 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-200"
              onClick={onClose}
              type="button"
            >
              Done
            </button>
          </div>
        ) : (
          <form className="mt-5" onSubmit={handleSubmit}>
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-slate-800">
                Personal message
              </span>
              <textarea
                className="min-h-32 w-full resize-y rounded-lg border border-slate-300 px-3 py-3 text-sm leading-6 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100 disabled:bg-slate-50"
                disabled={isSending}
                maxLength={1000}
                onChange={(event) => setMessage(event.target.value)}
                placeholder={`Tell ${recipient.name.split(" ")[0]} what you would like to create together...`}
                value={message}
                aria-describedby="request-message-count"
              />
            </label>
            <div className="mt-1 flex justify-between gap-3 text-xs text-slate-500">
              <span id="request-message-count">{message.length}/1000 characters</span>
              <span>From {sender.name}</span>
            </div>

            {(validationError || error) && (
              <p className="mt-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800" role="alert">
                {validationError || error}
              </p>
            )}

            <div className="mt-5 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
              <button
                className="min-h-11 rounded-md border border-slate-300 px-4 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-100 disabled:opacity-50"
                disabled={isSending}
                onClick={onClose}
                type="button"
              >
                Cancel
              </button>
              <button
                className="inline-flex min-h-11 items-center justify-center gap-2 rounded-md bg-blue-700 px-4 text-sm font-semibold text-white transition hover:bg-blue-800 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-200 disabled:cursor-not-allowed disabled:bg-blue-400"
                disabled={isSending}
                type="submit"
              >
                {isSending ? (
                  <>
                    <LoaderCircle className="animate-spin" size={17} aria-hidden="true" />
                    Sending...
                  </>
                ) : (
                  <>
                    <Send size={15} aria-hidden="true" />
                    Send request
                  </>
                )}
              </button>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}