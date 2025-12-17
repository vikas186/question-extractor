'use client';

export default function Loader({ steps = [], currentStep = 0, message = '' }) {
  const defaultSteps = [
    'Uploading PDF...',
    'Converting to images...',
    'Running OCR...',
    'Extracting diagrams...',
    'Validating...',
    'Complete!'
  ];

  const displaySteps = steps.length > 0 ? steps : defaultSteps;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 backdrop-blur-sm">
      <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full mx-4">
        {/* Spinner */}
        <div className="flex justify-center mb-6">
          <div className="relative">
            <div className="w-20 h-20 border-4 border-gray-200 rounded-full"></div>
            <div className="w-20 h-20 border-4 border-primary-600 rounded-full absolute top-0 left-0 animate-spin border-t-transparent"></div>
          </div>
        </div>

        {/* Current Message */}
        {message && (
          <p className="text-center text-lg font-semibold text-gray-900 mb-6">
            {message}
          </p>
        )}

        {/* Steps Progress */}
        <div className="space-y-3">
          {displaySteps.map((step, index) => (
            <div
              key={index}
              className={`flex items-center space-x-3 transition-all ${
                index === currentStep
                  ? 'text-primary-600 font-semibold'
                  : index < currentStep
                  ? 'text-green-600'
                  : 'text-gray-400'
              }`}
            >
              {/* Icon */}
              <div className="flex-shrink-0">
                {index < currentStep ? (
                  // Completed
                  <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                ) : index === currentStep ? (
                  // Current
                  <svg className="w-6 h-6 animate-pulse" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                ) : (
                  // Pending
                  <div className="w-6 h-6 rounded-full border-2 border-current"></div>
                )}
              </div>

              {/* Step Text */}
              <span className="text-sm">{step}</span>
            </div>
          ))}
        </div>

        {/* Progress Bar */}
        <div className="mt-6">
          <div className="bg-gray-200 rounded-full h-2 overflow-hidden">
            <div
              className="bg-primary-600 h-full transition-all duration-500 ease-out"
              style={{
                width: `${((currentStep + 1) / displaySteps.length) * 100}%`
              }}
            ></div>
          </div>
          <p className="text-center text-xs text-gray-500 mt-2">
            Step {currentStep + 1} of {displaySteps.length}
          </p>
        </div>

        {/* Note */}
        <p className="text-center text-xs text-gray-500 mt-4">
          Please don't close this window
        </p>
      </div>
    </div>
  );
}
