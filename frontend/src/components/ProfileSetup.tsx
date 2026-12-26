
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
  onStart: (profile: Profile) => Promise<void>;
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
  loading,
  error,
}: Props) {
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

        <form
          onSubmit={(event) => {
            event.preventDefault();
            void onStart({
              city,
              diet,
              budget,
              allergens: selected,
            });
          }}
        >
          <label className="field-label">Delivery city</label>

          <select
            value={city}
            onChange={(event) => setCity(event.target.value)}
          >
            {cities.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>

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
            {loading ? "Creating your session..." : "Start ordering"}
          </button>
        </form>

        <p className="setup-footer">
          Powered by Gemini · MCP · FastAPI
        </p>
      </div>
    </main>
  );
}
