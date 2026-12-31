import logging 
import time
import uuid
from autogen_agentchat.base import TaskResult
from autogen_agentchat.messages import ModelClientStreamingChunkEvent
from autogen_core import CancellationToken
from app import config
from app.schemas import Claim, Evidence, Findings, ResearchPlan, ReviewVerdict, SupportCheck
from app.tools import search_local_documents, words

log = logging.getLogger("research")

async def ask(agent, task: str, schema = None, attempts: int = 3):
    for attempt in range(1, attempts + 1):
        await agent.on_reset(CancellationToken())
        start = time.perf_counter()
        try:
            result = await agent.run(task=task)
            content = result.messages[-1].content
            if schema and not isinstance(content, schema):
                raise ValueError("wrong output type. ")
            for m in result.messages:
                log.info("agent=%s events=%s attempt=%d secs=%.1f", agent.name, type(m).__name__, attempt, time.perf_counter() - start)
            return content
        except ValueError as valErr:
            log.warning("agent=%s attempt=%d error=%s", agent.name, attempt, type(valErr).__name__)
    return RuntimeError(f"{agent.name} gave not valid output after {attempts} attempts")

async def make_plan(agents, topic: str) -> ResearchPlan:
    return await ask(agents.planner, f"topic: {topic}" , ResearchPlan)

async def research(agents, query: str) -> list[Evidence]:
    agents.found.clear()
    await ask(agents.researcher, f"Find Evidence for: {query}. ")
    hits = {h.source_id : h for h in search_local_documents(query)}
    for source_id, hit in agents.found.items():
        if words(query) & words(hit.excerpt):
            hits.setdefault(source_id, hit)
    return list(hits.values())[:5]

async def analyze(agents, question: str, evidence: list[Evidence]) -> Findings:
    labels = {str(i) : e.source_id for i, e in enumerate(evidence, 1)}
    listing = "\n".join(f"E{i} : {e.excerpt}" for i, e in enumerate(evidence, 1))
    findings = await ask(agents.analyst , f"QUESTION: {question}\n EVIDENCE: \n {listing}", Findings)
    for claim in findings.claims:
        numbers = ["".join(c for c in label if c.isdigit()) for label in claim.source_ids]
        claim.source_ids = list(dict.fromkeys(labels[n] for n in numbers if n in labels))
    return findings

async def review(agents, claims: list[Claim], evidence: list[Evidence]):
    text = {e.source_id : e.excerpt for e in evidence}
    approved, rejected = [], []
    for claim in claims:
        ok = False
        if claim.source_ids:
            cited = "\n".join(text[s] for s in claim.source_ids)
            check = await ask(agents.checker, f"EVIDENCE: \n {cited} \n CLAIM: {claim.text}", SupportCheck)
            ok = check.supported
        (approved if ok else rejected).append(claim)
    passed = bool(claims) and not rejected
    verdict = ReviewVerdict(
        verdict= "APPROVED" if passed else "NEEDS_MORE_EVIDENCE",
        unsupported_claims=[c.text for c in rejected],
        follow_up_questions=[c.text for c in rejected],
        rationale=f"{len(approved)} of {len(claims)} claims supported"
    )
    return verdict, approved

async def investigate(agents, question: str, max_revisions: int):
    query, approved, gaps, evidence_used, dropped = question, {} , [] , {} , 0
    for attempt in range(max_revisions + 1):
        evidence = await research(agents, query)
        if not evidence:
            return [], ["No local evidence found."], {}, 0
        evidence_used.update({e.source_id : e for e in evidence})
        findings = await analyze(agents, question, evidence)
        verdict, good = await review(agents, findings.claims, evidence)
        log.info("retry = %d verdict = %s %s", attempt, verdict.verdict, verdict.rationale)
        approved.update({c.text: c for c in good})
        gaps, dropped = findings.gaps, len(verdict.unsupported_claims)
        if verdict.verdict == "APPROVED":
            break
        query = " ".join([question, *verdict.follow_up_questions])
    log.info("termination=%s", "approved" if verdict.verdict == "APPROVED" else "retry_limit")
    return list(approved.values()), gaps, evidence_used, dropped

async def write_overview(agents, topic: str, claims: list[Claim]) -> str:
    await agents.writer.on_reset(CancellationToken())
    findings = "\n".join(f"- {c.text}" for c in claims)
    final = ""
    async for event in agents.writer.run_stream(task=f"TOPIC: {topic}\n APPROVED FINDINGS: \n {findings}"):
        if isinstance(event, ModelClientStreamingChunkEvent):
            print(event.content, end="", flush=True)
        elif isinstance(event, TaskResult):
            final = str(event.messages[-1].content)

    print()
    return final.strip()

async def run_research(agents, plan: ResearchPlan, max_revisions: int = config.MAX_REVISIONS) -> str:
    log.info("run=%s start", uuid.uuid4().hex[:8])
    sections, unanswered, all_claims, sources = [], [], [], []
    for question in plan.questions:
        print(f"\n >> {question}")
        claims, gaps, evidence, dropped = await investigate(agents, question, max_revisions)
        unanswered += [f"{question} : {g}" for g in gaps if g.strip()]
        if dropped:
            unanswered.append(f"{question} : {dropped} claim(s) removed by fact check. ")
        if not claims:
            unanswered.append(f"{question} :  no approved answer. ")
            continue
        all_claims += claims
        sections.append(f"### {question} \n" + "\n".join(
            f"-{c.text} [{", ".join(c.source_ids)}]" for c in claims
        ))
        for claim in claims:
            sources.update({s : evidence[s] for s in claim.source_ids})

    overview = (await write_overview(agents, plan.topic, all_claims) if all_claims
                else "The local knowledge base does not contain enough evidence on this topic.")

    # Python assembles the report, so citations cannot be lost or invented by the writer.
    bullets = lambda items: "\n".join(f"- {i}" for i in items) or "- None recorded."
    return "\n\n".join([
        f"# Research report: {plan.topic}",
        "## Overview", overview,
        "## Detailed findings", "\n\n".join(sections) or "No approved findings.",
        "## Limitations", bullets([
            "Based only on local files, found by keyword search.",
            "Claims were checked by a small local model; verify them before relying on them.",
            "The overview is model-written and is not separately fact-checked."]),
        "## Unanswered questions", bullets(unanswered),
        "## References", bullets(f"{s} (data/knowledge/{sources[s].file_name})" for s in sorted(sources)),
    ]) + "\n"