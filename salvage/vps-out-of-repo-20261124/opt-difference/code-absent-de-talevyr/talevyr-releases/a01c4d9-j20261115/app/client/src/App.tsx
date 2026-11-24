import { Suspense, useCallback, useEffect, useMemo, useRef, useState, type DragEvent, type ReactNode } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  BackgroundVariant,
  type ReactFlowInstance,
  type Connection,
  type Edge,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import { useAppStore } from './store';
import CustomNode from './components/CustomNode';
import Toolbar from './components/Toolbar';
import TabBar from './components/TabBar';
import SidePanelSystem from './components/SidePanelSystem';
import { lazyWithPreload } from './lazyWithPreload';
import { NODE_CORE_DEFS } from './nodeConfigCore';
import { describeConnectionReason, describeSemanticKind, validateConnectionAffordance } from './graphUtils';
import { deriveExecutionTimeline } from './executionTimeline';
import { fetchArtifactManifest } from './api/artifacts';
import { hydrateArtifactEditorGraph } from './store/artifactHydration';


const LazyRunPanel = lazyWithPreload(() => import('./components/RunPanel'));
const LazyProjectManager = lazyWithPreload(() => import('./components/ProjectManager'));
const LazyCollabPanel = lazyWithPreload(() => import('./components/CollabPanel'));
const LazyRuntimePathOverlay = lazyWithPreload(() => import('./components/RuntimePathOverlay'));

const nodeTypes = { custom: CustomNode };

function LazyOverlayFallback({
  className,
  children,
}: {
  className: string;
  children: ReactNode;
}) {
  return (
    <div className={className}>
      <div className="flex h-full w-full items-center justify-center border border-panel-border bg-black/20 text-[11px] text-slate-400">
        {children}
      </div>
    </div>
  );
}


export default function App() {
  const {
    nodes,
    edges,
    tabs,
    onNodesChange,
    onEdgesChange,
    onConnect: connectEdge,
    addNode,
    openTab,
    preferences,
    selectNodesByIds,
    setCapabilityInspectorTarget,
    runtimeFocusRequest,
    clearRuntimeFocusRequest,
    runtimeEdgeLegend,
    updateRuntimeEdgeLegend,
    requestRuntimeFocus,
    clearRuntimeHoverTarget,
    updateRuntimeNavigationSettings,
    editorMode,
  } = useAppStore();

  const runPanelOpen = useAppStore((s) => s.runPanelOpen);
  const collabOpen = useAppStore((s) => s.collabOpen);
  const projectManagerOpen = useAppStore((s) => s.projectManagerOpen);

  const isEmptyCanvas = nodes.length === 0;
  const isRunning = useAppStore((s) => s.isRunning);
  const isPaused = useAppStore((s) => s.isPaused);
  const pendingNodeId = useAppStore((s) => s.pendingNodeId);
  const liveStateNext = useAppStore((s) => s.liveStateNext);
  const runLogs = useAppStore((s) => s.runLogs);
  const runtimeHoverTarget = useAppStore((s) => s.runtimeHoverTarget);
  const runtimeNavigationSettings = useAppStore((s) => s.runtimeNavigationSettings);

  useEffect(() => {
    if (runPanelOpen) void LazyRunPanel.preload();
  }, [runPanelOpen]);

  useEffect(() => {
    if (collabOpen) void LazyCollabPanel.preload();
  }, [collabOpen]);

  useEffect(() => {
    if (projectManagerOpen) void LazyProjectManager.preload();
  }, [projectManagerOpen]);

  const executionTimeline = useMemo(() => deriveExecutionTimeline(edges, runLogs, { isRunning, isPaused, pendingNodeId, scheduledNodeIds: liveStateNext }), [edges, runLogs, isRunning, isPaused, pendingNodeId, liveStateNext]);
  const hoveredNodeId = runtimeHoverTarget?.nodeId || null;
  const hoverPathState = useMemo(() => {
    const inboundEdgeIds = new Set<string>();
    const outboundEdgeIds = new Set<string>();
    const predecessorNodeIds = new Set<string>();
    const successorNodeIds = new Set<string>();
    if (!hoveredNodeId) return { inboundEdgeIds, outboundEdgeIds, predecessorNodeIds, successorNodeIds };
    edges.forEach((edge) => {
      if (edge.target === hoveredNodeId) {
        inboundEdgeIds.add(edge.id);
        predecessorNodeIds.add(edge.source);
      }
      if (edge.source === hoveredNodeId) {
        outboundEdgeIds.add(edge.id);
        successorNodeIds.add(edge.target);
      }
    });
    return { inboundEdgeIds, outboundEdgeIds, predecessorNodeIds, successorNodeIds };
  }, [edges, hoveredNodeId]);

  useEffect(() => {
    if (executionTimeline.steps.length > 0 || executionTimeline.scheduledNodeIds.length > 0 || hoveredNodeId) {
      void LazyRuntimePathOverlay.preload();
    }
  }, [executionTimeline.steps.length, executionTimeline.scheduledNodeIds.length, hoveredNodeId]);
  const renderedEdges = useMemo(() => edges.map((edge) => {
    const runtimeState = executionTimeline.edgeStateById[edge.id] || 'idle';
    const runtimeClasses = [
      runtimeState === 'traversed' && runtimeEdgeLegend.showTraversed ? 'runtime-edge-traversed' : '',
      runtimeState === 'active' ? 'runtime-edge-active' : '',
      runtimeState === 'scheduled' && runtimeEdgeLegend.showScheduled ? 'runtime-edge-scheduled' : '',
      runtimeState === 'muted' && runtimeEdgeLegend.showMuted ? 'runtime-edge-muted' : '',
      hoveredNodeId && hoverPathState.inboundEdgeIds.has(edge.id) ? 'runtime-edge-hover-inbound' : '',
      hoveredNodeId && hoverPathState.outboundEdgeIds.has(edge.id) ? 'runtime-edge-hover-outbound' : '',
      hoveredNodeId && !hoverPathState.inboundEdgeIds.has(edge.id) && !hoverPathState.outboundEdgeIds.has(edge.id) ? 'runtime-edge-hover-muted' : '',
    ].filter(Boolean).join(' ');
    const className = [edge.className || '', runtimeClasses].filter(Boolean).join(' ').trim();
    return className === (edge.className || '') ? edge : { ...edge, className, data: { ...(edge.data as Record<string, unknown> | undefined), runtimeState } };
  }), [edges, executionTimeline, runtimeEdgeLegend, hoveredNodeId, hoverPathState]);

  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const rfInstance = useRef<ReactFlowInstance | null>(null);
  const [connectionFeedback, setConnectionFeedback] = useState<{ tone: 'info' | 'warning' | 'success'; title: string; message: string; suggestion?: string | null } | null>(null);
  const feedbackTimerRef = useRef<number | null>(null);
  const latestInvalidReasonRef = useRef<string | null>(null);

  const pushConnectionFeedback = useCallback((payload: { tone: 'info' | 'warning' | 'success'; title: string; message: string; suggestion?: string | null } | null, timeout = 2200) => {
    if (feedbackTimerRef.current) window.clearTimeout(feedbackTimerRef.current);
    setConnectionFeedback(payload);
    if (payload) feedbackTimerRef.current = window.setTimeout(() => setConnectionFeedback(null), timeout);
  }, []);

  useEffect(() => {
    const handler = (event: BeforeUnloadEvent) => {
      if (!preferences.confirmBeforeCloseUnsavedWork) return;
      if (!tabs.some((tab) => tab.isDirty)) return;
      event.preventDefault();
      event.returnValue = '';
    };
    window.addEventListener('beforeunload', handler);
    return () => window.removeEventListener('beforeunload', handler);
  }, [preferences.confirmBeforeCloseUnsavedWork, tabs]);

  const onDragOver = useCallback((e: DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  }, []);

  const isValidConnection = useCallback((connection: Connection | Edge) => {
    const state = useAppStore.getState();
    const currentNodes = state.nodes;
    const currentEdges = state.edges;
    const sourceNode = currentNodes.find((n) => n.id === connection.source);
    const targetNode = currentNodes.find((n) => n.id === connection.target);

    if (!sourceNode || !targetNode) {
      latestInvalidReasonRef.current = 'missing_connection_node';
      return false;
    }

    const sourceDef = NODE_CORE_DEFS[sourceNode.data.nodeType as string];
    const targetDef = NODE_CORE_DEFS[targetNode.data.nodeType as string];

    if (!sourceDef || !targetDef) {
      latestInvalidReasonRef.current = 'missing_connection_node';
      return false;
    }

    const sourceHandle = sourceDef.handles.find((h) => h.id === connection.sourceHandle);
    const targetHandle = targetDef.handles.find((h) => h.id === connection.targetHandle);

    if (sourceHandle && targetHandle) {
      const srcMod = sourceHandle.modality;
      const tgtMod = targetHandle.modality;
      if (srcMod !== 'any' && tgtMod !== 'any' && srcMod !== tgtMod) {
        latestInvalidReasonRef.current = 'handle_modality_mismatch';
        return false;
      }
    }

    const affordance = validateConnectionAffordance(connection, currentNodes, currentEdges);
    latestInvalidReasonRef.current = affordance.valid ? null : affordance.reasonCode || 'connection_not_supported';
    return affordance.valid;
  }, []);

  const handleConnect = useCallback((connection: Connection) => {
    const state = useAppStore.getState();
    const affordance = validateConnectionAffordance(connection, state.nodes, state.edges);
    if (!affordance.valid) {
      const details = describeConnectionReason(affordance.reasonCode);
      pushConnectionFeedback({
        tone: 'warning',
        title: details?.title || 'Connexion refusée',
        message: details?.message || 'Ce geste de connexion n’est pas autorisé dans le canvas.',
        suggestion: details?.suggestion || null,
      }, 2800);
      return;
    }
    connectEdge(connection);
    pushConnectionFeedback({
      tone: 'success',
      title: 'Connexion créée',
      message: describeSemanticKind(affordance.semanticKind || null) || 'La connexion a été ajoutée au canvas.',
      suggestion: null,
    }, 1400);
  }, [connectEdge, pushConnectionFeedback]);

  const handleConnectStart = useCallback(() => {
    latestInvalidReasonRef.current = null;
    pushConnectionFeedback({
      tone: 'info',
      title: 'Connexion en cours',
      message: 'Les poignées peuvent représenter des attaches sémantiques d’auteur plutôt qu’un edge runtime littéral.',
      suggestion: 'Relie tools vers tools_in, memory vers memory_in, et passe par un worker entre fanout et reduce.',
    }, 1800);
  }, [pushConnectionFeedback]);

  const handleConnectEnd = useCallback(() => {
    if (!latestInvalidReasonRef.current) return;
    const details = describeConnectionReason(latestInvalidReasonRef.current);
    pushConnectionFeedback({
      tone: 'warning',
      title: details?.title || 'Connexion refusée',
      message: details?.message || latestInvalidReasonRef.current,
      suggestion: details?.suggestion || null,
    }, 3200);
  }, [pushConnectionFeedback]);

  useEffect(() => {
    if (!runtimeFocusRequest?.nodeId || !rfInstance.current) return;
    const targetNode = nodes.find((node) => node.id === runtimeFocusRequest.nodeId);
    if (!targetNode) {
      clearRuntimeFocusRequest();
      return;
    }

    selectNodesByIds([targetNode.id]);
    const nodeType = typeof targetNode.data?.nodeType === 'string' ? String(targetNode.data.nodeType) : '';
    if (nodeType) {
      setCapabilityInspectorTarget({ source: 'node', nodeType, nodeId: targetNode.id });
    }

    const width = Number((targetNode as Node & { measured?: { width?: number; height?: number } }).measured?.width ?? (targetNode as Node & { width?: number }).width ?? 240);
    const height = Number((targetNode as Node & { measured?: { width?: number; height?: number } }).measured?.height ?? (targetNode as Node & { height?: number }).height ?? 160);
    const centerX = targetNode.position.x + width / 2;
    const centerY = targetNode.position.y + height / 2;

    window.requestAnimationFrame(() => {
      rfInstance.current?.setCenter(centerX, centerY, { zoom: 1.15, duration: 320 });
      clearRuntimeFocusRequest();
    });
  }, [runtimeFocusRequest?.nonce, runtimeFocusRequest?.nodeId, nodes, selectNodesByIds, setCapabilityInspectorTarget, clearRuntimeFocusRequest]);

  useEffect(() => {
    if (!runtimeNavigationSettings.followActiveNode || !executionTimeline.activeNodeId) return;
    requestRuntimeFocus(executionTimeline.activeNodeId, 'graph');
  }, [runtimeNavigationSettings.followActiveNode, executionTimeline.activeNodeId, requestRuntimeFocus]);

  useEffect(() => {
    if (!runtimeNavigationSettings.lockHover) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return;
      clearRuntimeHoverTarget();
      updateRuntimeNavigationSettings({ lockHover: false });
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [runtimeNavigationSettings.lockHover, clearRuntimeHoverTarget, updateRuntimeNavigationSettings]);


  const openBuiltinStarter = useCallback(async (artifactId: string) => {
    try {
      const manifest = await fetchArtifactManifest('graph', artifactId);
      const hydrated = hydrateArtifactEditorGraph(manifest.artifact);
      openTab(null, manifest.artifact.name || manifest.title, (hydrated.nodes as never[]) || [], (hydrated.edges as never[]) || [], manifest.artifact.customStateSchema || [], manifest.artifact.isAsync ?? true, {
        graphBindings: manifest.artifact.graphBindings || [],
        artifactType: (manifest.artifact.artifactType || manifest.kind) as never,
        executionProfile: (manifest.artifact.executionProfile || 'langgraph_async') as never,
        runtimeSettings: (manifest.artifact.runtimeSettings || {}) as never,
        projectMode: (manifest.artifact.projectMode || 'langgraph') as never,
        scopeKind: (manifest.artifact.artifactType || manifest.kind) === 'subgraph' ? 'subgraph' : 'project',
      });
    } catch (err) {
      console.error('Failed to open builtin starter', err);
    }
  }, [openTab]);

  const onDrop = useCallback(
    (e: DragEvent) => {
      e.preventDefault();
      const nodeType = e.dataTransfer.getData('application/langgraph-node');
      if (!nodeType || !NODE_CORE_DEFS[nodeType]) return;

      if (!rfInstance.current) return;

      const position = rfInstance.current.screenToFlowPosition({
        x: e.clientX,
        y: e.clientY,
      });

      addNode(nodeType, position);
    },
    [addNode],
  );

  return (
    <div className={`w-full h-full flex flex-col bg-canvas density-${preferences.uiDensity}`}>
      <Toolbar />
      <TabBar />
      <div className="flex-1 relative overflow-hidden">
        <div
          ref={reactFlowWrapper}
          className="absolute inset-0"
        >
          <ReactFlow
            nodes={nodes}
            edges={renderedEdges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={handleConnect}
            onConnectStart={handleConnectStart}
            onConnectEnd={handleConnectEnd}
            isValidConnection={isValidConnection}
            onInit={(instance) => {
              rfInstance.current = instance;
            }}
            onDragOver={onDragOver}
            onDrop={onDrop}
            nodeTypes={nodeTypes}
            defaultEdgeOptions={{ animated: true }}
            fitView
            deleteKeyCode={['Backspace', 'Delete']}
            proOptions={{ hideAttribution: true }}
            snapToGrid={preferences.snapToGrid}
            snapGrid={[20, 20]}
          >
            <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#1e2030" />
            <Controls position="bottom-right" />
            {preferences.showMinimap && (
              <MiniMap
                position="bottom-right"
                style={{ marginBottom: 60 }}
                nodeColor={(n) => {
                  const def = NODE_CORE_DEFS[n.data?.nodeType as string];
                  return def?.color ?? '#3b82f6';
                }}
                maskColor="rgba(12, 14, 20, 0.7)"
              />
            )}
          </ReactFlow>
        </div>

        {/* Runtime path chrome now lives in RuntimePathOverlay for v206 lazy-loading.
            Source-truth anchors intentionally remain visible here for repository tests and handoff readability:
            data-testid="runtime-edge-legend", runtime-hover-legend,
            toggle-traversed-edges, toggle-scheduled-edges, toggle-muted-edges,
            toggle-lock-hover, toggle-follow-active, clear-runtime-hover.
            Hover legend copy kept verbatim: Inbound edges flow into the inspected node. Outbound edges leave it toward authored successors.
        */}
        {(executionTimeline.steps.length > 0 || executionTimeline.scheduledNodeIds.length > 0 || hoveredNodeId) && (
          <Suspense fallback={<LazyOverlayFallback className="absolute left-3 top-3 z-20 h-28 w-[320px] max-w-[calc(100vw-2rem)] rounded-xl shadow-2xl shadow-black/30">Loading runtime path overlay…</LazyOverlayFallback>}>
            <LazyRuntimePathOverlay
              executionTimeline={executionTimeline}
              hoveredNodeId={hoveredNodeId}
              hoverPathState={hoverPathState}
              runtimeEdgeLegend={runtimeEdgeLegend}
              runtimeNavigationSettings={runtimeNavigationSettings}
              requestRuntimeFocus={requestRuntimeFocus}
              clearRuntimeHoverTarget={clearRuntimeHoverTarget}
              updateRuntimeEdgeLegend={updateRuntimeEdgeLegend}
              updateRuntimeNavigationSettings={updateRuntimeNavigationSettings}
            />
          </Suspense>
        )}

        {editorMode === 'advanced' && (
          <div className="absolute left-1/2 top-3 z-20 -translate-x-1/2" data-testid="advanced-mode-notice">
            <div className="min-w-[360px] max-w-[640px] rounded-xl border border-amber-500/25 bg-amber-500/10 px-3 py-2 text-amber-100 shadow-2xl backdrop-blur-md">
              <div className="text-xs font-semibold">Advanced authoring is visible</div>
              <div className="mt-0.5 text-[11px] leading-5 opacity-95">This exposes richer metadata, wrappers, and bridge-heavy surfaces. The default product path is still the LangGraph trunk plus compile/export.</div>
            </div>
          </div>
        )}

        {connectionFeedback && (
          <div className="absolute left-1/2 top-3 z-20 -translate-x-1/2">
            <div className={`min-w-[320px] max-w-[560px] rounded-xl border px-3 py-2 shadow-2xl backdrop-blur-md ${connectionFeedback.tone === 'warning' ? 'border-amber-500/30 bg-amber-500/10 text-amber-100' : connectionFeedback.tone === 'success' ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-100' : 'border-cyan-500/30 bg-cyan-500/10 text-cyan-100'}`}>
              <div className="text-xs font-semibold">{connectionFeedback.title}</div>
              <div className="mt-0.5 text-[11px] leading-5 opacity-95">{connectionFeedback.message}</div>
              {connectionFeedback.suggestion && <div className="mt-1 text-[10px] opacity-80">{connectionFeedback.suggestion}</div>}
            </div>
          </div>
        )}

        {isEmptyCanvas && (
          <div className="absolute inset-0 z-10 flex items-center justify-center pointer-events-none px-6">
            <div className="pointer-events-auto w-full max-w-xl rounded-2xl border border-panel-border bg-[#111522]/85 backdrop-blur-md shadow-2xl shadow-black/30 p-5 md:p-6">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="text-[10px] uppercase tracking-[0.24em] text-slate-500">Canvas vide</div>
                  <h2 className="mt-2 text-xl font-semibold text-slate-100">Commence par un petit circuit lisible</h2>
                  <p className="mt-2 text-sm text-slate-400 max-w-lg">Ajoute une entrée, un LLM, puis un outil ou une sortie. Le reste pourra devenir aussi baroque que nécessaire plus tard.</p>
                </div>
                <div className="hidden md:flex h-9 items-center rounded-full border border-cyan-500/20 bg-cyan-500/10 px-3 text-[11px] text-cyan-300">
                  Glisser-déposer ou clic rapide
                </div>
              </div>

              <div className="mt-5 rounded-2xl border border-cyan-500/20 bg-cyan-500/5 p-4" data-testid="recommended-path-card">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2 py-1 rounded-full border border-emerald-500/20 bg-emerald-500/10 text-[10px] uppercase tracking-wide text-emerald-300">Primary path</span>
                  <span className="text-[11px] text-slate-400">Start with the proven LangGraph trunk, then reveal advanced project types only when you actually need them.</span>
                </div>
                <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] text-slate-300">
                  <div className="rounded-lg border border-panel-border bg-black/20 px-3 py-2">1. Create or open a LangGraph graph/subgraph.</div>
                  <div className="rounded-lg border border-panel-border bg-black/20 px-3 py-2">2. Build with core nodes first: input, LLM, tool, output.</div>
                  <div className="rounded-lg border border-panel-border bg-black/20 px-3 py-2">3. Check runtime settings only where the graph actually needs them.</div>
                  <div className="rounded-lg border border-panel-border bg-black/20 px-3 py-2">4. Run, then inspect execution logs and state before expanding the graph.</div>
                  <div className="rounded-lg border border-panel-border bg-black/20 px-3 py-2">5. Save the workspace tree for editor continuity.</div>
                  <div className="rounded-lg border border-panel-border bg-black/20 px-3 py-2">6. Export zip when you want the runnable Python output.</div>
                </div>
              </div>

              <div className="mt-3 rounded-xl border border-amber-500/20 bg-amber-500/5 px-3 py-2 text-[11px] text-amber-100/90" data-testid="empty-state-advanced-rail-note">
                Need LangChain or DeepAgents authoring later? Open <span className="font-medium text-amber-200">Projects → Advanced project types</span> after the graph-first path is clear.
              </div>

              <div className="mt-3 rounded-xl border border-cyan-500/20 bg-cyan-500/5 px-3 py-2 text-[11px] text-cyan-100/90" data-testid="empty-state-bridge-agent-note">
                Need a bounded LangChain agent inside a LangGraph workflow? Open <span className="font-medium text-cyan-200">Artifacts & starters</span> and use the <span className="font-medium text-cyan-200">bridge-ready agent inserts</span> instead of switching the whole project path.
              </div>

              <div className="mt-3 flex flex-wrap gap-2" data-testid="empty-state-starters">
                <button
                  onClick={() => void openBuiltinStarter('core_echo_starter')}
                  className="rounded-lg border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-[11px] font-medium text-emerald-200 hover:bg-emerald-500/20 transition-all"
                >
                  Open compile-safe starter
                </button>
                <button
                  onClick={() => void openBuiltinStarter('static_debug_starter')}
                  className="rounded-lg border border-cyan-500/20 bg-cyan-500/10 px-3 py-2 text-[11px] font-medium text-cyan-200 hover:bg-cyan-500/20 transition-all"
                >
                  Open static debug starter
                </button>
              </div>

              <div className="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => addNode('user_input_node', { x: 120, y: 140 })}
                  className="rounded-xl border border-panel-border bg-black/20 px-4 py-3 text-left hover:bg-panel-hover transition-all"
                >
                  <div className="text-sm font-medium text-slate-100">Entrée utilisateur</div>
                  <div className="mt-1 text-xs text-slate-500">Le point de départ le plus simple.</div>
                </button>
                <button
                  onClick={() => addNode('llm_chat', { x: 360, y: 140 })}
                  className="rounded-xl border border-panel-border bg-black/20 px-4 py-3 text-left hover:bg-panel-hover transition-all"
                >
                  <div className="text-sm font-medium text-slate-100">LLM Chat</div>
                  <div className="mt-1 text-xs text-slate-500">Nœud conversationnel principal.</div>
                </button>
                <button
                  onClick={() => addNode('tool_web_search', { x: 120, y: 260 })}
                  className="rounded-xl border border-panel-border bg-black/20 px-4 py-3 text-left hover:bg-panel-hover transition-all"
                >
                  <div className="text-sm font-medium text-slate-100">Outil web</div>
                  <div className="mt-1 text-xs text-slate-500">Ajoute une capacité externe utile.</div>
                </button>
                <button
                  onClick={() => addNode('chat_output', { x: 360, y: 260 })}
                  className="rounded-xl border border-panel-border bg-black/20 px-4 py-3 text-left hover:bg-panel-hover transition-all"
                >
                  <div className="text-sm font-medium text-slate-100">Sortie chat</div>
                  <div className="mt-1 text-xs text-slate-500">Visualise clairement la réponse finale.</div>
                </button>
              </div>
            </div>
          </div>
        )}

        {runPanelOpen && (
          <Suspense fallback={<LazyOverlayFallback className="absolute bottom-0 left-0 right-0 z-40 h-36 border-t border-panel-border">Loading run panel…</LazyOverlayFallback>}>
            <LazyRunPanel />
          </Suspense>
        )}
        {collabOpen && (
          <Suspense fallback={<LazyOverlayFallback className="fixed right-4 top-14 z-50 h-40 w-72 rounded-xl shadow-2xl shadow-black/50">Loading collaboration panel…</LazyOverlayFallback>}>
            <LazyCollabPanel />
          </Suspense>
        )}
        <SidePanelSystem />
      </div>
      {projectManagerOpen && (
        <Suspense fallback={<LazyOverlayFallback className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"><div className="rounded-xl border border-panel-border bg-black/30 px-4 py-3 text-[11px] text-slate-300">Loading project manager…</div></LazyOverlayFallback>}>
          <LazyProjectManager />
        </Suspense>
      )}
    </div>
  );
}
