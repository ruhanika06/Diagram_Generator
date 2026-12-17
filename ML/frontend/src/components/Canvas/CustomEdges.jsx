import React, { memo } from 'react';
import { BaseEdge, EdgeLabelRenderer, getSmoothStepPath } from '@xyflow/react';

export const LabeledEdge = memo(({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  style = {},
  markerEnd,
  label,
  selected,
  data,
}) => {
  const highlighted = selected || data?.highlighted;
  let [edgePath, labelX, labelY] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetPosition,
    targetX,
    targetY,
    borderRadius: 8,
  });

  if (data?.sequenceOrder) {
    const offset = 43 + data.sequenceOrder * 64;
    const start = sourceY + offset;
    const end = targetY + offset;
    if (sourceX === targetX) {
      edgePath = `M ${sourceX},${start} h 38 v 24 h -38`;
      labelX = sourceX + 42;
      labelY = start + 12;
    } else {
      edgePath = `M ${sourceX},${start} L ${targetX},${end}`;
      labelX = (sourceX + targetX) / 2;
      labelY = (start + end) / 2;
    }
  }

  return (
    <>
      <BaseEdge
        path={edgePath}
        markerEnd={markerEnd}
        style={{
          ...style,
          strokeDasharray: data?.relType === 'return' ? '6 4' : undefined,
          strokeWidth: highlighted ? 2.6 : 1.65,
          stroke: data?.metadata?.cycle ? '#f291a6' : highlighted ? '#a9ddff' : (style.stroke || '#708dae'),
          filter: highlighted ? 'drop-shadow(0 0 3px #75bcf378)' : undefined,
        }}
      />
      {label && (
        <EdgeLabelRenderer>
          <div
            style={{
              position: 'absolute',
              transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
              pointerEvents: 'all',
            }}
            className={`edge-label-pill ${highlighted ? 'selected' : ''}`}
          >
            {data?.metadata?.guard && <span className="sequence-guard">[{data.metadata.guard}] </span>}
            {label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
});

LabeledEdge.displayName = 'LabeledEdge';
