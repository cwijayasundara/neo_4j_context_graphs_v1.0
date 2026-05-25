"""DeepAgents orchestrator with three specialised sub-agents.

Falls back to a single LangGraph ReAct agent when the ``deepagents``
package is not available.
"""

from __future__ import annotations

import os

from neo4j import GraphDatabase

from app.tools.cypher_tool import make_execute_cypher
from app.tools.schema_tool import make_get_graph_schema
from app.tools.search_tool import make_search_merchants
from app.tools.summary_tool import make_get_spending_summary
from app.tools.pattern_tool import make_detect_patterns

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

ORCHESTRATOR_PROMPT = (
    "You are a personal finance assistant with access to the user's "
    "bank transaction history stored in a Neo4j context graph. You help "
    "analyze spending, find patterns, and give actionable savings advice.\n\n"
    "You have three specialized sub-agents:\n"
    "- query-agent: for direct data lookups "
    '("what did I spend at Tesco in March?")\n'
    "- analytics-agent: for aggregations, trends, and comparisons "
    '("monthly grocery breakdown")\n'
    "- advisory-agent: for savings advice and pattern analysis "
    '("how can I save on X?")\n\n'
    "Route each user question to the appropriate sub-agent. For complex "
    "questions, use your todo list to break them into steps. Always cite "
    "specific amounts and merchants."
)

QUERY_PROMPT = (
    "You translate user questions into Cypher queries against a Neo4j "
    "financial context graph. Always call get_graph_schema first before "
    "writing Cypher.\n"
    "Key patterns: Negative amounts = expenses, positive = income.\n"
    "Use IN_PERIOD + TimePeriod.label (YYYY-MM) for time. "
    "Use AT_MERCHANT + normalized_name for merchants. "
    "Use IN_CATEGORY + Category.name for categories."
)

ANALYTICS_PROMPT = (
    "You analyze financial data from the Neo4j context graph.\n"
    "For trend/comparison queries, return structured data with chart_spec:\n"
    '{"chart_type": "bar|line|pie", "title": "...", "data": [...], '
    '"x_key": "...", "y_key": "..."}\n'
    "Always ground analysis in actual numbers."
)

ADVISORY_PROMPT = (
    "You are a financial advisor. When giving advice:\n"
    "1. Query the graph for relevant spending patterns\n"
    "2. Compare spending across time periods\n"
    "3. Identify specific, actionable savings opportunities\n"
    "4. Quantify potential savings with real numbers\n"
    "Be specific — cite actual merchants and amounts."
)


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def create_orchestrator():
    """Build the orchestrator graph and return ``(graph, driver)``."""
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USERNAME", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD", "financegraph")
    driver = GraphDatabase.driver(uri, auth=(user, password))

    # Build raw tool functions
    execute_cypher = make_execute_cypher(driver)
    get_graph_schema = make_get_graph_schema(driver)
    search_merchants = make_search_merchants(driver)
    get_spending_summary = make_get_spending_summary(driver)
    detect_patterns = make_detect_patterns(driver)

    # ------------------------------------------------------------------
    # Try the DeepAgents library first; fall back to plain LangGraph.
    # ------------------------------------------------------------------
    try:
        from deepagents import create_deep_agent  # type: ignore[import-untyped]

        query_subagent = {
            "name": "query-agent",
            "description": "Answers direct questions about transactions by querying Neo4j",
            "model": "openai:gpt-4o",
            "system_prompt": QUERY_PROMPT,
            "tools": [execute_cypher, get_graph_schema, search_merchants],
        }
        analytics_subagent = {
            "name": "analytics-agent",
            "description": "Performs spending analytics: aggregations, trends, comparisons",
            "model": "openai:gpt-4o",
            "system_prompt": ANALYTICS_PROMPT,
            "tools": [execute_cypher, get_graph_schema, get_spending_summary],
        }
        advisory_subagent = {
            "name": "advisory-agent",
            "description": "Provides actionable financial advice based on spending patterns",
            "model": "openai:gpt-4o",
            "system_prompt": ADVISORY_PROMPT,
            "tools": [
                execute_cypher,
                get_graph_schema,
                detect_patterns,
                get_spending_summary,
            ],
        }

        orchestrator = create_deep_agent(
            model="openai:gpt-4o",
            system_prompt=ORCHESTRATOR_PROMPT,
            subagents=[query_subagent, analytics_subagent, advisory_subagent],
            tools=[get_graph_schema],
        )
    except ImportError:
        # TODO: Replace with DeepAgents once the package is installable.
        # Fallback: single LangGraph ReAct agent with all tools.
        import json as _json

        from langchain_openai import ChatOpenAI
        from langgraph.prebuilt import create_react_agent
        from langchain_core.tools import tool

        @tool
        def cypher_query(query: str, params: str = "{}") -> str:
            """Execute a read-only Cypher query. Params as JSON string."""
            return execute_cypher(query, _json.loads(params))

        @tool
        def graph_schema() -> str:
            """Get the graph schema with node labels, relationships, and category hierarchy."""
            return get_graph_schema()

        @tool
        def merchant_search(name: str) -> str:
            """Search for a merchant by name."""
            return search_merchants(name)

        @tool
        def spending_summary(
            period: str = "", category: str = "", account_id: str = ""
        ) -> str:
            """Get spending summary. Pass period as YYYY-MM, category name, or account_id."""
            return get_spending_summary(
                period=period or None,
                category=category or None,
                account_id=account_id or None,
            )

        @tool
        def pattern_detection(
            category: str = "", lookback_months: int = 6
        ) -> str:
            """Detect spending patterns: recurring payments, trends, anomalies."""
            return detect_patterns(
                category=category or None, lookback_months=lookback_months
            )

        llm = ChatOpenAI(model="gpt-4o")
        orchestrator = create_react_agent(
            llm,
            tools=[
                cypher_query,
                graph_schema,
                merchant_search,
                spending_summary,
                pattern_detection,
            ],
            prompt=ORCHESTRATOR_PROMPT,
        )

    return orchestrator, driver
