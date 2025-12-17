'use client';

import { MathJax } from 'better-react-mathjax';
import { getDiagramUrl } from '../lib/api';
import { useState } from 'react';

export default function QuestionViewer({ question, backendUrl, showBoundingBoxes = false }) {
  const [expandedDiagram, setExpandedDiagram] = useState(null);

  return (
    <div className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
      {/* Header with Question Number and Page */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-bold bg-primary-600 text-white">
            Q{question.question_no}
          </span>
          <span className="text-sm text-gray-500">Page {question.page}</span>
        </div>
        {question.id && (
          <span className="text-xs text-gray-400 font-mono">{question.id.slice(0, 8)}</span>
        )}
      </div>

      {/* Question Text */}
      <div className="mb-4">
        <p className="text-gray-800 leading-relaxed whitespace-pre-wrap">
          {question.text}
        </p>
      </div>

      {/* Equations */}
      {question.equations && question.equations.length > 0 && (
        <div className="mb-4 space-y-2">
          <h4 className="text-sm font-semibold text-gray-700 mb-2">Equations:</h4>
          {question.equations.map((eq, index) => (
            <div key={index} className="bg-gray-50 rounded-lg p-3 border border-gray-200">
              <MathJax>
                {`\\[${eq.latex || eq}\\]`}
              </MathJax>
            </div>
          ))}
        </div>
      )}

      {/* Diagrams */}
      {question.diagrams && question.diagrams.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-semibold text-gray-700 mb-2">Diagrams:</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {question.diagrams.map((diagram, index) => {
              const imagePath = typeof diagram === 'string' ? diagram : diagram.image_path;
              const description = typeof diagram === 'object' ? diagram.description : '';
              const imageUrl = getDiagramUrl(imagePath);

              return (
                <div key={index} className="border border-gray-200 rounded-lg overflow-hidden hover:border-primary-400 transition-colors">
                  <div 
                    className="relative cursor-pointer group"
                    onClick={() => setExpandedDiagram(expandedDiagram === index ? null : index)}
                  >
                    <img
                      src={imageUrl}
                      alt={description || `Diagram ${index + 1}`}
                      className="w-full h-auto"
                      onError={(e) => {
                        e.target.onerror = null;
                        e.target.src = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200"><rect fill="%23ddd"/><text x="50%" y="50%" text-anchor="middle" fill="%23999">Image not found</text></svg>';
                      }}
                    />
                    <div className="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-10 transition-all flex items-center justify-center">
                      <svg className="w-8 h-8 text-white opacity-0 group-hover:opacity-100 transition-opacity" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0zM10 7v3m0 0v3m0-3h3m-3 0H7" />
                      </svg>
                    </div>
                  </div>
                  {description && (
                    <div className="px-3 py-2 bg-gray-50 text-sm text-gray-600">
                      {description}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Tables */}
      {question.tables && question.tables.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-semibold text-gray-700 mb-2">Tables:</h4>
          {question.tables.map((table, index) => (
            <div key={index} className="bg-gray-50 rounded-lg p-4 border border-gray-200 mb-2">
              <pre className="text-xs text-gray-700 whitespace-pre-wrap font-mono">
                {typeof table === 'string' ? table : table.content}
              </pre>
            </div>
          ))}
        </div>
      )}

      {/* Position Info (optional, for debugging) */}
      {showBoundingBoxes && question.position && (
        <div className="mt-4 pt-4 border-t border-gray-200">
          <p className="text-xs text-gray-500">
            Position: [{question.position.map(p => Math.round(p)).join(', ')}]
          </p>
        </div>
      )}

      {/* Lightbox for expanded diagram */}
      {expandedDiagram !== null && (
        <div 
          className="fixed inset-0 bg-black bg-opacity-75 z-50 flex items-center justify-center p-4"
          onClick={() => setExpandedDiagram(null)}
        >
          <div className="relative max-w-4xl max-h-full">
            <button
              onClick={() => setExpandedDiagram(null)}
              className="absolute top-4 right-4 bg-white rounded-full p-2 shadow-lg hover:bg-gray-100"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            <img
              src={getDiagramUrl(
                typeof question.diagrams[expandedDiagram] === 'string' 
                  ? question.diagrams[expandedDiagram] 
                  : question.diagrams[expandedDiagram].image_path
              )}
              alt="Expanded diagram"
              className="max-w-full max-h-full rounded-lg"
              onClick={(e) => e.stopPropagation()}
            />
          </div>
        </div>
      )}
    </div>
  );
}
