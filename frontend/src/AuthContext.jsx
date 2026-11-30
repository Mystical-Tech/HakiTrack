// Holds "who is logged in" so every page can ask, without passing props around.
import { createContext, useContext, useEffect, useState } from "react";
import { api, tokens } from "./api.js";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // On page refresh, React forgets the user. Ask Django again using the saved token.
  useEffect(() => {
    if (!tokens.access) {
      setLoading(false);
      return;
    }
    api("/auth/me/")
      .then(setUser)
      .catch(() => tokens.clear())
      .finally(() => setLoading(false));
  }, []);

  async function login(username, password) {
    tokens.save(await api("/auth/login/", { method: "POST", auth: false, body: { username, password } }));
    setUser(await api("/auth/me/"));
  }

  async function logout() {
    try {
      await api("/auth/logout/", { method: "POST", body: { refresh: tokens.refresh } });
    } catch {
      // Even if the server cannot be reached, forget the tokens in this browser.
    }
    tokens.clear();
    setUser(null);
  }

  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}
