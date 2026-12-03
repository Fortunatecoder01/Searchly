import { useState } from "react";
import { authRequest } from "../../services/auth";

const inputStyle =
  "w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100";

export default function AuthScreen({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const register = mode === "register";
  const reset = mode === "reset";
  const verify = mode === "verify";
  const needsCode = register || reset || verify;
  const busy = loading || sending;

  function changeMode(nextMode) {
    setMode(nextMode);
    setPassword("");
    setCode("");
    setError("");
    setMessage("");
  }

  async function sendCode() {
    if (!email.trim() || !email.includes("@")) {
      setError("Enter your email address first.");
      return;
    }

    setSending(true);
    setError("");
    setMessage("");
    setCode("");

    try {
      const result = await authRequest(
        "/api/auth/request-code",
        "POST",
        {
          email: email.trim(),
          purpose: reset ? "reset" : "verify",
        }
      );

      setMessage(result.message);
    } catch (error) {
      setError(error.message);
    } finally {
      setSending(false);
    }
  }

  async function submit(event) {
    event.preventDefault();

    setLoading(true);
    setError("");

    try {
      if (register) {
        const result = await authRequest(
          "/api/auth/register",
          "POST",
          { name, email, password, code }
        );

        onLogin(result.user);

      } else if (reset) {
        const result = await authRequest(
          "/api/auth/reset-password",
          "POST",
          { email, password, code }
        );

        changeMode("login");
        setMessage(result.message);

      } else {
        const result = await authRequest(
          "/api/auth/login",
          "POST",
          {
            email,
            password,
            code: verify ? code : "",
          }
        );

        onLogin(result.user);
      }

    } catch (error) {
      if (
        mode === "login" &&
        error.message.toLowerCase().includes("verify your email")
      ) {
        setMode("verify");

        setMessage(
          "Request a verification code to activate your existing account."
        );
      } else {
        setError(error.message);
      }
    } finally {
      setLoading(false);
    }
  }

  const titles = {
    login: "Welcome back",
    register: "Create your account",
    verify: "Verify your email",
    reset: "Reset your password",
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 p-5">
      <section className="w-full max-w-md rounded-2xl border bg-white p-6 sm:p-8 shadow-sm">

        <h1 className="text-3xl font-bold text-blue-600">
          Searchly
        </h1>

        <p className="mb-8 mt-2 text-gray-600">
          Your degree. Your next opportunity.
        </p>

        <h2 className="mb-5 text-2xl font-semibold">
          {titles[mode]}
        </h2>

        <form onSubmit={submit} className="space-y-4">

          {register && (
            <label className="block text-sm font-medium">
              Full name

              <input
                className={`${inputStyle} mt-2`}
                value={name}
                onChange={(event) =>
                  setName(event.target.value)
                }
                autoComplete="name"
                maxLength={80}
                disabled={busy}
                required
              />
            </label>
          )}

          <label className="block text-sm font-medium">
            Email address

            <input
              type="email"
              className={`${inputStyle} mt-2`}
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setCode("");
                setMessage("");
              }}
              autoComplete="email"
              maxLength={254}
              disabled={busy}
              required
            />
          </label>

          {needsCode && (
            <div>
              <label className="block text-sm font-medium">
                Verification code

                <input
                  className={`${inputStyle} mt-2`}
                  value={code}
                  onChange={(event) =>
                    setCode(
                      event.target.value
                        .replace(/[^0-9]/g, "")
                        .slice(0, 6)
                    )
                  }
                  placeholder="6-digit code"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  minLength={6}
                  maxLength={6}
                  disabled={busy}
                  required
                />
              </label>

              <button
                type="button"
                onClick={sendCode}
                disabled={busy}
                className="mt-2 text-sm font-semibold text-blue-600 disabled:opacity-50"
              >
                {sending
                  ? "Sending code..."
                  : "Send verification code"}
              </button>

              <p className="mt-2 text-xs text-gray-500">
                Codes expire after 10 minutes.
                Wait 60 seconds before requesting another.
              </p>
            </div>
          )}

          <label className="block text-sm font-medium">
            {reset ? "New password" : "Password"}

            <input
              type={showPassword ? "text" : "password"}
              className={`${inputStyle} mt-2`}
              value={password}
              onChange={(event) =>
                setPassword(event.target.value)
              }
              autoComplete={
                register || reset
                  ? "new-password"
                  : "current-password"
              }
              minLength={register || reset ? 12 : 1}
              maxLength={128}
              disabled={busy}
              required
            />
          </label>

          <label className="flex gap-2 text-sm text-gray-600">
            <input
              type="checkbox"
              checked={showPassword}
              onChange={(event) =>
                setShowPassword(event.target.checked)
              }
            />

            Show password
          </label>

          {(register || reset) && (
            <p className="text-xs text-gray-500">
              Use at least 12 characters.
            </p>
          )}

          {message && (
            <p
              role="status"
              className="rounded-lg bg-blue-50 p-3 text-sm text-blue-700"
            >
              {message}
            </p>
          )}

          {error && (
            <p
              role="alert"
              className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
            >
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-lg bg-blue-600 px-4 py-3 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {loading
              ? "Please wait..."
              : register
              ? "Create verified account"
              : verify
              ? "Verify and sign in"
              : reset
              ? "Update password"
              : "Sign in"}
          </button>

        </form>

        <div className="mt-6 space-y-3 text-center text-sm">
          {mode === "login" ? (
            <>
              <button
                type="button"
                disabled={busy}
                className="block w-full text-blue-600"
                onClick={() => changeMode("reset")}
              >
                Forgot password?
              </button>

              <p>
                New to Searchly?{" "}

                <button
                  type="button"
                  disabled={busy}
                  className="font-semibold text-blue-600"
                  onClick={() => changeMode("register")}
                >
                  Create account
                </button>
              </p>
            </>
          ) : (
            <button
              type="button"
              disabled={busy}
              className="font-medium text-blue-600"
              onClick={() => changeMode("login")}
            >
              Back to sign in
            </button>
          )}
        </div>

      </section>
    </main>
  );
}
