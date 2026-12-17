import React, { useRef, useMemo, useEffect, useState } from 'react';
import {
  ReactFlow,
  MiniMap,
  Controls,
  Background,
  BackgroundVariant,
  useReactFlow,
  useNodesInitialized,
  MarkerType,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import {
  FlowchartNode,
  ArchitectureNode,
  ConceptNode,
  CodeNode,
  SequenceNode,
  ERNode,
  NetworkNode,
  DependencyNode,
} from './CustomNodes';
import { LabeledEdge } from './CustomEdges';
import {
  Plus,
  Trash2,
  Maximize2,
  RefreshCw,
  ZoomIn,
  ZoomOut,
  Map,
  Sparkles,
  Diamond,
  Box,
  Pencil,
  Database,
} from 'lucide-react';

export default function DiagramCanvas({
  nodes,
  edges,
  onNodesChange,
  onEdgesChange,
  onConnect,
  onNodeClick,
  onEdgeClick,
  onPaneClick,
  selectedNode,
  selectedEdge,
  onAddNode,
  onDeleteSelected,
  onAutoLayout,
  onNodeDragStop,
  fitRevision = 0,
  isPreview = false,
  setIsPreview,
}) {
  const { fitView, getViewport, setViewport, zoomIn, zoomOut } = useReactFlow();
  const [showMinimap, setShowMinimap] = useState(true);
  const initialized = useNodesInitialized();
  const lastFit = useRef(-1);
  const editingViewport = useRef(null);
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const motionDuration = reducedMotion ? 0 : 200;

  // Keep the graph mounted. Fit it for preview, then restore the editing viewport.
  useEffect(() => {
    if (isPreview) {
      editingViewport.current ??= getViewport();
      if (initialized) fitView({ padding: 0.24, maxZoom: 1.2 });
    } else if (editingViewport.current) {
      const previous = editingViewport.current;
      editingViewport.current = null;
      setViewport(previous);
    }
  }, [fitView, getViewport, initialized, isPreview, setViewport]);

  // Auto-fit only when a new document arrives or the layout is explicitly reset.
  useEffect(() => {
    if (isPreview || !initialized || lastFit.current === fitRevision) return;
    lastFit.current = fitRevision;
    fitView({ padding: 0.14, minZoom: 0.78, maxZoom: 1.25 });
  }, [fitView, fitRevision, initialized, isPreview]);

  const nodeTypes = useMemo(
    () => ({
      flowchart: FlowchartNode,
      process: FlowchartNode,
      architecture: ArchitectureNode,
      concept: ConceptNode,
      concept_map: ConceptNode,
      code: CodeNode,
      code_flow: CodeNode,
      sequence: SequenceNode,
      sequence_diagram: SequenceNode,
      er: ERNode,
      er_diagram: ERNode,
      network: NetworkNode,
      network_topology: NetworkNode,
      dependency: DependencyNode,
      dependency_graph: DependencyNode,
    }),
    []
  );

  const edgeTypes = useMemo(
    () => ({
      labeled: LabeledEdge,
    }),
    []
  );

  const displayEdges = useMemo(() => edges.map((edge) => {
    const connected = selectedNode && (edge.source === selectedNode.id || edge.target === selectedNode.id);
    const highlighted = Boolean(connected || edge.id === selectedEdge?.id || edge.selected);
    const color = edge.data?.metadata?.cycle ? '#f291a6' : highlighted ? '#a9ddff' : '#708dae';
    return {
      ...edge,
      data: { ...edge.data, highlighted },
      markerEnd: edge.data?.bidirectional ? undefined : {
        type: MarkerType.ArrowClosed,
        width: 19,
        height: 19,
        color,
      },
    };
  }), [edges, selectedNode, selectedEdge]);

  return (
    <div className={`canvas-container relative w-full h-full flex-1 overflow-hidden ${isPreview ? 'is-preview' : ''}`}>
      {setIsPreview && (
        <button
          type="button"
          className="preview-toggle"
          aria-pressed={isPreview}
          onClick={() => setIsPreview(!isPreview)}
        >
          {isPreview ? <Pencil size={14} /> : <Box size={15} />}
          {isPreview ? 'Back to editing' : '3D Preview'}
        </button>
      )}
      <div className="canvas-floating-toolbar" inert={isPreview || undefined}>
        <div className="flex items-center gap-1">
          <button
            onClick={() => onAddNode('process')}
            className="canvas-tool-btn"
            title="Add Process Step"
          >
            <Plus size={14} className="text-blue-600" />
            <span>Step</span>
          </button>
          <button
            onClick={() => onAddNode('decision')}
            className="canvas-tool-btn"
            title="Add Decision Diamond"
          >
            <Diamond size={13} className="text-amber-600" />
            <span>Decision</span>
          </button>
          <button
            onClick={() => onAddNode('database')}
            className="canvas-tool-btn"
            title="Add Database Node"
          >
            <Database size={13} className="text-sky-600" />
            <span>Data</span>
          </button>
        </div>

        <div className="toolbar-separator" />

        <div className="flex items-center gap-1">
          <button
            onClick={onAutoLayout}
            className="canvas-tool-btn"
            title="Auto-organize Layout"
          >
            <RefreshCw size={13} />
            <span>Auto Layout</span>
          </button>
          <button
            onClick={() => fitView({ padding: 0.18, maxZoom: 1.4, duration: motionDuration })}
            className="canvas-tool-btn"
            title="Fit Diagram to View"
          >
            <Maximize2 size={13} />
            <span>Fit</span>
          </button>
          <button
            onClick={() => zoomIn({ duration: motionDuration })}
            className="canvas-tool-icon-btn"
            title="Zoom In"
          >
            <ZoomIn size={14} />
          </button>
          <button
            onClick={() => zoomOut({ duration: motionDuration })}
            className="canvas-tool-icon-btn"
            title="Zoom Out"
          >
            <ZoomOut size={14} />
          </button>
          <button
            onClick={() => setShowMinimap((v) => !v)}
            className={`canvas-tool-icon-btn ${showMinimap ? 'active' : ''}`}
            title="Toggle Minimap"
            aria-pressed={showMinimap}
          >
            <Map size={14} />
          </button>
        </div>

        {(selectedNode || selectedEdge) && (
          <>
            <div className="toolbar-separator" />
            <button
              onClick={onDeleteSelected}
              className="canvas-tool-btn text-rose-600 hover:bg-rose-50 border-rose-200"
              title="Delete Selected Item (Delete/Backspace)"
            >
              <Trash2 size={13} />
              <span>Delete</span>
            </button>
          </>
        )}
      </div>

      {/* Empty State Welcome Card */}
      {(!nodes || nodes.length === 0) && !isPreview && (
        <div className="canvas-empty-state">
          <div className="empty-state-card">
            <div className="empty-state-icon-wrap">
              <Sparkles size={24} className="text-blue-600" />
            </div>
            <h3 className="empty-state-title">Diagram Workspace Ready</h3>
            <p className="empty-state-desc">
              Enter a description in the left panel to automatically generate flowcharts, architectures, sequence diagrams, ER schemas, and dependency graphs.
            </p>
            <div className="empty-state-actions">
              <button
                onClick={() => onAddNode('process')}
                className="btn btn-secondary text-xs"
              >
                <Plus size={14} />
                <span>Add Node Manually</span>
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="diagram-plane" inert={isPreview || undefined}>
        <ReactFlow
          nodes={nodes}
          edges={displayEdges}
          onNodesChange={onNodesChange}
          onNodeDragStop={onNodeDragStop}
          nodesDraggable={!isPreview}
          nodesConnectable={!isPreview}
          elementsSelectable={!isPreview}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={onNodeClick}
          onEdgeClick={onEdgeClick}
          onPaneClick={onPaneClick}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          minZoom={0.2}
          maxZoom={2.5}
          connectionLineStyle={{ stroke: '#a9ddff', strokeWidth: 2 }}
        >
          <Controls
            position="bottom-right"
            showInteractive={false}
            className="canvas-flow-controls"
          />
          {showMinimap && (
            <MiniMap
              position="bottom-left"
              nodeColor={(n) => {
                if (n.type === 'code') return '#779abb';
                if (n.type === 'architecture') return '#a99cec';
                if (n.type === 'er') return '#0284c7';
                if (n.type === 'network') return '#059669';
                return '#9bc9ed';
              }}
              className="canvas-minimap"
            />
          )}
          <Background variant={BackgroundVariant.Dots} gap={24} size={1.2} color="#7fadd3" />
        </ReactFlow>
      </div>
    </div>
  );
}
