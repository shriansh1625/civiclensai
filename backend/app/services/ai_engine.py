"""
CivicLens AI — AI Summarization & Q&A Engine (v2 — DB-connected)
Dynamically queries scheme data, detects categories/states from
user questions, and returns structured card + text responses.
"""

import re
import logging
from typing import List, Dict, Optional

logger = logging.getLogger("civiclens.ai_engine")

NOISE_PHRASES = [
    "select language",
    "close accessibility controls",
    "dark contrast",
    "light contrast",
    "invert",
    "resize text",
    "skip to main content",
    "i am still learning",
    "accessibility",
    "screen reader",
]


def _looks_noisy_text(text: str) -> bool:
    t = (text or "").lower()
    if not t:
        return True
    if any(phrase in t for phrase in NOISE_PHRASES):
        return True
    if re.search(r"(know more\s*){3,}", t):
        return True
    if re.search(r"(home\s+about\s+contact|login\s+register\s+menu)", t):
        return True
    return False


def clean_extracted_text(text: str) -> str:
    """Remove website UI/accessibility noise and repeated boilerplate from extracted text."""
    if not text:
        return ""

    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return ""

    # Split into sentence-like chunks for filtering and de-duplication.
    chunks = re.split(r"(?<=[.!?])\s+|\s{2,}", normalized)
    filtered: List[str] = []
    seen = set()

    for chunk in chunks:
        c = chunk.strip()
        if len(c) < 8:
            continue
        c_lower = c.lower()
        if _looks_noisy_text(c_lower):
            continue
        if c_lower in seen:
            continue
        seen.add(c_lower)
        filtered.append(c)

    if not filtered:
        return normalized[:2000]

    return " ".join(filtered)[:4000]


def sanitize_summary_text(summary: str, fallback_text: str = "") -> str:
    """Clean summary text and recover with generated summary if stored summary looks polluted."""
    cleaned_summary = clean_extracted_text(summary or "")
    if cleaned_summary and not _looks_noisy_text(cleaned_summary):
        return cleaned_summary

    if fallback_text:
        return summarize_document(fallback_text)

    return cleaned_summary or "Summary is being refreshed from latest source content."

# ────────────────────────────────────────────────────────────────
# CATEGORY / STATE / INTENT DETECTION
# ────────────────────────────────────────────────────────────────

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "agriculture": ["farm", "farmer", "agriculture", "crop", "kisan", "agri", "soil", "irrigation", "mandi", "fasal", "bima", "drone"],
    "education": ["student", "scholarship", "education", "college", "university", "school", "study", "phd", "fellowship", "pmrf", "inspire", "nsp", "vidyalaxmi"],
    "health": ["health", "hospital", "medicine", "ayushman", "doctor", "treatment", "immunization", "abha", "insurance", "aushadhi"],
    "startup": ["startup", "innovation", "incubator", "seed fund", "atal", "dpiit", "venture", "atal innovation"],
    "business": ["msme", "loan", "mudra", "enterprise", "business", "udyam", "cgtmse", "champions"],
    "welfare": ["welfare", "pension", "housing", "vishwakarma", "artisan", "solar", "surya", "nrega", "mgnrega"],
    "technology": ["digital", "technology", "semiconductor", "broadband", "bharatnet", "internet", "it", "meity"],
    "employment": ["job", "employment", "skill", "apprentice", "internship", "training", "pmkvy"],
    "housing": ["housing", "awas", "home", "house", "pmay", "urban", "gramin", "construction"],
}

STATES = [
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh",
    "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka",
    "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya", "mizoram",
    "nagaland", "odisha", "punjab", "rajasthan", "sikkim", "tamil nadu",
    "telangana", "tripura", "uttar pradesh", "uttarakhand", "west bengal",
    "delhi", "jammu", "kashmir", "ladakh", "north east",
]


def detect_categories(text: str) -> List[str]:
    """Detect which scheme categories a question relates to."""
    t = text.lower()
    cats = []
    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in t for kw in keywords):
            cats.append(cat)
    return cats


def detect_state(text: str) -> Optional[str]:
    """Detect an Indian state mentioned in the query."""
    t = text.lower()
    for s in STATES:
        if s in t:
            return s.title()
    return None


INTENT_PATTERNS = {
    "eligibility": ["eligible", "eligibility", "who can", "qualification", "criteria", "am i eligible"],
    "application": ["how to apply", "application", "registration", "register", "apply", "process"],
    "deadline": ["deadline", "last date", "when", "due date", "expires", "expiry"],
    "budget": ["budget", "allocation", "funds", "crore", "how much", "amount", "financial"],
    "benefits": ["benefits", "what do i get", "advantage", "perks", "how much money"],
    "documents": ["documents", "papers", "required documents", "what documents", "proof"],
    "compare": ["compare", "difference", "vs", "versus", "which is better"],
    "list": ["list", "all schemes", "show me", "what schemes", "available", "tell me about schemes"],
}


def detect_intent(text: str) -> str:
    """Detect question intent / type."""
    t = text.lower()
    for intent, keywords in INTENT_PATTERNS.items():
        if any(kw in t for kw in keywords):
            return intent
    return "general"


# ────────────────────────────────────────────────────────────────
# SUMMARIZATION
# ────────────────────────────────────────────────────────────────

def summarize_document(text: str, max_length: int = 300) -> str:
    """
    Generate a concise summary of a government document/scheme.
    Uses extractive summarization (production: AMD EPYC-hosted LLM).
    """
    if not text or len(text) < 20:
        return "No content available for summarization."

    text = clean_extracted_text(text)
    text = re.sub(r'\s+', ' ', text).strip()
    if not text or len(text) < 20:
        return "No meaningful content available for summarization."

    sentences = re.split(r'(?<=[.!?])\s+', text)
    if not sentences:
        return text[:max_length]

    important_keywords = [
        "scheme", "benefit", "eligible", "apply", "subsidy", "grant",
        "deadline", "objective", "aim", "provide", "support", "assistance",
        "crore", "lakh", "percent", "government", "ministry", "launched",
        "initiative", "programme", "mission", "yojana",
    ]

    scored = []
    for i, sentence in enumerate(sentences):
        if _looks_noisy_text(sentence):
            continue
        score = sum(2 for kw in important_keywords if kw in sentence.lower())
        score += max(0, 5 - i)
        words = len(sentence.split())
        if 8 < words < 40:
            score += 2
        scored.append((score, i, sentence))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_sentences = sorted(scored[:4], key=lambda x: x[1])
    if not top_sentences:
        return text[:max_length]

    summary = " ".join(s[2] for s in top_sentences)
    if len(summary) > max_length:
        summary = summary[:max_length - 3] + "..."
    return summary


def generate_user_relevant_summary(user_profile: dict, document: dict) -> str:
    """Personalized summary highlighting aspects relevant to user."""
    user_type = user_profile.get("user_type", "citizen")
    state = user_profile.get("state", "All India")
    base_summary = sanitize_summary_text(
        document.get("ai_summary", ""),
        fallback_text=document.get("description", ""),
    )

    relevance_notes = []
    audience = document.get("target_audience", "citizen")
    if audience == user_type or audience == "citizen":
        relevance_notes.append(f"Directly relevant to you as a {user_type}.")

    doc_state = document.get("state", "All India")
    if doc_state == "All India" or state in str(doc_state):
        relevance_notes.append(f"Available in {state}.")

    deadline = document.get("deadline", "")
    if deadline and deadline != "Ongoing":
        relevance_notes.append(f"Deadline: {deadline} — apply soon!")

    budget = document.get("budget_allocated", 0)
    if budget and budget > 5000:
        relevance_notes.append(f"Large-scale scheme (₹{budget:,.0f} Cr budget).")

    if relevance_notes:
        return base_summary + "\n\n📌 " + " ".join(relevance_notes)
    return base_summary


# ────────────────────────────────────────────────────────────────
# SCHEME CARD BUILDER
# ────────────────────────────────────────────────────────────────

def build_scheme_card(scheme: dict, relevance_tag: str = "") -> dict:
    """Build a structured scheme card dict for chat responses."""
    return {
        "id": scheme.get("id", 0),
        "title": scheme.get("title", ""),
        "ministry": scheme.get("ministry", ""),
        "category": scheme.get("category", ""),
        "eligibility": (scheme.get("eligibility") or "")[:200],
        "benefits": (scheme.get("benefits") or "")[:200],
        "budget_cr": scheme.get("budget_allocated", 0),
        "deadline": scheme.get("deadline", ""),
        "source_url": scheme.get("source_url", ""),
        "relevance_tag": relevance_tag,
    }


# ────────────────────────────────────────────────────────────────
# CONVERSATIONAL Q&A ENGINE
# ────────────────────────────────────────────────────────────────

class CivicQAEngine:
    """
    Conversational Q&A engine that dynamically searches DB-provided
    scheme data to answer civic intelligence queries.
    """

    def answer_question(
        self,
        question: str,
        context: Optional[str] = None,
        schemes: Optional[List[dict]] = None,
    ) -> Dict:
        q_lower = question.lower().strip()
        intent = detect_intent(q_lower)
        categories = detect_categories(q_lower)
        state = detect_state(q_lower)
        schemes = schemes or []

        # ── Filter schemes by detected category/state ─────────
        relevant = self._smart_search(q_lower, schemes, categories, state)

        # ── Respond by intent ─────────────────────────────────
        if intent == "eligibility" and relevant:
            return self._eligibility_response(q_lower, relevant)
        if intent == "application" and relevant:
            return self._application_response(q_lower, relevant)
        if intent == "deadline":
            return self._deadline_response(q_lower, relevant, schemes)
        if intent == "budget":
            return self._budget_response(q_lower, relevant, schemes)
        if intent == "benefits" and relevant:
            return self._benefits_response(q_lower, relevant)
        if intent == "documents" and relevant:
            return self._documents_response(q_lower, relevant)
        if intent == "compare" and len(relevant) >= 2:
            return self._compare_response(relevant[:2])
        if intent == "list" or (categories and not relevant):
            # Show schemes for the detected category
            cat_schemes = [s for s in schemes if s.get("category") in categories] if categories else schemes[:8]
            return self._list_response(cat_schemes or schemes[:8], categories)

        # ── General keyword search ────────────────────────────
        if relevant:
            return self._general_response(q_lower, relevant)

        # ── Fallback ──────────────────────────────────────────
        return self._fallback_response(schemes)

    # ── Smart search ──────────────────────────────────────────

    def _smart_search(
        self, query: str, schemes: List[dict],
        categories: List[str], state: Optional[str],
    ) -> List[dict]:
        """Score and rank schemes by relevance to query."""
        words = set(w for w in query.split() if len(w) >= 3)
        scored = []
        for s in schemes:
            score = 0
            title_l = s.get("title", "").lower()
            desc_l = s.get("description", "").lower()
            cat = s.get("category", "")
            summary_l = s.get("ai_summary", "").lower()

            # Direct title match is strongest
            for w in words:
                if w in title_l:
                    score += 8
                if w in summary_l:
                    score += 3
                if w in desc_l:
                    score += 2

            # Category match
            if cat in categories:
                score += 6

            # State match
            s_state = s.get("state", "All India")
            if state and (state.lower() in s_state.lower() or s_state == "All India"):
                score += 3

            if score > 0:
                scored.append((score, s))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored]

    # ── Intent-specific response generators ───────────────────

    def _eligibility_response(self, query: str, relevant: List[dict]) -> Dict:
        top = relevant[:3]
        answer = "I've cross-referenced the eligibility criteria for the most relevant policies. Here is your personalized breakdown:\n\n"
        cards = []
        for i, s in enumerate(top, 1):
            answer += f"### {i}. {s['title']}\n"
            answer += f"**Eligibility Blueprint:**\n"
            criteria = s.get('eligibility', 'Check official portal').split('.')
            for c in criteria[:3]:
                if c.strip():
                    answer += f"- {c.strip()}\n"
            answer += "\n"
            cards.append(build_scheme_card(s, "Eligibility Match"))
            
        answer += "*Disclaimer: Always verify final criteria on the official portal.*"
        
        return {
            "answer": answer,
            "sources": [s.get("source_url", "") for s in top],
            "confidence": 0.95,
            "scheme_cards": cards,
            "suggested_actions": ["How do I apply?", "Check required documents", "Show budget allocated"],
        }

    def _application_response(self, query: str, relevant: List[dict]) -> Dict:
        top = relevant[0]
        answer = f"I've compiled the official application process for **{top['title']}** into a sequential guide:\n\n"
        answer += f"### Application Workflow\n"
        answer += f"1. **Portal Navigation**: Access the primary portal via [this link]({top.get('source_url', 'myscheme.gov.in')}).\n"
        answer += f"2. **Eligibility Verification**: Ensure you fulfill: *{str(top.get('eligibility', 'Basic citizen criteria'))[:150]}...*\n"
        answer += f"3. **Document Procurement**: Keep these ready: **{top.get('documents_required', 'Aadhaar, Bank Account')}**.\n"
        answer += f"4. **Form Submission**: Complete the e-form and securely upload self-attested documents.\n"
        answer += f"5. **Tracking**: Retain your unique Application Registration Number (ARN) for status tracking.\n\n"
        
        answer += "💡 *Expert Tip: Use your local Common Service Centre (CSC) if you encounter digital accessibility barriers.*"
        
        return {
            "answer": answer,
            "sources": [top.get("source_url", "")],
            "confidence": 0.93,
            "scheme_cards": [build_scheme_card(top, "Application Guide")],
            "suggested_actions": ["Am I fully eligible?", "What are the core benefits?", "Show latest deadlines"],
        }

    def _deadline_response(self, query: str, relevant: List[dict], all_schemes: List[dict]) -> Dict:
        # Gather schemes with non-ongoing deadlines
        deadline_schemes = [s for s in (relevant or all_schemes) if s.get("deadline") and s["deadline"] != "Ongoing"]
        ongoing = [s for s in (relevant or all_schemes) if s.get("deadline") == "Ongoing"]

        answer = "I've scanned the timeline parameters for your request. Here are the critical application windows:\n\n"
        cards = []
        if deadline_schemes:
            answer += "### ⏰ Time-Critical Deadlines\n\n"
            for s in deadline_schemes[:4]:
                answer += f"- **{s['title']}**\n  **Last Date:** `{s['deadline']}`\n"
                cards.append(build_scheme_card(s, "⏰ Expiring Soon"))
            answer += "\n"
        if ongoing[:3]:
            answer += "### ✅ Always Open (Rolling Applications)\n\n"
            for s in ongoing[:3]:
                answer += f"- **{s['title']}** (Apply anytime)\n"
        if not deadline_schemes and not ongoing:
            answer = "I couldn't identify specific expiration dates for your query. Ensure you refer to the official MyScheme portal for the absolute latest directives."
        return {
            "answer": answer,
            "sources": [s.get("source_url", "") for s in deadline_schemes[:3]],
            "confidence": 0.91,
            "scheme_cards": cards,
            "suggested_actions": ["Show comprehensive scheme list", "Am I eligible for these?", "How do I apply?"],
        }

    def _budget_response(self, query: str, relevant: List[dict], all_schemes: List[dict]) -> Dict:
        target = relevant or all_schemes
        target = [s for s in target if s.get("budget_allocated", 0) > 0]
        target.sort(key=lambda s: s.get("budget_allocated", 0), reverse=True)
        top = target[:4]

        total = sum(s.get("budget_allocated", 0) for s in target)
        answer = f"I've aggregated the financial data. Across the **{len(target)}** matching schemes, the total allocated budget is **₹{total:,.0f} Crore**.\n\n"
        answer += "### Highest Funded Initiatives\n\n"
        cards = []
        for i, s in enumerate(top, 1):
            b = s.get("budget_allocated", 0)
            answer += f"**{i}. {s['title']}**\n"
            answer += f"- **Allocated Budget**: ₹{b:,.0f} Crore\n"
            answer += f"- **Primary Objective**: {s.get('ai_summary', '')[:80]}...\n\n"
            cards.append(build_scheme_card(s, f"₹{b:,.0f} Cr"))
        return {
            "answer": answer,
            "sources": ["https://www.indiabudget.gov.in/"],
            "confidence": 0.98,
            "scheme_cards": cards,
            "suggested_actions": ["Show top schemes by benefits", "Analyze eligibility for these", "Filter by state"],
        }

    def _benefits_response(self, query: str, relevant: List[dict]) -> Dict:
        top = relevant[:3]
        answer = "I've extracted the direct citizen benefits for these initiatives:\n\n"
        cards = []
        for i, s in enumerate(top, 1):
            answer += f"### {i}. {s['title']}\n"
            answer += f"- **Core Advantages**: {s.get('benefits', 'Review on portal')}\n\n"
            cards.append(build_scheme_card(s, "Benefits Extracted"))
        return {
            "answer": answer,
            "sources": [s.get("source_url", "") for s in top],
            "confidence": 0.94,
            "scheme_cards": cards,
            "suggested_actions": ["Am I eligible for any?", "What is the application procedure?", "Required paperwork"],
        }

    def _documents_response(self, query: str, relevant: List[dict]) -> Dict:
        top = relevant[:3]
        answer = "Based on official guidelines, here is your documentation checklist:\n\n"
        cards = []
        for i, s in enumerate(top, 1):
            answer += f"### {i}. {s['title']}\n"
            docs = s.get('documents_required', 'Aadhaar, Bank Account, Passport Photo').split(',')
            for d in docs[:4]:
                if d.strip():
                    answer += f"- **{d.strip()}**\n"
            answer += "\n"
            cards.append(build_scheme_card(s, "Document List"))
        answer += "💡 *Tip: Ensure all documents are self-attested and digitized in PDF format under 2MB before applying online.*\n"
        return {
            "answer": answer,
            "sources": [s.get("source_url", "") for s in top],
            "confidence": 0.96,
            "scheme_cards": cards,
            "suggested_actions": ["Guide me through the application", "Validate my eligibility", "Show financial benefits"],
        }

    def _compare_response(self, two: List[dict]) -> Dict:
        a, b = two[0], two[1]
        answer = f"I have run a comparative analysis on **{a['title']}** versus **{b['title']}**:\n\n"
        
        answer += f"### ⚖️ Comparison Breakdown\n\n"
        answer += f"- **Ministry**: {a.get('ministry','-')}  *(vs)*  {b.get('ministry','-')}\n"
        answer += f"- **Target Audience**: {a.get('target_audience','Citizens')}  *(vs)*  {b.get('target_audience','Citizens')}\n"
        answer += f"- **Budget**: ₹{a.get('budget_allocated',0):,.0f} Cr  *(vs)*  ₹{b.get('budget_allocated',0):,.0f} Cr\n"
        answer += f"- **Deadline**: {a.get('deadline','-')}  *(vs)*  {b.get('deadline','-')}\n\n"
        
        answer += "### Key Differences\n"
        answer += f"**{a['title']}** focuses more on {str(a.get('ai_summary', ''))[:80]}..., whereas **{b['title']}** leans towards {str(b.get('ai_summary', ''))[:80]}...\n"
        
        return {
            "answer": answer,
            "sources": [a.get("source_url", ""), b.get("source_url", "")],
            "confidence": 0.96,
            "scheme_cards": [build_scheme_card(a, "Option A"), build_scheme_card(b, "Option B")],
            "suggested_actions": ["Which has better individual benefits?", "Show eligibility for both", "Compare documents needed"],
        }

    def _list_response(self, schemes: List[dict], categories: List[str]) -> Dict:
        cat_str = " and ".join(categories).title() if categories else "all categories"
        answer = f"I've initiated a deep search across our civic database for **{cat_str}** and identified **{len(schemes)}** matches. Here is a curated selection of the most impactful initiatives:\n\n"
        cards = []
        for i, s in enumerate(schemes[:6], 1):
            budget = s.get("budget_allocated", 0)
            tag = f"₹{budget:,.0f} Cr" if budget else s.get("category", "")
            summary = s.get("ai_summary", s.get("description", ""))[:120].strip()
            answer += f"### {i}. {s['title']}\n"
            answer += f"- **Ministry**: {s.get('ministry', 'Government of India')}\n"
            answer += f"- **Focus**: {summary}...\n"
            if budget:
                answer += f"- **Budget Allocated**: ₹{budget:,.0f} Crore\n"
            answer += "\n"
            cards.append(build_scheme_card(s, tag))
        if len(schemes) > 6:
            answer += f"\n*I found {len(schemes) - 6} additional schemes. Use the **Scheme Explorer** for a comprehensive view.*"
        return {
            "answer": answer,
            "sources": [s.get("source_url", "") for s in schemes[:3]],
            "confidence": 0.94,
            "scheme_cards": cards,
            "suggested_actions": ["Show eligibility criteria", "Sort by highest budget", "Show approaching deadlines"],
        }

    def _general_response(self, query: str, relevant: List[dict]) -> Dict:
        top = relevant[:3]
        answer = "I've analyzed your request and extracted the most relevant comprehensive details from the policy database:\n\n"
        cards = []
        for i, s in enumerate(top, 1):
            answer += f"### {i}. {s.get('title', '')}\n"
            answer += f"**Overview:** {s.get('ai_summary', s.get('description', '')[:200])}\n\n"
            answer += f"- **Target Audience**: {s.get('target_audience', 'Citizens')}\n"
            answer += f"- **Key Benefits**: {s.get('benefits', 'Details on portal')[:100]}...\n\n"
            cards.append(build_scheme_card(s, "Highly Relevant"))
        
        answer += "\n*Would you like to explore the application process or verify document prerequisites for any of these?*"
        
        return {
            "answer": answer,
            "sources": [s.get("source_url", "") for s in top],
            "confidence": 0.89,
            "scheme_cards": cards,
            "suggested_actions": ["How to apply for #1?", "Check eligibility", "What documents are needed?"],
        }

    def _fallback_response(self, schemes: List[dict]) -> Dict:
        total = len(schemes)
        answer = (
            f"I act as your Autonomous Civic Intelligence Agent. I currently monitor **{total} active government schemes** "
            f"spanning agriculture, education, health, startups, MSME, urban housing, and fundamental welfare programs.\n\n"
            "### 🤖 How to interact with me:\n"
            "- **Ask for recommendations**: *\"What schemes are available for farmers in Karnataka?\"*\n"
            "- **Check eligibility**: *\"Am I eligible for startup seed funding?\"*\n"
            "- **Compare modules**: *\"Compare MUDRA vs CGTMSE\"*\n"
            "- **Track deadlines**: *\"Show me schemes with approaching deadlines\"*\n"
            "- **Procedural help**: *\"How do I apply for PM-KISAN?\"*\n\n"
            "*I use natural language processing to deduce your category, intent, and structural prerequisites automatically.*"
        )
        return {
            "answer": answer,
            "sources": [],
            "confidence": 0.85,
            "scheme_cards": [],
            "suggested_actions": ["Show comprehensive scheme list", "Scholarships for students", " एग्रीकल्चर स्कीम्स (Agriculture)", "Startup initial funding"],
        }


# Singleton instance
qa_engine = CivicQAEngine()
