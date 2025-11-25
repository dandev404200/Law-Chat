<script setup>
import { ref, onMounted, watch, computed, inject } from 'vue';
import { summarizeDeposition } from '../services/api';
import PdfViewer from '../components/PdfViewer.vue';
import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import { useMatterStore } from '../stores/matterStore';

// Get sidebar state from parent
const sidebarOpen = inject('sidebarOpen', ref(true));
const toggleSidebar = inject('toggleSidebar', () => { });

const { selectedMatter } = useMatterStore();

// Create matter-scoped storage key
const STORAGE_KEY = computed(() => `deposition_summary_data_${selectedMatter.value.id}`);

const fileInput = ref(null);
const selectedFile = ref(null);
const isProcessing = ref(false);
const summaries = ref([]);
const error = ref(null);
const pdfViewerRef = ref(null);
const currentHighlight = ref(null);
const fileMetadata = ref(null); // Store file metadata separately
const hasActualFile = ref(false); // Track if we have a real File object

// Load data from localStorage on mount
onMounted(() => {
  loadMatterData();
});

// Watch for matter changes and reload data
watch(selectedMatter, () => {
  loadMatterData();
}, { deep: true });

const loadMatterData = () => {
  // Clear current state
  summaries.value = [];
  selectedFile.value = null;
  fileMetadata.value = null;
  hasActualFile.value = false;
  error.value = null;
  currentHighlight.value = null;

  // Load data for current matter
  const savedData = localStorage.getItem(STORAGE_KEY.value);
  if (savedData) {
    try {
      const parsed = JSON.parse(savedData);
      summaries.value = parsed.summaries || [];
      fileMetadata.value = parsed.fileMetadata || null;
      // Don't set selectedFile - we don't have the actual file
      hasActualFile.value = false;
    } catch (e) {
      console.error('Error loading saved data:', e);
      localStorage.removeItem(STORAGE_KEY.value);
    }
  }
};

// Save data to localStorage whenever summaries change
watch(summaries, (newSummaries) => {
  if (newSummaries.length > 0) {
    const metadata = selectedFile.value ? {
      name: selectedFile.value.name,
      size: selectedFile.value.size,
      type: selectedFile.value.type
    } : fileMetadata.value;

    const dataToSave = {
      summaries: newSummaries,
      fileMetadata: metadata,
      savedAt: new Date().toISOString()
    };
    localStorage.setItem(STORAGE_KEY.value, JSON.stringify(dataToSave));
    fileMetadata.value = metadata;
  }
}, { deep: true });

const handleFileSelect = (event) => {
  const file = event.target.files[0];
  if (file && file.type === 'application/pdf') {
    selectedFile.value = file;
    hasActualFile.value = true;
    error.value = null;
  } else {
    error.value = 'Please select a valid PDF file';
    selectedFile.value = null;
    hasActualFile.value = false;
  }
};

const triggerFileInput = () => {
  fileInput.value.click();
};

const reuploadFileInput = ref(null);

const triggerReuploadInput = () => {
  reuploadFileInput.value.click();
};

const handleReupload = (event) => {
  const file = event.target.files[0];
  if (file && file.type === 'application/pdf') {
    selectedFile.value = file;
    hasActualFile.value = true;
    error.value = null;
    // Don't clear summaries - just load the PDF for viewing
  } else {
    error.value = 'Please select a valid PDF file';
  }
};

const processSummary = async () => {
  if (!selectedFile.value) {
    error.value = 'Please select a PDF file first';
    return;
  }

  isProcessing.value = true;
  error.value = null;
  summaries.value = [];

  try {
    const data = await summarizeDeposition(selectedFile.value);
    summaries.value = data.summaries || [];
    hasActualFile.value = true;
    // Data will be saved to localStorage via the watch
  } catch (err) {
    error.value = err.message || 'An error occurred while processing the deposition';
    console.error('Processing error:', err);
  } finally {
    isProcessing.value = false;
  }
};

const clearResults = () => {
  selectedFile.value = null;
  summaries.value = [];
  error.value = null;
  currentHighlight.value = null;
  fileMetadata.value = null;
  hasActualFile.value = false;
  if (fileInput.value) {
    fileInput.value.value = '';
  }
  if (reuploadFileInput.value) {
    reuploadFileInput.value.value = '';
  }
  // Clear from localStorage
  localStorage.removeItem(STORAGE_KEY.value);
};

// Parse page:line string like "5:12-6:20" into range object
const parsePageLine = (pageLineStr) => {
  const match = pageLineStr.match(/(\d+):(\d+)-(\d+):(\d+)/);
  if (match) {
    return {
      startPage: parseInt(match[1]),
      startLine: parseInt(match[2]),
      endPage: parseInt(match[3]),
      endLine: parseInt(match[4])
    };
  }
  return null;
};

// Handle clicking on page:line citation
const handleCitationClick = (pageLineStr) => {
  const range = parsePageLine(pageLineStr);
  if (range) {
    currentHighlight.value = range;
    // Scroll to PDF viewer if needed
    const pdfSection = document.getElementById('pdf-viewer-section');
    if (pdfSection) {
      pdfSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }
};

const downloadPDF = () => {
  if (summaries.value.length === 0) return;

  // Create new PDF document
  const doc = new jsPDF();

  // Get filename from original PDF (use metadata if file not available)
  const sourceName = selectedFile.value?.name || fileMetadata.value?.name || 'deposition.pdf';
  const originalFilename = sourceName.replace('.pdf', '');
  const filename = `${originalFilename}_summary.pdf`;

  // Add title
  doc.setFontSize(18);
  doc.setFont(undefined, 'bold');
  doc.text('Deposition Summary', 14, 20);

  // Add metadata
  doc.setFontSize(10);
  doc.setFont(undefined, 'normal');
  doc.text(`Source: ${sourceName}`, 14, 28);
  doc.text(`Total Entries: ${summaries.value.length}`, 14, 34);
  doc.text(`Generated: ${new Date().toLocaleString()}`, 14, 40);

  // Prepare table data
  const tableData = summaries.value.map(summary => [
    summary.page_line,
    summary.summary,
    summary.subject
  ]);

  // Add table
  autoTable(doc, {
    startY: 48,
    head: [['Page:Line', 'Summary', 'Subject']],
    body: tableData,
    styles: {
      fontSize: 9,
      cellPadding: 4,
      overflow: 'linebreak',
      lineColor: [200, 200, 200],
      lineWidth: 0.1
    },
    headStyles: {
      fillColor: [25, 46, 91], // Primary dark color
      textColor: [255, 255, 255],
      fontStyle: 'bold',
      halign: 'left'
    },
    columnStyles: {
      0: { cellWidth: 30, halign: 'left' }, // Page:Line
      1: { cellWidth: 100, halign: 'left' }, // Summary
      2: { cellWidth: 50, halign: 'left' }  // Subject
    },
    alternateRowStyles: {
      fillColor: [249, 250, 251]
    },
    margin: { top: 48, left: 14, right: 14 }
  });

  // Save the PDF
  doc.save(filename);
};
</script>

<template>
  <main class="flex-1 flex flex-col h-full w-full relative bg-neutral-light min-w-0">
    <!-- Header -->
    <header class="bg-white h-16 border-b border-gray-200 flex items-center justify-between px-4 shadow-sm z-10">
      <div class="flex items-center gap-3">
        <!-- Hamburger button (when sidebar is closed) -->
        <button v-if="!sidebarOpen" @click="toggleSidebar"
          class="p-2 text-primary hover:bg-gray-100 rounded-lg transition-colors" title="Open Sidebar">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <h2 class="text-primary font-serif font-bold text-xl">Deposition Summary</h2>
      </div>
    </header>

    <!-- Main Content Area -->
    <div class="flex-1 overflow-hidden flex flex-col">
      <!-- Upload Section (shown when no results) -->
      <div v-if="summaries.length === 0" class="flex-1 overflow-y-auto p-4 md:p-8">
        <div class="max-w-4xl mx-auto space-y-6">
          <div class="bg-white rounded-lg shadow-soft p-6 border border-gray-200">
            <h3 class="text-lg font-semibold text-neutral-dark mb-4">Upload Deposition Transcript</h3>

            <div class="space-y-4">
              <!-- File Input (Hidden) -->
              <input ref="fileInput" type="file" accept=".pdf" @change="handleFileSelect" class="hidden" />

              <!-- File Selection Area -->
              <div class="flex items-center gap-4">
                <button @click="triggerFileInput"
                  class="px-6 py-3 bg-primary hover:bg-primary-dark text-white rounded-lg transition-colors shadow-md font-medium"
                  :disabled="isProcessing">
                  <span class="flex items-center gap-2">
                    <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24"
                      stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                        d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                    </svg>
                    Select PDF File
                  </span>
                </button>

                <div v-if="selectedFile" class="flex-1 flex items-center gap-3 text-sm text-neutral-dark">
                  <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 text-primary" fill="none" viewBox="0 0 24 24"
                    stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <span class="font-medium truncate">{{ selectedFile.name }}</span>
                  <span class="text-gray-500">({{ (selectedFile.size / 1024 / 1024).toFixed(2) }} MB)</span>
                </div>
              </div>

              <!-- Action Buttons -->
              <div class="flex items-center gap-3">
                <button @click="processSummary" :disabled="!selectedFile || isProcessing"
                  class="px-8 py-3 bg-accent-blue hover:bg-blue-600 text-white rounded-lg transition-colors shadow-md font-semibold disabled:opacity-50 disabled:cursor-not-allowed">
                  <span v-if="!isProcessing" class="flex items-center gap-2">
                    <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24"
                      stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                        d="M13 10V3L4 14h7v7l9-11h-7z" />
                    </svg>
                    Generate Summary
                  </span>
                  <span v-else class="flex items-center gap-2">
                    <svg class="animate-spin h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none"
                      viewBox="0 0 24 24">
                      <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                      <path class="opacity-75" fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z">
                      </path>
                    </svg>
                    Processing...
                  </span>
                </button>
              </div>

              <!-- Error Message -->
              <div v-if="error" class="p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3">
                <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 text-red-600 mt-0.5" fill="none"
                  viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div class="flex-1">
                  <p class="text-sm font-semibold text-red-800">Error</p>
                  <p class="text-sm text-red-700">{{ error }}</p>
                </div>
              </div>
            </div>
          </div>

          <!-- Empty State -->
          <div class="bg-white rounded-lg shadow-soft p-12 border border-gray-200 text-center">
            <svg xmlns="http://www.w3.org/2000/svg" class="h-16 w-16 mx-auto text-gray-300 mb-4" fill="none"
              viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <h3 class="text-lg font-semibold text-gray-600 mb-2">No Summary Generated Yet</h3>
            <p class="text-sm text-gray-500">Upload a deposition PDF and click "Generate Summary" to begin</p>
          </div>
        </div>
      </div>

      <!-- Results Section - 2 Column Layout (Summary Table | PDF Viewer) -->
      <div v-else class="flex-1 flex overflow-hidden">
        <!-- Left Column: Summary Table -->
        <div class="flex-1 flex flex-col overflow-hidden border-r border-gray-200">
          <!-- Table Header with Download and Clear Buttons -->
          <div class="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
            <div>
              <h3 class="text-lg font-semibold text-neutral-dark">Summary Results</h3>
              <p class="text-sm text-gray-600 mt-1">
                {{ summaries.length }} entries found
                <span v-if="fileMetadata" class="text-gray-500"> • {{ fileMetadata.name }}</span>
              </p>
            </div>
            <div class="flex items-center gap-3">
              <button @click="downloadPDF"
                class="px-4 py-2 bg-accent-blue hover:bg-blue-600 text-white rounded-lg transition-colors font-medium text-sm shadow-md flex items-center gap-2">
                <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24"
                  stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                Download PDF
              </button>
              <button @click="clearResults"
                class="px-4 py-2 bg-gray-200 hover:bg-gray-300 text-neutral-dark rounded-lg transition-colors font-medium text-sm">
                Clear Results
              </button>
            </div>
          </div>

          <!-- Scrollable Table -->
          <div class="flex-1 overflow-y-auto">
            <table class="w-full">
              <thead class="bg-primary-dark text-white sticky top-0 z-10">
                <tr>
                  <th class="px-6 py-4 text-left text-sm font-semibold uppercase tracking-wider w-32">Page:Line</th>
                  <th class="px-6 py-4 text-left text-sm font-semibold uppercase tracking-wider">Summary</th>
                  <th class="px-6 py-4 text-left text-sm font-semibold uppercase tracking-wider w-64">Subject</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-gray-200 bg-white">
                <tr v-for="(summary, index) in summaries" :key="index" class="hover:bg-gray-50 transition-colors">
                  <!-- Clickable Page:Line Cell -->
                  <td class="px-6 py-4 text-sm font-mono align-top">
                    <button @click="handleCitationClick(summary.page_line)"
                      class="text-accent-blue hover:text-blue-700 hover:underline font-semibold transition-colors text-left"
                      :title="`Jump to ${summary.page_line}`">
                      {{ summary.page_line }}
                    </button>
                  </td>
                  <td class="px-6 py-4 text-sm text-neutral-dark leading-relaxed align-top">
                    {{ summary.summary }}
                  </td>
                  <td class="px-6 py-4 align-top">
                    <span
                      class="inline-block px-3 py-1 bg-primary-light/10 text-primary-dark text-sm rounded-full font-medium">
                      {{ summary.subject }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Right Column: PDF Viewer -->
        <div id="pdf-viewer-section" class="w-[35%] flex flex-col bg-gray-100">
          <PdfViewer v-if="selectedFile && hasActualFile" ref="pdfViewerRef" :pdf-file="selectedFile"
            :highlight-range="currentHighlight" />

          <!-- Message when PDF not available (restored from localStorage) -->
          <div v-else class="flex items-center justify-center h-full p-8">
            <div class="text-center max-w-md">
              <svg xmlns="http://www.w3.org/2000/svg" class="h-16 w-16 mx-auto text-gray-300 mb-4" fill="none"
                viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <h3 class="text-lg font-semibold text-gray-600 mb-2">PDF Not Available</h3>
              <p class="text-sm text-gray-500 mb-4">
                The summary data has been restored, but the original PDF file is not available.
              </p>
              <p class="text-sm text-gray-600 mb-4">
                Upload the PDF to view it alongside the summary and use the page:line links.
              </p>

              <!-- Hidden file input for re-upload -->
              <input ref="reuploadFileInput" type="file" accept=".pdf" @change="handleReupload" class="hidden" />

              <!-- Re-upload button -->
              <button @click="triggerReuploadInput"
                class="px-6 py-3 bg-primary hover:bg-primary-dark text-white rounded-lg transition-colors shadow-md font-medium inline-flex items-center gap-2">
                <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24"
                  stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                    d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
                Upload PDF
              </button>

              <p v-if="fileMetadata" class="text-xs text-gray-400 mt-3">
                Expected file: {{ fileMetadata.name }}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </main>
</template>

<style scoped>
.fade-in-up {
  animation: fadeInUp 0.3s ease-out;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(10px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
