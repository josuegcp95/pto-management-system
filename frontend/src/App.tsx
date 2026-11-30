
import { useEffect, useState } from "react";
import LoginPage from "./LoginPage";
import EmployeeDashboard from "./EmployeeDashboard";
import ManagerDashboard from "./ManagerDashboard";
import ChatAssistant from "./ChatAssistant";
import { getCurrentUser } from "./api";
import {
  APIError,
  getAuthToken,
  setAuthToken,
} from "./apiClient";
import type { User } from "./types";
import "./App.css";

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [restoringSession, setRestoringSession] = useState(
    () => Boolean(getAuthToken())
  );
  const [restoreError, setRestoreError] = useState("");

  useEffect(() => {
    if (!getAuthToken()) {
      return;
    }

    let cancelled = false;

    async function restoreSession() {
      try {
        const authenticatedUser = await getCurrentUser();

        if (!cancelled) {
          setUser(authenticatedUser);
        }
      } catch (error) {
        if (cancelled) return;

        if (error instanceof APIError && error.status === 401) {
          setAuthToken(null);
        } else {
          setRestoreError(
            "Unable to restore your session. Please try refreshing."
          );
        }
      } finally {
        if (!cancelled) {
          setRestoringSession(false);
        }
      }
    }

    void restoreSession();

    return () => {
      cancelled = true;
    };
  }, []);


  useEffect(() => {
    function handleSessionExpired() {
      setAuthToken(null);
      setUser(null);
      setRestoreError("");
      setRestoringSession(false);
    }

    window.addEventListener("auth:expired", handleSessionExpired);

    return () => {
      window.removeEventListener("auth:expired", handleSessionExpired);
    };
  }, []);

  
  function handleLogin(authenticatedUser: User) {
    setRestoreError("");
    setUser(authenticatedUser);
  }

  function handleLogout() {
    setAuthToken(null);
    setUser(null);
    setRestoreError("");
  }

  if (restoringSession) {
    return <p>Restoring your session...</p>;
  }

  if (restoreError) {
    return (
      <main>
        <p role="alert">{restoreError}</p>
        <button onClick={() => window.location.reload()}>
          Try Again
        </button>
        <button onClick={handleLogout}>
          Return to Login
        </button>
      </main>
    );
  }

  if (!user) {
    return <LoginPage onLogin={handleLogin} />;
  }

  return (
    <main>
      <header>
        <h1>PTO Management System</h1>
        <p>Welcome, {user.name}!</p>
        <button onClick={handleLogout}>Log Out</button>
      </header>

      <hr />

      {user.role === "manager" ? (
        <ManagerDashboard />
      ) : (
        <EmployeeDashboard />
      )}

      <hr />

      <ChatAssistant key={user.employee_id} />
    </main>
  );
}

export default App;
