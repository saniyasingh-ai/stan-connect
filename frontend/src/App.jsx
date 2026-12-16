
import { useEffect, useState } from "react";
import { LoaderCircle, Sparkles, UserRound, UsersRound } from "lucide-react";

import {
  decideCollaborationRequest,
  fetchCreatorMatches,
  fetchCreators,
  fetchReceivedCollaborationRequests,
  fetchSentCollaborationRequests,
  sendCollaborationRequest,
} from "./api/creators.js";

import {
  getCurrentUser,
  loginUser,
  logoutUser,
  registerUser,
} from "./api/auth.js";

import AuthPage from "./components/AuthPage.jsx";
import CreatorOnboarding from "./components/CreatorOnboarding.jsx";
import CreatorProfileCard from "./components/CreatorProfileCard.jsx";
import CollaborationRequestModal from "./components/CollaborationRequestModal.jsx";
import CollaborationRequestsPanel from "./components/CollaborationRequestsPanel.jsx";
import CreatorProfile from "./components/CreatorProfile.jsx";
import FilterBar from "./components/FilterBar.jsx";

const INITIAL_FILTERS = { matchType: "all", minScore: 0, limit: 10 };

function creatorLocation(creator) {
  return creator.locality
    ? `${creator.city} | ${creator.locality}`
    : creator.city;
}

// Main App with Authentication
export default function App() {
  const [authStatus, setAuthStatus] = useState("loading");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState("");
  const [onboardingRequired, setOnboardingRequired] = useState(false);
  const [profilePreview, setProfilePreview] = useState(null);

  // Check existing session when app opens
  useEffect(() => {
    getCurrentUser()
      .then(() => {
        setAuthStatus("authenticated");
      })
      .catch((error) => {
        setAuthStatus("unauthenticated");

        if (error.status !== 401) {
          setAuthError(error.message);
        }
      });
  }, []);

  // Login
  async function handleLogin(credentials) {
    setAuthLoading(true);
    setAuthError("");

    try {
      await loginUser(credentials);
      await getCurrentUser();
      setAuthStatus("authenticated");
    } catch (error) {
      setAuthError(error.message);
    } finally {
      setAuthLoading(false);
    }
  }

  // Registration
  async function handleRegister(credentials) {
    setAuthLoading(true);
    setAuthError("");

    try {
      await registerUser(credentials);
      await loginUser(credentials);
      await getCurrentUser();
      setProfilePreview(null);
      setOnboardingRequired(true);
      setAuthStatus("authenticated");
    } catch (error) {
      setAuthError(error.message);
    } finally {
      setAuthLoading(false);
    }
  }

  // Logout
  async function handleLogout() {
    setAuthError("");

    try {
      await logoutUser();
    } catch (error) {
      setAuthError(error.message);
    } finally {
      setOnboardingRequired(false);
      setProfilePreview(null);
      setAuthStatus("unauthenticated");
    }
  }

  // Loading screen while checking session
  if (authStatus === "loading") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <LoaderCircle
          className="animate-spin text-blue-700"
          size={28}
          aria-hidden="true"
        />
        <span className="ml-3 text-sm text-slate-600">
          Checking your session...
        </span>
      </div>
    );
  }

  // Show Login/Register when not authenticated
  if (authStatus === "unauthenticated") {
    return (
      <AuthPage
        onLogin={handleLogin}
        onRegister={handleRegister}
        loading={authLoading}
        error={authError}
      />
    );
  }

  if (onboardingRequired) {
    if (!profilePreview) {
      return <CreatorOnboarding onSubmit={setProfilePreview} />;
    }

    const previewCreator = {
      name: profilePreview.creatorName,
      username: profilePreview.username,
      city: profilePreview.location,
      niche: profilePreview.niche,
      platform: "Not specified",
      follower_count: profilePreview.followerCount,
      collaboration_goals: profilePreview.collaborationGoals,
      availability: profilePreview.availability,
      content_style: profilePreview.contentStyle,
    };

    return (
      <main className="min-h-screen bg-slate-50 px-4 py-10 text-slate-900 sm:px-6">
        <section className="mx-auto max-w-2xl">
          <p className="text-sm font-semibold text-blue-700">Profile preview</p>
          <h1 className="mt-2 text-2xl font-bold tracking-tight">Your creator profile is ready</h1>
          <p className="mb-6 mt-2 text-sm leading-6 text-slate-600">
            This is a local preview. Your profile has not been saved to the server.
          </p>
          <CreatorProfileCard creator={previewCreator} showActions={false} />
          <button
            type="button"
            onClick={() => setOnboardingRequired(false)}
            className="mt-5 min-h-11 w-full rounded-lg bg-blue-700 px-4 text-sm font-semibold text-white transition hover:bg-blue-800 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-200"
          >
            Continue to creator discovery
          </button>
        </section>
      </main>
    );
  }

  // Show existing app after authentication
  return <CreatorDiscovery onLogout={handleLogout} />;
}

// Existing Creator Discovery
function CreatorDiscovery({ onLogout }) {
  const [creators, setCreators] = useState([]);
  const [selectedCreatorId, setSelectedCreatorId] = useState("");
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [matches, setMatches] = useState([]);
  const [creatorStatus, setCreatorStatus] = useState("loading");
  const [creatorError, setCreatorError] = useState("");
  const [matchStatus, setMatchStatus] = useState("idle");
  const [matchError, setMatchError] = useState("");
  const [creatorRetry, setCreatorRetry] = useState(0);
  const [matchRetry, setMatchRetry] = useState(0);
  const [requestTarget, setRequestTarget] = useState(null);
  const [sendStatus, setSendStatus] = useState("idle");
  const [sendError, setSendError] = useState("");
  const [sentRequests, setSentRequests] = useState([]);
  const [receivedRequests, setReceivedRequests] = useState([]);
  const [requestListStatus, setRequestListStatus] = useState("idle");
  const [requestListError, setRequestListError] = useState("");
  const [requestActionError, setRequestActionError] = useState("");
  const [requestActionId, setRequestActionId] = useState(null);
  const [requestRefresh, setRequestRefresh] = useState(0);
  const [requestFilters, setRequestFilters] = useState({
    sent: "all",
    received: "all",
  });
  const [profileCreatorId, setProfileCreatorId] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    setCreatorStatus("loading");
    setCreatorError("");

    fetchCreators({ signal: controller.signal })
      .then((profiles) => {
        setCreators(profiles);
        setSelectedCreatorId((currentId) => {
          const currentExists = profiles.some(
            (profile) => String(profile.id) === currentId,
          );

          return currentExists
            ? currentId
            : profiles[0]
              ? String(profiles[0].id)
              : "";
        });

        setCreatorStatus("success");
      })
      .catch((error) => {
        if (error.name === "AbortError") return;

        setCreatorError(error.message);
        setCreatorStatus("error");
      });

    return () => controller.abort();
  }, [creatorRetry]);

  useEffect(() => {
    if (!selectedCreatorId || creatorStatus !== "success") {
      setMatches([]);
      setMatchStatus("idle");
      return undefined;
    }

    const controller = new AbortController();
    setMatches([]);
    setMatchError("");
    setMatchStatus("loading");

    const timer = window.setTimeout(() => {
      fetchCreatorMatches(Number(selectedCreatorId), {
        matchType: filters.matchType,
        minScore: filters.minScore,
        limit: filters.limit,
        signal: controller.signal,
      })
        .then((results) => {
          setMatches(results);
          setMatchStatus("success");
        })
        .catch((error) => {
          if (error.name === "AbortError") return;

          setMatchError(error.message);
          setMatchStatus("error");
        });
    }, 250);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [selectedCreatorId, filters, creatorStatus, matchRetry]);

  useEffect(() => {
    setRequestTarget(null);
    setSendStatus("idle");
    setSendError("");
  }, [selectedCreatorId]);

  useEffect(() => {
    if (!selectedCreatorId || creatorStatus !== "success") {
      setSentRequests([]);
      setReceivedRequests([]);
      setRequestListStatus("idle");
      return undefined;
    }

    const controller = new AbortController();
    const creatorId = Number(selectedCreatorId);

    setRequestListStatus("loading");
    setRequestListError("");
    setRequestActionError("");

    Promise.all([
      fetchSentCollaborationRequests(creatorId, {
        status: requestFilters.sent,
        signal: controller.signal,
      }),
      fetchReceivedCollaborationRequests(creatorId, {
        status: requestFilters.received,
        signal: controller.signal,
      }),
    ])
      .then(([sent, received]) => {
        setSentRequests(sent);
        setReceivedRequests(received);
        setRequestListStatus("success");
      })
      .catch((error) => {
        if (error.name === "AbortError") return;

        setRequestListError(error.message);
        setRequestListStatus("error");
      });

    return () => controller.abort();
  }, [
    selectedCreatorId,
    creatorStatus,
    requestFilters,
    requestRefresh,
  ]);

  const selectedCreator = creators.find(
    (creator) => String(creator.id) === selectedCreatorId,
  );

  function handleSendRequest(message) {
    if (!selectedCreatorId || !requestTarget) {
      return Promise.resolve();
    }

    if (Number(selectedCreatorId) === requestTarget.id) {
      setSendError(
        "You cannot send a collaboration request to your own profile.",
      );
      setSendStatus("error");
      return Promise.resolve();
    }

    setSendStatus("loading");
    setSendError("");

    return sendCollaborationRequest(Number(selectedCreatorId), {
      recipientId: requestTarget.id,
      message,
    })
      .then(() => {
        setSendStatus("success");
        setRequestRefresh((version) => version + 1);
      })
      .catch((error) => {
        setSendError(
          error.status === 409
            ? "A pending request already exists between these creators."
            : error.message,
        );

        setSendStatus("error");
      });
  }

  async function handleRequestDecision(requestId, action) {
    if (!selectedCreatorId) return;

    setRequestActionId(requestId);
    setRequestActionError("");

    try {
      await decideCollaborationRequest(
        Number(selectedCreatorId),
        requestId,
        action,
      );

      setRequestRefresh((version) => version + 1);
    } catch (error) {
      setRequestActionError(error.message);
    } finally {
      setRequestActionId(null);
    }
  }

  function closeRequestModal() {
    setRequestTarget(null);
    setSendStatus("idle");
    setSendError("");
  }

  function handleSelectedProfileChange(event) {
    setRequestTarget(null);
    setSendStatus("idle");
    setSendError("");
    setSelectedCreatorId(event.target.value);
  }

  function hasPendingRequestWith(creatorId) {
    return (
      sentRequests.some(
        (request) =>
          request.recipient.id === creatorId &&
          request.status === "pending",
      ) ||
      receivedRequests.some(
        (request) =>
          request.sender.id === creatorId &&
          request.status === "pending",
      )
    );
  }

  async function handleProfileUpdated(updatedCreator) {
    setCreators((current) =>
      current.map((creator) =>
        creator.id === updatedCreator.id ? updatedCreator : creator,
      ),
    );

    setMatchRetry((attempt) => attempt + 1);
    setRequestRefresh((version) => version + 1);
  }

  if (profileCreatorId !== null) {
    return (
      <CreatorProfile
        creatorId={profileCreatorId}
        canEdit={profileCreatorId === Number(selectedCreatorId)}
        onBack={() => setProfileCreatorId(null)}
        onProfileUpdated={handleProfileUpdated}
      />
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <a
            className="flex items-center gap-3"
            href="#top"
            aria-label="Stan Connect home"
          >
            <span className="flex size-10 items-center justify-center rounded-lg bg-blue-700 text-white">
              <UsersRound aria-hidden="true" size={21} />
            </span>

            <span className="text-lg font-bold tracking-tight text-slate-950">
              Stan Connect
            </span>
          </a>

          <div className="flex items-center gap-4">
            <span className="hidden items-center gap-2 text-sm text-slate-500 sm:flex">
              <span
                className={`size-2 rounded-full ${
                  creatorStatus === "success"
                    ? "bg-emerald-500"
                    : creatorStatus === "error"
                      ? "bg-red-500"
                      : "bg-amber-400"
                }`}
                aria-hidden="true"
              />

              {creatorStatus === "success"
                ? "Connected"
                : creatorStatus === "error"
                  ? "Connection issue"
                  : "Connecting"}
            </span>

            <button
              type="button"
              onClick={onLogout}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main
        id="top"
        className="mx-auto max-w-7xl px-4 pb-16 sm:px-6 lg:px-8"
      >
        <section className="border-b border-slate-200 py-8 sm:py-10">
          <div className="flex items-center gap-2 text-sm font-semibold text-blue-700">
            <Sparkles aria-hidden="true" size={16} />
            Creator discovery
          </div>

          <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
            Find your next collaboration
          </h1>

          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600 sm:text-base">
            Explore creators whose niche, goals, schedule, and style align
            with yours.
          </p>
        </section>

        <section
          aria-labelledby="profile-heading"
          className="grid gap-6 border-b border-slate-200 py-7 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] lg:items-start"
        >
          <div>
            <h2
              id="profile-heading"
              className="text-base font-semibold text-slate-950"
            >
              Your creator profile
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Choose the profile to find matches for.
            </p>

            {creatorStatus === "loading" && (
              <div
                className="mt-4 flex items-center gap-2 text-sm text-slate-500"
                role="status"
              >
                <LoaderCircle
                  className="animate-spin"
                  size={17}
                  aria-hidden="true"
                />
                Loading creator profiles...
              </div>
            )}

            {creatorStatus === "error" && (
              <div
                className="mt-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800"
                role="alert"
              >
                <p>{creatorError}</p>

                <button
                  className="mt-3 font-semibold underline underline-offset-2"
                  onClick={() =>
                    setCreatorRetry((attempt) => attempt + 1)
                  }
                  type="button"
                >
                  Retry loading profiles
                </button>
              </div>
            )}

            {creatorStatus === "success" && creators.length === 0 && (
              <p className="mt-4 rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-600">
                No creator profiles are available yet.
              </p>
            )}

            {creatorStatus === "success" && creators.length > 0 && (
              <label className="mt-4 block">
                <span className="sr-only">
                  Select your creator profile
                </span>

                <select
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-3 text-sm text-slate-900 shadow-sm outline-none transition focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
                  value={selectedCreatorId}
                  onChange={handleSelectedProfileChange}
                >
                  {creators.map((creator) => (
                    <option key={creator.id} value={creator.id}>
                      {creator.name} | @{creator.username} | {creator.city}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </div>

          {selectedCreator && (
            <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-lg font-semibold text-slate-950">
                    {selectedCreator.name}
                  </p>

                  <p className="mt-0.5 text-sm text-slate-500">
                    @{selectedCreator.username}
                  </p>
                </div>

                <span className="rounded-md bg-blue-50 px-2.5 py-1 text-sm font-semibold text-blue-800">
                  {selectedCreator.niche}
                </span>
              </div>

              <p className="mt-3 text-sm leading-6 text-slate-600">
                {selectedCreator.bio}
              </p>

              <p className="mt-3 text-xs leading-5 text-blue-800">
                Demo identity: changing the selected profile changes whose
                sent and received requests you manage.
              </p>

              <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 border-t border-slate-100 pt-3 text-sm text-slate-600">
                <span>{creatorLocation(selectedCreator)}</span>
                <span>{selectedCreator.platform}</span>
                <span>
                  {selectedCreator.follower_count.toLocaleString()} followers
                </span>
              </div>

              <button
                className="mt-4 inline-flex min-h-10 items-center gap-2 rounded-md border border-slate-300 px-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-100"
                onClick={() => setProfileCreatorId(selectedCreator.id)}
                type="button"
              >
                <UserRound size={15} aria-hidden="true" />
                View Profile
              </button>
            </div>
          )}
        </section>

        <section
          aria-labelledby="filters-heading"
          className="border-b border-slate-200 py-6"
        >
          <div className="mb-4">
            <h2
              id="filters-heading"
              className="text-base font-semibold text-slate-950"
            >
              Match filters
            </h2>
          </div>

          <FilterBar filters={filters} onChange={setFilters} />
        </section>

        <section aria-labelledby="matches-heading" className="pt-7">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2
                id="matches-heading"
                className="text-xl font-bold text-slate-950"
              >
                Creator matches
              </h2>

              {matchStatus === "success" && (
                <p className="mt-1 text-sm text-slate-500">
                  {matches.length}{" "}
                  {matches.length === 1 ? "match" : "matches"}
                  {selectedCreator ? ` for ${selectedCreator.name}` : ""}
                </p>
              )}
            </div>
          </div>

          {matchStatus === "loading" && (
            <div
              className="flex min-h-40 items-center justify-center gap-3 rounded-lg border border-slate-200 bg-white text-sm text-slate-600"
              role="status"
            >
              <LoaderCircle
                className="animate-spin text-blue-700"
                size={20}
                aria-hidden="true"
              />
              Finding compatible creators...
            </div>
          )}

          {matchStatus === "error" && (
            <div
              className="rounded-lg border border-red-200 bg-red-50 p-5 text-sm text-red-800"
              role="alert"
            >
              <p>{matchError}</p>

              <button
                className="mt-3 font-semibold underline underline-offset-2"
                onClick={() => setMatchRetry((attempt) => attempt + 1)}
                type="button"
              >
                Retry matching request
              </button>
            </div>
          )}

          {matchStatus === "success" && matches.length === 0 && (
            <div className="rounded-lg border border-slate-200 bg-white px-5 py-12 text-center">
              <p className="font-semibold text-slate-900">
                No matches for these filters
              </p>

              <p className="mt-1 text-sm text-slate-500">
                Try another match type or lower the minimum score.
              </p>
            </div>
          )}

          {matchStatus === "success" && matches.length > 0 && (
            <div className="grid gap-4 lg:grid-cols-2">
              {matches.map((match) => (
                <CreatorProfileCard
                  key={match.creator.id}
                  creator={match.creator}
                  match={match}
                  collaborateDisabled={
                    match.creator.id === Number(selectedCreatorId) ||
                    requestListStatus === "loading" ||
                    hasPendingRequestWith(match.creator.id)
                  }
                  collaborateLabel={
                    match.creator.id === Number(selectedCreatorId)
                      ? "Your profile"
                      : hasPendingRequestWith(match.creator.id)
                        ? "Request pending"
                        : "Send Collaboration Request"
                  }
                  onCollaborate={setRequestTarget}
                  onViewProfile={(creator) => setProfileCreatorId(creator.id)}
                />
              ))}
            </div>
          )}
        </section>

        {selectedCreator && (
          <CollaborationRequestsPanel
            creator={selectedCreator}
            sentRequests={sentRequests}
            receivedRequests={receivedRequests}
            status={requestListStatus}
            error={requestListError}
            actionError={requestActionError}
            actionRequestId={requestActionId}
            filters={requestFilters}
            onFilterChange={(direction, status) =>
              setRequestFilters((current) => ({
                ...current,
                [direction]: status,
              }))
            }
            onAccept={(requestId) =>
              handleRequestDecision(requestId, "accept")
            }
            onReject={(requestId) =>
              handleRequestDecision(requestId, "reject")
            }
            onRetry={() =>
              setRequestRefresh((version) => version + 1)
            }
          />
        )}
      </main>

      {requestTarget && selectedCreator && (
        <CollaborationRequestModal
          sender={selectedCreator}
          recipient={requestTarget}
          status={sendStatus}
          error={sendError}
          onSubmit={handleSendRequest}
          onClose={closeRequestModal}
        />
      )}
    </div>
  );
}
