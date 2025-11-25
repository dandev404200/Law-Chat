<script setup>
import { VuePDF, usePDF } from '@tato30/vue-pdf';
import '@tato30/vue-pdf/style.css';
import { ref, watch, nextTick } from 'vue';

const props = defineProps({
  pdfFile: {
    type: File,
    required: true
  },
  highlightRange: {
    type: Object,
    default: null
    // Expected format: { startPage: 5, startLine: 12, endPage: 6, endLine: 20 }
  }
});

// Convert File to URL for vue-pdf
const pdfUrl = ref(null);
const totalPages = ref(0);
const currentPageInput = ref(1);

// Create object URL from File
watch(() => props.pdfFile, (file) => {
  if (file) {
    if (pdfUrl.value) {
      URL.revokeObjectURL(pdfUrl.value);
    }
    pdfUrl.value = URL.createObjectURL(file);
  }
}, { immediate: true });

// Load PDF
const { pdf, pages } = usePDF(pdfUrl);

// Watch for PDF load to get total pages
watch(pages, (newPages) => {
  if (newPages) {
    totalPages.value = newPages;
  }
});

// Watch for highlight range changes to auto-scroll and highlight
watch(() => props.highlightRange, (range) => {
  if (range) {
    // Jump to the start page (+1 for intro/cover page offset)
    const targetPage = range.startPage + 1;
    scrollToPage(targetPage);

    // Trigger highlighting for all pages (needs delay to allow render)
    nextTick(() => {
      updateAllHighlights();
    });
  } else {
    clearAllHighlights();
  }
}, { deep: true });

const scrollToPage = (pageNum) => {
  if (pageNum >= 1 && pageNum <= totalPages.value) {
    currentPageInput.value = pageNum;
    nextTick(() => {
      const pageElement = document.getElementById(`pdf-page-${pageNum}`);
      if (pageElement) {
        pageElement.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  }
};

// Core Highlighting Logic: Determine geometry, then find intersecting text spans
// These constants match our calibrated geometric overlay
const LINE_HEIGHT_PCT = 3.2;
const TOP_OFFSET_PCT = 10.2;

const getTargetVerticalRange = (pageNum) => {
  const currentDocPage = pageNum - 1;

  if (!props.highlightRange || currentDocPage < props.highlightRange.startPage || currentDocPage > props.highlightRange.endPage) {
    return null;
  }

  const range = props.highlightRange;
  const isStartPage = currentDocPage === range.startPage;
  const isEndPage = currentDocPage === range.endPage;

  let startLine = 1;
  let endLine = 25;

  if (isStartPage) {
    startLine = range.startLine;
  }

  if (isEndPage) {
    endLine = range.endLine;
  }

  if (startLine < 1) startLine = 1;

  // Calculate expected vertical range for these lines
  const topPct = TOP_OFFSET_PCT + ((startLine - 1) * LINE_HEIGHT_PCT);
  const heightPct = (endLine - startLine + 1) * LINE_HEIGHT_PCT;
  const bottomPct = topPct + heightPct;

  return { min: topPct, max: bottomPct };
};

const handlePageLoaded = (event) => {
  // Wait for text layer to populate in DOM
  setTimeout(() => {
    updatePageHighlight(event.page);
  }, 300);
};

// Apply highlights to a specific page by directly styling text spans
const updatePageHighlight = (pageNum) => {
  const range = getTargetVerticalRange(pageNum);
  const container = document.getElementById(`pdf-page-${pageNum}`);

  if (!container) return;

  // 1. Clear existing highlights on this page
  const highlightedSpans = container.querySelectorAll('.highlighted-text');
  highlightedSpans.forEach(span => span.classList.remove('highlighted-text'));

  if (!range) return;

  // 2. Find text layer spans
  // We search all spans within the container.
  const spans = container.querySelectorAll('span');

  spans.forEach(span => {
    // Skip spans that aren't part of the text layer positioning flow
    if (!span.offsetParent) return;

    // Ignore whitespace/empty spans to avoid highlighting blank areas
    if (!span.textContent.trim()) return;

    // Calculate position relative to the text layer using offset metrics
    // This is robust against scaling and different unit types (px vs %)
    const layerHeight = span.offsetParent.offsetHeight;
    if (layerHeight === 0) return;

    const spanTopPct = (span.offsetTop / layerHeight) * 100;

    // Check if span falls within the target vertical range
    // We add a tiny buffer to capture spans that might be slightly misaligned
    if (spanTopPct >= (range.min - 0.5) && spanTopPct <= (range.max + 0.5)) {
      span.classList.add('highlighted-text');
    }
  });
};

const updateAllHighlights = () => {
  for (let i = 1; i <= totalPages.value; i++) {
    updatePageHighlight(i);
  }
};

const clearAllHighlights = () => {
  const highlighted = document.querySelectorAll('.highlighted-text');
  highlighted.forEach(el => el.classList.remove('highlighted-text'));
};

// Expose methods
defineExpose({
  goToPage: scrollToPage,
  jumpToLineRange: (range) => {
    if (range) {
      scrollToPage(range.startPage + 1);
      // Note: Watcher will trigger updateAllHighlights
    }
  }
});
</script>

<template>
  <div class="pdf-viewer-container flex flex-col h-full bg-gray-100">
    <!-- PDF Controls -->
    <div
      class="pdf-controls bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between shadow-sm z-10">
      <div class="flex items-center gap-3">
        <div class="flex items-center gap-2 text-sm">
          <span class="text-gray-600">Jump to page:</span>
          <input v-model.number="currentPageInput" type="number" min="1" :max="totalPages"
            class="w-16 px-2 py-1 border border-gray-300 rounded text-center focus:outline-none focus:ring-2 focus:ring-primary"
            @change="scrollToPage(currentPageInput)" />
          <span class="text-gray-600">/ {{ totalPages }}</span>
        </div>
      </div>

      <div class="text-sm text-gray-600 font-medium">
        {{ pdfFile?.name || 'Deposition Transcript' }}
      </div>
    </div>

    <!-- Line Range Indicator Banner -->
    <div v-if="highlightRange"
      class="bg-yellow-100 border-l-4 border-yellow-500 px-4 py-3 flex items-center gap-3 z-10">
      <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 text-yellow-600 flex-shrink-0" fill="none"
        viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
          d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
      <span class="text-sm font-medium text-yellow-800">
        Viewing: Page {{ highlightRange.startPage }}, Lines {{ highlightRange.startLine }}-{{
          highlightRange.endLine }}
        <span v-if="highlightRange.startPage !== highlightRange.endPage">
          (continues to Page {{ highlightRange.endPage }})
        </span>
      </span>
    </div>

    <!-- PDF Display Area (Scrollable) -->
    <div class="pdf-display flex-1 overflow-auto p-4">
      <div v-if="pdf" class="max-w-4xl mx-auto space-y-4">
        <!-- Loop through all pages -->
        <div v-for="page in totalPages" :key="page" :id="`pdf-page-${page}`"
          class="bg-white shadow-lg relative page-container overflow-hidden">
          <!--
            Pass page number to handler.
            @loaded emits when PDF rendering completes, triggering text highlight logic
          -->
          <VuePDF :pdf="pdf" :page="page" text-layer class="pdf-page" @loaded="handlePageLoaded({ page })" />

          <!-- Page Number Indicator -->
          <div class="absolute bottom-2 right-4 text-xs text-gray-400 font-mono">
            {{ page }}
          </div>
        </div>
      </div>
      <div v-else class="flex items-center justify-center h-full">
        <div class="text-center">
          <svg class="animate-spin h-12 w-12 text-primary mx-auto mb-4" xmlns="http://www.w3.org/2000/svg" fill="none"
            viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z">
            </path>
          </svg>
          <p class="text-gray-600">Loading PDF...</p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.pdf-viewer-container {
  min-height: 0;
}

.pdf-display {
  background: #f5f5f5;
}

.pdf-page {
  /* width: 100%; */
}

.page-container {
  min-height: 200px;
  /* Prevent collapse during loading */
}

/* Ensure PDF renders properly */
:deep(.vue-pdf-embed) {
  /* width: 100%; */
}



/*
  Direct Text Highlight Style
  Applied dynamically to PDF text layer spans
*/
:deep(.highlighted-text) {
  background-color: rgba(250, 204, 21, 0.5) !important;
  /* yellow-400 */
  border-radius: 3px;
  box-shadow: 0 0 4px rgba(250, 204, 21, 0.3);
}
</style>
