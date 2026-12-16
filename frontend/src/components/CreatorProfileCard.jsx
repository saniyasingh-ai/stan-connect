import "./CreatorProfileCard.css";

const EMPTY = "Not specified";

function initialsFrom(name = "Creator") {
  return name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}

function asList(value) {
  if (Array.isArray(value)) return value.filter(Boolean);
  return typeof value === "string" && value.trim() ? [value.trim()] : [];
}

function displayFollowerCount(value) {
  const count = Number(value);
  if (Number.isFinite(count) && count >= 0) return count.toLocaleString();
  return typeof value === "string" && value.trim() ? value.trim() : "Not specified";
}

/**
 * Stan Connect creator summary card.
 * Pass a creator object and optional action callbacks. Callbacks receive that creator.
 */
export default function CreatorProfileCard({
  creator,
  match,
  onViewProfile,
  onCollaborate,
  collaborateDisabled = false,
  collaborateLabel = "Send Collaboration Request",
  showActions = true,
}) {
  if (!creator || typeof creator !== "object") return null;

  const name = creator.name?.trim() || "Creator";
  const username = String(creator.username || "").replace(/^@/, "");
  const city = creator.city || creator.location?.city || "";
  const locality = creator.locality || creator.location?.locality || "";
  const location = [city, locality].filter(Boolean).join(" · ") || EMPTY;
  const niche = creator.niche || creator.content_niche || EMPTY;
  const platform = creator.platform || creator.social_platform || EMPTY;
  const followerCount = displayFollowerCount(
    creator.follower_count ?? creator.followerCount,
  );
  const bio = creator.bio?.trim() || "This creator hasn’t added a bio yet.";
  const goals = asList(creator.collaboration_goals ?? creator.collaborationGoals ?? creator.goals);
  const availability = creator.availability || EMPTY;
  const contentStyle = creator.content_style || creator.contentStyle || EMPTY;
  const image = creator.profile_image || creator.profileImage || creator.avatarUrl;

  return (
    <article className="cpc-card" aria-label={`${name}'s creator profile`}>
      <div className="cpc-card-top">
        <div className="cpc-identity">
          {image ? (
            <img className="cpc-avatar" src={image} alt={`${name} profile`} />
          ) : (
            <div className="cpc-avatar cpc-avatar-initials" aria-hidden="true">
              {initialsFrom(name)}
            </div>
          )}
          <div className="cpc-name-wrap">
            <h2 className="cpc-name">{name}</h2>
            <p className="cpc-username">{username ? `@${username}` : "@creator"}</p>
          </div>
        </div>
        <span className="cpc-niche-badge">{niche}</span>
      </div>

      <p className="cpc-bio">{bio}</p>

      {match && (
        <div className="cpc-match-summary" aria-label="Match details">
          <span className="cpc-match-score">{Math.round(match.score)}<small> / 100 match</small></span>
          {Array.isArray(match.reasons) && match.reasons.length > 0 && (
            <ul className="cpc-match-reasons">
              {match.reasons.slice(0, 2).map((reason, index) => <li key={`${reason}-${index}`}>{reason}</li>)}
            </ul>
          )}
        </div>
      )}

      <div className="cpc-stats" aria-label="Creator details">
        <div className="cpc-stat">
          <span className="cpc-stat-label">Location</span>
          <span className="cpc-stat-value" title={location}>{location}</span>
        </div>
        <div className="cpc-stat">
          <span className="cpc-stat-label">Platform</span>
          <span className="cpc-stat-value">{platform}</span>
        </div>
        <div className="cpc-stat">
          <span className="cpc-stat-label">Followers</span>
          <span className="cpc-stat-value">{followerCount}</span>
        </div>
      </div>

      <div className="cpc-meta-grid">
        <div className="cpc-meta-item">
          <span className="cpc-meta-label">Collaboration goals</span>
          {goals.length ? (
            <div className="cpc-tags">
              {goals.map((goal) => <span className="cpc-tag" key={goal}>{goal}</span>)}
            </div>
          ) : <span className="cpc-meta-value">{EMPTY}</span>}
        </div>
        <div className="cpc-meta-row">
          <div className="cpc-meta-item">
            <span className="cpc-meta-label">Availability</span>
            <span className="cpc-meta-value">{availability}</span>
          </div>
          <div className="cpc-meta-item">
            <span className="cpc-meta-label">Content style</span>
            <span className="cpc-meta-value">{contentStyle}</span>
          </div>
        </div>
      </div>

      {showActions && <div className="cpc-actions">
        <button
          className="cpc-button cpc-button-secondary"
          type="button"
          onClick={() => onViewProfile?.(creator)}
        >
          View Profile
        </button>
        <button
          className="cpc-button cpc-button-primary"
          type="button"
          disabled={collaborateDisabled}
          onClick={() => onCollaborate?.(creator)}
        >
          <svg aria-hidden="true" viewBox="0 0 20 20" className="cpc-button-icon">
            <path d="M10 4v12M4 10h12" />
          </svg>
          {collaborateLabel}
        </button>
      </div>}
    </article>
  );
}

/** Fictional creator data for a standalone preview or manual component test. */
export const SAMPLE_CREATOR = {
  id: "sample-creator-01",
  name: "Maya Patel",
  username: "mayamakes",
  city: "Mumbai",
  locality: "Bandra West",
  niche: "Food & lifestyle",
  platform: "Instagram",
  follower_count: 28400,
  bio: "Sharing quick, colorful recipes and the little places that make a city feel like home.",
  collaboration_goals: ["Make content together", "Brand partnerships", "Meet local creators"],
  availability: "Weekends",
  content_style: "Storytelling",
};
