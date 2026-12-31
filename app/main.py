import asyncio
import logging
from app import config
from app.agents import create_agents
from app.config import create_model_client
from app.workflow import make_plan, run_research

async def main():
    config.OUTPUT_DIT.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=config.OUTPUT_DIT / "run.log",
        level=logging.WARNING,
        format="%(asctime)s %(message)s"
    )
    logging.getLogger("research").setLevel(logging.INFO)
    topic = input("Research topic: ").strip()[:500]
    if not topic:
        raise SystemExit("Topic cannot be Empty")

    client = create_model_client()
    try:
        agents = create_agents(client)
        plan = await make_plan(agents, topic)
        plan.topic = topic
        print("\nPlan:\n" + "\n".join(f"{i}. {q}" for i, q in enumerate(plan.questions, 1)))
        if input("\nApprove this plan? [y/N] ").strip().lower() != "y":   # human approval
            print("Plan not approved.")
            return
        report = await run_research(agents, plan)
        path = config.OUTPUT_DIT / "report.md"
        path.write_text(report, encoding="utf-8")
        print(f"\nSaved {path}")
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(main())