import asyncio
import json
import sys
from autogen_agentchat.base import TaskResult
from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat, SelectorGroupChat
from app import config
from app.agents import create_agents
from app.config import create_model_client

def members(a):
    return [a.researcher, a.analyst, a.checker, a.writer]

def stop_condition():
    return TextMentionTermination("REPORT_READY" , sources=["report_writer"]) | MaxMessageTermination(8)

def make_team(client, kind: str):
    agents = create_agents(client, reflect=True)
    if kind == "selector":
        return SelectorGroupChat(
            members(agents),
            model_client= client,
            termination_condition=stop_condition(),
            selector_prompt=(
                """
                Roles:
                {roles}
                History:
                {history}
                Pick the next speaker from {participants}
                Research, analyzem checkm then write. Reply with the name only.
                """
            )
        )
    return RoundRobinGroupChat(members(agents), termination_condition=stop_condition())

async def main():
    kind = "selector" if "selector" in sys.argv else "round_robin"
    client = create_model_client()
    try:
        team = make_team(client, kind)
        task = "Research: What is RAG? The report_writer must end with REPORT_READY."
        async for even in team.run_stream(task=task):
            if isinstance(even, TaskResult):
                print("\nStopped becasue. ", even.stop_reason)
            else:
                print(f"\n--- {type(even).__name__} from {even.source} \n {even.to_text()}")

        config.OUTPUT_DIT.mkdir(exist_ok=True)
        path = config.OUTPUT_DIT / f"{kind}_state.json"
        path.write_text(json.dumps(await team.save_state(), default=str), encoding='utf-8')
        restored = make_team(client, kind)
        await restored.load_state(json.loads(path.read_text(encoding="utf-8")))
        print(f"State saved to adn reloaded from {path}")
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(main())
    