import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000, // 5 minutes for extraction
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Upload PDF and extract data
 * @param {File} file - PDF file to upload
 * @returns {Promise<Object>} Extraction result
 */
export async function uploadPDF(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await apiClient.post('/api/extract', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
}

/**
 * Get extraction status (for polling if needed)
 * @param {string} id - Extraction ID
 * @returns {Promise<Object>} Status response
 */
export async function getExtractionStatus(id) {
  const response = await apiClient.get(`/api/status/${id}`);
  return response.data;
}

/**
 * Get extraction result
 * @param {string} id - Extraction ID
 * @returns {Promise<Object>} Extraction result
 */
export async function getExtractionResult(id) {
  const response = await apiClient.get(`/api/result/${id}`);
  return response.data;
}

/**
 * Get full URL for diagram image
 * @param {string} path - Relative path to diagram
 * @returns {string} Full URL
 */
export function getDiagramUrl(path) {
  // Remove leading slash if present
  const cleanPath = path.startsWith('/') ? path.slice(1) : path;
  return `${API_BASE_URL}/${cleanPath}`;
}

/**
 * Health check
 * @returns {Promise<Object>} Health status
 */
export async function healthCheck() {
  const response = await apiClient.get('/health');
  return response.data;
}

export default apiClient;
