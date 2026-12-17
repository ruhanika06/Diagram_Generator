import React, { useState } from 'react';
import {
  Sparkles,
  Play,
  FileCode,
  Network,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  BookOpen,
  AlertTriangle,
} from 'lucide-react';
import CodeEditor from './CodeEditor';
import { SAMPLE_CODE_SNIPPETS } from '../constants/samples';

export default function LeftPanel({
  mode,
  isCollapsed,
  setIsCollapsed,
  style,
  onResizeStart,
  // Text to diagram props
  promptText,
  setPromptText,
  diagramType,
  setDiagramType,
  layoutDirection,
  setLayoutDirection,
  onGenerateDiagram,
  isGenerating,
  // Explain code props
  code,
  setCode,
  activeLineNumber,
  selectedLineRange,
  onLineClick,
  codeLanguage,
  codeLanguages = [{ language: 'python', name: 'Python 3' }],
  onCodeLanguageChange,
  codeViewMode,
  setCodeViewMode,
  onAnalyzeCode,
  isAnalyzing,
  onTraceCode,
  isTracing,
  onExplainCode,
  isExplaining,
  // Error feedback
  errorMessage,
  onClearError,
}) {
  const [selectedCodeSample, setSelectedCodeSample] = useState('');
  const isPython = codeLanguage === 'python';
  const codeActionInProgress = isAnalyzing || isTracing || isExplaining;

  const handleSelectCodeSample = (sample) => {
    setSelectedCodeSample(sample.id);
    setCode(sample.code);
  };

  if (isCollapsed) {
    return (
      <aside className="left-panel-collapsed" aria-label="Expand Controls">
        <button
          onClick={() => setIsCollapsed(false)}
          className="collapse-toggle-btn"
          title="Expand Left Panel"
          aria-label="Expand Left Panel"
        >
          <ChevronRight size={16} />
        </button>
        <div className="vertical-label-rail">
          <span>{mode === 'text' ? 'TEXT TO DIAGRAM' : 'EXPLAIN CODE'}</span>
        </div>
      </aside>
    );
  }

  return (
    <aside className={mode === 'text' ? 'left-panel prompt-panel' : 'left-panel'} aria-label="Editor Controls" style={style}>
      <div className="panel-header">
        <div className="flex items-center justify-between w-full">
          <div className="flex items-center gap-2">
            {mode === 'text' ? (
              <Sparkles size={16} className="text-blue-600" />
            ) : (
              <FileCode size={16} className="text-indigo-600" />
            )}
            <h2 className="panel-title">
              {mode === 'text' ? 'Text to Diagram' : 'Code Analysis & Trace'}
            </h2>
          </div>
          <button
            onClick={() => setIsCollapsed(true)}
            className="collapse-toggle-btn"
            title="Collapse Panel (Maximize Canvas)"
            aria-label="Collapse Left Panel"
          >
            <ChevronLeft size={16} />
          </button>
        </div>
      </div>

      <div className="panel-body">
        {/* Error notification banner */}
        {errorMessage && (
          <div className="error-banner">
            <div className="flex items-start gap-2">
              <AlertTriangle size={15} className="text-rose-600 shrink-0 mt-0.5" />
              <div className="flex-1 text-xs text-rose-800 leading-relaxed font-medium">
                {errorMessage}
              </div>
              <button
                onClick={onClearError}
                className="text-rose-500 hover:text-rose-800 text-xs font-bold"
                aria-label="Dismiss error"
              >
                ✕
              </button>
            </div>
          </div>
        )}

        {/* ---------------- MODE: TEXT TO DIAGRAM ---------------- */}
        {mode === 'text' && (
          <div className="prompt-workspace">
            <div className="prompt-composer">
              <label htmlFor="prompt-input" className="section-label">Natural Language Prompt</label>
              <textarea
                id="prompt-input"
                value={promptText}
                onChange={(e) => setPromptText(e.target.value)}
                placeholder="Describe the process, system, or relationships you want to diagram…"
                rows={6}
                className="lucid-textarea"
              />
              <div className="prompt-footer">
                <span className="prompt-count">{promptText?.length || 0} / 10,000</span>
                {promptText && (
                  <button type="button" onClick={() => setPromptText('')} className="prompt-clear">
                    Clear
                  </button>
                )}
              </div>
            </div>

            {/* Diagram Type Selector */}
            <div className="prompt-options">
              <div>
                <label htmlFor="diagram-type-select" className="section-label">
                  Diagram Family
                </label>
                <select
                  id="diagram-type-select"
                  value={diagramType}
                  onChange={(e) => setDiagramType(e.target.value)}
                  className="lucid-select"
                >
                  <option value="">Auto-Detect (ML Model)</option>
                  <option value="flowchart">Flowchart</option>
                  <option value="architecture">Software Architecture</option>
                  <option value="concept_map">Concept Map</option>
                  <option value="sequence_diagram">Sequence Diagram</option>
                  <option value="er_diagram">Entity-Relationship</option>
                  <option value="network_topology">Network Topology</option>
                  <option value="dependency_graph">Dependency / CI-CD</option>
                </select>
              </div>

              <div>
                <label htmlFor="layout-direction-select" className="section-label">
                  Layout Flow
                </label>
                <select
                  id="layout-direction-select"
                  value={layoutDirection}
                  onChange={(e) => setLayoutDirection(e.target.value)}
                  className="lucid-select"
                >
                  <option value="TB">Top to bottom</option>
                  <option value="LR">Left to right</option>
                </select>
              </div>
            </div>

            <button
              id="generate-btn"
              onClick={onGenerateDiagram}
              disabled={isGenerating}
              className="btn-primary w-full"
            >
              {isGenerating ? (
                <>
                  <RotateCcw size={14} className="animate-spin" />
                  <span>Analyzing & Synthesizing...</span>
                </>
              ) : (
                <>
                  <Sparkles size={14} />
                  <span>Generate Diagram</span>
                </>
              )}
            </button>
          </div>
        )}

        {/* ---------------- MODE: EXPLAIN CODE ---------------- */}
        {mode === 'code' && (
          <div className="code-workspace">
            <div className="code-language-card">
              <label htmlFor="code-language-select" className="section-label">Language</label>
              <div className="code-language-field">
                <FileCode size={15} aria-hidden="true" />
                <select
                id="code-language-select"
                className="lucid-select"
                value={codeLanguage}
                disabled={codeActionInProgress}
                onChange={(event) => {
                  setSelectedCodeSample('');
                  onCodeLanguageChange?.(event.target.value);
                }}
              >
                {codeLanguages.map(({ language, name }) => (
                  <option key={language} value={language}>{name}</option>
                ))}
                </select>
              </div>
              <div className="code-language-shortcuts" aria-label="Common languages">
                {codeLanguages.filter(({ language }) => ['python', 'c', 'cpp', 'javascript'].includes(language)).map(({ language, name }) => (
                  <button
                    type="button"
                    key={language}
                    aria-pressed={codeLanguage === language}
                    disabled={codeActionInProgress}
                    onClick={() => {
                      if (language === codeLanguage) return;
                      setSelectedCodeSample('');
                      onCodeLanguageChange?.(language);
                    }}
                  >
                    {language === 'python' ? 'Python' : name}
                  </button>
                ))}
              </div>
            </div>

            {/* View mode toggle */}
            {isPython && (
              <div className="mode-segmented-control code-view-toggle">
                <button
                  onClick={() => setCodeViewMode('cfg')}
                  className={`mode-btn ${
                    codeViewMode === 'cfg'
                      ? 'active'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                  title="Control Flow Graph"
                >
                  CFG
                </button>
                <button
                  onClick={() => setCodeViewMode('call_graph')}
                  className={`mode-btn ${
                    codeViewMode === 'call_graph'
                      ? 'active'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                  title="Function Call Graph"
                >
                  Calls
                </button>
              </div>
            )}

            {/* Code Samples Dropdown */}
            <div className="code-editor-card">
              <div className="code-editor-heading">
                <label htmlFor="code-editor-input" className="section-label">Code Snippet</label>
                <span>{code ? code.split('\n').length : 0} lines</span>
              </div>
              {isPython && <select
                id="code-sample-select"
                aria-label="Python sample"
                value={selectedCodeSample}
                onChange={(e) => {
                  const sample = SAMPLE_CODE_SNIPPETS.find((s) => s.id === e.target.value);
                  if (sample) handleSelectCodeSample(sample);
                }}
                className="lucid-select mb-2"
              >
                <option value="">Select a Python sample...</option>
                {SAMPLE_CODE_SNIPPETS.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.title}
                  </option>
                ))}
              </select>}

              {/* Custom Gutter Code Editor */}
              <CodeEditor
                code={code}
                onChange={setCode}
                activeLineNumber={activeLineNumber}
                selectedLineRange={selectedLineRange}
                onLineClick={onLineClick}
              />
            </div>

            {/* Code Actions Grid */}
            <div className="code-actions">
              <button
                id="analyze-code-btn"
                onClick={onAnalyzeCode}
                disabled={codeActionInProgress || !code.trim()}
                className="btn-secondary"
                title={isPython ? 'Generate Python analysis diagram' : 'Generate a code diagram'}
              >
                {isAnalyzing ? (
                  <RotateCcw size={13} className="animate-spin" />
                ) : (
                  <Network size={13} />
                )}
                <span>{isPython ? (codeViewMode === 'cfg' ? 'Analyze CFG' : 'Call Graph') : 'Generate Code Diagram'}</span>
              </button>

              <button
                id="explain-code-btn"
                onClick={onExplainCode}
                disabled={codeActionInProgress || !code.trim()}
                className="btn-secondary"
                title="Get Pedagogical Explanation"
              >
                {isExplaining ? (
                  <RotateCcw size={13} className="animate-spin" />
                ) : (
                  <BookOpen size={13} />
                )}
                <span>Explain Line</span>
              </button>
            </div>

            {/* Run Execution Trace CTA */}
            <button
              id="trace-code-btn"
              onClick={onTraceCode}
              disabled={codeActionInProgress || !code.trim()}
              className="btn-primary w-full"
              title={isPython ? "Run Python and capture execution state" : "Play through source lines and their explanations"}
            >
              {isTracing ? (
                <>
                  <RotateCcw size={14} className="animate-spin" />
                  <span>{isPython ? "Executing in Sandbox..." : "Preparing walkthrough..."}</span>
                </>
              ) : (
                <>
                  <Play size={14} fill="currentColor" />
                  <span>{isPython ? "Run Sandbox Trace" : "Play Walkthrough"}</span>
                </>
              )}
            </button>
          </div>
        )}
      </div>

      {!isCollapsed && onResizeStart && (
        <div
          className="resize-handle-left"
          onMouseDown={onResizeStart}
          title="Drag to resize panel"
        />
      )}
    </aside>
  );
}
