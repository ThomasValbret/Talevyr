import type { RuntimeEdgeLegendSettings, RuntimeNavigationSettings } from '../store';

type RuntimePathOverlayProps = {
  executionTimeline: {
    activeNodeId: string | null;
    traversedEdgeIds: string[];
    scheduledPathEdgeIds: string[];
    scheduledNodeIds: string[];
    edgeStateById: Record<string, 'idle' | 'traversed' | 'active' | 'scheduled' | 'muted'>;
  };
  hoveredNodeId: string | null;
  hoverPathState: {
    inboundEdgeIds: Set<string>;
    outboundEdgeIds: Set<string>;
    predecessorNodeIds: Set<string>;
    successorNodeIds: Set<string>;
  };
  runtimeEdgeLegend: RuntimeEdgeLegendSettings;
  runtimeNavigationSettings: RuntimeNavigationSettings;
  requestRuntimeFocus: (nodeId: string, source?: 'graph' | 'timeline' | 'run_log' | 'state') => void;
  clearRuntimeHoverTarget: () => void;
  updateRuntimeEdgeLegend: (updates: Partial<RuntimeEdgeLegendSettings>) => void;
  updateRuntimeNavigationSettings: (updates: Partial<RuntimeNavigationSettings>) => void;
};

export default function RuntimePathOverlay({
  executionTimeline,
  hoveredNodeId,
  hoverPathState,
  runtimeEdgeLegend,
  runtimeNavigationSettings,
  requestRuntimeFocus,
  clearRuntimeHoverTarget,
  updateRuntimeEdgeLegend,
  updateRuntimeNavigationSettings,
}: RuntimePathOverlayProps) {
  return (
    <div className="absolute left-3 top-3 z-20" data-testid="runtime-edge-legend">
      <div className="w-[320px] max-w-[calc(100vw-2rem)] rounded-xl border border-panel-border bg-[#111522]/85 px-3 py-2 shadow-2xl shadow-black/30 backdrop-blur-md">
        <div className="flex items-center justify-between gap-2">
          <div>
            <div className="text-[10px] uppercase tracking-[0.22em] text-slate-500">Runtime path</div>
            <div className="mt-1 text-xs text-slate-300">Interactive graph correspondence for the current run.</div>
          </div>
          {executionTimeline.activeNodeId && (
            <button
              onClick={() => requestRuntimeFocus(executionTimeline.activeNodeId!, 'graph')}
              className="px-2 py-1 rounded-md border border-emerald-500/20 bg-emerald-500/10 text-[11px] text-emerald-300 font-mono hover:bg-emerald-500/15 transition-all"
            >
              current #{executionTimeline.activeNodeId}
            </button>
          )}
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <button
            onClick={() => updateRuntimeEdgeLegend({ showTraversed: !runtimeEdgeLegend.showTraversed })}
            className={`px-2 py-1 rounded-md border text-[11px] transition-all ${runtimeEdgeLegend.showTraversed ? 'border-cyan-500/20 bg-cyan-500/10 text-cyan-300' : 'border-panel-border bg-black/20 text-slate-500'}`}
            data-testid="toggle-traversed-edges"
          >
            traversed {executionTimeline.traversedEdgeIds.length}
          </button>
          <button
            onClick={() => updateRuntimeEdgeLegend({ showScheduled: !runtimeEdgeLegend.showScheduled })}
            className={`px-2 py-1 rounded-md border text-[11px] transition-all ${runtimeEdgeLegend.showScheduled ? 'border-amber-500/20 bg-amber-500/10 text-amber-300' : 'border-panel-border bg-black/20 text-slate-500'}`}
            data-testid="toggle-scheduled-edges"
          >
            scheduled {executionTimeline.scheduledPathEdgeIds.length}
          </button>
          <button
            onClick={() => updateRuntimeEdgeLegend({ showMuted: !runtimeEdgeLegend.showMuted })}
            className={`px-2 py-1 rounded-md border text-[11px] transition-all ${runtimeEdgeLegend.showMuted ? 'border-slate-500/20 bg-slate-500/10 text-slate-300' : 'border-panel-border bg-black/20 text-slate-500'}`}
            data-testid="toggle-muted-edges"
          >
            dim idle {executionTimeline.edgeStateById ? Object.values(executionTimeline.edgeStateById).filter((value) => value === 'muted').length : 0}
          </button>
        </div>
        <div className="mt-3 rounded-lg border border-panel-border bg-black/20 px-2.5 py-2" data-testid="runtime-hover-legend">
          <div className="flex items-center justify-between gap-2">
            <div>
              <div className="text-[10px] uppercase tracking-wide text-slate-500">Hover brushing</div>
              <div className="mt-1 text-[11px] text-slate-400">Inbound edges flow into the inspected node. Outbound edges leave it toward authored successors. Press Esc to clear a locked hover.</div>
            </div>
            {hoveredNodeId && <span className="px-1.5 py-0.5 rounded border border-violet-500/20 bg-violet-500/10 text-[10px] text-violet-200 font-mono">hover #{hoveredNodeId}</span>}
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            <span className="px-2 py-1 rounded-md border border-sky-500/20 bg-sky-500/10 text-[11px] text-sky-300">inbound {hoverPathState.inboundEdgeIds.size}</span>
            <span className="px-2 py-1 rounded-md border border-violet-500/20 bg-violet-500/10 text-[11px] text-violet-300">outbound {hoverPathState.outboundEdgeIds.size}</span>
            <span className="px-2 py-1 rounded-md border border-panel-border bg-black/20 text-[11px] text-slate-400">pred {hoverPathState.predecessorNodeIds.size}</span>
            <span className="px-2 py-1 rounded-md border border-panel-border bg-black/20 text-[11px] text-slate-400">succ {hoverPathState.successorNodeIds.size}</span>
          </div>
          {hoveredNodeId && (
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              <div className="rounded-md border border-sky-500/15 bg-sky-500/5 px-2 py-2" data-testid="runtime-hover-predecessor-ids">
                <div className="text-[10px] uppercase tracking-wide text-sky-300/80">Predecessor node ids</div>
                <div className="mt-1 flex flex-wrap gap-1">
                  {Array.from(hoverPathState.predecessorNodeIds).length > 0 ? Array.from(hoverPathState.predecessorNodeIds).map((nodeId) => (
                    <button key={`pred-${nodeId}`} onClick={() => requestRuntimeFocus(nodeId, 'graph')} className="px-1.5 py-0.5 rounded border border-sky-500/20 bg-sky-500/10 text-[10px] text-sky-200 font-mono hover:bg-sky-500/15 transition-all">#{nodeId}</button>
                  )) : <span className="text-[11px] text-slate-500">none</span>}
                </div>
              </div>
              <div className="rounded-md border border-violet-500/15 bg-violet-500/5 px-2 py-2" data-testid="runtime-hover-successor-ids">
                <div className="text-[10px] uppercase tracking-wide text-violet-300/80">Successor node ids</div>
                <div className="mt-1 flex flex-wrap gap-1">
                  {Array.from(hoverPathState.successorNodeIds).length > 0 ? Array.from(hoverPathState.successorNodeIds).map((nodeId) => (
                    <button key={`succ-${nodeId}`} onClick={() => requestRuntimeFocus(nodeId, 'graph')} className="px-1.5 py-0.5 rounded border border-violet-500/20 bg-violet-500/10 text-[10px] text-violet-200 font-mono hover:bg-violet-500/15 transition-all">#{nodeId}</button>
                  )) : <span className="text-[11px] text-slate-500">none</span>}
                </div>
              </div>
            </div>
          )}
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button
            onClick={() => {
              const next = !runtimeNavigationSettings.lockHover;
              updateRuntimeNavigationSettings({ lockHover: next });
              if (!next) clearRuntimeHoverTarget();
            }}
            className={`px-2 py-1 rounded-md border text-[11px] transition-all ${runtimeNavigationSettings.lockHover ? 'border-violet-500/20 bg-violet-500/10 text-violet-300' : 'border-panel-border bg-black/20 text-slate-400'}`}
            data-testid="toggle-lock-hover"
          >
            hover lock {runtimeNavigationSettings.lockHover ? 'on' : 'off'}
          </button>
          <button
            onClick={() => updateRuntimeNavigationSettings({ followActiveNode: !runtimeNavigationSettings.followActiveNode })}
            className={`px-2 py-1 rounded-md border text-[11px] transition-all ${runtimeNavigationSettings.followActiveNode ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-300' : 'border-panel-border bg-black/20 text-slate-400'}`}
            data-testid="toggle-follow-active"
          >
            follow active {runtimeNavigationSettings.followActiveNode ? 'on' : 'off'}
          </button>
          <button
            onClick={() => updateRuntimeNavigationSettings({ autoScrollMatchingLogs: !runtimeNavigationSettings.autoScrollMatchingLogs })}
            className={`px-2 py-1 rounded-md border text-[11px] transition-all ${runtimeNavigationSettings.autoScrollMatchingLogs ? 'border-cyan-500/20 bg-cyan-500/10 text-cyan-300' : 'border-panel-border bg-black/20 text-slate-400'}`}
            data-testid="toggle-runtime-auto-scroll-matching-logs"
          >
            log sync {runtimeNavigationSettings.autoScrollMatchingLogs ? 'on' : 'off'}
          </button>
          {runtimeNavigationSettings.lockHover && hoveredNodeId && (
            <button
              onClick={() => {
                clearRuntimeHoverTarget();
                updateRuntimeNavigationSettings({ lockHover: false });
              }}
              className="px-2 py-1 rounded-md border border-red-500/20 bg-red-500/10 text-[11px] text-red-300 transition-all"
              data-testid="clear-runtime-hover"
            >
              unlock hover #{hoveredNodeId}
            </button>
          )}
        </div>
        <div className="mt-3 rounded-lg border border-panel-border bg-black/20 px-2.5 py-2 text-[10px] leading-5 text-slate-400">
          Click any runtime chip to lock the inspected node without keeping the pointer pressed.
        </div>
        {executionTimeline.scheduledNodeIds.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="text-[10px] uppercase tracking-wide text-slate-500">Scheduled next</span>
            {executionTimeline.scheduledNodeIds.slice(0, 6).map((nodeId) => (
              <button
                key={nodeId}
                onClick={() => requestRuntimeFocus(nodeId, 'graph')}
                className="px-1.5 py-0.5 rounded border border-amber-500/20 text-[10px] text-amber-300 bg-amber-500/10 font-mono hover:bg-amber-500/15 transition-all"
              >
                #{nodeId}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
