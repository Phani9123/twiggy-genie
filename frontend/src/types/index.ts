
export type Diet =
  | "veg"
  | "jain"
  | "eggetarian"
  | "nonveg";

export interface Profile {
  diet: Diet;
  allergens: string[];
  city: string;
  budget: number;
  address?: string | null;
  lat?: number | null;
  lng?: number | null;
}

export interface CartItem {
  dish_id: string;
  restaurant_id: string;
  restaurant_name: string;
  name: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
  veg_type: string;
  allergens: string[];
  delivery_eta_minutes: number;
}

export interface Cart {
  items: CartItem[];
  item_count: number;
  total: number;
  currency: string;
  budget: number;
  remaining_budget: number;
  delivery_eta_minutes: number;
}

export interface ToolTrace {
  tool: string;
  arguments: Record<string, unknown>;
  result: Record<string, unknown>;
  success: boolean;
  duration_ms: number;
}

export interface Order {
  order_id: string;
  status: string;
  total: number;
  currency: string;
  items: CartItem[];
  created_at: string;
}

export interface Usage {
  prompt_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface ChatResponse {
  reply: string;
  tool_trace: ToolTrace[];
  cart: Cart;
  order: Order | null;
  awaiting_confirmation: boolean;
  awaiting_high_total: boolean;
  usage: Usage;
  latency_ms: number;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  trace?: ToolTrace[];
  latency?: number;
  usage?: Usage;
}


export type StreamEvent =
  | {
      type: "start";
      message: string;
    }
  | {
      type: "tool_start";
      tool: string;
      arguments: Record<string, unknown>;
    }
  | {
      type: "tool_result";
      trace: ToolTrace;
    }
  | {
      type: "final";
      data: ChatResponse;
    }
  | {
      type: "error";
      message: string;
    }
  | {
      type: "heartbeat";
    };