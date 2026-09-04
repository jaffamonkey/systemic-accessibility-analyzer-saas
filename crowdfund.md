## Systemic Accessibility Analyzer — Mitigate Your Digital Compliance Risk

**Run comprehensive WCAG compliance scans, generate interactive component heatmaps, and drastically reduce your accessibility debt across multiple analysis engines simultaneously.**

---

### The Problem: The Hidden Risk of Scanner Noise

Managing accessibility across large digital estates is no longer just a UX issue; it is a critical legal and operational risk. In the UK alone, the "Purple Pound"—the spending power of disabled households—is worth £274 billion per year, yet inaccessible digital services are costing businesses hundreds of millions every month in lost revenue. Furthermore, strict regulatory enforcement, most notably the European Accessibility Act (EAA) affecting UK businesses exporting to the EU, has made compliance an immediate organizational priority.

However, standard automated testing engines overwhelm engineering teams by recording entries per URL node. This creates a dangerous illusion: management thinks the site is failing everywhere, but the engineering team is too paralyzed by the noise of the scanner to fix anything. A single global component bug will trigger hundreds of repetitive failures across a site's templates, forcing teams to triage them as distinct, unrelated tasks. The risk surface remains wide open.

**The Reality:** The actual engineering root cause is often simply one single shared component possessing a faulty CSS color assignment.

---

### The Solution: Fix Once, Benefit Many

The **Systemic Accessibility Analyzer** serves as an advanced architectural analysis and reporting layer for multi-tool accessibility scan outputs. It transforms raw, overwhelming testing data into actionable intelligence for business decision-makers.

Instead of logging every automated scanner match as an isolated defect, the engine normalizes incoming attributes and groups matching issue footprints into highly actionable remediation patterns.

#### Core Features You Are Funding:

*   **Multi-Engine Consensus:** Process reports from multiple accessibility tools—including axe-core, IBM Accessibility Checker, Pa11y, and HTMLCS—into a single, unified analysis model to prove due diligence.
*   **Component Learning Inspector:** The Component Inspector monitors incoming DOM patterns and actively learns the design system. When an unknown pattern appears frequently, the engine auto-classifies it and saves it to a persistent knowledge base, drastically reducing the "noise" in future audits.
*   **Visual Issue Mapping:** Every job run automatically generates interactive tab-mappers, virtual screenreader simulations, and Color Vision Deficiency (CVD) simulators to evaluate visual accessibility.
*   **Custom Target Filtering:** Natively supports user-defined WCAG target level filtering (A/AA/AAA) to match your specific regulatory requirements.
*   **Private BI-Ready Dashboards:** Maintain private internal workbooks and interactive dashboards to hand your development team enriched, BI-ready data and actionable shortlists. Organizations can seamlessly manage their own debt via downloadable `.xlsx` workbooks.

---

### The Roadmap: From Evidence to Intelligence

The Systemic Accessibility Analyzer is evolving from a multi-tool reporting platform into an accessibility intelligence engine. **Don't count findings. Find consensus.**

*   **Phase 1 (Current) — The Evidence Engine:** Collects and normalizes accessibility evidence, featuring cross-tool deduplication and a new Color Vision Deficiency (CVD) simulation tool.
*   **Phase 2 (Next) — Accessibility Intelligence:** Shifts focus to automated component-level root-cause identification, design system learning, and tool confidence scoring.
*   **Phase 3 (Future) — Guidance:** Explores suggested code repairs, design-system insights, and prioritised remediation tracking.

---

### Backer Rewards & Support Tiers

#### Tier 1: The Internal QA License (1-Year Subscription) — £79
*Perfect for independent quality professionals and small testing teams.*
*   **12 Months Full Platform Access:** Unlock the unified analysis model and all visual issue mapping tools.
*   **Self-Serve SaaS:** Manage your own debt via robust API access, custom WCAG filtering, and downloadable `.xlsx` workbooks.
*   **Early Beta Access:** Be the first to test the Phase 2 component intelligence engine before public launch.

#### Tier 2: The DevOps Integrator (1-Year Subscription) — £299
*Built for QA Managers and DevOps leads managing CI/CD pipelines.*
*   **Production API Access:** Integrate the analysis engine seamlessly into existing CI/CD workflows.
*   **Custom Webhooks:** Feed normalized, deduplicated accessibility data directly into your internal BI tools.

#### Tier 3: The Lifetime Founder — £499 *(Limited to 50)*
*For executive sponsors wanting permanent infrastructure integration.*
*   **Uncapped Lifetime Access:** Never pay a subscription fee. Get permanent access to the web dashboard, API integrations, and all future updates.

#### Tier 4: The "Fix-Once" Audit Package — £1,500 *(Limited to 12)*
*Ideal for digital agencies and heavily regulated sectors requiring rigorous validation.*
*   **Comprehensive WCAG 2.2 AA Audit:** A full evaluation of your digital estate run directly by Practical Accessibility Ltd. Because automated coverage remains partial, expert validation packages address subjective criteria like cognitive paths and logical keyboard tracking.
*   **Private BI Dashboard & Workbook:** Receive the fully enriched spreadsheet workbook for rapid remediation planning.
*   **Remediation Consultation:** A strategic post-audit review to walk your technical leads through high-priority component targets and "fix-once" strategies.

#### Tier 5: Enterprise Engineering Partnership — £5,000 *(Limited to 3)*
*For enterprise teams needing bespoke pipeline architecture.*
*   **Specialist Support Block:** Dedicated, high-ticket consulting sprints to build custom ingestion adapters for enterprise CI/CD pipelines.
*   **Custom Adapter Development:** A dedicated ingestion adapter built specifically for your proprietary internal testing tools or crawler logic.

---

### About the Creator

I’m Paul Littlebury, a quality engineer and tester with more than 25 years of experience in the industry. Through my United Kingdom consultancy, Practical Accessibility Ltd, I’ve seen firsthand how massive issue backlogs paralyze engineering teams. I built the Systemic Accessibility Analyzer because I believe that accessibility tooling should help developers and management understand problems at the root-component level, not just bury them in repetitive URL-level defect reports.




git add tools/tool_runners/a11yhawk/package-lock.json
git add tools/tool_runners/alfa/package-lock.json
git add tools/tool_runners/axe-scan/
git add tools/tool_runners/axe_core_runner/package-lock.json
git add tools/tool_runners/colorblind-checker/package-lock.json
git add tools/tool_runners/contrast_checker/package-lock.json
git add tools/tool_runners/html_sniffer_runner/package-lock.json
git add tools/tool_runners/ibm_runner/package-lock.json
git add tools/tool_runners/lighthouse_runner/package-lock.json
git add tools/tool_runners/nu-html-checker/
git add tools/tool_runners/oobee_runner/package-lock.json
git add tools/tool_runners/pa11y_runner/
git add tools/tool_runners/pa11y_runner_axe/package-lock.json
git add tools/tool_runners/pa11y_runner_htmlcs/package-lock.json
git add tools/tool_runners/speca11y/package-lock.json
git add tools/tool_runners/tab-map-runner/package-lock.json
git add tools/tool_runners/uuv_runner/package-lock.json
git add tools/tool_runners/virtual_screenreader_runner/package-lock.json
git add analyzer/services/wcag_rules.py
git add requirements.txt
git add Dockerfile