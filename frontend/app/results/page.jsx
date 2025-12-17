'use client';

import { useEffect, useState, Suspense } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import QuestionViewer from '../../components/QuestionViewer';
import DownloadButton from '../../components/DownloadButton';

function ResultsContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [extractionData, setExtractionData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedPage, setSelectedPage] = useState('all');

  useEffect(() => {
    // Try to get data from session storage
    const storedData = sessionStorage.getItem('extraction_result');
    
    if (storedData) {
      try {
        const data = JSON.parse(storedData);
        setExtractionData(data);
        setLoading(false);
      } catch (err) {
        setError('Failed to load extraction data');
        setLoading(false);
      }
    } else {
      setError('No extraction data found. Please upload a PDF first.');
      setLoading(false);
    }
  }, []);

  const filteredQuestions = extractionData?.questions?.filter(q => 
    selectedPage === 'all' || q.page === parseInt(selectedPage)
  ) || [];

  const pageNumbers = extractionData?.questions
    ? [...new Set(extractionData.questions.map(q => q.page))].sort((a, b) => a - b)
    : [];

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center px-4">
        <div className="text-center">
          <div className="mb-4">
            <svg className="mx-auto h-16 w-16 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Error Loading Results</h2>
          <p className="text-gray-600 mb-6">{error}</p>
          <button
            onClick={() => router.push('/')}
            className="px-6 py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
          >
            Go Back Home
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b sticky top-0 z-10">
        <div className="container mx-auto px-4 py-4">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                Extraction Results
              </h1>
              {extractionData?.source_pdf && (
                <p className="text-sm text-gray-600 mt-1">
                  {extractionData.source_pdf}
                </p>
              )}
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={() => router.push('/')}
                className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
              >
                ← Back
              </button>
              <DownloadButton 
                data={extractionData} 
                filename={`extraction-${extractionData?.extraction_id?.slice(0, 8)}.json`}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="container mx-auto px-4 py-8">
        <div className="grid lg:grid-cols-4 gap-8">
          {/* Sidebar */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-lg shadow-md p-6 sticky top-24">
              {/* Metadata */}
              <h3 className="font-semibold text-gray-900 mb-4">Summary</h3>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">Total Pages:</span>
                  <span className="font-semibold">{extractionData?.total_pages || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Questions:</span>
                  <span className="font-semibold">{extractionData?.extraction_metadata?.total_questions || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Diagrams:</span>
                  <span className="font-semibold">{extractionData?.extraction_metadata?.total_diagrams || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Model:</span>
                  <span className="font-semibold text-xs">{extractionData?.extraction_metadata?.model || 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">DPI:</span>
                  <span className="font-semibold">{extractionData?.extraction_metadata?.dpi || 'N/A'}</span>
                </div>
              </div>

              {/* Validation Status */}
              {extractionData?.validation && (
                <div className="mt-6 pt-6 border-t">
                  <h3 className="font-semibold text-gray-900 mb-3">Validation</h3>
                  <div className={`px-3 py-2 rounded-lg text-sm font-medium ${
                    extractionData.validation.valid 
                      ? 'bg-green-100 text-green-800' 
                      : 'bg-yellow-100 text-yellow-800'
                  }`}>
                    {extractionData.validation.valid ? '✓ Passed' : '⚠ Has Warnings'}
                  </div>
                  {(extractionData.validation.total_errors > 0 || extractionData.validation.total_warnings > 0) && (
                    <div className="mt-2 text-xs space-y-1">
                      {extractionData.validation.total_errors > 0 && (
                        <p className="text-red-600">Errors: {extractionData.validation.total_errors}</p>
                      )}
                      {extractionData.validation.total_warnings > 0 && (
                        <p className="text-yellow-600">Warnings: {extractionData.validation.total_warnings}</p>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Page Filter */}
              {pageNumbers.length > 0 && (
                <div className="mt-6 pt-6 border-t">
                  <h3 className="font-semibold text-gray-900 mb-3">Filter by Page</h3>
                  <select
                    value={selectedPage}
                    onChange={(e) => setSelectedPage(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  >
                    <option value="all">All Pages</option>
                    {pageNumbers.map(page => (
                      <option key={page} value={page}>Page {page}</option>
                    ))}
                  </select>
                </div>
              )}
            </div>
          </div>

          {/* Main Content */}
          <div className="lg:col-span-3">
            {filteredQuestions.length === 0 ? (
              <div className="bg-white rounded-lg shadow-md p-12 text-center">
                <svg className="mx-auto h-16 w-16 text-gray-400 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p className="text-gray-600">No questions found</p>
              </div>
            ) : (
              <div className="space-y-6">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-xl font-semibold text-gray-900">
                    {selectedPage === 'all' 
                      ? `All Questions (${filteredQuestions.length})` 
                      : `Page ${selectedPage} (${filteredQuestions.length} questions)`
                    }
                  </h2>
                </div>

                {filteredQuestions.map((question, index) => (
                  <QuestionViewer
                    key={question.id || index}
                    question={question}
                    backendUrl={process.env.NEXT_PUBLIC_BACKEND_URL}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ResultsPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    }>
      <ResultsContent />
    </Suspense>
  );
}
