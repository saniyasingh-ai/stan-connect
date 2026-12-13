import { useState } from "react";
import { LoaderCircle } from "lucide-react";

function initialValues(creator) {
  return {
    name: creator.name,
    username: creator.username,
    bio: creator.bio,
    niche: creator.niche,
    city: creator.city,
    locality: creator.locality || "",
    platform: creator.platform,
    follower_count: String(creator.follower_count),
    collaboration_goals: creator.collaboration_goals,
    availability: creator.availability,
    content_style: creator.content_style,
    instagram_url: creator.instagram_url || "",
    youtube_url: creator.youtube_url || "",
    other_social_links: (creator.other_social_links || []).join("\n"),
  };
}

const TEXT_FIELDS = [
  ["name", "Name", { required: true, maxLength: 100 }],
  ["username", "Username", { required: true, maxLength: 50 }],
  ["niche", "Niche", { required: true, maxLength: 60 }],
  ["city", "City", { required: true, maxLength: 80 }],
  ["locality", "Locality", { maxLength: 100 }],
  ["platform", "Platform", { required: true, maxLength: 40 }],
  ["collaboration_goals", "Collaboration goals", { required: true, maxLength: 250 }],
  ["availability", "Availability", { required: true, maxLength: 60 }],
  ["content_style", "Content style", { required: true, maxLength: 100 }],
];

function fieldClassName() {
  return "mt-1 min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100";
}

export default function CreatorProfileForm({
  creator,
  saving,
  error,
  onSave,
  onCancel,
}) {
  const [values, setValues] = useState(() => initialValues(creator));

  function updateField(event) {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
  }

  function handleSubmit(event) {
    event.preventDefault();
    onSave({
      ...values,
      follower_count: Number(values.follower_count),
      locality: values.locality.trim() || null,
      instagram_url: values.instagram_url.trim() || null,
      youtube_url: values.youtube_url.trim() || null,
      other_social_links: values.other_social_links
        .split("\n")
        .map((url) => url.trim())
        .filter(Boolean),
    });
  }

  return (
    <form className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7" onSubmit={handleSubmit}>
      <div>
        <h2 className="text-xl font-bold text-slate-950">Edit creator profile</h2>
        <p className="mt-1 text-sm text-slate-600">
          Changes are saved to this creator profile.
        </p>
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {TEXT_FIELDS.map(([name, label, options]) => (
          <label className="block" key={name}>
            <span className="text-sm font-medium text-slate-800">{label}</span>
            <input
              className={fieldClassName()}
              name={name}
              value={values[name]}
              onChange={updateField}
              required={options.required || false}
              maxLength={options.maxLength}
              disabled={saving}
              autoComplete="off"
            />
          </label>
        ))}

        <label className="block">
          <span className="text-sm font-medium text-slate-800">Follower count</span>
          <input
            className={fieldClassName()}
            name="follower_count"
            type="number"
            min="0"
            step="1"
            required
            value={values.follower_count}
            onChange={updateField}
            disabled={saving}
          />
        </label>

        <div className="block sm:col-span-2">
          <label className="block">
            <span className="text-sm font-medium text-slate-800">Bio</span>
            <textarea
              className={`${fieldClassName()} min-h-28 resize-y`}
              name="bio"
              maxLength={300}
              value={values.bio}
              onChange={updateField}
              disabled={saving}
            />
          </label>
          <span className="mt-1 block text-right text-xs text-slate-500">
            {values.bio.length}/300
          </span>
        </div>

        <label className="block">
          <span className="text-sm font-medium text-slate-800">Instagram URL</span>
          <input
            className={fieldClassName()}
            name="instagram_url"
            type="url"
            maxLength={500}
            placeholder="https://instagram.com/yourname"
            value={values.instagram_url}
            onChange={updateField}
            disabled={saving}
          />
        </label>

        <label className="block">
          <span className="text-sm font-medium text-slate-800">YouTube URL</span>
          <input
            className={fieldClassName()}
            name="youtube_url"
            type="url"
            maxLength={500}
            placeholder="https://youtube.com/@yourname"
            value={values.youtube_url}
            onChange={updateField}
            disabled={saving}
          />
        </label>

        <label className="block sm:col-span-2">
          <span className="text-sm font-medium text-slate-800">Other social media URLs</span>
          <textarea
            className={`${fieldClassName()} min-h-24 resize-y`}
            name="other_social_links"
            placeholder="Add one https:// URL per line"
            value={values.other_social_links}
            onChange={updateField}
            disabled={saving}
          />
        </label>
      </div>

      {error && (
        <p className="mt-5 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800" role="alert">
          {error}
        </p>
      )}

      <div className="mt-6 flex flex-col-reverse gap-3 border-t border-slate-100 pt-5 sm:flex-row sm:justify-end">
        <button
          className="min-h-11 rounded-md border border-slate-300 px-4 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-100 disabled:opacity-50"
          disabled={saving}
          onClick={onCancel}
          type="button"
        >
          Cancel
        </button>
        <button
          className="inline-flex min-h-11 items-center justify-center gap-2 rounded-md bg-blue-700 px-5 text-sm font-semibold text-white transition hover:bg-blue-800 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-200 disabled:cursor-not-allowed disabled:bg-blue-400"
          disabled={saving}
          type="submit"
        >
          {saving && <LoaderCircle className="animate-spin" size={17} aria-hidden="true" />}
          {saving ? "Saving..." : "Save changes"}
        </button>
      </div>
    </form>
  );
}