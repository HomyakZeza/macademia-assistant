import json
from typing import Any
from .agent.loop import AgentLoop
from .agent.runner import mcp_stdio_session
from .history import HistoryStore
from .llm.client import DeepSeekClient
from .sandbox.executor import SandboxExecutor


class DialogService:
    def __init__(
            self,
            history_store: HistoryStore,
            llm: DeepSeekClient,
            sandbox: SandboxExecutor,
            verbose: bool = False,
    ):
        self.history_store = history_store
        self.llm = llm
        self.sandbox = sandbox
        self.verbose = verbose

    async def ask(
            self,
            conversation_key: str,
            requester_people_id: str,
            user_query: str,
    ) -> str:
        async with mcp_stdio_session() as mcp_session:
            agent = AgentLoop(
                llm=self.llm,
                sandbox=self.sandbox,
                mcp_session=mcp_session,
                requester_people_id=requester_people_id,
                verbose=self.verbose,
            )

            messages = await self.history_store.load(conversation_key)

            messages.append({"role": "user", "content": user_query})

            final_response = await agent.run_with_history(messages)

            await self.history_store.save(conversation_key, messages)

            return final_response