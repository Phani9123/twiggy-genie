
import { useState } from "react";
import {
  Sparkles,
  ShieldCheck,
  ArrowRight,
  LoaderCircle,
  Utensils,
} from "lucide-react";

import type { Profile, Diet } from "../types";

interface Props {
  onStart: (profile: Profile, account?: {email: string; password: string; address: string}) => Promise<void>;
  onLogin: (email: string, password: string) => Promise<void>;
  loading: boolean;
  error: string;
}

const cities = [
  "Bengaluru",
  "Hyderabad",
  "Mumbai",
  "Delhi",
  "Chennai",
  "Pune",
];

const diets: { value: Diet; label: string; icon: string }[] = [
  { value: "veg", label: "Vegetarian", icon: "🥬" },
  { value: "jain", label: "Jain", icon: "🌱" },
  { value: "eggetarian", label: "Eggetarian", icon: "🥚" },
  { value: "nonveg", label: "Non-vegetarian", icon: "🍗" },
];

const allergens = [
  "peanut",
  "tree_nut",
  "dairy",
  "gluten",
  "egg",
  "soy",
  "fish",
  "shellfish",
  "sesame",
];

export default function ProfileSetup({
  onStart,
  onLogin,
  loading,
  error,
}: Props) {
  const [mode, setMode] = useState<"demo" | "signup" | "login">("demo");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [address, setAddress] = useState("");
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [diet, setDiet] = useState<Diet>("veg");
  const [budget, setBudget] = useState(500);
  const [selected, setSelected] = useState<string[]>([]);

  function toggleAllergen(value: string) {
    setSelected((previous) =>
      previous.includes(value)
        ? previous.filter((item) => item !== value)
        : [...previous, value],
    );
  }

  return (
    <main className="setup-page">
      <div className="setup-card">
        <div className="brand-icon">
          <Utensils size={28} />
        </div>

        <div className="eyebrow">
          <Sparkles size={14} /> YOUR PERSONAL FOOD ASSISTANT
        </div>

        <h1>Meet Twiggy Genie.</h1>

        <p className="muted">
          Your cravings. Your preferences. Your budget.
          Let AI handle the search.
        </p>

        <div className="auth-tabs" role="group" aria-label="Session type">
          {(["demo", "signup", "login"] as const).map((option) => (
            <button key={option} type="button" disabled={loading}
              aria-pressed={mode === option}
              className={mode === option ? "primary-button" : "secondary-button"}
              onClick={() => { setMode(option); setPassword(""); }}>
              {option === "demo" ? "Try demo" : option === "signup" ? "Sign up" : "Log in"}
            </button>
          ))}
        </div>

        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (mode === "login") {
              void onLogin(email, password);
              return;
            }
            const profile: Profile = {city, diet, budget, allergens: selected,
              lat: lat.trim() ? Number(lat) : null,
              lng: lng.trim() ? Number(lng) : null,
            };
            void onStart(profile, mode === "signup" ? {email, password, address} : undefined);
          }}
        >
          {mode !== "demo" && <>
            <label className="field-label" htmlFor="account-email">Email</label>
            <input id="account-email" type="email" maxLength={254} autoComplete="email"
              value={email} onChange={e => setEmail(e.target.value)} required />
            <label className="field-label" htmlFor="account-password">Password</label>
            <input id="account-password" type="password" minLength={8} maxLength={128}
              autoComplete={mode === "signup" ? "new-password" : "current-password"}
              value={password} onChange={e => setPassword(e.target.value)} required />
          </>}
          {mode !== "login" && <>
          <label className="field-label">Delivery city</label>

          <select
            value={city}
            onChange={(event) => setCity(event.target.value)}
          >
            {cities.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>

          {mode === "signup" && <>
            <label className="field-label" htmlFor="delivery-address">Delivery address</label>
            <input id="delivery-address" type="text" autoComplete="street-address"
              minLength={5} maxLength={500} value={address}
              onChange={e => setAddress(e.target.value)} required
              placeholder="Flat, street, area" />
          </>}
          <details className="coordinates">
            <summary>Optional delivery coordinates</summary>
            <p className="muted">Without coordinates, ETA uses your city's centre.</p>
            <div className="coordinate-grid">
              <div><label className="field-label" htmlFor="latitude">Latitude</label>
                <input id="latitude" type="number" min={-90} max={90} step="any"
                  required={lng.trim() !== ""} value={lat} onChange={e => setLat(e.target.value)} /></div>
              <div><label className="field-label" htmlFor="longitude">Longitude</label>
                <input id="longitude" type="number" min={-180} max={180} step="any"
                  required={lat.trim() !== ""} value={lng} onChange={e => setLng(e.target.value)} /></div>
            </div>
          </details>
          <label className="field-label">
            Dietary preference
          </label>

          <div className="diet-grid">
            {diets.map((item) => (
              <button
                type="button"
                key={item.value}
                className={`diet-option ${
                  diet === item.value ? "selected" : ""
                }`}
                onClick={() => setDiet(item.value)}
              >
                <span>{item.icon}</span>
                {item.label}
              </button>
            ))}
          </div>

          <label className="field-label">
            Allergens to avoid
          </label>

          <div className="chip-group">
            {allergens.map((item) => (
              <button
                key={item}
                type="button"
                className={`chip ${
                  selected.includes(item) ? "selected" : ""
                }`}
                onClick={() => toggleAllergen(item)}
              >
                {item.replace("_", " ")}
              </button>
            ))}
          </div>

          <label className="field-label">
            Maximum order budget (₹)
          </label>

          <input
            type="number"
            min={1}
            max={100000}
            required
            value={budget}
            onChange={(event) =>
              setBudget(Number(event.target.value))
            }
          />

          <div className="safety-note">
            <ShieldCheck size={20} />
            <span>
              Your preferences are enforced by the backend,
              not just the AI. Allergen checks use available
              dataset information.
            </span>
          </div>

          </>}
          {error && <div className="error-box">{error}</div>}

          <button
            className="primary-button full-width"
            disabled={loading}
            type="submit"
          >
            {loading ? (
              <LoaderCircle className="spin" size={18} />
            ) : (
              <ArrowRight size={18} />
            )}
            {loading ? "Please wait..." : mode === "login" ? "Log in" : mode === "signup" ? "Create account" : "Start ordering"}
          </button>
        </form>

        <p className="setup-footer">
          Powered by Gemini · MCP · FastAPI
        </p>
      </div>
    </main>
  );
}
