
import {
  Utensils,
  MapPin,
  Wallet,
  Settings2,
  ShieldCheck,
} from "lucide-react";

import type { Profile } from "../types";

interface Props {
  profile: Profile;
  loading: boolean;
  onReset: () => void;
}

export default function Header({
  profile,
  loading,
  onReset,
}: Props) {
  return (
    <header className="app-header">
      <div className="brand">
        <div className="brand-icon small">
          <Utensils size={22} />
        </div>

        <div>
          <h1>Twiggy Genie</h1>
          <p>Your intelligent food assistant</p>
        </div>
      </div>

      <div className="header-profile">
        <span>
          <MapPin size={15} /> {profile.city}
        </span>

        <span>
          <ShieldCheck size={15} /> {profile.diet}
        </span>

        <span>
          <Wallet size={15} /> ₹{profile.budget}
        </span>
      </div>

      <button
        className="secondary-button"
        disabled={loading}
        onClick={() => {
          if (
            window.confirm(
              "Sign out? Your current conversation will be cleared. Registered users can log in again.",
            )
          ) {
            onReset();
          }
        }}
      >
        <Settings2 size={16} />
        Sign out
      </button>
    </header>
  );
}
