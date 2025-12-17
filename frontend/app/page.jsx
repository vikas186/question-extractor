'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import FileUploader from '../components/FileUploader';
import { uploadPDF } from '../lib/api';

export default function HomePage() {
  const router = useRouter();
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleFileSelect = (file) => {
    setSelectedFile(file);
    setError('');
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setError('Please select a PDF file first');
      return;
    }

    setLoading(true);
    setError('');

    try {
      // Call API to upload and extract
      const result = await uploadPDF(selectedFile);

      if (result.success) {
        // Store result in session storage
        sessionStorage.setItem('extraction_result', JSON.stringify(result));
        
        // Redirect to results page
        router.push(`/results?id=${result.extraction_id}`);
      } else {
        setError(result.error || 'Extraction failed. Please try again.');
      }
    } catch (err) {
      console.error('Upload error:', err);
      
      if (err.response) {
        // Server responded with error
        setError(err.response.data?.detail || err.response.data?.error || 'Server error occurred');
      } else if (err.request) {
        // No response from server
        setError('Cannot connect to server. Please ensure the backend is running on port 8000.');
      } else {
        // Other errors
        setError(err.message || 'An unexpected error occurred');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      <div className="container mx-auto px-4 py-12">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold text-gray-900 mb-4">
            PDF Question Paper Extractor
          </h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Extract questions, diagrams, equations, and tables from PDF question papers 
            using AI-powered OCR and computer vision
          </p>
        </div>

        {/* Features */}
        <div className="grid md:grid-cols-4 gap-6 mb-12 max-w-4xl mx-auto">
          <div className="text-center">
            <div className="bg-blue-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-3">
              <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <h3 className="font-semibold text-gray-800">Questions</h3>
            <p className="text-sm text-gray-600">Extract all Q&A</p>
          </div>

          <div className="text-center">
            <div className="bg-green-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-3">
              <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
            </div>
            <h3 className="font-semibold text-gray-800">Diagrams</h3>
            <p className="text-sm text-gray-600">Detect images</p>
          </div>

          <div className="text-center">
            <div className="bg-purple-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-3">
              <svg className="w-8 h-8 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
              </svg>
            </div>
            <h3 className="font-semibold text-gray-800">Equations</h3>
            <p className="text-sm text-gray-600">LaTeX format</p>
          </div>

          <div className="text-center">
            <div className="bg-yellow-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-3">
              <svg className="w-8 h-8 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M3 14h18m-9-4v8m-7 0h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
            </div>
            <h3 className="font-semibold text-gray-800">Tables</h3>
            <p className="text-sm text-gray-600">Structured data</p>
          </div>
        </div>

        {/* Upload Section */}
        <div className="max-w-2xl mx-auto">
          <FileUploader onFileSelect={handleFileSelect} loading={loading} />

          {error && (
            <div className="mt-6 p-4 bg-red-50 border-l-4 border-red-400 rounded">
              <div className="flex">
                <svg className="h-5 w-5 text-red-400" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
                <p className="ml-3 text-sm text-red-700">{error}</p>
              </div>
            </div>
          )}

          {selectedFile && !loading && (
            <div className="mt-6">
              <button
                onClick={handleUpload}
                className="w-full bg-primary-600 text-white py-4 px-6 rounded-lg font-semibold text-lg hover:bg-primary-700 transition-colors shadow-lg hover:shadow-xl"
              >
                Extract Question Paper
              </button>
            </div>
          )}

          {loading && (
            <div className="mt-6 text-center">
              <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
              <p className="mt-4 text-gray-600 font-medium">Uploading and processing...</p>
              <p className="text-sm text-gray-500">This may take a few minutes</p>
            </div>
          )}
        </div>

        {/* Info Section */}
        <div className="max-w-2xl mx-auto mt-16 text-center text-gray-600">
          <p className="text-sm">
            Powered by <span className="font-semibold">Gemini Vision</span>, <span className="font-semibold">LangChain</span>, and <span className="font-semibold">OpenCV</span>
          </p>
        </div>
      </div>
    </div>
  );
}
