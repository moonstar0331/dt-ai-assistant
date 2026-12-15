"""Connect the planner, knowledge retrieval, and question routes."""


def create_plan(llama, knowledge_index, *, observe=None, schema_ddl=None, schema_knowledge=None):
    from app.agent.knowledge_answer import KnowledgeAnswer
    from app.agent.map_planner import Planner
    from app.retrieval.schema_knowledge import SchemaKnowledge

    return KnowledgeAnswer(Planner(llama).plan, llama, knowledge_index,
                           schema_knowledge=schema_knowledge or SchemaKnowledge.load(ddl_path=schema_ddl),
                           observe=observe).handle
