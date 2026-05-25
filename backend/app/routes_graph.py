"""Graph exploration API routes — node listing, neighbor expansion."""

from fastapi import APIRouter, HTTPException, Query
from neo4j import Driver

router = APIRouter(prefix="/api/graph", tags=["graph"])
_driver: Driver | None = None


def init_graph(driver: Driver):
    global _driver
    _driver = driver


@router.get("/nodes")
def get_nodes(
    label: str = Query(..., description="Node label e.g. Merchant, Category"),
    limit: int = Query(50, ge=1, le=500),
):
    """Get nodes for visualization, filtered by label."""
    with _driver.session() as session:
        result = session.run(
            f"MATCH (n:`{label}`) RETURN elementId(n) AS id, labels(n) AS labels, "
            f"properties(n) AS properties LIMIT $limit",
            {"limit": limit},
        )
        nodes = []
        for r in result:
            node = {
                "id": r["id"],
                "labels": r["labels"],
                "properties": dict(r["properties"]),
            }
            nodes.append(node)
        return {"nodes": nodes, "count": len(nodes)}


@router.get("/neighbors/{node_id}")
def get_neighbors(
    node_id: str,
    depth: int = Query(1, ge=1, le=3),
):
    """Expand a node's relationships up to given depth.

    Uses APOC path expansion when available, falls back to
    variable-length pattern matching.
    """
    with _driver.session() as session:
        # Try APOC first for richer expansion
        try:
            result = session.run(
                """CALL apoc.path.subgraphAll($nodeId, {maxLevel: $depth})
                YIELD nodes, relationships
                UNWIND nodes AS n
                WITH collect(DISTINCT {
                    id: elementId(n),
                    labels: labels(n),
                    properties: properties(n)
                }) AS nodeList,
                relationships
                UNWIND relationships AS r
                RETURN nodeList AS nodes,
                collect(DISTINCT {
                    id: elementId(r),
                    type: type(r),
                    startNode: elementId(startNode(r)),
                    endNode: elementId(endNode(r)),
                    properties: properties(r)
                }) AS relationships""",
                {"nodeId": node_id, "depth": depth},
            ).single()
            if result:
                return {
                    "nodes": result["nodes"],
                    "relationships": result["relationships"],
                }
        except Exception:
            pass  # APOC not available, fall back

        # Fallback: simple variable-length match
        result = session.run(
            """MATCH (start) WHERE elementId(start) = $nodeId
            OPTIONAL MATCH path = (start)-[*1..""" + str(depth) + """]->(end)
            WITH start, collect(DISTINCT {
                id: elementId(end),
                labels: labels(end),
                properties: properties(end)
            }) AS neighbors
            RETURN {
                id: elementId(start),
                labels: labels(start),
                properties: properties(start)
            } AS source, neighbors""",
            {"nodeId": node_id},
        ).single()
        if not result:
            raise HTTPException(status_code=404, detail="Node not found")
        return {
            "source": result["source"],
            "neighbors": [n for n in result["neighbors"] if n["id"] is not None],
        }
