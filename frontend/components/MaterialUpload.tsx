'use client';

import { useState } from 'react';
import { materialsApi } from '@/lib/api';

interface MaterialUploadProps {
  userEmail: string;
  subjectId: string;
  userSubjectId: string;
  topic_id: string | null;
  onUploadSuccess?: () => void;
}

export default function MaterialUpload({
  userEmail,
  subjectId,
  userSubjectId,
  topic_id,
  onUploadSuccess
}: MaterialUploadProps) {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState('');

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setMessage('');
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setMessage('⚠️ Please select a file first');
      return;
    }

    setUploading(true);
    setMessage('');

    try {
      const response = await materialsApi.upload(
        file, 
        userEmail, 
        subjectId, 
        topic_id || undefined
      );
      
      setMessage(`✅ ${response.message}`);
      setFile(null);

      // Reset file input
      const fileInput = document.getElementById('file-input') as HTMLInputElement;
      if (fileInput) fileInput.value = '';

      // Notify parent of successful upload
      onUploadSuccess?.();

      // Auto-dismiss success message after 5 seconds
      setTimeout(() => {
        setMessage('');
      }, 5000);
      
    } catch (error) {
      let errorMsg = 'Failed to upload file';
      if (error instanceof Error) {
        // Parse and clean up error messages
        const msg = error.message;
        if (msg.includes('value too long') || msg.includes('character varying')) {
          errorMsg = 'Upload failed due to a data length issue. Please contact support.';
        } else if (msg.includes('File type') && msg.includes('not supported')) {
          errorMsg = 'File type not supported. Please use PDF, DOCX, or TXT.';
        } else if (msg.includes('not found')) {
          errorMsg = 'Subject not found. Please try again.';
        } else {
          errorMsg = msg;
        }
      }
      setMessage(`Upload failed: ${errorMsg}`);
      console.error('Upload error:', error);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-4">
        <div className="flex-1">
          <label 
            htmlFor="file-input" 
            className="block text-sm font-medium text-gray-700 mb-2"
          >
            Upload Study Material
          </label>
          <input
            id="file-input"
            type="file"
            onChange={handleFileChange}
            accept=".pdf,.docx,.txt" 
            className="block w-full text-sm text-gray-500
              file:mr-4 file:py-2 file:px-4
              file:rounded-lg file:border-0
              file:text-sm file:font-semibold
              file:bg-blue-50 file:text-blue-700
              hover:file:bg-blue-100
              cursor-pointer"
            disabled={uploading}
          />
          <p className="text-xs text-gray-500 mt-1">
            Supported formats: PDF, DOCX, TXT
          </p>
        </div>

        <button
          onClick={handleUpload}
          disabled={!file || uploading}
          className="px-6 py-2 bg-blue-600 text-white rounded-lg 
            hover:bg-blue-700 disabled:bg-gray-300 
            disabled:cursor-not-allowed font-medium
            transition-colors"
        >
          {uploading ? 'Uploading...' : 'Upload'}
        </button>
      </div>

      {/* File info */}
      {file && (
        <div className="text-sm text-gray-600">
          Selected: <span className="font-medium">{file.name}</span> 
          ({(file.size / 1024 / 1024).toFixed(2)} MB)
        </div>
      )}

      {/* Status message */}
      {message && (
        <div className={`text-sm font-medium p-3 rounded-lg ${
          message.includes('✅') 
            ? 'bg-green-50 text-green-700 border border-green-200' 
            : message.includes('⚠️')
            ? 'bg-yellow-50 text-yellow-700 border border-yellow-200'
            : 'bg-red-50 text-red-700 border border-red-200'
        }`}>
          {message}
        </div>
      )}
    </div>
  );
}