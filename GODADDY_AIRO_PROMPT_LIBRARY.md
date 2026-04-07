# GoDaddy Airo Prompt Library - CivicLens AI

Last updated: April 6, 2026

This file contains every prompt sequence prepared for building and polishing the CivicLens AI hackathon website in GoDaddy Airo.

## Recommended Use Order (Tomorrow)

1. Use Prompt 1 to generate the full base experience.
2. Use Prompt 2 to improve first draft quality.
3. Use Prompt 3 to force full functionality (except auth).
4. Use Prompt 4 to remove placeholders and dead controls.
5. Use Prompt 5, 6, and 7 for ultra-premium UI/UX, motion, and final polish.

---

## Prompt 1 - Master Build Prompt (World-Class Base)

~~~text
Build a premium, hackathon-winning website for a civic-tech platform named CivicPulse AI.

Goal:
Create a stunning, futuristic, highly usable product website and web app experience that helps citizens discover government schemes, check eligibility, receive alerts, validate documents, and chat with an AI assistant. The design must feel world-class, cinematic, and product-grade, not a generic template.

Core outcome:
1. Exceptional UI/UX with advanced visual effects and motion.
2. Fully responsive desktop + mobile experience.
3. Real working flows (forms, filtering, search, authentication screens, dashboards, chat UI, alerts, admin views).
4. Clear information architecture and conversion-focused onboarding.

Visual Direction:
- Style: Neo-civic futuristic, glass + depth + soft realism, data-driven interface.
- Color system: Deep navy, electric cyan, emerald, coral accents, warm neutral surfaces.
- Typography: Bold modern geometric headlines + clean readable body text.
- Backgrounds: Layered gradients, subtle noise texture, animated mesh/glow orbs, soft grid overlays.
- Components: Frosted glass cards, luminous borders, dynamic shadows, smooth rounded corners, high visual hierarchy.
- Charts and data visuals: Elegant animated donut/bar/line charts for schemes, spending, and user activity.
- Imagery: Purposeful civic-tech illustrations and UI mock visuals, no generic stock look.

Motion and Effects:
- Smooth page-load reveal choreography with staggered animation.
- Scroll-linked parallax sections and depth transitions.
- Magnetic buttons, hover tilt cards, animated gradients, micro-interactions.
- Loading states with skeleton shimmer and tasteful transitions.
- Cursor-reactive glow effects on key hero sections.
- Keep animations performant and refined (no clutter).

Site Structure:
1. Landing Page
- Hero with strong headline, subheadline, CTA buttons (Explore Schemes, Start Eligibility Check).
- Animated product preview panel.
- Trust section (citizens served, schemes indexed, alerts sent).
- Features section with icon cards and motion.
- Testimonials and impact metrics.
- Final CTA and polished footer.

2. Scheme Explorer
- Advanced filters: category, state, age, income, gender, disability, employment, deadline.
- Search with instant suggestions.
- Scheme cards with eligibility badges, deadlines, benefit summary, apply action.
- Compare schemes panel.

3. AI Chat Assistant
- Conversational UI with left panel prompts and right panel responses.
- Suggested questions, confidence indicator, reasoning summary panel.
- Save conversation and recommended schemes list.

4. Personalized Dashboard
- Welcome panel with profile completion and recommendation score.
- Charts: category distribution, budget utilization, application status timeline.
- Quick actions: validate docs, set alerts, continue application.

5. Alerts Center
- Smart notifications feed with priority levels.
- Subscription controls by location/category/profile fit.
- Deadline reminders and status updates.

6. Document Validator
- Drag-and-drop upload experience.
- Document checklist, status chips, validation results, improvement suggestions.
- Clear success/error states and retry flows.

7. Admin Insights / Data Crawl Monitor
- Admin login view.
- Crawling status widgets, source health indicators, recent logs, error alerts.
- Controls for refresh, source management, and scheduling.

8. Auth Flows
- Beautiful login/register screens with clear form UX.
- Password visibility toggle, validation, inline errors, remember me.
- Optional social sign-in placeholders.

UX Requirements:
- Accessibility: WCAG AA contrast, keyboard-friendly interactions, visible focus states.
- Mobile-first behavior: adaptive layouts, sticky bottom actions on mobile where useful.
- Fast and clear interaction feedback for every user action.
- Empty states, no-results states, and friendly error recovery patterns.
- Keep copy concise, trustworthy, and citizen-friendly.

Technical/Build Requirements:
- Generate a modern, component-based frontend with reusable UI system.
- Include design tokens for colors, spacing, typography, shadows, radius, motion timings.
- Create clean navigation and route structure for all pages above.
- Prepare API-ready integration points for auth, schemes, chat, alerts, and document validation.
- Ensure production-quality performance and SEO basics.
- Avoid generic boilerplate patterns and default-looking layouts.

Brand Voice:
Confident, helpful, transparent, human-centered, trustworthy civic intelligence.

Final instruction:
Deliver an award-level visual experience with polished interactions, premium composition, and clear usability. The site should feel like a top startup product showcased on major design platforms while remaining practical and easy for citizens to use.
~~~

---

## Prompt 2 - First Draft Upgrade Prompt

~~~text
Upgrade this design to a top 1% hackathon-grade product experience.
Increase visual originality, cinematic polish, and interaction depth while preserving usability.
Add stronger art direction, better spacing rhythm, higher typography contrast, richer data visual storytelling, and smoother motion choreography.
Make each page feel intentionally designed, not template-based.
Keep accessibility and mobile performance excellent.
~~~

---

## Prompt 3 - Full Functionality + Advanced UI Prompt

~~~text
Rebuild this website as a world-class, production-grade civic AI web app named CivicLens AI.

Critical constraints:
- No placeholder pages.
- No "Coming Soon" sections.
- Every navigation item must open a complete, working page.
- Login/Signup can be hidden or disabled for now.
- Everything else must be functional end-to-end in the frontend.

Primary objective:
Deliver a hackathon-winning UI/UX with advanced graphics, elite visual effects, and polished interactions that feel like a top global product team designed it.

Visual art direction:
- Premium neo-civic style: cinematic, futuristic, trustworthy.
- Color palette (not generic purple): deep navy base, cyan electric highlights, emerald success, coral alert accent, warm neutral text surfaces.
- Layered backgrounds: animated gradient mesh, subtle grid lines, soft glow orbs, low-opacity noise texture.
- Components: glassmorphism cards, luminous borders, depth shadows, smooth 16-24px radius rhythm, high-contrast typography hierarchy.
- Typography pairing: bold geometric heading + highly readable body font.
- UI density: clean and breathing on desktop, compact and touch-friendly on mobile.

Motion and interaction requirements:
- Staggered section reveals on page load.
- Scroll-linked parallax depth in hero and feature sections.
- Card hover tilt + glow tracking.
- Animated buttons with magnetic hover and press feedback.
- Skeleton loaders, smooth state transitions, graceful empty states.
- Charts animate in with easing.
- Keep motion elegant and performant (no lag, no over-animation).

Information architecture and pages (all required and functional):
1) Landing
- Hero, value proposition, CTA, animated product preview.
- Impact metrics (citizens helped, schemes indexed, alerts delivered).
- Feature cards, testimonials, trust signals, footer.
- CTA routes must work.

2) Scheme Explorer
- Real searchable/filterable scheme list.
- Filters: category, state, age, income, gender, disability, employment status, deadline.
- Sort by relevance, deadline, benefit amount.
- Scheme details modal/page with eligibility, benefits, deadlines, required docs.
- Save/bookmark scheme and compare up to 3 schemes.

3) AI Chat Assistant
- Full chat UI with suggested prompts and quick actions.
- Context-aware replies from scheme data.
- Confidence indicator and reasoning summary panel.
- "Recommended schemes" generated from current conversation context.
- Conversation history in local state/local storage.

4) Personalized Dashboard
- Profile strength/completion meter.
- Recommended schemes section.
- Application pipeline/status widgets.
- Animated charts: category distribution, alerts trend, progress timeline.
- Quick actions linking to validator, alerts, scheme explorer.

5) Alerts Center
- Notifications feed with priority chips (high, medium, low).
- Alert subscriptions by state/category/profile eligibility.
- Deadline reminders and "mark as read".
- Toggle channels UI (in-app/email placeholders are fine visually, but local behavior must work).

6) Document Validator
- Drag-and-drop upload UI.
- Document checklist by scheme.
- Validation results with status chips, missing fields, and fix suggestions.
- Retry, remove, and re-validate flows.
- Use client-side validation simulation if backend is unavailable.

7) Admin Insights / Crawl Monitor
- Admin dashboard UI (no auth gate required now).
- Data source health cards, crawl job status, logs table, error alerts.
- Buttons for refresh, run crawl, pause schedule (frontend-functional with visible state updates).
- Trend mini charts for source performance.

8) About / Platform Info
- Mission, how it works, privacy and trust messaging.
- Team/roadmap style section with premium layout.

Functional behavior requirements:
- Use real routed pages, not static anchors.
- All major buttons and menus must perform an action.
- Use local mock data only where API is unavailable, but keep structure API-ready.
- Persist key user interactions in browser storage (bookmarks, alert prefs, chat history).
- Handle loading, error, empty, and success states across features.
- Ensure mobile responsiveness for every page and component.

Quality bar:
- Must look custom-designed, not template-like.
- Must feel coherent as one product.
- Must pass a demo where every feature except login/signup is clickable and working.
- Must be visually impressive enough for a top hackathon frontend/UI-UX judging panel.

Final enforcement:
Before finishing, run a self-check and remove any remaining placeholder text, dead links, or non-functional controls.
~~~

---

## Prompt 4 - Strict Completion Pass

~~~text
Do a strict completion pass now.

Tasks:
- Find and remove all placeholders, all "Coming Soon" labels, all dead buttons.
- Ensure each nav item leads to a complete page with working interactions.
- Make every primary action produce visible UI feedback.
- Upgrade visual polish: spacing rhythm, typography hierarchy, animation timing consistency, hover/active states.
- Improve mobile behavior for all sections and keep desktop premium.
- Keep login/signup excluded for now.

Return only when the app is demo-ready with fully working frontend features.
~~~

---

## Prompt 5 - Visual System Overhaul (Theme Cohesion)

~~~text
Take the current CivicLens AI project and do a pure design-system overhaul without removing existing functionality.

Non-negotiable:
- Keep all current working features and flows exactly functional.
- Do not remove pages, routes, filters, chat flows, dashboard widgets, alerts, document validator, or admin monitor.
- Do not introduce placeholder sections.
- Login/signup can stay hidden/disabled.

Design objective:
- Make the interface look globally premium, cohesive, and intentional.
- Fix the current "odd" visual feel by enforcing one strong art direction across every page.

Art direction lock:
- Theme: Aurora Grid Noir (futuristic civic intelligence, elegant, cinematic, trustworthy).
- Palette:
  - Base: deep navy and midnight blue surfaces.
  - Primary glow: electric cyan.
  - Secondary accent: emerald.
  - Alert accent: coral/orange (limited use).
  - Text: warm off-white + cool muted secondary text.
- Remove random color usage and enforce strict token-based colors only.
- Use one typography system consistently:
  - Headlines: bold geometric modern font.
  - Body/UI: clean humanist sans.
- Enforce spacing rhythm with an 8px system and consistent section padding.
- Use consistent border radius and shadow depth scale.
- Remove any visually clashing elements, mismatched gradients, or inconsistent component styles.

Background and composition:
- Use layered atmospheric backgrounds:
  - subtle animated gradient mesh
  - low-opacity blueprint grid
  - soft radial glows near focal elements
  - subtle film/noise texture
- Keep backgrounds elegant and quiet behind content.
- Improve alignment, container widths, and vertical rhythm so pages feel premium and balanced.

Component redesign (same functionality):
- Navigation: refined translucent glass bar, clear active states, premium hover transitions.
- Cards: frosted glass + luminous edge + depth shadow, consistent card hierarchy.
- Buttons: stronger contrast, clear primary/secondary variants, polished hover/press states.
- Inputs and filters: cleaner spacing, better labels, elegant focus rings, improved readability.
- Tables/charts: cleaner visual hierarchy and richer data readability.

Outcome:
- The app should look like one coherent, top-tier product designed by a world-class frontend team.
~~~

---

## Prompt 6 - Motion and Visual Effects Master Pass

~~~text
Now apply an advanced motion design pass to the existing UI while preserving performance and usability.

Motion goals:
- Every interaction should feel alive, premium, and intentional.
- No cheap or excessive animation; smooth, cinematic, purposeful motion only.

Required effects:
- Page-load choreography with staggered reveals and depth fades.
- Route transitions with subtle directional continuity.
- Scroll-based parallax in hero/background layers.
- Card hover tilt (small angle), cursor-reactive glow, and soft lift.
- Button microinteractions:
  - magnetic hover pull
  - animated gradient sheen
  - tactile press feedback
- Nav link underline/indicator motion with spring-like easing.
- Chart entrance animations with progressive reveal.
- AI chat:
  - message enter transitions
  - typing indicator animation
  - streaming-like response feel
- Skeleton shimmer loaders and graceful state transitions.
- Toast/feedback animations for save, bookmark, subscribe, validate actions.

Interaction quality:
- Add clear hover, active, focus, loading, success, warning, and error states for all major controls.
- Ensure animations are smooth at 60fps target.
- Add reduced-motion accessibility fallback automatically.
- Keep text readable during all motion states.

Outcome:
- The entire product should feel flagship-level in motion quality, suitable for top hackathon judging.
~~~

---

## Prompt 7 - Hackathon Winning Polish and Consistency QA

~~~text
Do a final elite polish pass focused on visual consistency, demo impact, and perceived quality.

Strict QA checklist:
- Remove all visual inconsistencies in spacing, font sizes, shadows, radii, and glow intensity.
- Ensure every page follows the same design language and motion language.
- Ensure no dead buttons, dead tabs, or non-responsive controls.
- Ensure all primary actions provide visible feedback.
- Improve mobile responsiveness:
  - clean stacking
  - touch-friendly controls
  - no overflow issues
  - preserved premium look on small screens
- Improve desktop wow factor:
  - strong hero composition
  - polished section transitions
  - premium data-visual styling
- Keep feature behavior intact and working across all sections except auth.

Final output standard:
- Must look custom-crafted, not template-based.
- Must feel ready for a live hackathon demo.
- Must clearly impress judges on UI quality, motion sophistication, and UX clarity.
~~~

---

## Fast Copy Plan (If You Are Short on Time)

1. Paste Prompt 3.
2. Paste Prompt 4.
3. Paste Prompt 5.
4. Paste Prompt 6.
5. Paste Prompt 7.

This path is best when your features already work and you only need premium UI/UX, animation, and final polish.
