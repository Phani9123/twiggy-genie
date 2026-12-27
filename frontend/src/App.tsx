
import Header from "./components/Header";
import ProfileSetup from "./components/ProfileSetup";
import ChatPanel from "./components/ChatPanel";
import CartPanel from "./components/CartPanel";
import OrderTracker from "./components/OrderTracker";

import { useGenie } from "./hooks/useGenie";

export default function App() {
  const genie = useGenie();

  if (!genie.profile) {
    return (
      <ProfileSetup
        onStart={genie.startSession}
        onLogin={genie.loginSession}
        loading={genie.loading}
        error={genie.error}
      />
    );
  }

  return (
    <div className="app-shell">
      <Header
        profile={genie.profile}
        loading={genie.loading}
        onReset={genie.resetSession}
      />

      <main className="workspace">
        <ChatPanel
          messages={genie.messages}
          loading={genie.loading}
          error={genie.error}
          liveTraces={genie.liveTraces}
          activeTool={genie.activeTool}
          onSend={genie.sendMessage}
        />

        <aside className="sidebar">
          <CartPanel
            cart={genie.cart}
            profile={genie.profile}
            loading={genie.loading}
            awaitingConfirmation={genie.awaitingConfirmation}
            awaitingHighTotal={genie.awaitingHighTotal}
            onSend={genie.sendMessage}
            onQuantity={genie.changeQuantity}
          />

          {genie.order && (
            <OrderTracker
              order={genie.order}
              token={genie.token}
              loading={genie.loading}
              onSend={genie.sendMessage}
            />
          )}
        </aside>
      </main>

      <footer className="app-footer">
        <span>Twiggy Genie · India AI Open</span>
        <span>Gemini + MCP + FastAPI + PostgreSQL</span>
      </footer>
    </div>
  );
}
