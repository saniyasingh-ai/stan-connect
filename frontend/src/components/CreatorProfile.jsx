import { useEffect, useState } from "react";
import { ArrowLeft, ExternalLink, LoaderCircle, MapPin, Pencil, UsersRound } from "lucide-react";

import { fetchCreator, patchCreator } from "../api/creators.js";
import CreatorProfileForm from "./CreatorProfileForm.jsx";

function creatorInitials(name) {
  const parts = name.trim().split(/\s+/).filter(Boolean).slice(0, 2);
  return parts.map((part) => part[0]).join("").toUpperCase() || "SC";
}

function ProfileDetail({ label, children }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 sm:p-5">
      <dt className="text-xs font-semibold uppercase text-slate-500">{label}</dt>
      <dd className="mt-2 whitespace-pre-wrap break-words text-sm leading-6 text-slate-800">
        {children || "Not provided"}
      </dd>
    </div>
  );
}

export default function CreatorProfile({
  creatorId,
  canEdit,
  onBack,
  onProfileUpdated,
}) {
  const [creator, setCreator] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [isEditing, setIsEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saveSuccess, setSaveSuccess] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setCreator(null);
    setError("");
    setStatus("loading");
    setIsEditing(false);

    fetchCreator(creatorId, { signal: controller.signal })
      .then((profile) => {
        setCreator(profile);
        setStatus("success");
      })
      .catch((requestError) => {
        if (requestError.name === "AbortError") return;
        setError(requestError.message);
        setStatus(requestError.status === 404 ? "not-found" : "error");
      });

    return () => controller.abort();
  }, [creatorId, retry]);

  async function handleSave(updates) {
    setSaving(true);
    setSaveError("");
    setSaveSuccess("");
    try {
      const updatedCreator = await patchCreator(creatorId, updates);
      setCreator(updatedCreator);
      await onProfileUpdated(updatedCreator);
      setIsEditing(false);
      setSaveSuccess("Profile saved successfully.");
    } catch (requestError) {
      setSaveError(
        requestError.status === 409
          ? "That username is already in use. Choose another username."
          : requestError.message,
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center px-4 py-4 sm:px-6 lg:px-8">
          <button
            className="inline-flex min-h-10 items-center gap-2 rounded-md px-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-100"
            onClick={onBack}
            type="button"
          >
            <ArrowLeft size={17} aria-hidden="true" />
            Back to discovery
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-7 sm:px-6 sm:py-10 lg:px-8">
        {status === "loading" && (
          <div className="flex min-h-56 items-center justify-center gap-3 rounded-lg border border-slate-200 bg-white text-sm text-slate-600" role="status">
            <LoaderCircle className="animate-spin text-blue-700" size={20} aria-hidden="true" />
            Loading creator profile...
          </div>
        )}

        {status === "not-found" && (
          <div className="rounded-lg border border-slate-200 bg-white px-5 py-12 text-center">
            <h1 className="text-xl font-semibold text-slate-950">Creator not found</h1>
            <p className="mt-2 text-sm text-slate-600">
              This creator profile may no longer be available.
            </p>
            <button
              className="mt-5 min-h-10 rounded-md bg-blue-700 px-4 text-sm font-semibold text-white hover:bg-blue-800"
              onClick={onBack}
              type="button"
            >
              Back to discovery
            </button>
          </div>
        )}

        {status === "error" && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-5 text-sm text-red-800" role="alert">
            <h1 className="font-semibold">Could not load this profile</h1>
            <p className="mt-2">{error}</p>
            <div className="mt-4 flex flex-wrap gap-3">
              <button
                className="min-h-10 rounded-md bg-blue-700 px-4 font-semibold text-white hover:bg-blue-800"
                onClick={() => setRetry((attempt) => attempt + 1)}
                type="button"
              >
                Retry
              </button>
              <button
                className="min-h-10 rounded-md border border-red-300 px-4 font-semibold text-red-800 hover:bg-red-100"
                onClick={onBack}
                type="button"
              >
                Back to discovery
              </button>
            </div>
          </div>
        )}

        {status === "success" && creator && (
          <>
            {isEditing ? (
              <CreatorProfileForm
                creator={creator}
                saving={saving}
                error={saveError}
                onSave={handleSave}
                onCancel={() => {
                  setIsEditing(false);
                  setSaveError("");
                }}
              />
            ) : (
              <>
                {saveSuccess && (
                  <p className="mb-4 rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800" role="status">
                    {saveSuccess}
                  </p>
                )}
                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-8">
              <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:gap-7">
                <div
                  className="flex size-24 shrink-0 items-center justify-center rounded-full bg-blue-100 text-2xl font-bold text-blue-800 sm:size-28"
                  aria-label={`${creator.name} initials avatar`}
                >
                  {creatorInitials(creator.name)}
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-blue-700">Creator profile</p>
                  <h1 className="mt-1 break-words text-2xl font-bold text-slate-950 sm:text-3xl">
                    {creator.name}
                  </h1>
                  <p className="mt-1 text-sm text-slate-500">@{creator.username}</p>
                  <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-slate-600">
                    <span className="inline-flex items-center gap-1.5">
                      <MapPin size={15} aria-hidden="true" />
                      {creator.locality
                        ? `${creator.city} | ${creator.locality}`
                        : creator.city}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <UsersRound size={15} aria-hidden="true" />
                      {creator.follower_count.toLocaleString()} followers
                    </span>
                  </div>
                </div>
                {canEdit && (
                  <button
                    className="inline-flex min-h-10 shrink-0 items-center justify-center gap-2 self-start rounded-md border border-slate-300 px-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-100 sm:ml-auto sm:self-center"
                    onClick={() => {
                      setSaveError("");
                      setSaveSuccess("");
                      setIsEditing(true);
                    }}
                    type="button"
                  >
                    <Pencil size={15} aria-hidden="true" />
                    Edit Profile
                  </button>
                )}
              </div>
              <p className="mt-6 max-w-3xl whitespace-pre-wrap text-sm leading-7 text-slate-700 sm:text-base">
                {creator.bio || "No bio provided."}
              </p>
              </section>

            <section className="mt-7" aria-labelledby="profile-details-heading">
              <h2 id="profile-details-heading" className="mb-4 text-lg font-bold text-slate-950">
                Creator details
              </h2>
              <dl className="grid gap-3 sm:grid-cols-2">
                <ProfileDetail label="Niche">{creator.niche}</ProfileDetail>
                <ProfileDetail label="Platform">{creator.platform}</ProfileDetail>
                <ProfileDetail label="Collaboration goals">
                  {creator.collaboration_goals}
                </ProfileDetail>
                <ProfileDetail label="Availability">{creator.availability}</ProfileDetail>
                <div className="sm:col-span-2">
                  <ProfileDetail label="Content style">{creator.content_style}</ProfileDetail>
                </div>
              </dl>
            </section>

            {(creator.instagram_url || creator.youtube_url || creator.other_social_links?.length > 0) && (
              <section className="mt-7" aria-labelledby="social-links-heading">
                <h2 id="social-links-heading" className="mb-4 text-lg font-bold text-slate-950">
                  Social links
                </h2>
                <div className="flex flex-wrap gap-3">
                  {creator.instagram_url && (
                    <a
                      className="inline-flex min-h-10 items-center gap-2 rounded-md border border-slate-200 bg-white px-3 text-sm font-medium text-blue-800 hover:border-blue-300"
                      href={creator.instagram_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Instagram <ExternalLink size={14} aria-hidden="true" />
                    </a>
                  )}
                  {creator.youtube_url && (
                    <a
                      className="inline-flex min-h-10 items-center gap-2 rounded-md border border-slate-200 bg-white px-3 text-sm font-medium text-blue-800 hover:border-blue-300"
                      href={creator.youtube_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      YouTube <ExternalLink size={14} aria-hidden="true" />
                    </a>
                  )}
                  {creator.other_social_links?.map((url) => (
                    <a
                      className="inline-flex min-h-10 max-w-full items-center gap-2 truncate rounded-md border border-slate-200 bg-white px-3 text-sm font-medium text-blue-800 hover:border-blue-300"
                      href={url}
                      key={url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <span className="truncate">{new URL(url).hostname}</span>
                      <ExternalLink className="shrink-0" size={14} aria-hidden="true" />
                    </a>
                  ))}
                </div>
              </section>
            )}
              </>
            )}
          </>
        )}
      </main>
    </div>
  );
}