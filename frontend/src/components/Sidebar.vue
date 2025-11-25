<script setup>
import { ref, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { useMatterStore } from '../stores/matterStore';

defineProps({
  isOpen: Boolean,
  currentRoute: String
});

defineEmits(['close', 'toggle']);

const router = useRouter();
const { matters, selectedMatter, selectMatter } = useMatterStore();

// Dropdown state
const isDropdownOpen = ref(false);
const dropdownRef = ref(null);
const buttonRef = ref(null);

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value;
};

const handleMatterSelect = (matter) => {
  selectMatter(matter);
  isDropdownOpen.value = false;
};

const navigateTo = (routeName) => {
  router.push({ name: routeName });
};

// Click outside handler
const handleClickOutside = (event) => {
  if (
    dropdownRef.value &&
    buttonRef.value &&
    !dropdownRef.value.contains(event.target) &&
    !buttonRef.value.contains(event.target)
  ) {
    isDropdownOpen.value = false;
  }
};

onMounted(() => {
  document.addEventListener('click', handleClickOutside);
});

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside);
});
</script>

<template>
  <aside :class="[
    'bg-primary-dark text-white transition-[width] duration-300 ease-in-out flex flex-col shadow-xl overflow-hidden',
    isOpen ? 'w-72' : 'w-0'
  ]">
    <div class="w-72 flex flex-col h-full">
      <!-- Logo Area -->
      <div class="p-6 border-b border-primary-light/30 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <div
            class="w-10 h-10 bg-white rounded text-primary-dark flex items-center justify-center font-serif font-bold text-xl shadow-lg">
            B</div>
          <div>
            <h1 class="font-serif text-xl font-semibold tracking-wide">BCA</h1>
            <p class="text-xs text-gray-300 uppercase tracking-wider">Attorneys at Law</p>
          </div>
        </div>
        <!-- Close Button -->
        <button @click="$emit('close')"
          class="flex text-gray-400 hover:text-white transition-colors p-1 rounded hover:bg-primary-light"
          title="Collapse Sidebar">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
          </svg>
        </button>
      </div>

      <!-- Matter Context Switcher -->
      <div class="px-4 pt-4 pb-2 relative">
        <button ref="buttonRef" @click="toggleDropdown"
          class="w-full bg-accent-blue hover:bg-blue-600 text-white rounded-lg px-4 py-3 flex items-center justify-between transition-colors shadow-md">
          <div class="flex items-center gap-3 flex-1 min-w-0">
            <!-- Briefcase Icon -->
            <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 flex-shrink-0" fill="none" viewBox="0 0 24 24"
              stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
            <div class="text-left flex-1 min-w-0">
              <div class="font-semibold text-sm truncate">{{ selectedMatter.name }}</div>
              <div class="text-xs text-blue-100 truncate">{{ selectedMatter.client }}</div>
            </div>
          </div>
          <!-- Chevron Icon -->
          <svg xmlns="http://www.w3.org/2000/svg" :class="[
            'h-5 w-5 flex-shrink-0 transition-transform',
            isDropdownOpen ? 'rotate-180' : ''
          ]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
          </svg>
        </button>

        <!-- Dropdown Menu -->
        <div v-if="isDropdownOpen" ref="dropdownRef"
          class="absolute top-full left-4 right-4 mt-2 bg-white rounded-lg shadow-xl z-50 overflow-hidden border border-gray-200">
          <div class="px-3 py-2 bg-gray-50 border-b border-gray-200">
            <p class="text-xs font-semibold text-gray-500 uppercase tracking-wider">Switch Matter</p>
          </div>
          <div class="max-h-64 overflow-y-auto">
            <button v-for="matter in matters" :key="matter.id" @click="handleMatterSelect(matter)" :class="[
              'w-full text-left px-4 py-3 hover:bg-gray-50 transition-colors border-b border-gray-100 last:border-b-0',
              selectedMatter.id === matter.id ? 'bg-blue-50 border-l-4 border-l-accent-blue' : ''
            ]">
              <div class="font-semibold text-sm text-gray-900">{{ matter.name }}</div>
              <div class="text-xs text-gray-500 mt-0.5">{{ matter.client }}</div>
            </button>
          </div>
          <div class="border-t border-gray-200">
            <button
              class="w-full text-left px-4 py-3 hover:bg-gray-50 transition-colors text-accent-blue font-medium text-sm flex items-center gap-2">
              <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24"
                stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
              </svg>
              Create New Matter
            </button>
          </div>
        </div>
      </div>

      <!-- Navigation Menu -->
      <nav class="flex-1 overflow-y-auto px-3 py-4 space-y-2">
        <div class="px-3 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wider">Workflows</div>

        <!-- Chat Assistant Link -->
        <button @click="navigateTo('chat')" :class="[
          'w-full text-left px-4 py-3 rounded-md text-sm transition-colors flex items-center gap-3',
          currentRoute === 'chat'
            ? 'bg-accent-blue text-white font-semibold'
            : 'text-gray-300 hover:bg-primary-light hover:text-white'
        ]">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
          </svg>
          <span>Chat Assistant</span>
        </button>

        <!-- Deposition Summary Link -->
        <button @click="navigateTo('deposition-summary')" :class="[
          'w-full text-left px-4 py-3 rounded-md text-sm transition-colors flex items-center gap-3',
          currentRoute === 'deposition-summary'
            ? 'bg-accent-blue text-white font-semibold'
            : 'text-gray-300 hover:bg-primary-light hover:text-white'
        ]">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <span>Deposition Summary</span>
        </button>

        <!-- Case Files Link -->
        <button @click="navigateTo('case-files')" :class="[
          'w-full text-left px-4 py-3 rounded-md text-sm transition-colors flex items-center gap-3',
          currentRoute === 'case-files'
            ? 'bg-accent-blue text-white font-semibold'
            : 'text-gray-300 hover:bg-primary-light hover:text-white'
        ]">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
          </svg>
          <span>Case Files</span>
        </button>
      </nav>

      <!-- Footer Section -->
      <div class="border-t border-primary-light/30">
        <!-- Settings Link -->
        <button @click="navigateTo('settings')" :class="[
          'w-full text-left px-7 py-3 text-sm transition-colors flex items-center gap-3',
          currentRoute === 'settings'
            ? 'bg-accent-blue text-white font-semibold'
            : 'text-gray-300 hover:bg-primary-light hover:text-white'
        ]">
          <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          <span>Settings</span>
        </button>

        <!-- User Profile -->
        <div class="p-4 bg-primary-dark">
          <div class="flex items-center gap-3">
            <div class="w-9 h-9 rounded-full bg-primary-light flex items-center justify-center border border-gray-600">
              <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5 text-gray-300" fill="none" viewBox="0 0 24 24"
                stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                  d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
            </div>
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium text-white truncate">J. Attorney</p>
              <p class="text-xs text-gray-400 truncate">PARTNER</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </aside>
</template>

<style scoped>
/* Ensure dropdown appears above other content */
.z-50 {
  z-index: 50;
}
</style>
