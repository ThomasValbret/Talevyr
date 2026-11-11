import { useState } from 'react';
import { Plus, X, ChevronDown, ChevronRight, Settings } from 'lucide-react';
import { NODE_DEFS, MODALITY_COLORS, type FieldDef, type Modality } from '../nodeConfig';

type RouteEntry = {
  value: string;
  handle_id: string;
};

type RuntimeLibraryGroup = { name: string; agents: Array<{ name: string; description?: string }> };

function RoutesField({
  value,
  onChange,
}: {
  value: RouteEntry[] | Record<string, string>;
  onChange: (v: unknown) => void;
}) {
  const routes: RouteEntry[] = Array.isArray(value)
    ? value
    : Object.entries(value).map(([k, v]) => ({ value: k, handle_id: v }));

  const [newValue, setNewValue] = useState('');
  const [newHandleId, setNewHandleId] = useState('');

  const addRoute = () => {
    if (newValue.trim() && newHandleId.trim()) {
      onChange([...routes, { value: newValue.trim(), handle_id: newHandleId.trim() }]);
      setNewValue('');
      setNewHandleId('');
    }
  };

  const removeRoute = (idx: number) => onChange(routes.filter((_, i) => i !== idx));

  return (
    <div className="node-field">
      <label>Routes</label>
      {routes.map((route, idx) => (
        <div key={`${route.handle_id}:${idx}`} className="route-row">
          <input type="text" value={route.value} readOnly style={{ opacity: 0.7 }} title="Valeur" />
          <input type="text" value={route.handle_id} readOnly style={{ opacity: 0.7 }} title="Handle ID" />
          <button onClick={() => removeRoute(idx)} title="Supprimer">
            <X size={12} />
          </button>
        </div>
      ))}
      <div className="route-row">
        <input
          type="text"
          value={newValue}
          placeholder="valeur (ex: continue)"
          onChange={(e) => setNewValue(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && addRoute()}
        />
        <input
          type="text"
          value={newHandleId}
          placeholder="handle_id (ex: continue)"
          onChange={(e) => setNewHandleId(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && addRoute()}
        />
        <button
          onClick={addRoute}
          title="Ajouter"
          style={{ color: '#10b981' }}
          onMouseEnter={(e) => {
            e.currentTarget.style.background = '#10b981';
            e.currentTarget.style.borderColor = '#10b981';
            e.currentTarget.style.color = '#fff';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.background = '#0f1117';
            e.currentTarget.style.borderColor = '#2a2f45';
            e.currentTarget.style.color = '#10b981';
          }}
        >
          <Plus size={12} />
        </button>
      </div>
    </div>
  );
}

function StringListField({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string[];
  onChange: (v: unknown) => void;
  placeholder?: string;
}) {
  const [input, setInput] = useState('');

  const addItem = () => {
    const trimmed = input.trim();
    if (trimmed && !value.includes(trimmed)) {
      onChange([...value, trimmed]);
      setInput('');
    }
  };

  const removeItem = (idx: number) => onChange(value.filter((_, i) => i !== idx));

  return (
    <div className="node-field">
      <label>{label}</label>
      {value.length > 0 && (
        <div className="tag-list">
          {value.map((item, idx) => (
            <span key={`${item}:${idx}`} className="tag-item">
              {item}
              <button onClick={() => removeItem(idx)} className="tag-remove">
                <X size={10} />
              </button>
            </span>
          ))}
        </div>
      )}
      <div className="route-row">
        <input
          type="text"
          value={input}
          placeholder={placeholder}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && addItem()}
        />
        <button
          onClick={addItem}
          title="Ajouter"
          style={{ color: '#10b981' }}
          onMouseEnter={(e) => {
            e.currentTarget.style.background = '#10b981';
            e.currentTarget.style.borderColor = '#10b981';
            e.currentTarget.style.color = '#fff';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.background = '#0f1117';
            e.currentTarget.style.borderColor = '#2a2f45';
            e.currentTarget.style.color = '#10b981';
          }}
        >
          <Plus size={12} />
        </button>
      </div>
    </div>
  );
}

function SubagentLibrarySelectorField({
  field,
  value,
  onChange,
  groups,
  currentGroup,
}: {
  field: FieldDef;
  value: unknown;
  onChange: (v: unknown) => void;
  groups: RuntimeLibraryGroup[];
  currentGroup: string;
}) {
  const normalizedGroup = currentGroup || 'default';
  const selectedGroup = groups.find((group) => group.name === normalizedGroup) || groups[0] || null;
  const availableAgents = selectedGroup?.agents || [];
  const currentValue = typeof value === 'string' ? value : '';
  const selectedAgent = field.key === 'target_agent' ? availableAgents.find((agent) => agent.name === currentValue) || null : null;
  const options = field.key === 'target_group'
    ? groups.map((group) => ({ value: group.name, label: group.name }))
    : [
        { value: '', label: 'Dispatch par groupe' },
        ...availableAgents.map((agent) => ({ value: agent.name, label: agent.name })),
      ];
  const effectiveValue = options.some((option) => option.value === currentValue)
    ? currentValue
    : (field.key === 'target_group' ? (selectedGroup?.name || '') : '');

  return (
    <div className="node-field">
      <label>{field.label}</label>
      <select value={effectiveValue} onChange={(e) => onChange(e.target.value)} disabled={field.key === 'target_agent' && !selectedGroup}>
        {field.key === 'target_group' && groups.length === 0 ? (
          <option value="">Créer un groupe dans la bibliothèque</option>
        ) : null}
        {options.map((option) => (
          <option key={option.value || '__dispatch__'} value={option.value}>{option.label}</option>
        ))}
      </select>
      {field.key === 'target_agent' ? (
        <div className="text-[10px] text-slate-500 mt-1 space-y-1">
          <div>{selectedGroup ? 'Laisser vide pour utiliser le mode dispatch du groupe sélectionné.' : 'Crée d’abord un groupe et des sous-agents dans la bibliothèque du projet.'}</div>
          {selectedAgent?.description ? <div className="text-slate-400">{selectedAgent.description}</div> : null}
        </div>
      ) : field.key === 'target_group' && selectedGroup ? (
        <div className="text-[10px] text-slate-500 mt-1">Groupe sélectionné : <span className="font-mono text-slate-400">{selectedGroup.name}</span> · {selectedGroup.agents.length} sous-agent(s)</div>
      ) : null}
    </div>
  );
}

function NodeField({
  field,
  value,
  onChange,
}: {
  field: FieldDef;
  value: unknown;
  onChange: (v: unknown) => void;
}) {
  if (field.type === 'select') {
    return (
      <div className="node-field">
        <label>{field.label}</label>
        <select value={(value as string) ?? ''} onChange={(e) => onChange(e.target.value)}>
          {field.options?.map((option) => (
            <option key={option.value} value={option.value}>{option.label}</option>
          ))}
        </select>
      </div>
    );
  }

  if (field.type === 'slider') {
    const num = typeof value === 'number' ? value : (field.defaultValue as number) ?? 0;
    return (
      <div className="node-field">
        <label>{field.label}</label>
        <div className="slider-wrap">
          <input
            type="range"
            min={field.min}
            max={field.max}
            step={field.step}
            value={num}
            onChange={(e) => onChange(parseFloat(e.target.value))}
          />
          <span className="slider-value">{num.toFixed(field.step && field.step < 0.1 ? 2 : 1)}</span>
        </div>
      </div>
    );
  }

  if (field.type === 'textarea') {
    return (
      <div className="node-field">
        <label>{field.label}</label>
        <textarea value={(value as string) ?? ''} placeholder={field.placeholder} onChange={(e) => onChange(e.target.value)} rows={3} />
      </div>
    );
  }

  if (field.type === 'number') {
    return (
      <div className="node-field">
        <label>{field.label}</label>
        <input
          type="number"
          value={value as number ?? field.defaultValue ?? ''}
          min={field.min}
          max={field.max}
          step={field.step}
          onChange={(e) => onChange(e.target.value === '' ? '' : parseFloat(e.target.value))}
        />
      </div>
    );
  }

  if (field.type === 'dynamic-routes') {
    return <RoutesField value={(value as RouteEntry[] | Record<string, string>) ?? {}} onChange={onChange} />;
  }

  if (field.type === 'key_value_list') {
    const list = (Array.isArray(value) ? value : field.defaultValue || []) as Array<{ key: string; value: string }>;
    return (
      <div className="node-field">
        <label className="flex justify-between items-center mb-1">
          {field.label}
          <button onClick={() => onChange([...list, { key: '', value: '' }])} className="text-blue-400 hover:text-white bg-blue-500/20 hover:bg-blue-500/40 rounded p-0.5"><Plus size={12} /></button>
        </label>
        <div className="flex flex-col gap-1">
          {list.map((item, i) => (
            <div key={`${item.key}:${i}`} className="flex items-center gap-1">
              <input type="text" placeholder="Clé" value={item.key} onChange={(e) => { const next = [...list]; next[i] = { ...next[i], key: e.target.value }; onChange(next); }} className="w-1/3 bg-black/30 border border-panel-border rounded px-1.5 py-1 text-xs text-white outline-none focus:border-blue-500" />
              <input type="text" placeholder="Valeur" value={item.value} onChange={(e) => { const next = [...list]; next[i] = { ...next[i], value: e.target.value }; onChange(next); }} className="flex-1 bg-black/30 border border-panel-border rounded px-1.5 py-1 text-xs text-white outline-none focus:border-blue-500" />
              <button onClick={() => onChange(list.filter((_, idx) => idx !== i))} className="text-slate-500 hover:text-red-400 p-0.5"><X size={12} /></button>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (field.type === 'string-list') {
    return <StringListField label={field.label} value={(value as string[]) ?? []} onChange={onChange} placeholder={field.placeholder} />;
  }

  return (
    <div className="node-field">
      <label>{field.label}</label>
      <input
        type="text"
        value={(value as string) ?? ''}
        placeholder={field.placeholder}
        onChange={(e) => onChange(e.target.value)}
        list={field.key.includes('key') ? 'state-keys-list' : undefined}
      />
    </div>
  );
}

export default function CustomNodeFieldEditor({
  nodeType,
  params,
  onParamChange,
  runtimeLibrary,
}: {
  nodeType: string;
  params: Record<string, unknown>;
  onParamChange: (key: string, value: unknown) => void;
  runtimeLibrary: RuntimeLibraryGroup[];
}) {
  const def = NODE_DEFS[nodeType];
  const [optionsOpen, setOptionsOpen] = useState(false);
  if (!def) return null;
  const hasAdvanced = Boolean(def.advancedFields?.length);
  const currentGroup = String((params.target_group as string) || 'default');

  return (
    <div className="node-body">
      {def.fields.map((field) => {
        if (def.type === 'tool_sub_agent' && (field.key === 'target_group' || field.key === 'target_agent')) {
          return (
            <SubagentLibrarySelectorField
              key={field.key}
              field={field}
              value={params[field.key]}
              onChange={(nextValue) => {
                onParamChange(field.key, nextValue);
                if (field.key === 'target_group') {
                  const nextGroup = String(nextValue || 'default');
                  const group = runtimeLibrary.find((entry) => entry.name === nextGroup);
                  const hasCurrentAgent = group?.agents?.some((agent) => agent.name === (params.target_agent as string));
                  if (!hasCurrentAgent) onParamChange('target_agent', '');
                }
              }}
              groups={runtimeLibrary}
              currentGroup={currentGroup}
            />
          );
        }

        return (
          <NodeField
            key={field.key}
            field={field}
            value={params[field.key]}
            onChange={(nextValue) => onParamChange(field.key, nextValue)}
          />
        );
      })}

      {hasAdvanced && (
        <div className="advanced-section">
          <button className="advanced-toggle" onClick={() => setOptionsOpen((open) => !open)}>
            <Settings size={12} />
            <span>Options avancées</span>
            {optionsOpen ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
          </button>
          {optionsOpen && (
            <div className="advanced-fields">
              {def.advancedFields!.map((field) => (
                <NodeField
                  key={field.key}
                  field={field}
                  value={params[field.key]}
                  onChange={(nextValue) => onParamChange(field.key, nextValue)}
                />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
