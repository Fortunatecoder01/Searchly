import { AccountShellContext } from "./components/layout/AccountShellContext";
import ThemeSettings from "./components/auth/ThemeSettings";
import AuthScreen from "./components/auth/AuthScreen";

import {
  getAccount,
  logoutAccount,
  getPreferences,
  savePreferences,
} from "./services/auth";

import { useEffect, useState } from "react";
import Router from "./router";

const inputStyle =
  "w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100";

const buttonStyle =
  "rounded-lg bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 disabled:opacity-50";

function AccountSettings({ user, onClose }) {
  const [settings, setSettings] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;

    getPreferences()
      .then((result) => {
        if (active) setSettings(result);
      })
      .catch((error) => {
        if (active) setError(error.message);
      });

    return () => {
      active = false;
    };
  }, []);

  function update(key, value) {
    setSettings((current) => ({
      ...current,
      [key]: value,
    }));

    setMessage("");
  }

  async function submit(event) {
    event.preventDefault();

    setError("");
    setMessage("");
    setSaving(true);

    try {
      const result = await savePreferences(settings);

      setSettings(result);
      setMessage("Preferences saved to your account.");
      window.dispatchEvent(new Event("searchly:preferences-changed"));
    } catch (error) {
      setError(error.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="border-b bg-white px-5 py-6">
      <div className="mx-auto max-w-3xl">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold">
            Account settings
          </h2>

          <button
            onClick={onClose}
            className="text-sm text-blue-600"
          >
            Close
          </button>
        </div>

        <p className="mt-2 font-medium">{user.name}</p>

        <p className="mb-5 text-sm text-gray-500">
          {user.email}
        </p>

        {error && (
          <p role="alert" className="mb-3 text-red-600">
            {error}
          </p>
        )}

        <ThemeSettings />
        {settings ? (
          <form
            onSubmit={submit}
            className="grid gap-4 sm:grid-cols-2"
          >
            <label className="text-sm font-medium">
              Preferred location

              <input
                className={`${inputStyle} mt-2`}
                placeholder="City, state or ZIP code"
                value={settings.location}
                maxLength={100}
                onChange={(event) =>
                  update("location", event.target.value)
                }
              />
            </label>

            <label className="text-sm font-medium">
              Preferred distance

              <select
                className={`${inputStyle} mt-2`}
                value={settings.miles}
                onChange={(event) =>
                  update("miles", Number(event.target.value))
                }
              >
                {[5, 10, 25, 50, 100, 0].map((miles) => (
                  <option key={miles} value={miles}>
                    {miles ? `${miles} miles` : "Any distance"}
                  </option>
                ))}
              </select>
            </label>

            <label className="text-sm font-medium">
              Minimum annual salary

              <input
                type="number"
                min={0}
                max={1000000}
                className={`${inputStyle} mt-2`}
                value={settings.salary_min}
                onChange={(event) =>
                  update(
                    "salary_min",
                    Number(event.target.value)
                  )
                }
              />
            </label>

            <label className="text-sm font-medium">
              Work arrangement

              <select
                className={`${inputStyle} mt-2`}
                value={settings.work_mode}
                onChange={(event) =>
                  update("work_mode", event.target.value)
                }
              >
                {["all", "Remote", "Hybrid", "On-site"].map(
                  (mode) => (
                    <option key={mode} value={mode}>
                      {mode === "all" ? "Any arrangement" : mode}
                    </option>
                  )
                )}
              </select>
            </label>

            <label className="text-sm font-medium">
              Career level

              <select
                className={`${inputStyle} mt-2`}
                value={settings.career_level}
                onChange={(event) =>
                  update("career_level", event.target.value)
                }
              >
                <option value="graduate">
                  Recent graduate
                </option>

                <option value="internship">
                  Internship
                </option>

                <option value="experienced">
                  Experienced
                </option>

                <option value="all">
                  All experience levels
                </option>
              </select>
            </label>

            <div className="flex items-end">
              <button
                type="submit"
                disabled={saving}
                className={buttonStyle}
              >
                {saving ? "Saving..." : "Save preferences"}
              </button>
            </div>

            <p className="text-xs text-gray-500 sm:col-span-2">
              Saved preferences are used by career recommendations and new job searches. You can override them when searching.
            </p>

            {message && (
              <p
                role="status"
                className="text-sm text-green-700 sm:col-span-2"
              >
                {message}
              </p>
            )}
          </form>
        ) : (
          !error && <p>Loading settings...</p>
        )}
      </div>
    </section>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let active = true;

    getAccount()
      .then((result) => {
        if (active) setUser(result.user);
      })
      .catch((error) => {
        if (active && error.status !== 401) {
          setError(error.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    function expired() {
      window.location.reload();
    }

    window.addEventListener(
      "searchly:session-expired",
      expired
    );

    return () => {
      active = false;

      window.removeEventListener(
        "searchly:session-expired",
        expired
      );
    };
  }, []);

  async function logout() {
    setLoggingOut(true);
    setError("");

    try {
      await logoutAccount();

      window.location.assign("/");
    } catch (error) {
      if (error.status === 401) {
        window.location.assign("/");
      } else {
        setError(error.message);
      }
    } finally {
      setLoggingOut(false);
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        Loading Searchly...
      </div>
    );
  }

  if (!user) {
    return (
      <>
        {error && (
          <p role="alert" className="bg-red-50 p-3 text-center text-red-700">
            {error}
          </p>
        )}

        <AuthScreen onLogin={setUser} />
      </>
    );
  }

  return (
    <AccountShellContext.Provider value={{
      user,
      loggingOut,
      logout,
      error,
      toggleSettings: () => setSettingsOpen(value => !value),
      settingsPanel: settingsOpen ? (
        <AccountSettings user={user} onClose={() => setSettingsOpen(false)} />
      ) : null,
    }}>
      <Router key={user.id} />
    </AccountShellContext.Provider>
  );
}
