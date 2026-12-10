"""Dialogue manager / orchestrator   (Lessons L1-L3)

Per-turn loop (see docs/architecture.md):
    1. validate input  (guardrails)          -> may short-circuit with an error reply
    2. route intent    (rule-based router)   -> help / reset / show_source / set_policy / advice / question
    3. READ state      (active policy, last topic, pending question)
    4. rewrite follow-up questions using state ("is there a waiting period for that?")
    5. decide scope    (explicit policy | state | infer from retrieval | ask clarification)
    6. retrieve (L6)  -> grounding check -> generate with citations (L7-L8)
    7. validate output, WRITE state, log a trace
The LLM (if any) never decides control flow; it only verbalises retrieved text.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

from . import guardrails as G
from .config import SETTINGS
from .generator import get_generator
from .retriever import Retriever, Hit

POLICY_KEYWORDS = {
    "HEALTH": re.compile(r"\b(health|securecare|mediclaim|medical (insurance|policy|plan))\b", re.I),
    "MOTOR": re.compile(r"\b(motor|car|vehicle|drivesafe|auto(mobile)?)\b", re.I),
    "TRAVEL": re.compile(r"\b(travel|trip|globeguard|abroad|overseas)\b", re.I),
}
FOLLOW_UP_START = re.compile(r"^(and|what about|how about|what if|also|is there|does (it|that|this)|"
                             r"is (it|that|this)|are (they|those)|how long|how much)\b", re.I)
PRONOUN = re.compile(r"\b(it|that|this|those|them|they)\b", re.I)
# Elliptical follow-ups without a pronoun, e.g. "And the limit?" / "What about the waiting period?"
ELLIPTICAL_START = re.compile(r"^(and|also|what about|how about)\b", re.I)
# Words that only ask about an aspect of the current topic (they do not name a new subject)
ASPECT_WORDS = {
    "and", "also", "what", "about", "how", "the", "a", "an", "is", "are", "there", "any", "for", "of",
    "on", "in", "to", "do", "does", "i", "need", "my", "much", "long", "many", "days", "months", "time",
    "limit", "limits", "maximum", "max", "amount", "cap", "sub", "sublimit", "waiting", "period", "wait",
    "cover", "covered", "coverage", "claim", "claims", "documents", "document", "required", "deductible",
    "exclusion", "exclusions", "excluded", "conditions", "condition", "co", "payment", "copay",
}

INTENT_RULES = [
    ("exit", re.compile(r"^(exit|quit|bye|goodbye)\W*$", re.I)),
    ("reset", re.compile(r"^(reset|start over|new conversation|clear)\W*$", re.I)),
    ("help", re.compile(r"^(help|\?|what can you do\??|menu)\W*$", re.I)),
    ("greeting", re.compile(r"^(hi|hello|hey|good (morning|afternoon|evening))\W*$", re.I)),
    ("list_policies", re.compile(r"\b(which|what|list) (policies|plans)\b.*\b(have|available|support|know)", re.I)),
    ("show_source", re.compile(r"\b(show|quote|give)( me)? (the )?(source|exact (text|wording)|full (clause|text))|"
                               r"where does it say", re.I)),
]

HELP_TEXT = (
    "I explain three SAMPLE insurance policies and cite the exact clause:\n"
    "  • HEALTH  – SecureCare Individual Health Plan\n"
    "  • MOTOR   – DriveSafe Private Car Package Policy\n"
    "  • TRAVEL  – GlobeGuard International Travel Policy\n"
    "Ask e.g. 'Is maternity covered in the health policy?', then follow up with "
    "'is there a waiting period for that?'. Say 'show source' to see the full clause, "
    "'reset' to start over."
)


@dataclass
class DialogueState:
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    turn: int = 0
    active_policy: str | None = None      # task state: which policy we are discussing
    last_topic: str | None = None         # clause title of last answer (for coreference)
    last_citations: list[str] = field(default_factory=list)
    pending_question: str | None = None   # question waiting for a clarification answer
    history: list[dict] = field(default_factory=list)  # sliding window of turns

    # --- session persistence (M4 improvement): state survives a restart -------------
    def save(self, directory: Path) -> Path:
        """Write the whole state to <directory>/<session_id>.json after every turn."""
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{self.session_id}.json"
        path.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    @classmethod
    def load(cls, directory: Path, session_id: str) -> "DialogueState":
        """Rebuild a saved state so follow-ups keep working in a new run."""
        path = directory / f"{session_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"No saved session '{session_id}' in {directory}")
        return cls(**json.loads(path.read_text(encoding="utf-8")))


@dataclass
class BotReply:
    text: str
    intent: str
    citations: list[str] = field(default_factory=list)
    trace: dict = field(default_factory=dict)


class InsuranceAssistant:
    def __init__(self, retriever: Retriever | None = None, generator=None, log: bool = True,
                 session_dir: Path | None = None, session_id: str | None = None):
        self.retriever = retriever or Retriever()
        self.generator = generator or get_generator()
        self.session_dir = session_dir          # None = do not persist (tests, web UI)
        if session_dir is not None and session_id:
            self.state = DialogueState.load(session_dir, session_id)   # resume
        else:
            self.state = DialogueState()
        self.log = log
        if log:
            SETTINGS.log_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ API
    def reset(self) -> None:
        self.state = DialogueState()

    def respond(self, user_text: str) -> BotReply:
        t0 = time.perf_counter()
        self.state.turn += 1
        trace = {"turn": self.state.turn, "input": user_text,
                 "state_before": self._state_snapshot()}
        reply = self._handle(user_text, trace)
        trace["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        trace["intent"] = reply.intent
        trace["state_after"] = self._state_snapshot()
        trace["response"] = reply.text
        reply.trace = trace
        self._remember(user_text, reply)
        self._write_log(trace)
        if self.session_dir is not None:
            self.state.save(self.session_dir)
        return reply

    # ------------------------------------------------------------- pipeline
    def _handle(self, user_text: str, trace: dict) -> BotReply:
        # 1. input validation
        chk = G.check_input(user_text)
        trace["input_check"] = {"ok": chk.ok, "reason": chk.reason, "masked": chk.masked}
        if not chk.ok:
            return BotReply(self._input_error(chk.reason), "invalid_input")
        text = chk.text
        pii_note = ("(I removed personal details such as "
                    f"{', '.join(chk.masked)} — they are not needed.)\n") if chk.masked else ""

        # 2. intent routing
        intent = self._route(text)
        if intent == "exit":
            return BotReply("Goodbye! Session ended.", intent)
        if intent == "reset":
            self.reset()
            return BotReply("Conversation reset. Which policy would you like to discuss?", intent)
        if intent in ("help", "greeting", "list_policies"):
            prefix = "Hello! " if intent == "greeting" else ""
            return BotReply(prefix + HELP_TEXT, intent)
        if intent == "show_source":
            return self._show_source()

        # 3. explicit policy mention updates task state
        mentioned = self._detect_policy(text)
        if mentioned:
            trace["policy_switch"] = f"{self.state.active_policy} -> {mentioned}"
            self.state.active_policy = mentioned

        # 3b. bare policy name answering a clarification question
        if self.state.pending_question and mentioned and len(text.split()) <= 4:
            text = self.state.pending_question
            trace["resumed_pending_question"] = text
            self.state.pending_question = None
        elif mentioned and len(text.split()) <= 4 and not G.looks_in_domain(text.replace(
                "policy", "")):
            name = SETTINGS.policy_names[mentioned]
            return BotReply(f"OK — now discussing the {name}. What would you like to know?",
                            "set_policy")

        # advice requests are answered with a scoped refusal
        if G.is_advice_request(text):
            return BotReply(
                "I can't recommend whether to buy, choose or claim — that needs a licensed "
                "advisor. I can explain what a policy's wording says about coverage, "
                "exclusions, waiting periods or claims. Which clause would you like explained?",
                "advice_refusal")

        # 4. follow-up rewriting (coreference with last topic)
        query = self._rewrite_follow_up(text)
        trace["retrieval_query"] = query

        # 5. scope decision
        policy = self.state.active_policy
        if policy is None:
            inferred, hits = self.retriever.infer_policy(query)
            trace["inferred_policy"] = inferred
            trace["candidates"] = [(h.chunk_id, h.score) for h in hits[:5]]
            if inferred is None:
                if hits and hits[0].score >= SETTINGS.min_similarity:
                    self.state.pending_question = query
                    found = sorted({h.policy_id for h in hits
                                    if h.score >= SETTINGS.min_similarity})
                    return BotReply(
                        pii_note + "This topic appears in more than one policy "
                        f"({', '.join(found)}). Which policy do you mean — health, motor or travel?",
                        "clarify")
                return BotReply(pii_note + self._no_evidence(text), "no_evidence")
            policy = self.state.active_policy = inferred

        # 6. retrieval + grounding check
        hits = self.retriever.search(query, policy_id=policy)
        trace["hits"] = [(h.chunk_id, h.score) for h in hits]
        relevant = [h for h in hits if h.score >= SETTINGS.min_similarity]
        if not relevant:
            return BotReply(pii_note + self._no_evidence(text, policy), "no_evidence")

        answer = self.generator.generate(query, relevant, self.state.history)
        trace["backend"] = answer.backend
        trace["generator_notes"] = answer.notes

        # 7. output validation + state write
        self.state.last_citations = answer.citations
        self.state.last_topic = relevant[0].clause_title
        return BotReply(pii_note + G.finalize_output(answer.text), "answer", answer.citations)

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _route(text: str) -> str:
        for name, pat in INTENT_RULES:
            if pat.search(text):
                return name
        return "question"

    @staticmethod
    def _detect_policy(text: str) -> str | None:
        found = [pid for pid, pat in POLICY_KEYWORDS.items() if pat.search(text)]
        return found[0] if len(found) == 1 else None

    def _rewrite_follow_up(self, text: str) -> str:
        topic = self.state.last_topic
        if not topic:
            return text
        is_follow = FOLLOW_UP_START.search(text) or len(text.split()) <= 5
        if is_follow and PRONOUN.search(text):
            return PRONOUN.sub(topic, text, count=1)
        # M4 change: "And the limit?" has no pronoun and no new subject -> attach the last topic.
        # "What about cosmetic surgery?" names a new subject, so it is left unchanged.
        if ELLIPTICAL_START.match(text) and not self._names_new_subject(text):
            return f"{text.rstrip(' ?.')} for {topic}?"
        return text

    @staticmethod
    def _names_new_subject(text: str) -> bool:
        """True if the text contains a content word beyond 'aspect' words (limit, waiting period ...)."""
        words = re.findall(r"[a-z]+", text.lower())
        return any(w not in ASPECT_WORDS for w in words)

    def _show_source(self) -> BotReply:
        if not self.state.last_citations:
            return BotReply("There is no previous answer to show a source for yet. "
                            "Ask a policy question first.", "show_source")
        blocks = []
        for cid in self.state.last_citations:
            h: Hit | None = self.retriever.get_clause(cid)
            if h:
                blocks.append(f"{h.citation} {h.policy_name} › {h.section} › "
                              f"{h.clause_title}\n\"{h.text}\"")
        return BotReply("Full source clause(s):\n\n" + "\n\n".join(blocks),
                        "show_source", list(self.state.last_citations))

    @staticmethod
    def _no_evidence(text: str, policy: str | None = None) -> str:
        if not G.looks_in_domain(text):
            return ("That is outside what I can help with. I only explain the sample health, "
                    "motor and travel insurance policies. Type 'help' for examples.")
        where = f"the {SETTINGS.policy_names[policy]}" if policy else "any of the sample policies"
        return (f"I could not find wording about that in {where}, so I won't guess. "
                "Try rephrasing, or ask about coverage, exclusions, waiting periods or claims.")

    @staticmethod
    def _input_error(reason: str) -> str:
        return {
            "empty": "Please type a question about a sample insurance policy.",
            "too_long": f"Your message is too long (max {SETTINGS.max_input_chars} characters). "
                        "Please ask one focused question.",
            "no_letters": "I couldn't understand that. Please ask a question in words.",
            "prompt_injection": "I can't change my instructions. I can only explain the sample "
                                "insurance policies — what would you like to know?",
        }.get(reason, "Invalid input.")

    def _remember(self, user_text: str, reply: BotReply) -> None:
        self.state.history.append({"user": user_text, "bot": reply.text,
                                   "intent": reply.intent, "citations": reply.citations})
        self.state.history = self.state.history[-SETTINGS.history_turns:]

    def _state_snapshot(self) -> dict:
        s = asdict(self.state)
        s.pop("history")
        s["history_len"] = len(self.state.history)
        return s

    def _write_log(self, trace: dict) -> None:
        if not self.log:
            return
        trace = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "session": self.state.session_id, **trace}
        path = SETTINGS.log_dir / f"session_{self.state.session_id}.jsonl"
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(trace, ensure_ascii=False) + "\n")
