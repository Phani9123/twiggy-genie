
import { useEffect, useState } from "react";
import {
  PackageCheck,
  CheckCircle2,
  Circle,
  XCircle,
} from "lucide-react";

import { api } from "../services/api";
import type { Order } from "../types";

const stages = [
  { id: "PLACED", label: "Order placed" },
  { id: "ACCEPTED", label: "Restaurant accepted" },
  { id: "PREPARING", label: "Preparing your food" },
  { id: "OUT_FOR_DELIVERY", label: "Out for delivery" },
  { id: "DELIVERED", label: "Delivered" },
];

interface Props {
  order: Order;
  token: string;
  loading: boolean;
  onSend: (message: string) => Promise<void>;
}

export default function OrderTracker({
  order,
  token,
  loading,
  onSend,
}: Props) {
  const [current, setCurrent] = useState(order);
  const [trackingError, setTrackingError] = useState("");

  useEffect(() => {
    setCurrent(order);

    let active = true;
    let timer: ReturnType<typeof setTimeout>;

    async function refresh() {
      try {
        const updated = await api.trackOrder(
          token,
          order.order_id,
        );

        if (!active) return;

        setCurrent(updated);
        setTrackingError("");

        if (
          updated.status !== "DELIVERED" &&
          updated.status !== "CANCELLED"
        ) {
          timer = setTimeout(refresh, 5000);
        }
      } catch {
        if (!active) return;

        setTrackingError("Tracking unavailable. Retrying...");
        timer = setTimeout(refresh, 10000);
      }
    }

    void refresh();

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [order, token]);

  const stage = stages.findIndex(
    (item) => item.id === current.status,
  );

  const cancelled = current.status === "CANCELLED";

  return (
    <section className="order-tracker">
      <h3>
        <PackageCheck size={19} /> Order tracking
      </h3>

      <p className="muted order-id">
        #{current.order_id.slice(0, 8)}
      </p>

      <div className="between">
        <strong>₹{current.total}</strong>
        <span className="status-pill">{current.status}</span>
      </div>

      {cancelled ? (
        <p className="danger-text">
          <XCircle size={16} /> Order cancelled
        </p>
      ) : (
        <div className="tracking-timeline">
          {stages.map((item, index) => (
            <div
              key={item.id}
              className={`tracking-stage ${
                index <= stage ? "completed" : ""
              }`}
            >
              {index <= stage ? (
                <CheckCircle2 size={19} />
              ) : (
                <Circle size={19} />
              )}

              <span>{item.label}</span>
            </div>
          ))}
        </div>
      )}

      {trackingError && (
        <small className="danger-text">{trackingError}</small>
      )}

      {(current.status === "PLACED" ||
        current.status === "ACCEPTED") && (
        <button
          className="secondary-button full-width"
          disabled={loading}
          onClick={() =>
            void onSend(`Cancel order ${current.order_id}`)
          }
        >
          Cancel order
        </button>
      )}

      <p className="muted">
        Simulated order lifecycle
      </p>
    </section>
  );
}
