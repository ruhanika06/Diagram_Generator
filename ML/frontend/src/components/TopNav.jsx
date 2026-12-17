import React, { useState, useEffect, useRef } from 'react';
import {
  Share2,
  RefreshCw,
  Download,
  Upload,
  Undo2,
  Redo2,
  Maximize2,
  FileCode,
  FileText,
  CheckCircle2,
  AlertCircle,
  FileJson,
  Image as ImageIcon,
} from 'lucide-react';

export default function TopNav({
  mode,
  setMode,
  title,
  setTitle,
  isDirty,
  onExport,
  onImport,
  onUndo,
  onRedo,
  canUndo,
  canRedo,
  onFitView,
  backendOnline,
  onShare,
  onCheckApi,
  checkingApi,
}) {
  const [showExportMenu, setShowExportMenu] = useState(false);
  const dropdownRef = useRef(null);

  // Close dropdown on outside click
  useEffect(() => {
    function handleClickOutside(event) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowExportMenu(false);
      }
    }
    if (showExportMenu) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [showExportMenu]);

  return (
    <header className="top-nav">
      <div className="workspace-identity">
        <button type="button" className="brand-logo share-diagram" onClick={onShare}
          title="Share diagram JSON or download a shareable copy" aria-label="Share diagram">
          <Share2 size={16} />
        </button>
        <input
          type="text"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          className="doc-title-input"
          placeholder="Untitled Diagram"
          aria-label="Diagram title"
          title="Rename diagram"
        />
        <div className="workspace-status">
          <button type="button" onClick={() => onExport?.('json')}
            className={`status-pill ${isDirty ? 'status-modified' : 'status-clean'}`}
            title="Download a JSON copy of this diagram">
            <Download size={12} />
            {isDirty ? 'Modified · Save' : 'Save JSON'}
          </button>
          <button type="button" onClick={onCheckApi} disabled={checkingApi}
            className={`status-pill ${backendOnline ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-rose-50 text-rose-700 border-rose-200'}`}
            title="Recheck the diagram generation API connection" aria-live="polite">
            <RefreshCw size={12} className={checkingApi ? 'animate-spin' : undefined} />
            {checkingApi ? 'Checking…' : backendOnline ? 'API Online' : 'API Offline'}
          </button>
        </div>
      </div>

      {/* Central Mode Switcher (Lucidchart-inspired dual workspace) */}
      <div className="mode-segmented-control" role="tablist">
        <button
          onClick={() => setMode('text')}
          className={`mode-btn ${mode === 'text' ? 'active' : ''}`}
          role="tab"
          aria-selected={mode === 'text'}
        >
          <FileText size={14} />
          <span>Text to Diagram</span>
        </button>
        <button
          onClick={() => setMode('code')}
          className={`mode-btn ${mode === 'code' ? 'active' : ''}`}
          role="tab"
          aria-selected={mode === 'code'}
        >
          <FileCode size={14} />
          <span>Explain Code</span>
        </button>
      </div>

      {/* Action Controls & Export */}
      <div className="flex items-center gap-2">
        <div className="flex items-center bg-slate-100 rounded-md p-0.5 border border-slate-200">
          <button
            onClick={onUndo}
            disabled={!canUndo}
            className="icon-action-btn"
            title="Undo (Ctrl+Z)"
            aria-label="Undo"
          >
            <Undo2 size={14} />
          </button>
          <button
            onClick={onRedo}
            disabled={!canRedo}
            className="icon-action-btn"
            title="Redo (Ctrl+Y)"
            aria-label="Redo"
          >
            <Redo2 size={14} />
          </button>
        </div>

        <button
          onClick={onFitView}
          className="icon-action-btn border border-slate-200"
          title="Fit to View (F)"
          aria-label="Fit to View"
        >
          <Maximize2 size={14} />
        </button>

        <label className="import-action-btn" title="Import Diagram JSON">
          <Upload size={14} />
          <span>Import</span>
          <input
            type="file"
            accept=".json"
            onChange={onImport}
            aria-label="Import Diagram JSON"
          />
        </label>

        <div className="relative" ref={dropdownRef}>
          <button
            onClick={() => setShowExportMenu(!showExportMenu)}
            className="export-primary-btn"
            aria-expanded={showExportMenu}
            aria-haspopup="true"
          >
            <Download size={14} />
            <span>Export</span>
          </button>

          {showExportMenu && (
            <div className="export-dropdown-menu" role="menu">
              <button
                onClick={() => {
                  onExport('png');
                  setShowExportMenu(false);
                }}
                className="dropdown-item flex items-center gap-2"
                role="menuitem"
              >
                <ImageIcon size={14} className="text-slate-500" />
                <span>PNG Image (.png)</span>
              </button>
              <button
                onClick={() => {
                  onExport('svg');
                  setShowExportMenu(false);
                }}
                className="dropdown-item flex items-center gap-2"
                role="menuitem"
              >
                <ImageIcon size={14} className="text-slate-500" />
                <span>SVG Vector (.svg)</span>
              </button>
              <div className="dropdown-divider" />
              <button
                onClick={() => {
                  onExport('json');
                  setShowExportMenu(false);
                }}
                className="dropdown-item flex items-center gap-2 font-medium text-blue-600"
                role="menuitem"
              >
                <FileJson size={14} className="text-blue-600" />
                <span>Diagram IR JSON (.json)</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
