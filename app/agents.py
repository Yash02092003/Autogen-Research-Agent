from dataclasses import dataclass
from autogen_agentchat.agents import AssistantAgent
from app.schemas import Evidence, Findings, ResearchPlan, SupportCheck
from app.tools import search_local_documents

def make_search_tool(found: dict[str, Evidence]):
    def search_knowledge(query: str) -> str:
        hits = search_local_documents(query)
        found.update({h.source_id : h for h in hits})
        return "\n".join(f"[{h.source_id}] {h.excerpt}" for h in hits) or "None"
    return search_knowledge

@dataclass
class Agents:
    planner: AssistantAgent
    researcher: AssistantAgent
    analyst: AssistantAgent
    checker: AssistantAgent
    writer: AssistantAgent
    found: dict

def create_agents(client, reflect: bool = False) -> Agents:
    found: dict[str, Evidence] = {}
    def agent(name, role, **extra):
        return AssistantAgent(name=name, model_client=client, system_message=role, description=role.split(".")[0], **extra)

    return Agents(
        planner=agent("panner",
                      "Turn the topic into 3 to 6 short, specific, non-overlapping research questions. "
                      "Do not answer them. ",
                      output_content_type = ResearchPlan),
        researcher= agent("researcher" ,
                          "Gather evidence. Always call search_knowledge with keywords from the questions. "
                          "Never invent source. ",
                          tools = [make_search_tool(found)],
                          reflect_on_tool_use=reflect),
        analyst = agent("analyst",
                        "Synthesize only the supplied evidence. Write at most 3 short claims that answer the"
                        "question, each with evidence lables (such as E1) that support it. List what the "
                        "evidence does not answer under gaps. ",
                        **({} if reflect else {"output_content_type" : Findings})),
        checker = agent("fact_checker",
                        "Audit one claim against the evidence. It is supported only if the evidence states it or "
                        "clearly implies it. Do not use outside knowledge. ",
                        **({} if reflect else {"output_content_type" : SupportCheck})),
        writer = agent("report_writer",
                       "Write a short plain text overview using only approved findings. Add no new facts "
                       "and no headings. ", 
                       model_client_stream = True),
        found = found
    )