
import {
  CheckCircle2,
  XCircle,
  Wrench,
  ChevronDown,
} from "lucide-react";

import type { ToolTrace as Trace } from "../types";

const labels: Record<string, string> = {
  search_restaurants: "Search restaurants",
  get_menu: "Inspect menu",
  add_to_cart: "Update cart",
  view_cart: "Read cart",
  preview_order: "Validate order preview",
  place_order: "Place confirmed order",
  track_order: "Track order",
  cancel_order: "Cancel order",
};

export default function ToolTrace({
  traces,
}: {
  traces: Trace[];
}) {
  if (!traces.length) return null;

  return (
    <details className="trace-container">
      <summary>
        <Wrench size={15} />
        <span>
          {traces.length} MCP tool
          {traces.length === 1 ? "" : "s"} executed
        </span>
        <ChevronDown size={15} />
      </summary>

      <div className="trace-list">
        {traces.map((trace, index) => (
          <details className="trace-item" key={index}>
            <summary>
              {trace.success ? (
                <CheckCircle2 size={16} className="success-text" />
              ) : (
                <XCircle size={16} className="danger-text" />
              )}

              <span>
                {labels[trace.tool] || trace.tool}
              </span>

              <small>{trace.duration_ms} ms</small>
            </summary>

            <div className="trace-details">
              <code>{trace.tool}</code>

              <p>Arguments</p>
              <pre>
                {JSON.stringify(trace.arguments, null, 2)}
              </pre>

              <p>Result</p>
              <pre>
                {JSON.stringify(trace.result, null, 2)}
              </pre>
            </div>
          </details>
        ))}
      </div>
    </details>
  );
}
