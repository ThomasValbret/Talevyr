import { SELECTABLE_PROVIDER_OPTIONS } from './providerContracts';
import type { FieldDef } from './nodeConfigCore';

export type NodeFieldSchema = {
  fields: FieldDef[];
  advancedFields?: FieldDef[];
};

export const NODE_FIELD_SCHEMAS: Record<string, NodeFieldSchema> = {
  user_input_node: {
    fields: [
      { key: 'prompt', label: 'Prompt affiché', type: 'text', placeholder: 'Saisissez une valeur :', defaultValue: 'Saisissez une valeur :' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'user_response', defaultValue: 'user_response' },
    ]
  },

  debug_print: {
    fields: [
      { key: 'input_key', label: 'Clé à inspecter', type: 'text', placeholder: 'messages', defaultValue: 'messages' },
    ]
  },

  static_text: {
    fields: [
      { key: 'text', label: 'Texte statique', type: 'textarea', placeholder: 'Contenu statique à injecter dans le state...' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'static_doc', defaultValue: 'static_doc' },
    ]
  },

  python_executor_node: {
    fields: [
      { key: 'code', label: 'Code Python', type: 'textarea', defaultValue: 'result = {"custom_vars": {"my_key": "val"}}' },
    ]
  },

  data_container: {
    fields: [
      { key: 'variables', label: 'Variables (Clé / Valeur)', type: 'key_value_list', defaultValue: [] },
    ]
  },

  runtime_context_read: {
    fields: [
      { key: 'context_key', label: 'Clé de contexte', type: 'text', placeholder: 'user_id (vide = tout le contexte)', defaultValue: '' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'runtime_context', defaultValue: 'runtime_context' },
      { key: 'default_value', label: 'Valeur par défaut', type: 'text', placeholder: 'none', defaultValue: '' },
    ]
  },

  chat_output: {
    fields: [
      { key: 'input_key', label: 'Clé du State (ex: messages)', type: 'text', defaultValue: 'messages' },
    ]
  },

  llm_chat: {
    fields: [
      {
        key: 'provider',
        label: 'Provider',
        type: 'select',
        options: SELECTABLE_PROVIDER_OPTIONS,
        defaultValue: 'openai',
      },
      { key: 'model_name', label: 'Modèle', type: 'text', placeholder: 'gpt-4o', defaultValue: 'gpt-4o' },
      { key: 'api_key_env', label: 'Clé API (variable env)', type: 'text', placeholder: 'OPENAI_API_KEY' },
      { key: 'temperature', label: 'Température', type: 'slider', min: 0, max: 2, step: 0.1, defaultValue: 0.7 },
      { key: 'system_prompt', label: 'System Prompt', type: 'textarea', placeholder: 'Tu es un assistant utile...' },
      { key: 'tools_linked', label: 'Outils liés', type: 'string-list', placeholder: 'nom de l\'outil' },
    ],
    advancedFields: [
      { key: 'max_tokens', label: 'Max Tokens', type: 'number', min: 1, max: 128000, step: 1, defaultValue: 4096 },
      { key: 'top_p', label: 'Top P', type: 'slider', min: 0, max: 1, step: 0.05, defaultValue: 1 },
      { key: 'frequency_penalty', label: 'Frequency Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'presence_penalty', label: 'Presence Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'api_base_url', label: 'API Base URL', type: 'text', placeholder: 'https://api.openai.com/v1' },
      { key: 'stop_sequences', label: 'Stop Sequences', type: 'string-list', placeholder: 'séquence' },
      { key: 'retries', label: 'Auto-Retry (réseau)', type: 'number', min: 0, max: 5, step: 1, defaultValue: 0 },
      { key: 'catch_errors', label: 'Catch Errors → State', type: 'select', options: [{ label: 'Non', value: '' }, { label: 'Oui', value: 'true' }], defaultValue: '' },
      { key: 'structured_schema_json', label: 'Schema JSON (Structured Output)', type: 'textarea', placeholder: '[{"name": "score", "type": "int", "description": "1 to 10"}]' },
      { key: 'structured_output_key', label: 'Structured Output Key', type: 'text', placeholder: 'custom_vars.analysis_data', defaultValue: '' },
      { key: 'execution_group', label: "Groupe d'exécution", type: 'text', placeholder: 'main', defaultValue: 'main' },
    ]
  },

  react_agent: {
    fields: [
      {
        key: 'provider',
        label: 'Provider',
        type: 'select',
        options: SELECTABLE_PROVIDER_OPTIONS,
        defaultValue: 'openai',
      },
      { key: 'model_name', label: 'Modèle', type: 'text', placeholder: 'gpt-4o', defaultValue: 'gpt-4o' },
      { key: 'api_key_env', label: 'Clé API (variable env)', type: 'text', placeholder: 'OPENAI_API_KEY' },
      { key: 'temperature', label: 'Température', type: 'slider', min: 0, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'system_prompt', label: 'Instructions Système', type: 'textarea', placeholder: 'Tu es un agent autonome capable d\'utiliser des outils...' },
      { key: 'tools_linked', label: 'Outils liés', type: 'string-list', placeholder: 'nom de l\'outil' },
    ],
    advancedFields: [
      { key: 'max_tokens', label: 'Max Tokens', type: 'number', min: 1, max: 128000, step: 1, defaultValue: 4096 },
      { key: 'top_p', label: 'Top P', type: 'slider', min: 0, max: 1, step: 0.05, defaultValue: 1 },
      { key: 'frequency_penalty', label: 'Frequency Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'presence_penalty', label: 'Presence Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'api_base_url', label: 'API Base URL', type: 'text', placeholder: 'http://127.0.0.1:1234/v1', defaultValue: '' },
      { key: 'stop_sequences', label: 'Stop Sequences', type: 'string-list', placeholder: 'séquence' },
      { key: 'max_iterations', label: 'Max Itérations', type: 'number', min: 1, max: 50, step: 1, defaultValue: 10 },
      { key: 'retries', label: 'Auto-Retry (réseau)', type: 'number', min: 0, max: 5, step: 1, defaultValue: 0 },
      { key: 'catch_errors', label: 'Catch Errors → State', type: 'select', options: [{ label: 'Non', value: '' }, { label: 'Oui', value: 'true' }], defaultValue: '' },
      { key: 'structured_schema_json', label: 'Schema JSON (Structured Output)', type: 'textarea', placeholder: '[{"name": "score", "type": "int", "description": "1 to 10"}]' },
      { key: 'structured_output_key', label: 'Structured Output Key', type: 'text', placeholder: 'custom_vars.analysis_data', defaultValue: '' },
      { key: 'execution_group', label: "Groupe d'exécution", type: 'text', placeholder: 'main', defaultValue: 'main' },
    ]
  },

  subgraph_node: {
    fields: [
      { key: 'target_subgraph', label: 'Nom du subgraph', type: 'text', placeholder: 'research_subgraph', required: true },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Sous-graphe enfant ou référence de subgraph sauvegardé...' },
    ]
  },

  sub_agent: {
    fields: [
      { key: 'target_subgraph', label: 'Artefact agent', type: 'text', placeholder: 'artifact:agent/research_agent', required: true },
      { key: 'system_prompt', label: 'Notes wrapper', type: 'textarea', placeholder: 'Notes de wrapper / d\'intégration pour cet artefact agent...' },
      { key: 'tools_linked', label: 'Outils liés', type: 'string-list', placeholder: 'nom de l\'outil' },
    ],
    advancedFields: [
      {
        key: 'provider',
        label: 'Provider',
        type: 'select',
        options: [
          { label: 'Hérite du parent', value: '' },
          { label: 'OpenAI', value: 'openai' },
          { label: 'OpenAI-compatible', value: 'openai_compat' },
          { label: 'LM Studio', value: 'lm_studio' },
          { label: 'llama.cpp server', value: 'llama_cpp' },
          { label: 'Anthropic', value: 'anthropic' },
          { label: 'Ollama', value: 'ollama' },
          { label: 'Ollama', value: 'ollama' },
          { label: 'Mistral', value: 'mistralai' },
        ],
        defaultValue: '',
      },
      { key: 'model_name', label: 'Modèle', type: 'text', placeholder: 'gpt-4o' },
      { key: 'api_key_env', label: 'Clé API (variable env)', type: 'text', placeholder: 'OPENAI_API_KEY' },
      { key: 'temperature', label: 'Température', type: 'slider', min: 0, max: 2, step: 0.1, defaultValue: 0.7 },
      { key: 'max_iterations', label: 'Max Itérations', type: 'number', min: 1, max: 50, step: 1, defaultValue: 10 },
      { key: 'retries', label: 'Auto-Retry (réseau)', type: 'number', min: 0, max: 5, step: 1, defaultValue: 0 },
      { key: 'catch_errors', label: 'Catch Errors → State', type: 'select', options: [{ label: 'Non', value: '' }, { label: 'Oui', value: 'true' }], defaultValue: '' },
    ]
  },

  tool_executor: {
    fields: []
  },

  rag_retriever_local: {
    fields: [
      { key: 'db_path', label: 'Vector DB Path', type: 'text', placeholder: './local_chroma_db', defaultValue: './local_chroma_db' },
      { key: 'collection_name', label: 'Vector Collection', type: 'text', placeholder: 'knowledge_base', defaultValue: 'knowledge_base' },
      { key: 'top_k', label: 'Top-K', type: 'number', min: 1, max: 20, step: 1, defaultValue: 4 },
    ],
    advancedFields: [
      { key: 'embedding_model', label: 'Modèle Embedding', type: 'text', placeholder: 'sentence-transformers/all-MiniLM-L6-v2' },
      { key: 'score_threshold', label: 'Score Minimum', type: 'slider', min: 0, max: 1, step: 0.05, defaultValue: 0 },
      { key: 'chunk_overlap', label: 'Chunk Overlap', type: 'number', min: 0, max: 500, step: 10, defaultValue: 50 },
      { key: 'retries', label: 'Auto-Retry', type: 'number', min: 0, max: 5, step: 1, defaultValue: 0 },
      { key: 'catch_errors', label: 'Catch Errors → State', type: 'select', options: [{ label: 'Non', value: '' }, { label: 'Oui', value: 'true' }], defaultValue: '' },
    ]
  },

  logic_router: {
    fields: [
      { key: 'state_key', label: 'State Key', type: 'text', placeholder: 'messages', defaultValue: 'messages' },
      { key: 'json_field', label: 'Champ JSON', type: 'text', placeholder: 'route', defaultValue: 'route' },
      { key: 'routes', label: 'Routes', type: 'dynamic-routes' },
      { key: 'fallback_handle', label: 'Fallback Handle', type: 'text', placeholder: 'fallback', defaultValue: 'fallback' },
    ]
  },

  structured_output_extract: {
    fields: [
      { key: 'source_key', label: 'Clé source', type: 'text', placeholder: 'analysis_struct', defaultValue: 'analysis_struct' },
      { key: 'field_name', label: 'Champ à extraire', type: 'text', placeholder: 'score (vide = payload complet)', defaultValue: '' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'structured_value', defaultValue: 'structured_value' },
      { key: 'default_value', label: 'Valeur par défaut', type: 'text', placeholder: '', defaultValue: '' },
    ]
  },

  structured_output_router: {
    fields: [
      { key: 'source_key', label: 'Clé source', type: 'text', placeholder: 'analysis_struct', defaultValue: 'analysis_struct' },
      { key: 'field_name', label: 'Champ de décision', type: 'text', placeholder: 'status', defaultValue: 'status' },
      { key: 'routes', label: 'Routes', type: 'dynamic-routes', defaultValue: {} },
      { key: 'fallback_handle', label: 'Route fallback', type: 'text', placeholder: 'fallback', defaultValue: 'fallback' },
    ]
  },

  context_trimmer: {
    fields: [
      { key: 'max_messages', label: 'Max Messages', type: 'number', min: 1, max: 100, step: 1, defaultValue: 10 },
    ],
    advancedFields: [
      { key: 'strategy', label: 'Stratégie', type: 'select', options: [{ label: 'Derniers messages', value: 'last' }, { label: 'Résumé', value: 'summary' }], defaultValue: 'last' },
      { key: 'keep_system', label: 'Garder System', type: 'select', options: [{ label: 'Oui', value: 'true' }, { label: 'Non', value: 'false' }], defaultValue: 'true' },
    ]
  },

  parallel_aggregator: {
    fields: [
      { key: 'input_keys', label: 'Clés d\'entrée (state)', type: 'string-list', placeholder: 'ex: research_data' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'final_context', defaultValue: 'final_context' },
    ]
  },

  human_interrupt: {
    fields: [
      { key: 'description', label: 'Raison de l\'interruption', type: 'textarea', placeholder: 'Validation humaine requise avant de continuer...' },
    ]
  },

  command_node: {
    fields: [
      { key: 'target_key', label: 'Clé custom_vars', type: 'text', placeholder: 'route_state', defaultValue: 'route_state' },
      { key: 'new_value', label: 'Nouvelle valeur', type: 'text', placeholder: 'approved', defaultValue: 'approved' },
    ],
    advancedFields: [
      { key: 'command_message', label: 'Message optionnel', type: 'textarea', placeholder: 'Message de trace ou de debug affiché au passage de commande.' },
    ]
  },

  handoff_node: {
    fields: [
      { key: 'handoff_key', label: 'Clé handoff', type: 'text', placeholder: 'active_agent', defaultValue: 'active_agent' },
      { key: 'handoff_value', label: 'Valeur handoff', type: 'text', placeholder: 'research_agent', defaultValue: 'research_agent' },
    ],
    advancedFields: [
      { key: 'handoff_message', label: 'Message optionnel', type: 'textarea', placeholder: 'Passage vers research_agent' },
    ]
  },

  send_fanout: {
    fields: [
      { key: 'items_key', label: 'Clé liste source', type: 'text', placeholder: 'documents', defaultValue: 'documents' },
      { key: 'item_state_key', label: 'Clé item worker', type: 'text', placeholder: 'current_item', defaultValue: 'current_item' },
    ],
    advancedFields: [
      { key: 'passthrough_state_keys', label: 'Clés state à propager', type: 'string-list', placeholder: 'topic,request_id' },
      { key: 'copy_messages', label: 'Copier messages', type: 'select', options: [{ label: 'Non', value: 'false' }, { label: 'Oui', value: 'true' }], defaultValue: 'false' },
      { key: 'copy_custom_vars', label: 'Copier custom_vars', type: 'select', options: [{ label: 'Oui', value: 'true' }, { label: 'Non', value: 'false' }], defaultValue: 'true' },
      { key: 'fanout_count_key', label: 'Clé count (optionnel)', type: 'text', placeholder: 'fanout_count', defaultValue: '' },
    ]
  },

  reduce_join: {
    fields: [
      { key: 'results_key', label: 'Clé résultats', type: 'text', placeholder: 'fanout_results', defaultValue: 'fanout_results' },
      { key: 'output_key', label: 'Clé sortie', type: 'text', placeholder: 'fanout_joined', defaultValue: 'fanout_joined' },
    ],
    advancedFields: [
      { key: 'join_mode', label: 'Mode reduce', type: 'select', options: [
        { label: 'Liste brute', value: 'list' },
        { label: 'Texte joint', value: 'text_join' },
        { label: 'Premier non nul', value: 'first_non_null' },
        { label: 'Count', value: 'count' },
      ], defaultValue: 'list' },
      { key: 'item_field', label: 'Champ item (optionnel)', type: 'text', placeholder: 'summary', defaultValue: '' },
      { key: 'separator', label: 'Séparateur texte', type: 'text', placeholder: '\n\n', defaultValue: '\n\n' },
      { key: 'progress_key', label: 'Clé progression (optionnel)', type: 'text', placeholder: 'fanout_progress', defaultValue: '' },
    ]
  },

  memory_checkpoint: {
    fields: [
      { key: 'description', label: 'Note', type: 'textarea', placeholder: 'Active la persistance MemorySaver pour ce graphe.' },
    ]
  },

  memoryreader: {
    fields: [
      { key: 'memory_key', label: 'Clé Mémoire', type: 'text', placeholder: 'profile', defaultValue: 'profile' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'memory_data', defaultValue: 'memory_data' },
    ]
  },

  memory_access: {
    fields: [
      { key: 'access_mode', label: 'Mode accès', type: 'select', options: [
        { label: 'Profile Read', value: 'profile_read' },
        { label: 'Store Get', value: 'get' },
        { label: 'Store Search', value: 'search' },
      ], defaultValue: 'profile_read' },
      { key: 'namespace_prefix', label: 'Namespace', type: 'text', placeholder: 'memory', defaultValue: 'memory' },
      { key: 'output_key', label: 'Clé sortie', type: 'text', placeholder: 'memory_payload', defaultValue: 'memory_payload' },
    ],
    advancedFields: [
      { key: 'user_id_key', label: 'User ID Key (profile)', type: 'text', placeholder: 'custom_vars.user_id', defaultValue: 'custom_vars.user_id' },
      { key: 'store_item_key', label: 'Store Key (get/profile)', type: 'text', placeholder: 'profile', defaultValue: 'profile' },
      { key: 'query_key', label: 'Clé requête (search)', type: 'text', placeholder: 'messages', defaultValue: 'messages' },
      { key: 'limit', label: 'Limite search', type: 'number', min: 1, max: 50, step: 1, defaultValue: 5 },
    ]
  },

  memorywriter: {
    fields: [
      { key: 'state_key_to_save', label: 'Clé State à sauvegarder', type: 'text', placeholder: 'messages', defaultValue: 'messages' },
      { key: 'memory_key', label: 'Clé Mémoire', type: 'text', placeholder: 'profile', defaultValue: 'profile' },
    ]
  },

  store_put: {
    fields: [
      { key: 'namespace_prefix', label: 'Namespace', type: 'text', placeholder: 'memory', defaultValue: 'memory' },
      { key: 'store_item_key', label: 'Store Key', type: 'text', placeholder: 'profile', defaultValue: 'profile' },
      { key: 'state_key_to_save', label: 'Clé State à sauvegarder', type: 'text', placeholder: 'messages', defaultValue: 'messages' },
    ],
    advancedFields: [
      { key: 'output_key', label: 'Clé reçu (optionnel)', type: 'text', placeholder: 'store_receipt', defaultValue: '' },
    ]
  },

  store_search: {
    fields: [
      { key: 'namespace_prefix', label: 'Namespace', type: 'text', placeholder: 'memory', defaultValue: 'memory' },
      { key: 'query_key', label: 'Clé requête', type: 'text', placeholder: 'messages', defaultValue: 'messages' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'store_results', defaultValue: 'store_results' },
    ],
    advancedFields: [
      { key: 'limit', label: 'Limite', type: 'number', min: 1, max: 50, step: 1, defaultValue: 5 },
    ]
  },

  store_get: {
    fields: [
      { key: 'namespace_prefix', label: 'Namespace', type: 'text', placeholder: 'memory', defaultValue: 'memory' },
      { key: 'store_item_key', label: 'Store Key', type: 'text', placeholder: 'profile', defaultValue: 'profile' },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'store_value', defaultValue: 'store_value' },
    ]
  },

  store_delete: {
    fields: [
      { key: 'namespace_prefix', label: 'Namespace', type: 'text', placeholder: 'memory', defaultValue: 'memory' },
      { key: 'store_item_key', label: 'Store Key', type: 'text', placeholder: 'profile', defaultValue: 'profile' },
    ],
    advancedFields: [
      { key: 'output_key', label: 'Clé reçu (optionnel)', type: 'text', placeholder: 'store_delete_receipt', defaultValue: '' },
    ]
  },

  update_state_node: {
    fields: [
      { key: 'target_key', label: 'Clé cible', type: 'text', placeholder: 'status', defaultValue: 'status' },
      { key: 'new_value', label: 'Nouvelle valeur', type: 'text', placeholder: '""', defaultValue: '""' },
    ]
  },

  file_loader_node: {
    fields: [
      { key: 'file_path', label: 'Chemin du fichier', type: 'text', placeholder: 'document.pdf', required: true },
      { key: 'output_key', label: 'Clé de sortie', type: 'text', placeholder: 'documents', defaultValue: 'documents' },
    ],
    advancedFields: [
      { key: 'catch_errors', label: 'Catch Errors → State', type: 'select', options: [{ label: 'Non', value: '' }, { label: 'Oui', value: 'true' }], defaultValue: '' },
    ]
  },

  tool_python_repl: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Exécute du code Python pour des calculs complexes...', defaultValue: 'Exécute du code Python pour faire des calculs complexes ou traiter des données.' },
    ]
  },

  tool_web_search: {
    fields: [
      { key: 'tavily_api_key', label: 'Tavily API Key (env var)', type: 'text', placeholder: 'TAVILY_API_KEY', required: true, defaultValue: 'TAVILY_API_KEY' },
      { key: 'max_results', label: 'Max results', type: 'number', min: 1, max: 10, step: 1, defaultValue: 3 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Tavily-backed web search...', defaultValue: 'Tavily-backed web search for current information.' },
    ]
  },

  tool_brave_search: {
    fields: [
      { key: 'brave_api_key', label: 'Brave API Key (env var)', type: 'text', placeholder: 'BRAVE_SEARCH_API_KEY', required: true, defaultValue: 'BRAVE_SEARCH_API_KEY' },
      { key: 'max_results', label: 'Max results', type: 'number', min: 1, max: 20, step: 1, defaultValue: 5 },
      { key: 'timeout_seconds', label: 'Timeout (s)', type: 'number', min: 1, max: 120, step: 1, defaultValue: 15 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Brave provider-backed web search...', defaultValue: 'Brave provider-backed web search for current public information.' },
    ]
  },

  tool_duckduckgo_search: {
    fields: [
      { key: 'max_results', label: 'Max results', type: 'number', min: 1, max: 20, step: 1, defaultValue: 5 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'DuckDuckGo search...', defaultValue: 'DuckDuckGo search for current public web results.' },
    ]
  },

  tool_tavily_extract: {
    fields: [
      { key: 'tavily_api_key', label: 'Tavily API Key (env var)', type: 'text', placeholder: 'TAVILY_API_KEY', required: true, defaultValue: 'TAVILY_API_KEY' },
      { key: 'extract_depth', label: 'Extract depth', type: 'select', options: [{ label: 'Basic', value: 'basic' }, { label: 'Advanced', value: 'advanced' }], defaultValue: 'basic' },
      { key: 'include_images', label: 'Include images', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Extracts content from provided URLs...', defaultValue: 'Tavily-backed URL extraction for provided pages.' },
    ]
  },

  tool_rest_api: {
    fields: [
      { key: 'url', label: 'URL', type: 'text', placeholder: 'https://api.example.com/endpoint', required: true },
      {
        key: 'method',
        label: 'Méthode',
        type: 'select',
        options: [
          { label: 'GET', value: 'GET' },
          { label: 'POST', value: 'POST' },
          { label: 'PUT', value: 'PUT' },
          { label: 'DELETE', value: 'DELETE' },
        ],
        defaultValue: 'POST',
      },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Appel API REST...', defaultValue: 'Appel API REST généré dynamiquement' },
    ],
    advancedFields: [
      { key: 'headers_json', label: 'Headers (JSON)', type: 'textarea', placeholder: '{"Authorization": "Bearer ..."}' },
    ]
  },

  tool_api_call: {
    fields: [
      { key: 'url', label: 'URL Endpoint', type: 'text', placeholder: 'https://api.example.com/endpoint', required: true },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Effectue une requête HTTP POST...', defaultValue: 'Effectue une requête HTTP POST vers l\'endpoint configuré.' },
    ],
    advancedFields: [
      { key: 'headers_json', label: 'Headers (JSON)', type: 'textarea', placeholder: '{"Authorization": "Bearer ...", "Content-Type": "application/json"}' },
    ]
  },

  tool_requests_get: {
    fields: [
      { key: 'base_url', label: 'Base URL', type: 'text', placeholder: 'https://api.example.com', defaultValue: '', required: false },
      { key: 'allow_full_urls', label: 'Allow full URLs', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'timeout_seconds', label: 'Timeout (s)', type: 'number', min: 1, max: 120, step: 1, defaultValue: 15 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Requests toolkit GET surface...', defaultValue: 'Requests toolkit GET surface for stateless HTTP reads.' },
    ],
    advancedFields: [
      { key: 'headers_json', label: 'Headers (JSON)', type: 'textarea', placeholder: '{"Authorization": "Bearer ..."}' },
    ]
  },

  tool_requests_post: {
    fields: [
      { key: 'base_url', label: 'Base URL', type: 'text', placeholder: 'https://api.example.com', defaultValue: '', required: false },
      { key: 'allow_full_urls', label: 'Allow full URLs', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'timeout_seconds', label: 'Timeout (s)', type: 'number', min: 1, max: 120, step: 1, defaultValue: 15 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Requests toolkit POST surface...', defaultValue: 'Requests toolkit POST surface for stateless HTTP writes or RPC-style calls.' },
    ],
    advancedFields: [
      { key: 'headers_json', label: 'Headers (JSON)', type: 'textarea', placeholder: '{"Authorization": "Bearer ...", "Content-Type": "application/json"}' },
    ]
  },

  tool_fs_list_dir: {
    fields: [
      { key: 'root_path', label: 'Root path', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'include_hidden', label: 'Include hidden', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'max_results', label: 'Max entries', type: 'number', min: 1, max: 500, step: 1, defaultValue: 100 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'List files and directories from a bounded local root...', defaultValue: 'Read-only local filesystem listing from a bounded root path.' },
    ]
  },

  tool_fs_read_file: {
    fields: [
      { key: 'root_path', label: 'Root path', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'max_bytes', label: 'Max bytes preview', type: 'number', min: 256, max: 5000000, step: 256, defaultValue: 200000 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Read one text file from a bounded local root...', defaultValue: 'Read one local text file from a bounded root path.' },
    ]
  },

  tool_fs_glob: {
    fields: [
      { key: 'root_path', label: 'Root path', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'include_hidden', label: 'Include hidden', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'max_results', label: 'Max matches', type: 'number', min: 1, max: 1000, step: 1, defaultValue: 200 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Find files by glob pattern under a bounded local root...', defaultValue: 'Read-only glob search across a bounded local filesystem root.' },
    ]
  },

  tool_fs_grep: {
    fields: [
      { key: 'root_path', label: 'Root path', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'file_glob', label: 'File glob', type: 'text', placeholder: '**/*', defaultValue: '**/*' },
      { key: 'case_sensitive', label: 'Case sensitive', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'include_hidden', label: 'Include hidden', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'max_matches', label: 'Max matches', type: 'number', min: 1, max: 5000, step: 1, defaultValue: 200 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Search text patterns across files under a bounded local root...', defaultValue: 'Read-only grep-style text search across a bounded local filesystem root.' },
    ]
  },

  tool_fs_write_file: {
    fields: [
      { key: 'root_path', label: 'Root path', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'create_dirs', label: 'Create missing dirs', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'overwrite_existing', label: 'Overwrite existing', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'max_bytes', label: 'Max bytes', type: 'number', min: 32, max: 5000000, step: 32, defaultValue: 200000 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Write one text file under a bounded local root...', defaultValue: 'Preview or apply one local text file under a bounded root path with explicit create-vs-overwrite and size guards.' },
    ]
  },

  tool_fs_edit_file: {
    fields: [
      { key: 'root_path', label: 'Root path', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'replace_all', label: 'Replace all matches', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'max_bytes', label: 'Max bytes', type: 'number', min: 32, max: 5000000, step: 32, defaultValue: 200000 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Edit one text file under a bounded local root...', defaultValue: 'Preview or apply one local text file edit under a bounded root path with explicit match-count and size guards.' },
    ]
  },

  tool_fs_apply_patch: {
    fields: [
      { key: 'root_path', label: 'Root path', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'allow_create', label: 'Allow file creation', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'create_dirs', label: 'Create missing dirs', type: 'select', options: [{ label: 'No', value: 'false' }, { label: 'Yes', value: 'true' }], defaultValue: 'false' },
      { key: 'max_files', label: 'Max files per patch', type: 'number', min: 1, max: 200, step: 1, defaultValue: 8 },
      { key: 'max_bytes', label: 'Max bytes per file', type: 'number', min: 32, max: 5000000, step: 32, defaultValue: 200000 },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Apply a bounded unified diff patch under a local root...', defaultValue: 'Preview or apply a bounded unified diff patch under a local root path with explicit touched-file, creation, rejection, and size guards.' },
    ]
  },

  tool_shell_command: {
    fields: [
      { key: 'root_path', label: 'Working root', type: 'text', placeholder: '.', defaultValue: '.' },
      { key: 'timeout_seconds', label: 'Timeout (s)', type: 'number', min: 1, max: 120, step: 1, defaultValue: 20 },
      { key: 'allowed_commands', label: 'Allowed commands', type: 'string-list', placeholder: 'python / pytest / ls' },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'User-armed local shell command tool...', defaultValue: 'User-armed bounded local shell subprocess surface with cwd and command allowlist guards and explicit blocked/failed/succeeded results.' },
    ]
  },

  tool_sql_query: {
    fields: [
      { key: 'db_path', label: 'SQLite path / URI', type: 'text', placeholder: 'data.db', defaultValue: 'data.db', required: true },
      { key: 'read_only', label: 'Mode', type: 'select', options: [{ label: 'Read-only', value: 'true' }, { label: 'Unsafe write (blocked)', value: 'false' }], defaultValue: 'true' },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Run a read-only SQL query...', defaultValue: 'Read-only SQL execution against a local SQLite database.' },
    ]
  },

  tool_sql_list_tables: {
    fields: [
      { key: 'db_path', label: 'SQLite path / URI', type: 'text', placeholder: 'data.db', defaultValue: 'data.db', required: true },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'List available tables...', defaultValue: 'Inspect available tables in the configured SQLite database.' },
    ]
  },

  tool_sql_get_schema: {
    fields: [
      { key: 'db_path', label: 'SQLite path / URI', type: 'text', placeholder: 'data.db', defaultValue: 'data.db', required: true },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Inspect the schema of one or more tables...', defaultValue: 'Inspect table schema in the configured SQLite database.' },
    ]
  },

  tool_sql_query_check: {
    fields: [
      { key: 'db_path', label: 'SQLite path / URI', type: 'text', placeholder: 'data.db', defaultValue: 'data.db', required: true },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Validate a SQL query before execution...', defaultValue: 'Validate a SQL query against read-only SQLite rules.' },
    ]
  },

  tool_github_get_issue: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Read a GitHub issue...', defaultValue: 'Read one GitHub issue from the configured repository.' },
    ]
  },

  tool_github_get_pull_request: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Read a GitHub pull request...', defaultValue: 'Read one GitHub pull request from the configured repository.' },
    ]
  },

  tool_github_read_file: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Read a file from GitHub...', defaultValue: 'Read a file from the configured GitHub repository.' },
    ]
  },

  tool_github_search_issues_prs: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Search issues and pull requests...', defaultValue: 'Search issues and pull requests in the configured GitHub repository.' },
    ]
  },

  tool_python_function: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Description de la fonction...' },
      { key: 'code', label: 'Code Python', type: 'textarea', placeholder: 'def ma_fonction(arg: str) -> str:\n    """Docstring."""\n    return result' },
    ]
  },

  tool_rpg_dice_roller: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Simule un jet de dés RPG...', defaultValue: 'Simule un jet de dés pour un jeu de rôle. L\'entrée doit utiliser la notation standard RPG, par exemple : \'1d20\', \'2d6\', ou \'3d8+2\'.' },
    ]
  },

  tool_pw_navigate: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Navigue vers une URL...', defaultValue: 'Navigue vers une URL dans le navigateur Playwright.' },
    ]
  },

  tool_pw_click: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Clique sur un élément...', defaultValue: 'Clique sur un élément de la page via son sélecteur CSS.' },
    ]
  },

  tool_pw_current_page: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Retourne l\'URL et le titre de la page courante...', defaultValue: 'Retourne l\'URL et le titre de la page web courante.' },
    ]
  },

  tool_pw_fill: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Remplit un champ de saisie...', defaultValue: 'Remplit un champ de saisie avec du texte via un sélecteur CSS (ex: input[name="q"], #search-input).' },
    ]
  },

  tool_playwright_wait: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Met le navigateur en pause...', defaultValue: 'Met le navigateur en pause pendant un nombre de secondes défini. À utiliser si la page indique "Chargement en cours..." ou si un élément n\'est pas encore apparu.' },
    ]
  },

  tool_playwright_scroll: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Fait défiler la page...', defaultValue: 'Fait défiler la page d\'un écran vers le bas ou vers le haut. Indispensable pour les pages infinies.' },
    ]
  },

  tool_playwright_keypress: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Simule l\'appui sur une touche...', defaultValue: 'Simule l\'appui sur une touche du clavier (Enter, Escape, Tab, ArrowDown, ArrowUp). Utile pour valider une recherche ou fermer un pop-up.' },
    ]
  },

  tool_pw_extract_text: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Extrait le texte visible...', defaultValue: 'Extrait le texte visible de la page web courante.' },
    ]
  },

  tool_pw_extract_links: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Extrait les liens hypertexte (markdown)...', defaultValue: 'Extrait tous les liens hypertexte de la page web courante au format markdown.' },
    ]
  },

  tool_pw_get_elements: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Récupère les éléments par sélecteur CSS...', defaultValue: 'Récupère les éléments correspondant au sélecteur CSS sur la page courante.' },
    ]
  },

  tool_playwright_extract_links: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Legacy Playwright link extraction...', defaultValue: 'Legacy Playwright link extraction surface kept for compatibility with older artifacts.' },
    ]
  },

  tool_playwright_screenshot: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Capture d\'écran de la page...', defaultValue: 'Prend une capture d\'écran de la page actuelle. Retourne l\'image en base64 pour analyse par un modèle Vision.' },
    ]
  },

  tool_llm_worker: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Agent expert pour traiter une sous-tâche', defaultValue: 'Agent expert pour traiter une sous-tâche' },
      { key: 'system_prompt', label: 'System Prompt', type: 'textarea', placeholder: 'Tu es un assistant expert.', defaultValue: 'Tu es un assistant expert.' },
      {
        key: 'provider',
        label: 'Provider',
        type: 'select',
        options: SELECTABLE_PROVIDER_OPTIONS,
      },
      { key: 'model_name', label: 'Modèle', type: 'text', placeholder: 'gpt-4o-mini', defaultValue: 'gpt-4o-mini' },
      { key: 'api_key_env', label: 'Clé API (variable env)', type: 'text', placeholder: 'OPENAI_API_KEY', defaultValue: '' },
      { key: 'api_base_url', label: 'API Base URL', type: 'text', placeholder: 'http://127.0.0.1:1234/v1', defaultValue: '' },
      { key: 'execution_group', label: "Groupe d'exécution", type: 'text', placeholder: 'main', defaultValue: 'main' },
    ],
    advancedFields: [
      { key: 'max_tokens', label: 'Max Tokens', type: 'number', min: 1, max: 128000, step: 1, defaultValue: 2048 },
      { key: 'top_p', label: 'Top P', type: 'slider', min: 0, max: 1, step: 0.05, defaultValue: 1 },
      { key: 'frequency_penalty', label: 'Frequency Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'presence_penalty', label: 'Presence Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'stop_sequences', label: 'Stop Sequences', type: 'string-list', placeholder: 'séquence' },
      { key: 'temperature', label: 'Température', type: 'slider', min: 0, max: 2, step: 0.1, defaultValue: 0 },
    ]
  },

  deep_agent_suite: {
    fields: [
      { key: 'target_subgraph', label: 'Artefact cible', type: 'text', placeholder: 'artifact:deep_agent/deep_agent_suite_starter', defaultValue: '' },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Suite Deep Agents référencée comme wrapper conceptuel', defaultValue: 'Suite Deep Agents référencée comme wrapper conceptuel.' },
      {
        key: 'planning_mode',
        label: 'Planning mode',
        type: 'select',
        options: [
          { label: 'Plan / Execute', value: 'plan_execute' },
          { label: 'Reflective', value: 'reflective' },
          { label: 'Delegation-first', value: 'delegation_first' },
        ],
      },
    ]
  },

  deep_subagent_worker: {
    fields: [
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Worker expert spécialisé pour sous-tâche', defaultValue: 'Worker expert spécialisé pour sous-tâche.' },
      { key: 'system_prompt', label: 'System Prompt', type: 'textarea', placeholder: 'Tu es un spécialiste mobilisable par une suite Deep Agents.', defaultValue: 'Tu es un spécialiste mobilisable par une suite Deep Agents.' },
      {
        key: 'provider',
        label: 'Provider',
        type: 'select',
        options: SELECTABLE_PROVIDER_OPTIONS,
      },
      { key: 'model_name', label: 'Modèle', type: 'text', placeholder: 'gpt-4o-mini', defaultValue: 'gpt-4o-mini' },
      { key: 'execution_group', label: "Groupe d'exécution", type: 'text', placeholder: 'delegates', defaultValue: 'delegates' },
    ]
  },

  deep_memory_skill: {
    fields: [
      { key: 'namespace_prefix', label: 'Namespace prefix', type: 'text', placeholder: 'deep_agent_profiles', defaultValue: 'deep_agent_profiles' },
      { key: 'user_id_key', label: 'User ID key', type: 'text', placeholder: 'user_id', defaultValue: 'user_id' },
      { key: 'output_key', label: 'Output key', type: 'text', placeholder: 'memory_data', defaultValue: 'memory_data' },
    ]
  },

  tool_sub_agent: {
    fields: [
      { key: 'target_group', label: 'Groupe', type: 'text', placeholder: 'Sélection assistée', defaultValue: 'default' },
      { key: 'target_agent', label: 'Sous-agent', type: 'text', placeholder: 'research_agent (optionnel)', defaultValue: '' },
      { key: 'description', label: 'Description', type: 'textarea', placeholder: 'Appelle un agent expert pour...', defaultValue: 'Appelle un agent expert pour résoudre une sous-tâche.' },
    ],
    advancedFields: [
      { key: 'max_invocations', label: 'Max invocations', type: 'number', min: 1, max: 10, step: 1, defaultValue: 1 },
      { key: 'allow_repeat', label: 'Répétitions autorisées', type: 'select', options: [{ label: 'Non', value: '' }, { label: 'Oui', value: 'true' }], defaultValue: '' },
      {
        key: 'provider',
        label: 'Provider',
        type: 'select',
        options: SELECTABLE_PROVIDER_OPTIONS,
        defaultValue: 'openai',
      },
      { key: 'model_name', label: 'Modèle', type: 'text', placeholder: 'gpt-4o-mini' },
      { key: 'api_key_env', label: 'Clé API (variable env)', type: 'text', placeholder: 'OPENAI_API_KEY' },
      { key: 'api_base_url', label: 'API Base URL', type: 'text', placeholder: 'http://127.0.0.1:1234/v1', defaultValue: '' },
      { key: 'max_tokens', label: 'Max Tokens', type: 'number', min: 1, max: 128000, step: 1, defaultValue: 2048 },
      { key: 'top_p', label: 'Top P', type: 'slider', min: 0, max: 1, step: 0.05, defaultValue: 1 },
      { key: 'frequency_penalty', label: 'Frequency Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'presence_penalty', label: 'Presence Penalty', type: 'slider', min: -2, max: 2, step: 0.1, defaultValue: 0 },
      { key: 'stop_sequences', label: 'Stop Sequences', type: 'string-list', placeholder: 'séquence' },
      { key: 'temperature', label: 'Température', type: 'slider', min: 0, max: 2, step: 0.1, defaultValue: 0.3 },
    ]
  }
};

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
