
import { useState } from "react";
import { Eye, EyeOff, Sparkles } from "lucide-react";

export default function AuthPage({
  onLogin,
  onRegister,
  loading = false,
  error = "",
}) {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [validationError, setValidationError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setValidationError("");

    if (!email.trim() || !password) {
      setValidationError("Please fill in all fields.");
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setValidationError("Please enter a valid email address.");
      return;
    }

    if (!isLogin && password.length < 8) {
      setValidationError("Password must be at least 8 characters.");
      return;
    }

    if (isLogin) {
      await onLogin({ email: email.trim(), password });
    } else {
      await onRegister({ email: email.trim(), password });
    }
  }

  return (
    <main className="min-h-screen bg-[#f7f8fc] flex items-center justify-center p-5">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-indigo-600 text-white mb-4">
            <Sparkles size={27} />
          </div>
          <h1 className="text-3xl font-bold text-gray-900">
            Stan Connect
          </h1>
          <p className="text-gray-500 mt-2">
            Connect. Collaborate. Create.
          </p>
        </div>

        <section className="bg-white rounded-2xl shadow-sm border border-gray-100 p-7 sm:p-9">
          <div className="mb-7">
            <h2 className="text-2xl font-bold text-gray-900">
              {isLogin ? "Welcome back!" : "Create your account"}
            </h2>
            <p className="text-sm text-gray-500 mt-2">
              {isLogin
                ? "Sign in to continue to your account."
                : "Join Stan Connect and find your next collaboration."}
            </p>
          </div>

          <div className="grid grid-cols-2 bg-gray-100 rounded-xl p-1 mb-6">
            <button
              type="button"
              onClick={() => {
                setIsLogin(true);
                setValidationError("");
              }}
              className={`py-2.5 rounded-lg text-sm font-semibold transition ${
                isLogin
                  ? "bg-white text-indigo-600 shadow-sm"
                  : "text-gray-500"
              }`}
            >
              Login
            </button>

            <button
              type="button"
              onClick={() => {
                setIsLogin(false);
                setValidationError("");
              }}
              className={`py-2.5 rounded-lg text-sm font-semibold transition ${
                !isLogin
                  ? "bg-white text-indigo-600 shadow-sm"
                  : "text-gray-500"
              }`}
            >
              Register
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Email address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
                className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Password
              </label>

              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  autoComplete={
                    isLogin ? "current-password" : "new-password"
                  }
                  className="w-full rounded-xl border border-gray-200 px-4 py-3 pr-12 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
                />

                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
                </button>
              </div>

              {!isLogin && (
                <p className="text-xs text-gray-400 mt-2">
                  Use at least 8 characters.
                </p>
              )}
            </div>

            {(validationError || error) && (
              <p role="alert" className="text-sm text-red-600 bg-red-50 rounded-lg p-3">
                {validationError || error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 disabled:cursor-not-allowed text-white font-semibold py-3 transition"
            >
              {loading
                ? "Please wait..."
                : isLogin
                  ? "Sign in"
                  : "Create account"}
            </button>
          </form>

          <p className="text-center text-sm text-gray-500 mt-6">
            {isLogin ? "New to Stan Connect?" : "Already have an account?"}{" "}
            <button
              type="button"
              onClick={() => {
                setIsLogin(!isLogin);
                setValidationError("");
              }}
              className="text-indigo-600 font-semibold hover:underline"
            >
              {isLogin ? "Create account" : "Login"}
            </button>
          </p>
        </section>

        <p className="text-center text-xs text-gray-400 mt-6">
          © 2026 Stan Connect. All rights reserved.
        </p>
      </div>
    </main>
  );
}
