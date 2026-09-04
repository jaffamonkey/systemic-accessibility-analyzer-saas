1. Route the Domain in Railway (The Apps)
Add the Domain: Open your frontend/app service in the Railway dashboard. Go to the Settings tab, scroll down to Networking, and click Custom Domain. Enter accessibilityreview.co.uk.

Configure DNS: Railway will provide a CNAME or A record. Drop that into your domain registrar's DNS settings. Railway will automatically provision the SSL certificate once the DNS propagates.

2. Update the Backend CORS (Also Railway)
FastAPI Settings: In your Python backend codebase, update your CORSMiddleware to explicitly allow [https://accessibilityreview.co.uk](https://accessibilityreview.co.uk) and [https://www.accessibilityreview.co.uk](https://www.accessibilityreview.co.uk).

Deploy: Push this small code update so your Railway backend will legally accept requests from your new domain.

3. Update Supabase (Auth & Database)
Authentication Site URL: In the Supabase Dashboard, navigate to Authentication > URL Configuration. Change the "Site URL" to [https://accessibilityreview.co.uk](https://accessibilityreview.co.uk).

Redirect URIs: In that same section, add the new domain to your "Redirect URLs" list. If you miss this, Supabase will block successful logins from the new domain!

4. Update Railway Environment Variables
The Variables Tab: Go through your services in the Railway dashboard and check the Variables tab. If you have any variables pointing to your old domain (or the auto-generated up.railway.app URL for the frontend), update them to the new domain.

Codebase Sweep: Do a quick find-and-replace in your code for the old domain to ensure any hardcoded links in your HTML or canonical meta tags are updated.

Once Railway gives you the green "Active" badge on the custom domain and Supabase has the new URLs, you'll be fully up and running on the new brand!