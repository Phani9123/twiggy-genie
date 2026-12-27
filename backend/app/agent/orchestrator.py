import json
import time

from backend.app.agent.gemini import GeminiClient
from backend.app.agent.mcp_client import (
    connect_mcp,
    execute_tool,
)
from backend.app.agent.prompts import SYSTEM_PROMPT
from backend.app.agent.session import get_session
from backend.app.agent.tools import TOOLS


MAX_TOOL_ROUNDS = 8

CONFIRMATIONS = {
    "yes",
    "confirm",
    "yes confirm",
    "confirm order",
    "yes confirm my order",
    "place the order",
    "yes place the order",
    "haan",
    "ha",
    "haan confirm karo",
    "order karo",
}

HIGH_TOTAL_CONFIRMATIONS = {
    "accept high total",
    "yes accept high total",
    "i accept the high total",
}

CANCELLATIONS = {
    "no",
    "don't order",
    "do not order",
    "reject",
    "no thanks",
}


def normalize(message):

    return " ".join(
        message.lower()
        .strip()
        .rstrip(".!")
        .replace(",", "")
        .split()
    )


def sanitize(value):

    if isinstance(value, dict):

        return {
            key: sanitize(item)
            for key, item in value.items()
            if key not in {
                "confirmation_token",
                "confirmation_id",
                "token",
                "api_key",
                "authorization",
            }
        }

    if isinstance(value, list):
        return [sanitize(item) for item in value]

    return value


def preview_text(preview):

    cart = preview.get("cart", {})
    lines = ["Your order preview:"]

    for item in cart.get("items", []):

        lines.append(
            f"- {item['name']} x "
            f"{item['quantity']} — "
            f"₹{item['subtotal']}"
        )

    lines.append(
        f"Total: ₹{preview.get('total', 0)}"
    )

    lines.append(
        "Estimated delivery: "
        f"{cart.get('delivery_eta_minutes', 0)} minutes"
    )

    lines.append(
        "Reply 'Yes' to confirm this order. "
        "The preview expires in five minutes."
    )

    return "\n".join(lines)


async def run_agent(
    user_id: str,
    token: str,
    message: str,
    profile: dict,
    on_event=None,
):

    async def emit(event):
        if on_event is not None:
            await on_event(event)

    started = time.perf_counter()

    state = get_session(user_id)

    trace = []

    usage = {
        "prompt_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
    }

    def finish(reply, cart=None, order=None):

        return {
            "reply": reply,
            "tool_trace": trace,
            "cart": sanitize(cart),
            "order": sanitize(order),
            "awaiting_confirmation": (
                state.pending_preview is not None
            ),
            "awaiting_high_total": (
                state.high_total_pending
            ),
            "usage": usage,
            "latency_ms": round(
                (time.perf_counter() - started)
                * 1000
            ),
        }

    async with state.lock:

        async with connect_mcp(token) as session:

            async def call(name, arguments=None):

                arguments = arguments or {}

                await emit({
                    "type": "tool_start",
                    "tool": name,
                    "arguments": sanitize(arguments),
                })

                begin = time.perf_counter()

                result = await execute_tool(
                    session,
                    name,
                    arguments,
                )

                entry = {
                    "tool": name,
                    "arguments": sanitize(arguments),
                    "result": sanitize(result),
                    "success": (
                        result.get("success") is not False
                    ),
                    "duration_ms": round(
                        (time.perf_counter() - begin) * 1000
                    ),
                }

                trace.append(entry)

                await emit({
                    "type": "tool_result",
                    "trace": entry,
                })

                return result

            def remember(reply):

                state.history.extend([
                    {
                        "role": "user",
                        "parts": [{"text": message}],
                    },
                    {
                        "role": "model",
                        "parts": [{"text": reply}],
                    },
                ])

                state.history = state.history[-20:]

            async def respond(reply, order=None):

                cart = await call("view_cart")

                remember(reply)

                return finish(reply, cart, order)

            normalized = normalize(message)

            # High-value acknowledgement is separate
            # from final order confirmation.

            if state.high_total_pending:

                if normalized in HIGH_TOTAL_CONFIRMATIONS:

                    state.high_total_pending = False

                    preview = await call(
                        "preview_order",
                        {"acknowledge_high_total": True},
                    )

                    if preview.get("status") == (
                        "AWAITING_CONFIRMATION"
                    ):

                        state.pending_preview = preview

                        return await respond(
                            preview_text(preview)
                        )

                    return await respond(
                        str(preview.get(
                            "error",
                            "Unable to preview order",
                        ))
                    )

                if normalized in CONFIRMATIONS:

                    return await respond(
                        "This order exceeds ₹2,000. "
                        "Reply 'Accept high total' first."
                    )

                state.high_total_pending = False

            # Only an explicit new user message can
            # authorize the place_order tool.

            if state.pending_preview:

                if normalized in CONFIRMATIONS:

                    preview = state.pending_preview

                    state.pending_preview = None

                    order = await call(
                        "place_order",
                        {
                            "confirmation_id": (
                                preview["confirmation_id"]
                            ),
                            "confirmed": True,
                            "acknowledge_high_total": (
                                preview.get("total", 0)
                                > 2000
                            ),
                        },
                    )

                    if order.get("success") is False:

                        return await respond(
                            "Order not placed: "
                            + str(order.get("error"))
                        )

                    state.last_order_id = order.get(
                        "order_id"
                    )

                    reply = (
                        "Order placed successfully!\n"
                        f"Order ID: {state.last_order_id}\n"
                        f"Total: ₹{order.get('total')}\n"
                        f"Status: {order.get('status')}"
                    )

                    return await respond(reply, order)

                if normalized in CANCELLATIONS:

                    state.pending_preview = None

                    return await respond(
                        "Checkout declined. "
                        "Your cart has been preserved."
                    )

                # Any different message invalidates
                # the application's pending approval.

                state.pending_preview = None

            elif normalized in CONFIRMATIONS:

                return await respond(
                    "There is no pending order preview. "
                    "Please request checkout first."
                )

            # Gemini receives trusted profile context
            # and server-owned conversation history.

            gemini = GeminiClient()

            system = (
                SYSTEM_PROMPT
                + "\nAuthenticated user profile:\n"
                + json.dumps(profile)
                + "\nLast known order ID: "
                + str(state.last_order_id)
            )

            contents = list(state.history)

            contents.append({
                "role": "user",
                "parts": [{"text": message}],
            })

            for _ in range(MAX_TOOL_ROUNDS):

                response = await gemini.generate(
                    contents=contents,
                    system_prompt=system,
                    tools=TOOLS,
                )

                metadata = response.get(
                    "usageMetadata", {}
                )

                usage["prompt_tokens"] += (
                    metadata.get("promptTokenCount", 0)
                )

                usage["output_tokens"] += (
                    metadata.get("candidatesTokenCount", 0)
                )

                usage["total_tokens"] += (
                    metadata.get("totalTokenCount", 0)
                )

                candidates = response.get(
                    "candidates", []
                )

                if not candidates:

                    return await respond(
                        "I could not process that request. "
                        "Please try again."
                    )

                content = candidates[0].get(
                    "content", {}
                )

                parts = content.get("parts", [])

                calls = [
                    part["functionCall"]
                    for part in parts
                    if "functionCall" in part
                ]

                if not calls:

                    reply = "\n".join(
                        part["text"]
                        for part in parts
                        if "text" in part
                        and not part.get("thought", False)
                    ).strip()

                    return await respond(
                        reply or "How can I help you?"
                    )

                # Preserve complete model content,
                # including thought signatures and IDs.

                contents.append(content)

                responses = []

                for function in calls:

                    name = function["name"]

                    arguments = function.get(
                        "args", {}
                    )

                    if name == "place_order":

                        result = {
                            "success": False,
                            "error": (
                                "Only the application can "
                                "authorize order placement"
                            ),
                        }

                    elif name == "preview_order":

                        # The model cannot acknowledge
                        # high-value checkout itself.

                        result = await call(
                            name,
                            {
                                "acknowledge_high_total":
                                    False
                            },
                        )

                    elif name in {
                        "search_restaurants",
                        "get_menu",
                        "add_to_cart",
                        "view_cart",
                        "track_order",
                        "cancel_order",
                    }:

                        result = await call(
                            name,
                            arguments,
                        )

                    else:

                        result = {
                            "success": False,
                            "error": "Tool not permitted",
                        }

                    if name == "preview_order":

                        status = result.get("status")

                        if status == (
                            "AWAITING_CONFIRMATION"
                        ):

                            state.pending_preview = result

                            return await respond(
                                preview_text(result)
                            )

                        if status == (
                            "HIGH_TOTAL_CONFIRMATION_REQUIRED"
                        ):

                            state.high_total_pending = True

                            return await respond(
                                f"Your total is "
                                f"₹{result.get('total')}. "
                                "Reply 'Accept high total' "
                                "to acknowledge this amount."
                            )

                    function_response = {
                        "name": name,
                        "response": {
                            "result": sanitize(result)
                        },
                    }

                    if function.get("id"):

                        function_response["id"] = (
                            function["id"]
                        )

                    responses.append({
                        "functionResponse":
                            function_response
                    })

                contents.append({
                    "role": "user",
                    "parts": responses,
                })

            return await respond(
                "The request required too many steps. "
                "Please review your cart and continue."
            )
