import { useState } from "react";

export default function AuthPage({ onLogin, onRegister, loading = false, error = "" }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const submit = (event) => {
    event.preventDefault();
    (mode === "login" ? onLogin : onRegister)({ email: email.trim(), password });
  };
  return <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10">
    <section className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">
      <div className="mb-6"><p className="text-sm font-bold text-blue-700">STAN CONNECT</p><h1 className="mt-2 text-2xl font-bold text-slate-950">{mode === "login" ? "Welcome back" : "Create your account"}</h1><p className="mt-1 text-sm text-slate-600">Connect with creators who help you grow.</p></div>
      <form className="space-y-4" onSubmit={submit}>
        <label className="block text-sm font-medium text-slate-700">Email address<input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-3" type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} /></label>
        <label className="block text-sm font-medium text-slate-700">Password<input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-3" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} minLength={mode === "register" ? 12 : 1} required value={password} onChange={e=>setPassword(e.target.value)} />{mode === "register" && <span className="mt-1 block text-xs text-slate-500">Use at least 12 characters.</span>}</label>
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        <button disabled={loading} className="w-full rounded-lg bg-blue-700 px-4 py-3 font-semibold text-white disabled:opacity-60">{loading ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}</button>
      </form>
      <p className="mt-5 text-center text-sm text-slate-600">{mode === "login" ? "New to Stan Connect?" : "Already have an account?"} <button className="font-semibold text-blue-700" onClick={()=>setMode(mode === "login" ? "register" : "login")} type="button">{mode === "login" ? "Create an account" : "Log in"}</button></p>
    </section>
  </main>;
}
