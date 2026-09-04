## Business Plan: Systemic Accessibility Analyzer

### 1. Executive Summary & Market Opportunity
Practical Accessibility Ltd presents the Systemic Accessibility Analyzer, an advanced architectural analysis and reporting layer designed to process multi-tool accessibility scan outputs. Aimed directly at Engineering Directors, QA Managers, and Compliance Officers, the platform transforms overwhelming automated scanner noise into actionable business intelligence. 

In the UK, the combined spending power of households with at least one disabled person—known as the "Purple Pound"—is worth approximately £274 billion per year to the economy. Despite this massive market, UK businesses consistently lose hundreds of millions of pounds every month because their digital services fail basic accessibility standards. 

This financial loss is compounded by strict regulatory enforcement. The European Accessibility Act (EAA), which entered full enforcement for private-sector digital services in mid-2025, heavily impacts any UK business trading with or exporting to the EU. To capture this £274 billion market and mitigate legal risks under both the UK Equality Act and the EAA, organizations are migrating away from manual, page-by-page testing toward automated, CI/CD-integrated testing platforms.

### 2. Target Market & Positioning
The product is positioned as a risk mitigation and operational efficiency platform for management, deliberately moving away from open-source developer utilities.

- **Primary Buyers:** Engineering Directors, QA Managers, and Compliance Officers needing to orchestrate high-level remediation across large digital estates.
- **Value for Management:** Delivers enriched, BI-ready data through private internal workbooks and interactive dashboards to track ROI and regulatory compliance.
- **Developer Engagement:** Developers are engaged purely as end-users via robust API access, allowing them to integrate the analysis engine seamlessly into existing CI/CD workflows.
- **DevOps & QA Leads:** Seeking multi-engine consensus (e.g., axe-core, IBM Accessibility Checker, Pa11y, HTMLCS) to filter noise and streamline development pipelines.

### 3. Product Strategy & Technical Architecture
Hosted reliably on Railway with Supabase managing secure authentication and S3 storage, the platform collapses massive raw data into lean remediation targets alongside interactive dashboards and BI-ready multi-sheet workbooks.

- **Multi-Engine Consensus:** The application processes and normalizes reports from tools like axe-core, IBM Accessibility Checker, Pa11y, and HTMLCS into a single unified analysis model.
- **Visual Mapping:** Every job run automatically generates interactive tab-mappers, virtual screenreader simulations, and Color Vision Deficiency (CVD) simulators.
- **Component Learning Inspector:** Monitors incoming DOM patterns and actively learns the design system. When an unknown pattern appears frequently, the engine auto-classifies it and saves it to a persistent knowledge base, drastically reducing the "noise" in future audits.
- **Core Processing:** Python and PostgreSQL drive the complex job database orchestration, compliance mapping, and data deduplication. Node.js and Playwright power the crawler architecture.

### 4. Competitor Analysis & Positioning
The digital accessibility market features distinct competitor categories. The Systemic Accessibility Analyzer is uniquely positioned to address the flaws in these existing models:

- **Single-Engine Scanners (e.g., axe DevTools, WAVE, Lighthouse):** These tools operate strictly on a page-by-page basis, generating overwhelming spreadsheets of isolated defects. **Advantage:** The Systemic Accessibility Analyzer uses component-level clustering and a learning inspector to group identical failures, allowing developers to resolve root causes globally.
- **Enterprise Compliance Platforms (e.g., Siteimprove, Level Access):** These are expensive, closed platforms relying on proprietary scanning engines. **Advantage:** Multi-engine consensus allows teams to utilize diverse testing tools within a single, unified analysis model, preserving their existing CI/CD investments.
- **Automated Overlays:** These mask problems rather than fixing the underlying code. **Advantage:** The platform provides BI-ready data required to actually fix the architecture at the source, genuinely mitigating legal risk.

### 5. Competitive Advantage Matrix

| Feature / Capability | Systemic Accessibility Analyzer | Enterprise Platforms (e.g., Siteimprove) | Single-Engine Scanners (e.g., axe, WAVE) |
| :--- | :--- | :--- | :--- |
| **Analysis Model*- | Multi-Engine Consensus | Proprietary / Single Engine | Single Engine |
| **Defect Reporting*- | Clustered by Design Component | URL / Page-Level | URL / Page-Level |
| **Data Export*- | BI-Ready `.xlsx` Workbooks | Closed Dashboard Ecosystem | Raw JSON / CSV |
| **Design System Logic*- | Persistent Knowledge Base | Blind to Shared UI | Blind to Shared UI |
| **Remediation Strategy*- | Fix-Once, Benefit Many | Manual Triage Required | Manual Triage Required |

### 6. Sales Strategy & The Executive Pitch
The commercial model protects the core intellectual property while establishing scalable recurring revenue. The pitch centers heavily on mitigating accessibility risk.

- **The Threat:** Accessibility debt is a critical legal and operational risk. Standard automated testing tools overwhelm engineering teams with thousands of isolated URL-level defects, paralyzing teams and leaving the risk surface wide open.
- **The Solution:** The engine translates raw defect data into a strategic risk mitigation plan by isolating root-component issues, rapidly closing down exposure to compliance failures.
- **Proving Due Diligence:** By processing reports from multiple accessibility tools into a unified model, organizations gain undeniable, BI-ready proof that they are actively managing and reducing their accessibility debt.
- **Preserving the Human Element:** The engine intentionally preserves vital manual-review flags, ensuring teams know exactly where expert intervention is legally and ethically required.

### 7. Lead Generation & Go-To-Market
The go-to-market strategy focuses on proving immediate value, allowing the tool to sell the consulting services.

- **LinkedIn Advocacy:** Publishing articles like "The Supply Chain of Accessibility Debt" captures executive attention by highlighting hidden operational risks.
- **Public Directory Hook:** A free public audit directory acts as a magnet for prospects to view baseline multi-engine consensus on their own sites, providing instant value.
- **Frictionless Upsell:** When a decision-maker wants to export the BI-ready workbooks, they are prompted to sign in, capturing their contact details. 

### 8. Commercial Strategy & Revenue Model
The business utilizes a product-led SaaS model that acts as an automated lead-generation engine for high-ticket consulting, leveraging 25 years of quality engineering expertise.

- **Self-Serve SaaS:** Subscriptions (e.g., £49 – £299/year) allow teams to manage their own debt via robust API access, user-defined WCAG target filtering (A/AA/AAA), and downloadable `.xlsx` workbooks.
- **The "Fix-Once" Audit:** Organizations can purchase expert validation packages (e.g., £1,500) to address subjective criteria like cognitive paths and logical keyboard tracking.
- **Engineering Partnerships:** Dedicated, high-ticket consulting sprints (e.g., £5,000+) to build custom ingestion adapters for enterprise CI/CD pipelines.

### 9. Financial Plan & Funding Allocation

The financial strategy for the Systemic Accessibility Analyzer maintains a minimal infrastructure overhead while directing early crowdfunding and consulting capital into accelerating software development and executive-tier UX design.

#### 9.1 Current & Near-Term Infrastructure Costs
The platform operates on a lean, serverless architecture that scales on demand:
*   **Application Hosting (Railway Pro):** ~$20 USD (~£15/month). Provides dedicated compute resources and team collaboration features to handle data-heavy, multi-engine scans.
*   **Database & Storage (Supabase Pro):** $25 USD (~£20/month). Unlocks an 8GB PostgreSQL database, 100GB of S3 storage for report artifacts, and removes inactivity pauses to guarantee enterprise availability.
*   **Total Monthly Overhead:** ~£35/month. A single annual Tier 1 SaaS subscriber fully funds operational hosting for an entire year.

#### 9.2 Capital Target: The £12,000 Milestone
The primary crowdfunding target is set at **£12,000**. This figure represents the exact capital required to fund a dedicated development and design sprint, without creating an unachievable barrier on the crowdfunding platform.

**Expenditure Breakdown:**
*   **Contract Development (~£6,500):** Brings in a freelance developer for 6–8 weeks to accelerate the Phase 2 Accessibility Intelligence roadmap, harden the public API, and scale the Component Learning Inspector.
*   **Dashboard UX/UI Design (~£4,000):** Engages a specialist product designer to elevate the dashboard interface, interactive heatmaps, and report visualizations to an executive enterprise standard.
*   **Hosting & Tooling Runway (~£600):** Pre-funds 12 months of Railway Pro, Supabase Pro, and peripheral services with an operational buffer for usage spikes.
*   **Launch & Lead Generation (~£900):** Budget for targeted LinkedIn promotion and technical content distribution to seed the free public audit directory.

#### 9.3 Revenue Pathway & Unit Economics
Because the commercial model blends software licensing with high-margin professional services, reaching the £12,000 target does not require mass-market volume:

| Backer Route | Package Breakdown | Total Revenue | Backer Count Required |
| :--- | :--- | :--- | :--- |
| **Enterprise Route** | 2x Enterprise Partnerships (£5,000) + 1x "Fix-Once" Audit (£1,500) + 1x Lifetime Founder (£499) | £11,999 | **4 backers** |
| **Consulting Route** | 8x "Fix-Once" Audits (£1,500) | £12,000 | **8 backers** |
| **Software-Only Route**| 24x Lifetime Founder Licenses (£499) | £11,976 | **24 backers** |

#### 9.4 Stretch Goals & Post-Target Scaling
Crossing the baseline target immediately unlocks predefined stretch goals to sustain campaign momentum:
*   **£12,000 (Funded):** Phase 2 Component Learning Inspector and full dashboard UX redesign.
*   **£25,000 (Stretch Goal 1):** Native, automated export integrations for Jira, Azure DevOps, and GitHub Issues.
*   **£40,000 (Stretch Goal 2):** Formal third-party security review, SOC2 compliance framework integration, and single sign-on (SSO) support for large enterprise procurement.