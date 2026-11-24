import type { FieldDef } from './nodeConfigCore';

export const NODE_REQUIRED_FIELD_META: Record<string, Array<Pick<FieldDef, 'key' | 'label'>>> = {
  subgraph_node: [{ key: 'target_subgraph', label: 'Nom du subgraph' }],
  sub_agent: [{ key: 'target_subgraph', label: 'Artefact agent' }],
  file_loader_node: [{ key: 'file_path', label: 'Chemin du fichier' }],
  tool_web_search: [{ key: 'tavily_api_key', label: 'Tavily API Key (env var)' }],
  tool_brave_search: [{ key: 'brave_api_key', label: 'Brave API Key (env var)' }],
  tool_tavily_extract: [{ key: 'tavily_api_key', label: 'Tavily API Key (env var)' }],
  tool_rest_api: [{ key: 'url', label: 'URL' }],
  tool_api_call: [{ key: 'url', label: 'URL Endpoint' }],
  tool_sql_query: [{ key: 'db_path', label: 'SQLite path / URI' }],
  tool_sql_list_tables: [{ key: 'db_path', label: 'SQLite path / URI' }],
  tool_sql_get_schema: [{ key: 'db_path', label: 'SQLite path / URI' }],
  tool_sql_query_check: [{ key: 'db_path', label: 'SQLite path / URI' }]
};

