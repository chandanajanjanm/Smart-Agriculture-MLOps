import { useState } from "react";
import { apiRequest } from "./api";

function BrandMark() {
  return (
    <span className="auth-brand-mark" aria-hidden="true">
      <svg viewBox="0 0 32 32" fill="none">
        <path d="M25 7C15 7 8 11 8 19c0 3.2 2.2 5.3 5.1 5.3C21 24.3 25 17 25 7Z" />
        <path d="M6 27c3.4-5.8 7.3-9.2 13.4-12" />
      </svg>
    </span>
  );
}

function AuthPage({ onAuthenticated }) {
  const [mode, setMode] = useState("signin");
  const [fullName, setFullName] = useState("");
  const [farmName, setFarmName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const isRegister = mode === "register";

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const user = await apiRequest(`/api/auth/${isRegister ? "register" : "login"}`, {
        method: "POST",
        body: JSON.stringify(
          isRegister
            ? { full_name: fullName, farm_name: farmName, email, password }
            : { email, password },
        ),
      });
      onAuthenticated(user);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-screen">
      <section className="auth-story">
        <a className="auth-brand" href="/" aria-label="TerraVera home">
          <BrandMark />
          <span>TerraVera</span>
        </a>
        <div className="auth-story-copy">
          <span className="auth-eyebrow"><i /> FIELDWORK, MADE CLEARER</span>
          <h1>Better decisions<br />start with <em>the ground.</em></h1>
          <p>Bring your fields, local conditions and crop intelligence into one thoughtful workspace.</p>
        </div>
        <div className="auth-landscape" aria-hidden="true">
          <span className="auth-sun" />
          <span className="auth-ridge ridge-one" />
          <span className="auth-ridge ridge-two" />
          <span className="auth-ridge ridge-three" />
          <span className="auth-land-caption">GROW WITH WHAT YOU KNOW</span>
        </div>
        <div className="auth-story-footer"><span>FIELD NOTES · 01</span><span>Grounded in your farm</span></div>
      </section>

      <section className="auth-panel">
        <div className="auth-mobile-brand"><BrandMark /><span>TerraVera</span></div>
        <div className="auth-form-wrap">
          <span className="auth-form-kicker">{isRegister ? "YOUR FARM, IN FOCUS" : "WELCOME BACK"}</span>
          <h2>{isRegister ? "Create your workspace" : "Good to have you back."}</h2>
          <p className="auth-subtitle">{isRegister ? "A few details to get your farm set up." : "Sign in to pick up where your farm left off."}</p>

          <div className="auth-mode-switch" role="tablist" aria-label="Account options">
            <button type="button" role="tab" aria-selected={!isRegister} className={!isRegister ? "selected" : ""} onClick={() => { setMode("signin"); setError(""); }}>Sign in</button>
            <button type="button" role="tab" aria-selected={isRegister} className={isRegister ? "selected" : ""} onClick={() => { setMode("register"); setError(""); }}>Create account</button>
          </div>

          <form className="auth-form" onSubmit={submit}>
            {isRegister && (
              <>
                <label>Full name<input autoComplete="name" required maxLength={80} value={fullName} onChange={(event) => setFullName(event.target.value)} placeholder="How should we address you?" /></label>
                <label>Farm or workspace name<input autoComplete="organization" required maxLength={100} value={farmName} onChange={(event) => setFarmName(event.target.value)} placeholder="e.g. Cedar Ridge Farm" /></label>
              </>
            )}
            <label>Email address<input type="email" autoComplete="email" required maxLength={254} value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" /></label>
            <label>Password
              <span className="auth-password-wrap">
                <input type={showPassword ? "text" : "password"} autoComplete={isRegister ? "new-password" : "current-password"} required minLength={isRegister ? 8 : undefined} maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} placeholder={isRegister ? "At least 8 characters" : "Enter your password"} />
                <button type="button" onClick={() => setShowPassword((visible) => !visible)}>{showPassword ? "Hide" : "Show"}</button>
              </span>
            </label>
            {error && <p className="auth-error" role="alert">{error}</p>}
            <button className="auth-submit" type="submit" disabled={loading}>{loading ? "One moment…" : isRegister ? "Create workspace" : "Sign in"}<span aria-hidden="true">→</span></button>
          </form>

          <p className="auth-switch-copy">{isRegister ? "Already growing with us?" : "New to TerraVera?"}{" "}
            <button type="button" onClick={() => { setMode(isRegister ? "signin" : "register"); setError(""); }}>{isRegister ? "Sign in" : "Create an account"}</button>
          </p>
          <p className="auth-privacy">Your farm data is private to your account.</p>
        </div>
      </section>
    </main>
  );
}

export default AuthPage;
