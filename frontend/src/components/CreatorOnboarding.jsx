import { useState } from "react";
import "./CreatorOnboarding.css";

const goalOptions = [
  "Brand partnerships",
  "Meet local creators",
  "Grow my audience",
  "Make content together",
  "Find a mentor",
  "Share ideas",
];

const styleOptions = ["Educational", "Lifestyle", "Storytelling", "Funny", "Cinematic", "A little of everything"];

const initialProfile = {
  creatorName: "",
  username: "",
  location: "",
  niche: "",
  platform: "Instagram",
  collaborationGoals: [],
  contentStyle: "",
  availability: "",
  followerCount: "",
};

const fieldLabels = {
  creatorName: "Creator name",
  username: "Username",
  location: "Location",
  niche: "Content niche",
  platform: "Main platform",
  collaborationGoals: "Collaboration goals",
  contentStyle: "Content style",
  availability: "Availability",
  followerCount: "Follower count",
};

export default function CreatorOnboarding({ onSubmit }) {
  const [profile, setProfile] = useState(initialProfile);
  const [errors, setErrors] = useState({});
  const [submitted, setSubmitted] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");

  const update = (key, value) => {
    setProfile((current) => ({ ...current, [key]: value }));
    setErrors((current) => ({ ...current, [key]: "" }));
    setSubmitted(false);
  };

  const toggleGoal = (goal) => {
    const next = profile.collaborationGoals.includes(goal)
      ? profile.collaborationGoals.filter((item) => item !== goal)
      : [...profile.collaborationGoals, goal];
    update("collaborationGoals", next);
  };

  const validate = () => {
    const nextErrors = {};
    Object.entries(profile).forEach(([key, value]) => {
      if (Array.isArray(value) ? value.length === 0 : !String(value).trim()) {
        nextErrors[key] = `${fieldLabels[key]} is required.`;
      }
    });
    if (profile.username && !/^[a-zA-Z0-9._]{2,30}$/.test(profile.username.trim())) {
      nextErrors.username = "Use 2–30 letters, numbers, periods, or underscores.";
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!validate()) {
      setSubmitted(false);
      const firstInvalid = event.currentTarget.querySelector('[aria-invalid="true"]');
      firstInvalid?.focus();
      return;
    }
    const followerCounts = { "under-1k": 500, "1k-10k": 5000, "10k-50k": 25000, "50k-100k": 75000, "100k-plus": 100000 };
    const payload = {
      name: profile.creatorName.trim(),
      username: profile.username.trim().replace(/^@/, ""),
      city: profile.location.trim(),
      niche: profile.niche.trim(),
      platform: profile.platform,
      follower_count: followerCounts[profile.followerCount],
      collaboration_goals: profile.collaborationGoals.join(", "),
      content_style: profile.contentStyle,
      availability: profile.availability,
      bio: "",
    };
    setSaving(true);
    setSaveError("");
    try {
      await onSubmit?.(payload);
      setSubmitted(true);
    } catch (error) {
      setSaveError(error.message || "Could not save your profile. Please try again.");
    } finally {
      setSaving(false);
    }
  };

    const errorProps = (key) => ({
    id: `${key}-error`,
    className: "co-error",
    role: "alert",
  });

  return (
    <main className="co-page">
      <header className="co-topbar">
        <a className="co-brand" href="#creator-onboarding" aria-label="Stan Connect home">
          <span className="co-brand-mark" aria-hidden="true">s</span>
          <span>stan<span className="co-brand-light"> connect</span></span>
        </a>
        <span className="co-top-note">Creator community <span className="co-live-dot" /></span>
      </header>

      <div className="co-layout" id="creator-onboarding">
        <aside className="co-intro">
          <div className="co-eyebrow"><span className="co-eyebrow-star">✳</span> YOUR NEXT CHAPTER STARTS HERE</div>
          <h1>Good things happen when <span>creators connect.</span></h1>
          <p className="co-intro-copy">Tell us a little about what you make. We’ll help you find your people and make something great together.</p>
          <div className="co-people-card" aria-label="Creators make more together">
            <div className="co-avatar-stack" aria-hidden="true">
              <span className="co-avatar co-avatar-one">J</span><span className="co-avatar co-avatar-two">M</span>
              <span className="co-avatar co-avatar-three">A</span><span className="co-avatar co-avatar-four">+</span>
            </div>
            <div><strong>Better, together.</strong><span>Find your kind of creative.</span></div>
            <span className="co-sparkle" aria-hidden="true">✦</span>
          </div>
          <div className="co-progress-note"><span className="co-progress-icon">01</span><span><strong>Your creator profile</strong><small>A few details, then you’re in.</small></span><span className="co-progress-line" /></div>
        </aside>

        <section className="co-form-card" aria-labelledby="co-form-title">
          <div className="co-form-heading">
            <span className="co-step-label">STEP 1 OF 1 <span>·</span> ABOUT YOU</span>
            <h2 id="co-form-title">Let’s get to know you</h2>
            <p>Make it yours. You can always update this later.</p>
          </div>

          <form onSubmit={handleSubmit} noValidate>
            <div className="co-fields-grid">
              <div className="co-field">
                <label htmlFor="co-creator-name">Creator name <span>*</span></label>
                <input id="co-creator-name" autoComplete="name" placeholder="e.g. Jamie Rivera" value={profile.creatorName} onChange={(e) => update("creatorName", e.target.value)} aria-invalid={Boolean(errors.creatorName)} aria-describedby={errors.creatorName ? "creatorName-error" : undefined} />
                {errors.creatorName && <span {...errorProps("creatorName")}>{errors.creatorName}</span>}
              </div>
              <div className="co-field">
                <label htmlFor="co-username">Username <span>*</span></label>
                <div className="co-input-prefix"><span aria-hidden="true">@</span><input id="co-username" autoComplete="username" placeholder="yourhandle" value={profile.username} onChange={(e) => update("username", e.target.value.replace(/^@/, ""))} aria-invalid={Boolean(errors.username)} aria-describedby={errors.username ? "username-error" : undefined} /></div>
                {errors.username && <span {...errorProps("username")}>{errors.username}</span>}
              </div>
              <div className="co-field">
                <label htmlFor="co-location">Location <span>*</span></label>
                <div className="co-input-icon"><svg aria-hidden="true" viewBox="0 0 20 20"><path d="M16 8.2c0 4.1-6 9-6 9s-6-4.9-6-9a6 6 0 1 1 12 0Z"/><circle cx="10" cy="8" r="2"/></svg><input id="co-location" autoComplete="address-level2" placeholder="City, country" value={profile.location} onChange={(e) => update("location", e.target.value)} aria-invalid={Boolean(errors.location)} aria-describedby={errors.location ? "location-error" : undefined} /></div>
                {errors.location && <span {...errorProps("location")}>{errors.location}</span>}
              </div>
              <div className="co-field">
                <label htmlFor="co-niche">Content niche <span>*</span></label>
                <input id="co-niche" placeholder="e.g. Food, beauty, gaming" value={profile.niche} onChange={(e) => update("niche", e.target.value)} aria-invalid={Boolean(errors.niche)} aria-describedby={errors.niche ? "niche-error" : undefined} />
                {errors.niche && <span {...errorProps("niche")}>{errors.niche}</span>}
              </div>
            </div>

            <fieldset className="co-choice-fieldset" aria-describedby={errors.collaborationGoals ? "collaborationGoals-error" : undefined}>
              <legend>What are you looking for? <span>*</span> <small>Choose all that fit</small></legend>
              <div className="co-chip-list">
                {goalOptions.map((goal) => {
                  const selected = profile.collaborationGoals.includes(goal);
                  return <button className={`co-chip${selected ? " is-selected" : ""}`} type="button" key={goal} aria-pressed={selected} onClick={() => toggleGoal(goal)}>{selected && <span aria-hidden="true">✓ </span>}{goal}</button>;
                })}
              </div>
              {errors.collaborationGoals && <span {...errorProps("collaborationGoals")}>{errors.collaborationGoals}</span>}
            </fieldset>

            <fieldset className="co-choice-fieldset co-style-fieldset" aria-describedby={errors.contentStyle ? "contentStyle-error" : undefined}>
              <legend>Your content style <span>*</span></legend>
              <div className="co-chip-list">
                {styleOptions.map((style) => <button className={`co-chip co-style-chip${profile.contentStyle === style ? " is-selected" : ""}`} type="button" key={style} aria-pressed={profile.contentStyle === style} onClick={() => update("contentStyle", style)}>{style}</button>)}
              </div>
              {errors.contentStyle && <span {...errorProps("contentStyle")}>{errors.contentStyle}</span>}
            </fieldset>

            <div className="co-fields-grid co-bottom-grid">
              <div className="co-field">
                <label htmlFor="co-platform">Main platform <span>*</span></label>
                <select id="co-platform" value={profile.platform} onChange={(e) => update("platform", e.target.value)}>
                  <option>Instagram</option><option>YouTube</option><option>TikTok</option><option>LinkedIn</option><option>Other</option>
                </select>
              </div>
              <div className="co-field">
                <label htmlFor="co-platform">Main platform <span>*</span></label>
                <select id="co-platform" value={profile.platform} onChange={(e) => update("platform", e.target.value)}><option>Instagram</option><option>YouTube</option><option>TikTok</option><option>LinkedIn</option><option>Other</option></select>
              </div>
              <div className="co-field">
                <label htmlFor="co-availability">Availability <span>*</span></label>
                <select id="co-availability" value={profile.availability} onChange={(e) => update("availability", e.target.value)} aria-invalid={Boolean(errors.availability)} aria-describedby={errors.availability ? "availability-error" : undefined}>
                  <option value="" disabled>Select your availability</option><option>Weekdays</option><option>Weekends</option><option>Flexible</option><option>Evenings</option>
                </select>
                {errors.availability && <span {...errorProps("availability")}>{errors.availability}</span>}
              </div>
              <div className="co-field">
                <label htmlFor="co-followers">Follower count <span>*</span></label>
                <select id="co-followers" value={profile.followerCount} onChange={(e) => update("followerCount", e.target.value)} aria-invalid={Boolean(errors.followerCount)} aria-describedby={errors.followerCount ? "followerCount-error" : undefined}>
                  <option value="" disabled>Select a range</option><option value="under-1k">Under 1K</option><option value="1k-10k">1K – 10K</option><option value="10k-50k">10K – 50K</option><option value="50k-100k">50K – 100K</option><option value="100k-plus">100K+</option>
                </select>
                {errors.followerCount && <span {...errorProps("followerCount")}>{errors.followerCount}</span>}
              </div>
            </div>

            {saveError && <p className="co-error" role="alert">{saveError}</p>}
            {saveError && <p className="co-error" role="alert">{saveError}</p>}
            {submitted && <p className="co-success" role="status"><span aria-hidden="true">✓</span> Your creator profile is ready to go.</p>}
            <button className="co-submit" type="submit" disabled={saving}>{saving ? "Saving profile…" : "Complete my profile"} <span aria-hidden="true">↗</span></button>
            <p className="co-privacy-note"><span aria-hidden="true">♡</span> Your info stays yours. We’ll only use it to make better connections.</p>
          </form>
        </section>
      </div>
      <footer className="co-footer"><span>MADE FOR CREATORS, BY CREATORS</span><span>GOOD THINGS ARE BETTER TOGETHER <span className="co-footer-heart">♥</span></span></footer>
    </main>
  );
}
