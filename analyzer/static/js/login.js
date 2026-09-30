
// Initialize Supabase
const SUPABASE_URL = 'https://egkooimzwjfgetyewgsy.supabase.co';
const SUPABASE_ANON_KEY = 'sb_publishable__gQYLX8j5qGfieJkT86PiA_vF8GQd2Y';
const supabaseClient = supabase.createClient(SUPABASE_URL, SUPABASE_ANON_KEY);

async function redirectIfLoggedIn() {
  const { data: { session } } = await supabaseClient.auth.getSession();
  if (session) {
    window.location.href = '/hub.html'; // or /dashboard depending on your route mapping
  }
}
redirectIfLoggedIn();

const emailInput = document.getElementById('email');
const passwordInput = document.getElementById('password');
const messageEl = document.getElementById('authMessage');
const submitBtn = document.getElementById('submitBtn');
const registerBtn = document.getElementById('registerBtn');
const forgotPasswordLink = document.getElementById('forgotPasswordLink');

// Handle Sign In (Existing Users)
document.getElementById('loginForm').addEventListener('submit', async (e) => {
  e.preventDefault();

  submitBtn.disabled = true;
  submitBtn.innerText = "Signing in...";
  messageEl.innerText = "";

  try {
    const { error } = await supabaseClient.auth.signInWithPassword({
      email: emailInput.value,
      password: passwordInput.value,
    });

    if (error) throw error;
    window.location.href = '/hub.html';
  } catch (error) {
    messageEl.innerText = error.message;
    messageEl.style.color = "#991b1b";
    submitBtn.disabled = false;
    submitBtn.innerText = "Sign In";
  }
});

// Handle Password Reset Request
forgotPasswordLink.addEventListener('click', async (e) => {
  e.preventDefault();
  const email = emailInput.value.trim();

  if (!email) {
    messageEl.innerText = "Please enter your email address above first, then click 'Forgot password?'.";
    messageEl.style.color = "#991b1b";
    return;
  }

  messageEl.innerText = "Sending password reset link...";
  messageEl.style.color = "var(--muted)";

  try {
    const { error } = await supabaseClient.auth.resetPasswordForEmail(email, {
      redirectTo: window.location.origin + '/hub.html',
    });

    if (error) throw error;

    messageEl.innerText = "Password reset link sent! Check your email inbox.";
    messageEl.style.color = "#166534";
  } catch (error) {
    messageEl.innerText = error.message;
    messageEl.style.color = "#991b1b";
  }
});

// Handle Sign Up (New Users)
registerBtn.addEventListener('click', async () => {
  if (!emailInput.value || !passwordInput.value) {
    messageEl.innerText = "Please enter an email and password to register.";
    messageEl.style.color = "#991b1b";
    return;
  }

  registerBtn.disabled = true;
  registerBtn.innerText = "Registering...";
  messageEl.innerText = "";

  try {
    const { data, error } = await supabaseClient.auth.signUp({
      email: emailInput.value,
      password: passwordInput.value,
    });

    if (error) throw error;

    if (data.user && data.user.identities && data.user.identities.length === 0) {
      messageEl.innerText = "An account with this email already exists. Use another email, or sign in.";
      messageEl.style.color = "#991b1b";
      return;
    }

    messageEl.innerText = "Success! Account created. Please check your email for confirmation link.";
    messageEl.style.color = "#166534";
  } catch (error) {
    messageEl.innerText = error.message;
    messageEl.style.color = "#991b1b";
  } finally {
    registerBtn.disabled = false;
    registerBtn.innerText = "Create Account";
  }
});
