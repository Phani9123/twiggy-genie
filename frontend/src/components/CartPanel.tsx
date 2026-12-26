
import {
  ShoppingCart,
  Minus,
  Plus,
  Trash2,
  ShieldCheck,
  Clock3,
  CheckCircle2,
} from "lucide-react";

import type { Cart, Profile } from "../types";

interface Props {
  cart: Cart | null;
  profile: Profile;
  loading: boolean;
  awaitingConfirmation: boolean;
  awaitingHighTotal: boolean;
  onSend: (message: string) => Promise<void>;
  onQuantity: (dishId: string, quantity: number) => Promise<void>;
}

export default function CartPanel({
  cart,
  profile,
  loading,
  awaitingConfirmation,
  awaitingHighTotal,
  onSend,
  onQuantity,
}: Props) {
  const total = cart?.total ?? 0;
  const budget = profile.budget;
  const percentage = Math.min(100, (total / budget) * 100);
  const hasItems = Boolean(cart?.items.length);

  return (
    <section className="cart-panel">
      <div className="panel-heading">
        <ShoppingCart size={20} />
        <div>
          <h2>Your cart</h2>
          <p>{cart?.item_count ?? 0} items</p>
        </div>
      </div>

      <div className="cart-content">
        {!hasItems && (
          <div className="empty-cart">
            <ShoppingCart size={40} />
            <h3>Your cart is empty</h3>
            <p>Ask Genie to find something delicious.</p>
          </div>
        )}

        {cart?.items.map((item) => (
          <div className="cart-item" key={item.dish_id}>
            <div className="cart-item-heading">
              <div>
                <strong>{item.name}</strong>
                <p>{item.restaurant_name}</p>
              </div>

              <button
                className="icon-button danger-text"
                disabled={loading}
                aria-label={`Remove ${item.name}`}
                onClick={() => void onQuantity(item.dish_id, 0)}
              >
                <Trash2 size={15} />
              </button>
            </div>

            <div className="cart-item-footer">
              <div className="quantity-control">
                <button
                  disabled={loading}
                  aria-label="Decrease quantity"
                  onClick={() =>
                    void onQuantity(
                      item.dish_id,
                      item.quantity - 1,
                    )
                  }
                >
                  <Minus size={14} />
                </button>

                <span>{item.quantity}</span>

                <button
                  disabled={loading || item.quantity >= 50}
                  aria-label="Increase quantity"
                  onClick={() =>
                    void onQuantity(
                      item.dish_id,
                      item.quantity + 1,
                    )
                  }
                >
                  <Plus size={14} />
                </button>
              </div>

              <strong>₹{item.subtotal}</strong>
            </div>
          </div>
        ))}

        <div className="budget-card">
          <div className="between">
            <span>Budget used</span>
            <strong>{percentage.toFixed(0)}%</strong>
          </div>

          <div className="progress-track">
            <div
              className="progress-fill"
              style={{ width: `${percentage}%` }}
            />
          </div>

          <div className="between muted">
            <span>₹{total} / ₹{budget}</span>
            <span>₹{budget - total} left</span>
          </div>
        </div>

        {hasItems && (
          <div className="delivery-note">
            <Clock3 size={17} />
            Estimated delivery: {cart?.delivery_eta_minutes} min
          </div>
        )}

        <div className="cart-total between">
          <span>Total</span>
          <strong>₹{total}</strong>
        </div>

        {awaitingHighTotal ? (
          <button
            className="primary-button full-width"
            disabled={loading}
            onClick={() => void onSend("Accept high total")}
          >
            Accept high-value order
          </button>
        ) : awaitingConfirmation ? (
          <>
            <button
              className="primary-button full-width"
              disabled={loading || !hasItems}
              onClick={() => void onSend("Yes")}
            >
              <CheckCircle2 size={18} />
              Confirm order
            </button>

            <button
              className="secondary-button full-width"
              disabled={loading}
              onClick={() => void onSend("No")}
            >
              Reject preview
            </button>
          </>
        ) : (
          <button
            className="primary-button full-width"
            disabled={loading || !hasItems}
            onClick={() =>
              void onSend("Show me my order preview")
            }
          >
            Review order
          </button>
        )}

        <div className="guardrail-card">
          <h3>
            <ShieldCheck size={18} /> Safety guardrails
          </h3>

          <p>Backend-enforced dietary restrictions</p>
          <p>Listed allergen filtering</p>
          <p>Maximum budget enforcement</p>
          <p>Explicit checkout confirmation</p>

          <small>
            Dataset allergen information cannot guarantee
            absence of cross-contamination.
          </small>
        </div>
      </div>
    </section>
  );
}
